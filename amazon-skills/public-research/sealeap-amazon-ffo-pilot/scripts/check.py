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
    where = text_field(data, "destination")
    missing = [k for k in ("route_confirmed", "eligible", "contract_checked", "same_unit",
                           "ownership_checked", "exit_terms_checked") if data.get(k) is not True]
    if missing:
        return {"state": "HOLD", "missing": missing}
    units = data.get("pilot_units")
    require(type(units) is int and units > 0, "pilot_units must be positive whole units")
    costs = {}
    for channel in ("ffo", "fba"):
        row = data[channel]
        require(row.get("currency") == currency, "convert using documented rates first")
        for check in ("fees_confirmed", "costs_confirmed"):
            require(check not in row or row[check] is True, "confirm seller costs before comparison")
        base = "supply_price" if channel == "ffo" else "retail_net"
        gross = scalar(row, base)
        cost = sum(scalar(row, key) for key in ("goods", "inbound", "fees", "ads", "returns"))
        costs[channel] = gross - cost
    downside = units * scalar(data, "exit_loss_per_unit") + scalar(data, "nonrecoverable_fixed")
    cash = units * scalar(data, "upfront_per_unit") + scalar(data, "nonrecoverable_fixed")
    issues = []
    if cash > scalar(data, "cash_limit"):
        issues.append("cash")
    if downside > scalar(data, "loss_limit"):
        issues.append("exit_loss")
    if costs["ffo"] < scalar(data, "minimum_contribution", signed=True):
        issues.append("contribution")
    return {"state": "HOLD" if issues else "PILOT_REVIEW", "market": where,
            "currency": currency, "unit_contribution": costs, "cash_needed": cash,
            "downside": downside, "limits_failed": issues}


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
