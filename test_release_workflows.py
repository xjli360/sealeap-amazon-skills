"""Reference-driven release regressions. No network or seller data."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import json
import runpy
import unittest


ROOT = Path(__file__).resolve().parent / "amazon-skills"


def load(slug, tool="check"):
    path = next(ROOT.glob("**/sealeap-" + slug + "/SKILL.md")).parent
    case = json.loads((path / "references" / (tool + ".example.json")).read_text())
    f = runpy.run_path(str(path / "scripts" / (tool + ".py")))["analyze"]
    return f, case


class Settlement(unittest.TestCase):
    def test_balance_is_not_cash(self):
        f, d = load("amazon-cashflow-reconciliation")
        result = f(d)
        self.assertEqual(result["operating_change"], -7)
        self.assertEqual(result["actual_bank_change"], -9)
        self.assertEqual(result["unexplained"], -2)
        self.assertEqual(result["ledger_gaps"], {})
        self.assertEqual(f(dict(d, other_cash=-2))["state"], "RECONCILED")

    def test_duplicates_scope_and_empty_ledger(self):
        f, d = load("amazon-cashflow-reconciliation")
        with self.assertRaises(ValueError):
            f(dict(d, events=d["events"] * 2))
        for key in ("scope", "currency"):
            sample = deepcopy(d)
            sample["events"][0][key] = "other"
            with self.assertRaises(ValueError):
                f(sample)
        flat = {k: {"start": 0, "end": 0, "confirmed_no_activity": True} for k in d["balances"]}
        d.update(profit=0, balances=flat)
        self.assertEqual(f(dict(d, events=[]))["state"], "RECONCILED")
        with self.assertRaises(ValueError):
            f(d)
        del flat["bank"]["confirmed_no_activity"]
        with self.assertRaises(ValueError):
            f(dict(d, events=[]))

    def test_activity_across_two_periods(self):
        f, d = load("xuanwu-amazon-reference-price-promotion-plan", "promotion_fees")
        self.assertEqual(f(d)["before_tax_unrounded"], 2005)
        self.assertEqual(f(d)["fees"][1]["variable"], 800)
        self.assertEqual(f(d)["fees"][1]["fixed"], 0)
        self.assertEqual(f(dict(d, lines=list(reversed(d["lines"])))), f(d))
        with self.assertRaises(ValueError):
            f(dict(d, lines=d["lines"] * 2))
        with self.assertRaises(ValueError):
            f(dict(d, terms_confirmed=False))

    def test_parent_day_and_cancellation(self):
        f, d = load("xuanwu-amazon-reference-price-promotion-plan", "promotion_fees")
        d.update(market="IN", currency="INR", kind="deal")
        def one(line, day, sales, ran=True):
            return dict(line=str(line), day=day, parent="P", currency="INR",
                        eligible_sales=sales, ran=ran, promotion=d["promotion"])
        d["lines"] = [one(1, "2027-01-05", 0), one(2, "2027-01-06", 100000),
                      one(3, "2027-01-06", 200000), one(4, "2027-01-07", 0, False)]
        self.assertEqual(f(d)["before_tax_unrounded"], 550)
        self.assertEqual(len(f(d)["fees"]), 2)
        d["lines"][0]["day"] = "2027-01-04"
        with self.assertRaises(ValueError):
            f(d)

    def test_japanese_promotion_currency(self):
        f, d = load("xuanwu-amazon-reference-price-promotion-plan", "promotion_fees")
        d.update(market="JP", currency="JPY")
        d["lines"] = [dict(d["lines"][0], currency="JPY", day="2027-04-01", eligible_sales=800000)]
        self.assertEqual(f(d)["before_tax_unrounded"], 900)
        d["lines"][0]["eligible_sales"] = 7000000
        self.assertEqual(f(d)["before_tax_unrounded"], 5100)
        with self.assertRaises(ValueError):
            f(dict(d, currency="USD"))


class Advertising(unittest.TestCase):
    def test_paid_clicks_and_multipliers(self):
        f, d = load("qiongqi-amazon-ppc-starting-bid-and-strategy", "bid_ceiling")
        x = f(dict(d, unit_session_percentage=0.4))
        self.assertEqual(x, f(d))
        self.assertEqual(x["target_mean_cpc"], Decimal("0.30"))
        self.assertEqual(x["auction_bid_bound"], Decimal("2.40"))
        self.assertEqual(x["observed_mean_cpc"], Decimal("0.35"))
        self.assertTrue(x["above_economic_limit"])
        self.assertEqual(f(dict(d, pre_ad_contribution=12))["effective_mean_ceiling"], Decimal("0.12"))
        for delta in ({"clicks": 0}, {"mature": False}, {"ad_sales": 0},
                      {"confirmed_factors": None}, {"comparable": False}):
            self.assertEqual(f({**d, **delta})["state"], "HOLD")
        for val in ("NaN", "Infinity", True, -1):
            with self.assertRaises(ValueError):
                f(dict(d, spend=val))

    def test_marginal_profit(self):
        f, d = load("taotie-amazon-sp-starter-structure-budget-pacing", "budget_delta")
        self.assertEqual(f(d)["net_change"], -6)
        self.assertEqual(f(d)["minimum_orders_to_break_even"], 3)
        self.assertEqual(f(dict(d, extra_retained_orders=3))["net_change"], 6)
        self.assertEqual(f(dict(d, comparable=False))["state"], "HOLD")
        self.assertIsNone(f(dict(d, unit_pre_ad_contribution=0))["minimum_orders_to_break_even"])

    def test_reissued_snapshot(self):
        f, d = load("amazon-unified-ad-report-analysis", "sb_replay")
        self.assertEqual(f(d)["deduplicated_spend"], 100)
        d["snapshots"][1]["spend"] = 92
        self.assertEqual(f(dict(d, snapshots=(d["snapshots"] * 2)[::-1]))["deduplicated_spend"], 92)
        d["snapshots"][1]["revision"] = 0
        with self.assertRaises(ValueError):
            f(d)
        d["snapshots"][0]["campaign"] = 42
        with self.assertRaises(ValueError):
            f(d)


class Logistics(unittest.TestCase):
    def test_ior(self):
        f, d = load("amazon-us-ior-readiness")
        self.assertEqual(f(d)["state"], "HOLD")
        self.assertFalse(f(d)["customs_release_determined"])
        del d["validation"]
        self.assertEqual(f(dict(d, ior="missing"))["state"], "STOP")
        self.assertEqual(f(dict(d, ace="rejected"))["state"], "STOP")
        self.assertEqual(f(dict(d, filing_date="2027-05-05"))["notice_scenario"], "proposed_warning_window")
        self.assertEqual(f(dict(d, filing_date="2027-05-06"))["notice_scenario"], "proposed_stricter_phase")
        clean = f(dict(d, ace="accepted", validation="no_issue", rule_confirmed=True))
        self.assertFalse(clean["customs_release_determined"])
        self.assertEqual(clean["state"], "BROKER_REVIEW")

    def test_ffo(self):
        f, d = load("amazon-ffo-pilot")
        self.assertEqual(f(d)["limits_failed"], ["exit_loss"])
        self.assertEqual(f(d)["unit_contribution"], {"fba": 250, "ffo": 200})
        self.assertEqual(f(dict(d, loss_limit=3600))["state"], "PILOT_REVIEW")
        self.assertEqual(f(dict(d, eligible=False))["state"], "HOLD")
        for field, val in (("fees_confirmed", False), ("currency", "USD"), ("fees", None)):
            with self.assertRaises(ValueError):
                f(dict(d, ffo={**d["ffo"], field: val}))


if __name__ == "__main__":
    unittest.main()
