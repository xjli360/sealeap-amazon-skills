"""Compare two sourced, per-unit FBA fee scenarios. Reads JSON, writes JSON to stdout."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def money(value, label):
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError(f"{label} must be a finite nonnegative amount")
    return number


def calculate(row):
    for key in ("sku", "market", "currency", "old_rate_version", "new_rate_version"):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f"Missing {key}")
    revenue = money(row["net_revenue"], "net revenue")
    others = money(row["other_variable_cost"], "other variable costs")
    denominator = money(row["ad_sales_basis"], "attributed sales basis")
    results = {}
    for period in ("old", "new"):
        fees = row[period + "_fees"]
        if not isinstance(fees, dict) or not fees or any(not name.strip() for name in fees):
            raise ValueError(f"Provide itemized {period} per-unit fees")
        total = sum(money(value, name) for name, value in fees.items())
        contribution = revenue - others - total
        results[period] = {
            "fees": str(total), "pre_ad_contribution": str(contribution),
            "break_even_acos_pct": str((100 * contribution / denominator).quantize(Decimal("0.01")))
            if denominator and contribution >= 0 else None,
        }
    delta = Decimal(results["new"]["pre_ad_contribution"]) - Decimal(results["old"]["pre_ad_contribution"])
    return {key: row[key] for key in ("sku", "market", "currency", "old_rate_version", "new_rate_version")} | {
        "scenarios": results, "contribution_change": str(delta), "basis": "supplied per-unit scenarios",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        rows = json.loads(args.input.read_text())
        if not isinstance(rows, list) or not rows:
            raise ValueError("Supply a nonempty list of SKU scenarios")
        print(json.dumps([calculate(row) for row in rows], indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, InvalidOperation) as error:
        parser.exit(2, f"Input error: {error}\n")


if __name__ == "__main__":
    main()
