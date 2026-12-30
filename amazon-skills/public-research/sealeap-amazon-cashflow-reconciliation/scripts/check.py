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
    entity = text_field(data, "scope")
    events = data.get("events")
    require(isinstance(events, list), "missing events")
    lines = ("receivable", "inventory", "payable", "bank")
    observed = {k: Decimal(0) for k in lines}
    seen = set()
    for row in events:
        require((row.get("currency"), row.get("scope")) == (currency, entity),
                "separate currencies and scopes")
        ledger = text_field(row, "ledger")
        require(ledger in lines, "invalid ledger")
        event = (ledger, text_field(row, "event"))
        require(event not in seen, "duplicate event in ledger")
        seen.add(event)
        observed[ledger] += scalar(row, "delta", signed=True)
    change = {}
    breaks = {}
    for name in lines:
        balance = data["balances"][name]
        change[name] = scalar(balance, "end", signed=True) - scalar(balance, "start", signed=True)
        active = any(key[0] == name for key in seen)
        no_activity = balance.get("confirmed_no_activity") is True
        require(not (active and no_activity), "ledger has flows despite no-activity confirmation")
        require(active or no_activity, "missing activity or explicit no-activity confirmation")
        difference = change[name] - observed[name]
        if difference != 0:
            breaks[name] = difference
    operating = (scalar(data, "profit", signed=True) + scalar(data, "non_cash", signed=True)
                 - change["receivable"] - change["inventory"] + change["payable"]
                 + scalar(data, "other_operating", signed=True))
    expected = operating + scalar(data, "other_cash", signed=True)
    gap = change["bank"] - expected
    return {"state": "RECONCILED" if not gap and not breaks else "HOLD",
            "scope": entity, "currency": currency, "ledger_gaps": breaks,
            "operating_change": operating, "expected_bank_change": expected,
            "actual_bank_change": change["bank"], "unexplained": gap}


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
