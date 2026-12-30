"""Local analysis of supplied data only. No account access or writes."""
import json
import sys
from pathlib import Path

from datetime import date

def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text_field(row, name):
    value = row.get(name)
    require(isinstance(value, str) and value.strip(), name + " must be nonempty text")
    return value.strip()


def analyze(data):
    when = date.fromisoformat(text_field(data, "filing_date"))
    status = data.get("ior") or "missing"
    response = data.get("ace") or "unknown"
    require(status in {"US", "foreign", "missing"}, "unknown IOR type")
    require(response in {"not_filed", "warning", "rejected", "accepted", "unknown"},
            "unrecognized ACE response")
    opened, cutoff = date(2027, 1, 5), date(2027, 5, 6)
    phase = ("prior_version" if when < opened else
             "proposed_warning_window" if when < cutoff else "proposed_stricter_phase")
    issues = []
    if response == "rejected":
        issues.append("actual_rejection")
    if status == "missing":
        issues.append("missing_ior_declaration")
    for name in ("identity_evidence", "authority_confirmed", "rule_confirmed"):
        if data.get(name) is not True:
            issues.append("check_" + name)
    # Only an authorized broker can confirm that the cited exception actually applies.
    risk = data.get("validation") or "unknown"
    require(risk in {"no_issue", "specified_failure", "other", "unknown"},
            "unsupported validation state")
    if risk == "specified_failure" and opened <= when < cutoff:
        issues.append("broker_review_of_specific_warning")
    elif risk != "no_issue":
        issues.append("resolve_validation_with_broker")
    if response in {"warning", "unknown"}:
        issues.append("check_actual_receipt")
    if when < opened:
        issues.append("check_prior_version")
    if response == "rejected" or status == "missing":
        state = "STOP"
    else:
        state = "HOLD" if issues else "BROKER_REVIEW"
    return {"state": state, "notice_scenario": phase, "receipt": response,
            "open_items": issues, "customs_release_determined": False}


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
