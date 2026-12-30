"""Local analysis of supplied data only. No account access or writes."""
import json
import sys
from pathlib import Path

from decimal import ROUND_CEILING

from decimal import Decimal, InvalidOperation


def number(value, field="amount", *, signed=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, float, Decimal)):
        raise ValueError(field + " must be numeric")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(field + " is invalid") from exc
    require(result.is_finite() and abs(result) < Decimal("1e16"), field + " is out of range")
    require(signed or result >= 0, field + " may not be negative")
    return result


def scalar(row, key, *, signed=False):
    return number(row.get(key), key, signed=signed)

def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text_field(row, name):
    value = row.get(name)
    require(isinstance(value, str) and value.strip(), name + " must be nonempty text")
    return value.strip()


def analyze(data):
    text_field(data, "currency")
    if data.get("mature") is not True or data.get("comparable") is not True:
        return {"state": "HOLD", "reason": "unmatched or immature windows"}
    spend = scalar(data, "test_spend") - scalar(data, "base_spend")
    require(spend > 0, "additional spend must be positive")
    diff = data["extra_retained_orders"]
    require(type(diff) is int, "use a signed order count")
    unit = scalar(data, "unit_pre_ad_contribution", signed=True)
    gain = unit * diff - spend
    needed = (spend / unit).to_integral_value(rounding=ROUND_CEILING) if unit > 0 else None
    return {"state": "REVIEW" if unit > 0 and gain > 0 else "HOLD",
            "incremental_spend": spend, "minimum_orders_to_break_even": needed,
            "net_change": gain, "causal_lift_proven": False}


def _unique(items):
    d = {}
    for key, value in items:
        require(key not in d, "duplicate JSON key")
        d[key] = value
    return d


def read_input(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
    require(isinstance(data, dict), "input must be an object")
    return data


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("provide one local input JSON file")
        result = analyze(read_input(sys.argv[1]))
        print(json.dumps(result, ensure_ascii=False, default=str, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        sys.exit("HOLD: " + str(exc))
