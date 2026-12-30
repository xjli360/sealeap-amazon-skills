"""Local analysis of supplied data only. No account access or writes."""
import json
import sys
from pathlib import Path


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
    currency = text_field(data, "currency")
    profile = text_field(data, "scope")
    clicks = data.get("clicks")
    require(type(clicks) is int and clicks >= 0, "clicks must be an integer")
    ratio = scalar(data, "target_acos")
    require(ratio > 0, "enter a positive ratio such as 0.20")
    if data.get("mature") is not True or data.get("comparable") is not True or not clicks:
        return {"state": "HOLD", "reason": "need mature comparable paid clicks"}
    sales = scalar(data, "ad_sales")
    target = ratio * sales / clicks
    margin_limit = scalar(data, "pre_ad_contribution", signed=True) / clicks
    actual = scalar(data, "spend") / clicks
    base = scalar(data, "base_bid")
    bound = None
    factors = data.get("confirmed_factors")
    if factors is not None:
        require(isinstance(factors, list) and factors, "empty factors")
        bound = base
        for raw in factors:
            factor = number(raw, "multiplier")
            require(factor > 0, "multipliers must be positive")
            bound *= factor
    limit = min(target, margin_limit)
    return {"state": "REVIEW" if limit > 0 and bound is not None else "HOLD",
            "scope": profile, "currency": currency, "target_mean_cpc": target,
            "margin_limit_per_click": margin_limit, "observed_mean_cpc": actual,
            "effective_mean_ceiling": max(Decimal(0), limit), "auction_bid_bound": bound,
            "above_economic_limit": actual > limit}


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
