"""Summarize matched postal observations in two windows without collecting addresses."""
import argparse
import json
from datetime import date, datetime
from pathlib import Path


def observations(rows, threshold, expected):
    out = {}
    for row in rows:
        postal = row["postal"]
        if not isinstance(postal, str) or not postal.strip() or postal in out:
            raise ValueError("Each window requires unique, nonempty postal sample identifiers")
        observed = datetime.fromisoformat(row["observed_local"])
        if observed.utcoffset() is None:
            raise ValueError("Use a local observation timestamp with UTC offset")
        status = row["status"]
        if status not in {"promised", "unavailable", "unknown"}:
            raise ValueError(f"Unknown status {status}")
        provided = {k: row[k] for k in expected if row.get(k) is not None}
        if "quantity" in provided and (type(provided["quantity"]) is not int or provided["quantity"] < 1):
            raise ValueError("An observed quantity must be a positive integer")
        changed = any(actual != expected[k] for k, actual in provided.items())
        matches = not changed and len(provided) == len(expected)
        resolved = "condition_changed" if changed else status if matches else "unknown"
        result = {"status": resolved, "earliest_days": None, "latest_days": None}
        if status == "promised":
            first, last = date.fromisoformat(row["earliest"]), date.fromisoformat(row["latest"])
            if not observed.date() <= first <= last:
                raise ValueError("Promise dates must be ordered and no earlier than observation")
            if matches:
                result["earliest_days"] = (first - observed.date()).days
                result["latest_days"] = (last - observed.date()).days
        out[postal] = result
    valid = [r["latest_days"] for r in out.values() if r["latest_days"] is not None]
    definite = sum(r["earliest_days"] is not None and r["earliest_days"] > threshold for r in out.values())
    latest_slow = sum(d > threshold for d in valid)
    return out, {"sampled": len(out), "with_dates": len(valid), "definite_slow": definite,
                 "latest_exceeds_threshold": latest_slow, "straddles_threshold": latest_slow - definite,
                 **{s: sum(r["status"] == s for r in out.values())
                    for s in ("unavailable", "unknown", "condition_changed")}}


def calculate(data):
    expected = {k: data[k] for k in ("market", "asin", "offer", "membership", "quantity")}
    if any(not isinstance(expected[k], str) or not expected[k].strip() for k in ("market", "asin", "offer", "membership")):
        raise ValueError("Market, ASIN, offer and membership condition are required")
    if type(expected["quantity"]) is not int or expected["quantity"] < 1:
        raise ValueError("Quantity must be a positive integer")
    threshold = data["slow_after_days"]
    if type(threshold) is not int or threshold < 0:
        raise ValueError("Threshold must be a nonnegative number of days")
    windows, summary = {}, {}
    for n in ("before", "after"):
        if not isinstance(data[n], list):
            raise ValueError("Each observation window must be a list")
        windows[n], summary[n] = observations(data[n], threshold, expected)
    comparisons = []
    for postal in sorted(windows["before"].keys() | windows["after"].keys()):
        old, new = [windows[n].get(postal, {"status": "not_sampled", "earliest_days": None, "latest_days": None}) for n in ("before", "after")]
        valid = old["latest_days"] is not None and new["latest_days"] is not None
        comparisons.append({"postal": postal, "before": old, "after": new,
                            "earliest_days_change": new["earliest_days"] - old["earliest_days"] if valid else None,
                            "latest_days_change": new["latest_days"] - old["latest_days"] if valid else None})
    return {"scope": expected, "summary": summary,
            "paired_promises": sum(r["latest_days_change"] is not None for r in comparisons),
            "postal_comparison": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(calculate(json.loads(args.input.read_text())), indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"Input error: {error}\n")


if __name__ == "__main__":
    main()
