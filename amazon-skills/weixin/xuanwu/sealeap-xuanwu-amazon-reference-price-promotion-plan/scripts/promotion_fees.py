"""Local analysis of supplied data only. No account access or writes."""
import json
import sys
from pathlib import Path

from datetime import date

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
    market = text_field(data, "market")
    promotion = text_field(data, "kind")
    ref = text_field(data, "promotion")
    config = {("US", "buy_get"): ("2027-01-15", "USD", "5", "0.02", "2000"),
              ("IN", "deal"): ("2027-01-05", "INR", "25", "0.0025", "500"),
              ("JP", "buy_get"): ("2027-04-01", "JPY", "100", "0.001", "5000")}
    require((market, promotion) in config, "unsupported market or promotion")
    start, currency, flat, rate, cap = config[market, promotion]
    require(text_field(data, "currency") == currency, "market currency mismatch")
    require(data.get("terms_confirmed") is True, "verify applicable terms first")
    entries = data["lines"]
    require(isinstance(entries, list) and entries, "missing running-day ledger")
    ids, amounts = set(), {}
    for row in entries:
        row_id = text_field(row, "line")
        require(row_id not in ids and row.get("promotion") == ref, "duplicate or wrong activity")
        ids.add(row_id)
        day = date.fromisoformat(text_field(row, "day"))
        require(day >= date.fromisoformat(start), "separate dates before the applicable schedule")
        require(row.get("currency") == currency, "currency mismatch")
        require(type(row.get("ran")) is bool, "running status required")
        value = scalar(row, "eligible_sales")
        if not row["ran"]:
            require(not value, "unstarted promotion with sales")
            continue
        key = (day.isoformat(), text_field(row, "parent")) if market == "IN" else (day.isoformat()[:7], ref)
        amounts[key] = amounts.get(key, Decimal(0)) + value
    paid = Decimal(0)
    total = Decimal(0)
    details = []
    for (period, target), value in sorted(amounts.items()):
        fixed = Decimal(flat) if market == "IN" or not details else Decimal(0)
        variable = min(Decimal(cap) - paid, Decimal(rate) * value)
        if market != "IN":
            paid += variable
        total += fixed + variable
        details.append({"period": period, "target": target, "fixed": fixed, "variable": variable})
    return {"currency": currency, "before_tax_unrounded": total, "fees": details}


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
