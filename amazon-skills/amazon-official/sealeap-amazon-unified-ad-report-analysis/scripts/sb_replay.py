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
    scope = text_field(data, "scope")
    names = {}
    reverse = set()
    for item in data["aliases"]:
        old, new = text_field(item, "old"), text_field(item, "new")
        require(old.isascii() and old.isdigit() and new.isascii() and new.isdigit(),
                "use original decimal identifier text")
        require(item.get("verified") is True and item.get("scope") == scope, "verify alias")
        require(old not in names and new not in reverse and old not in reverse and new not in names
                and old != new, "ambiguous or chained alias")
        names[old] = new
        reverse.add(new)
    latest, ids = {}, {}
    rows = data.get("snapshots")
    require(isinstance(rows, list) and rows, "expected snapshots")
    for row in rows:
        event, supplied = text_field(row, "event"), text_field(row, "campaign")
        require(row.get("scope") == scope and (supplied in names or supplied in reverse),
                "unmapped or out of scope")
        key = (names.get(supplied, supplied), text_field(row, "grain"))
        revision = row.get("revision")
        require(type(revision) is int and revision >= 0, "nonnegative revision required")
        spend = scalar(row, "spend")
        signature = (key, revision, spend)
        if event in ids:
            require(ids[event] == signature, "conflicting event")
            continue
        ids[event] = signature
        existing = latest.get(key)
        if existing and revision == existing[0]:
            require(spend == existing[1], "conflicting same-revision amounts")
        if existing is None or revision > existing[0]:
            latest[key] = (revision, spend)
    return {"scope": scope, "unique_events": len(ids), "snapshot_groups": len(latest),
            "deduplicated_spend": sum(v[1] for v in latest.values())}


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
