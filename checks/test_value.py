"""Synthetic outcome controls, with expectations derived separately from the code."""
from copy import deepcopy
from fractions import Fraction
import unittest
from unittest.mock import patch

from examples.buying.decisions import evaluate
from examples.buying.model import CHECKS, template
from rd1 import order_cost


def price(case, slot, amount, shipping=None, fees=None):
    row = case["offers"][slot]
    quote = row["delivery"]
    row["listing"]["price"] = quote["item"] = amount
    if shipping is not None:
        quote["shipping"] = shipping
    if fees is not None:
        quote["fees"] = fees
    quote["total"] = amount + quote["shipping"] + quote["tax"] + quote["fees"]


def economics():
    c = template()
    c["currency"] = "USD"
    c["buyer"].update(budget=1200, budget_currency="USD", mode="Quant", stress_bps=0)
    for slot, item, ship, fee, output, battery in [
        ("N", 1140, 30, 30, 100, 100), ("A", 760, 50, 30, 80, 83), ("B", 900, 40, 20, 96, 91)
    ]:
        row = c["offers"][slot]
        price(c, slot, item, ship, fee)
        row["delivery"]["currency"] = row["listing"]["currency"] = "USD"
        row["test"]["value"] = output
        row["inspection"].update(battery_pct=battery, repair=0, cost_currency="USD")
    for p in c["premium"].values():
        p.update(amount=0, currency="USD")
    c["peers"] = []
    return c


def policy():
    c = template()
    c["buyer"].update(budget=5200000, minimum_output=55, discount_bps=2500)
    c["premium"]["A"]["amount"] = 200000
    price(c, "N", 10000000, 0, 0)
    price(c, "A", 4500000, 60000, 40000)
    c["offers"]["A"]["test"]["value"] = 60
    for p, n in zip(c["peers"], [400, 440, 480, 500, 520, 560, 600]):
        p.update(ask=n*10000, day=c["as_of"])
    return c


class EconomicChecks(unittest.TestCase):
    def test_buyer_goal_changes_the_answer_without_rewriting_the_facts(self):
        c = economics()
        baseline = evaluate(c)
        for goal, selected in [("Least spend", ["A"]), ("Most output", ["N"]),
                               ("Output per cost", ["B"])]:
            c["buyer"]["goal"] = goal
            result = evaluate(c)
            self.assertEqual(result["answer"]["selected"], selected)
            self.assertEqual(result["offers"], baseline["offers"])
            self.assertFalse(result["answer"]["preference_used"])
            self.assertEqual(result["answer"]["sensitivity"] is None, goal != "Output per cost")

    def test_required_charge_alone_reverses_the_choice(self):
        c = economics()
        price(c, "N", 1000, 0, 0)
        price(c, "A", 850, 0, 0)
        c["offers"]["A"]["test"]["value"] = 90
        price(c, "B", 1250)
        before = evaluate(c)
        self.assertEqual(before["answer"]["selected"], ["A"])
        self.assertEqual(before["offers"]["A"]["economics"]["relative_value"], "18/17")
        price(c, "A", 850, fees=100)
        after = evaluate(c)
        self.assertEqual(after["answer"]["selected"], ["N"])
        self.assertEqual(after["offers"]["A"]["economics"]["relative_value"], "18/19")
        self.assertEqual(before["offers"]["N"], after["offers"]["N"])
        c["offers"]["A"]["delivery"]["fees"] = None
        result = evaluate(c)
        self.assertIsNone(result["offers"]["A"]["all_in"])
        self.assertEqual(result["answer"]["status"], "PROVISIONAL")
        self.assertIn("fees", result["answer"]["next"])

    def test_goal_protocol_and_threshold_must_use_the_same_units(self):
        c = template()
        c["buyer"]["protocol"] = "cpu-multi-v6"
        for row in c["offers"].values():
            row["test"]["protocol"] = "cpu-multi-v6"
        r = evaluate(c)
        self.assertEqual(r["answer"]["selected"], [])
        self.assertEqual(r["offers"]["A"]["d141"]["status"], "ABSTAIN")
        self.assertEqual(r["offers"]["A"]["d142"]["objective"]["status"], "ABSTAIN")
        c["buyer"]["minimum_output_unit"] = "points"
        self.assertEqual(evaluate(c)["answer"]["selected"], ["A"])
        c["offers"]["A"]["test"]["protocol"] = "cpu-single-v6"
        self.assertEqual(evaluate(c)["answer"]["selected"], ["B"])

    def test_exact_equivalence_and_reversal(self):
        c = economics()
        initial = evaluate(c)
        self.assertEqual(initial["answer"]["selected"], ["B"])
        self.assertEqual(initial["answer"]["most_output"], ["N"])
        self.assertEqual(initial["answer"]["least_spend"], ["A"])
        for slot, amount, cost, output, value in [
            ("N", 1200, "1200", "100", "1"),
            ("A", 840, "1050", "800/7", "8/7"),
            ("B", 960, "1000", "120", "6/5"),
        ]:
            row = initial["offers"][slot]
            self.assertEqual(row["all_in"], amount)
            e = row["economics"]
            self.assertEqual((e["cost_at_new_output"], e["output_at_new_cost"], e["relative_value"]),
                             (cost, output, value))
        self.assertEqual(initial["answer"]["sensitivity"]["first_losing_all_in"], 1009)
        for ask, lead in [(721, ["B"]), (720, ["A", "B"]), (719, ["A"]), (700, ["A"])]:
            price(c, "A", ask)
            result = evaluate(c)
            self.assertEqual(result["answer"]["selected"], lead)
            for slot in ("N", "B"):
                self.assertEqual(initial["offers"][slot], result["offers"][slot])
        a = result["offers"]["A"]
        self.assertEqual((a["all_in"], a["economics"]["cost_at_new_output"],
                          a["economics"]["output_at_new_cost"]), (780, "975", "1600/13"))

    def test_discrete_crossing_and_partial_preference(self):
        c = template()
        for amount, winner in [(181818, ["A"]), (181819, ["B"])]:
            c["offers"]["A"]["inspection"]["repair"] = amount
            self.assertEqual(evaluate(c)["answer"]["selected"], winner)
        del c["offers"]["B"]["preference"]
        result = evaluate(c)
        self.assertTrue(result["answer"]["limitations"])
        self.assertIsNone(result["offers"]["B"]["d142"]["wtp"])
        self.assertEqual(result["offers"]["B"]["d142"]["personal"]["status"], "ABSTAIN")

    def test_isolate_missing_fee_mismatch_and_unproven_battery(self):
        for section, field, value in [("delivery", "fees", None), ("test", "protocol", "wrong-preset"),
                                      ("inspection", "battery_pct", None), ("inspection", "battery_pct", 79)]:
            c = economics()
            c["offers"]["B"][section][field] = value
            result = evaluate(c)
            b = result["offers"]["B"]
            self.assertEqual(result["answer"]["selected"], ["A"])
            self.assertEqual(b["all_in"], None if section == "delivery" else 960)
            self.assertEqual(b["fit"], "PASS" if section == "delivery" else "FAIL" if value == 79 else "UNKNOWN")
            self.assertEqual(b["economics"]["relative_value"], "6/5" if section == "inspection" else None)
            self.assertFalse(result["answer"]["purchase_authorized"])

    def test_time_direction_and_reported_results(self):
        c = economics()
        c["buyer"].update(protocol="encode-time-v1")
        for slot, duration in zip("NAB", (36, 45, 40)):
            c["offers"][slot]["test"].update(protocol="encode-time-v1", value=duration)
        result = evaluate(c)
        self.assertEqual([result["offers"][k]["capacity"] for k in "NAB"], ["100", "80", "90"])
        self.assertEqual(result["offers"]["A"]["economics"]["relative_value"], "8/7")
        c["offers"]["A"]["test"]["basis"] = "reported"
        self.assertIsNone(evaluate(c)["offers"]["A"]["capacity"])

    def test_editable_unit_repair_changes_only_a(self):
        c = template()
        before = deepcopy(c)
        initial = evaluate(c)
        self.assertEqual(before, c)
        self.assertEqual(initial["answer"]["selected"], ["A"])
        self.assertEqual(initial["answer"]["sensitivity"]["first_losing_all_in"], 7681819)
        self.assertFalse(initial["answer"]["sensitivity"]["robust"])
        c["offers"]["A"]["inspection"]["repair"] = 600000
        revised = evaluate(c)
        self.assertEqual(revised["answer"]["selected"], ["B"])
        for slot in ("B", "N"):
            self.assertEqual(revised["offers"][slot], initial["offers"][slot])
        a = revised["offers"]["A"]
        self.assertEqual((a["price"], a["delivered"], a["all_in"]), (7350000, 7500000, 8100000))
        self.assertEqual(a["economics"]["cost_at_new_output"], "10125000")
        self.assertEqual(a["economics"]["output_at_new_cost"], "3232/27")
        self.assertEqual(a["review"], "ABSTAIN")
        self.assertEqual(a["d141"]["reduction_to_p25"], 150000)
        b = revised["offers"]["B"]
        self.assertEqual(b["d141"]["reduction_to_p25"], 500000)
        self.assertEqual(b["d142"]["objective"]["reduction"], 100000)
        self.assertTrue(b["d142"]["relies_on_premium"])
        self.assertEqual(b["review"], "ABSTAIN")

    def test_ram_gate_applies_to_actual_units(self):
        c = template()
        baseline = evaluate(c)
        p = dict(offer="A", target="A", predicate="gte", value=22,
                 quote="RAM at least 22 GB", text="I need RAM at least 22 GB")
        for change in [dict(target="B"), dict(text="For B only, I need RAM at least 22 GB"),
                       dict(text=p["text"] + ". Cancel that."), dict(text="Seller says " + p["quote"]),
                       dict(value=24), dict(predicate="lte"), dict(quote="22 GB")]:
            result = evaluate(dict(c, ram_edit=dict(p, **change)))
            self.assertEqual(result["ram_edit"]["status"], "HELD")
            self.assertEqual(result["offers"], baseline["offers"])
        result = evaluate(dict(c, ram_edit=p))
        self.assertEqual(result["answer"]["selected"], ["B"])
        self.assertEqual(result["offers"]["A"]["minimum_ram_gb"], 22)
        self.assertEqual(result["offers"]["A"]["fit"], "FAIL")
        self.assertEqual(result["offers"]["A"]["all_in"], 7600000)
        self.assertEqual(result["offers"]["B"], baseline["offers"]["B"])
        c["buyer"]["minimum_ram_gb"] = 24
        c["ram_edit"] = dict(p, text="Raise the minimum RAM to 22 GB.", quote="minimum RAM to 22 GB")
        self.assertEqual(evaluate(c)["ram_edit"]["status"], "HELD")


class EvidenceChecks(unittest.TestCase):
    def test_currency_never_relabels_repair_residual_budget_or_premium(self):
        c = economics()
        c["buyer"].update(budget_currency="IDR", mode="Integrated")
        c["offers"]["A"]["inspection"].update(cost_currency="IDR", repair=100000, residual_value=2500000)
        c["premium"]["B"].update(currency="IDR", amount=200000)
        r = evaluate(c)
        a, b = r["offers"]["A"], r["offers"]["B"]
        self.assertEqual(a["delivered"], 840)
        self.assertIsNone(a["repair"])
        self.assertIsNone(a["residual_value"])
        self.assertIsNone(b["affordable"])
        self.assertIsNone(b["d142"]["wtp"])
        self.assertEqual(r["answer"]["selected"], [])
        c["offers"]["A"]["inspection"]["safety"] = False
        self.assertEqual(evaluate(c)["offers"]["A"]["review"], "SKIP")

    def test_replacement_unit_cannot_inherit_an_inspection(self):
        c = template()
        c["offers"]["A"]["unit"] = "A-300"
        a = evaluate(c)["offers"]["A"]
        self.assertEqual(a["fit"], "UNKNOWN")
        for field in ("condition_note","capacity","price","repair","preference"):
            self.assertIsNone(a[field])

    def test_frozen_parser_and_assessor_actually_run(self):
        with patch.object(order_cost, "assess", wraps=order_cost.assess) as assess:
            result = evaluate(template())
            self.assertEqual(assess.call_count, 3)
            self.assertEqual(result["offers"]["A"]["delivered"], 7500000)
        for field in ("tax", "fees", "shipping", "total"):
            for omitted in (False, True):
                c = template()
                delivery = c["offers"]["A"]["delivery"]
                if omitted:
                    del delivery[field]
                else:
                    delivery[field] = None
                a = evaluate(c)["offers"]["A"]
                self.assertIsNone(a["delivered"])
                self.assertIsNone(a["affordable"])
                self.assertIsNone(a["economics"]["relative_value"])
                self.assertEqual(a["d141"]["status"], "BUY_ELIGIBLE")
                self.assertEqual(a["d142"]["objective"]["status"], "ABSTAIN")
                self.assertEqual(a["review"], "ABSTAIN")

    def test_rebinding_and_inconsistent_receipts(self):
        original = evaluate(template())
        for k, v in [("unit", "B-602"), ("listing_id", "Q-B"), ("variant", "Other"),
                     ("seller", "Elsewhere"), ("destination", "Bogor"), ("source", None),
                     ("day", "2026-12-25"), ("currency", "USD"), ("item", 7350100),
                     ("total", 7550000), ("quantity", 2)]:
            c = template()
            c["offers"]["A"]["delivery"][k] = v
            r = evaluate(c)
            self.assertIsNone(r["offers"]["A"]["delivered"], k)
            self.assertEqual(r["offers"]["B"], original["offers"]["B"])
        for section in ("test", "inspection", "delivery", "listing"):
            c = template()
            c["offers"]["A"][section] = deepcopy(c["offers"]["B"][section])
            if section == "listing":
                c["offers"]["A"][section]["listing_id"] = "other-id"
            self.assertEqual(evaluate(c)["offers"]["A"]["review"], "ABSTAIN")

    def test_all_evidence_must_be_current(self):
        for day in ("2026-12-27", "2026-11-25", None):
            for section in ("listing", "inspection", "test", "delivery"):
                c = template()
                c["offers"]["A"][section]["day"] = day
                self.assertEqual(evaluate(c)["offers"]["A"]["review"], "ABSTAIN")
        c = template()
        c["offers"]["N"]["test"]["protocol"] = "cpu-single-v6"
        a = evaluate(c)["offers"]["A"]
        self.assertIsNone(a["economics"]["cost_at_new_output"])
        self.assertIsNone(a["d142"]["hurdle_ceiling"])
        self.assertEqual(a["d141"]["status"], "ABSTAIN")

    def test_suspect_reference_cannot_set_the_ceiling(self):
        c = template()
        c["offers"]["N"]["inspection"]["authenticity"] = False
        a = evaluate(c)["offers"]["A"]
        self.assertEqual(a["all_in"], 7600000)
        self.assertIsNone(a["economics"]["relative_value"])
        self.assertEqual(a["d141"]["status"], "ABSTAIN")
        self.assertEqual(a["d142"]["objective"]["status"], "ABSTAIN")

    def test_unreported_repair_and_used_risk(self):
        c = template()
        r = c["offers"]["A"]["inspection"]
        for key in ("repair", "support_months", "risk", "depreciation_note"):
            saved, r[key] = r[key], None
            row = evaluate(c)["offers"]["A"]
            self.assertEqual(row["review"], "ABSTAIN")
            if key == "repair":
                self.assertIsNone(row["all_in"])
            r[key] = saved
        self.assertIsNone(evaluate(c)["offers"]["A"]["residual_value"])
        r.update(residual_value=0, depreciation_pct=0)
        self.assertEqual(evaluate(c)["offers"]["A"]["residual_value"], 0)

    def test_bad_types_and_unearned_result_claims(self):
        for amount in (True, 1.0, -1, "1", 10**24):
            c = template()
            c["offers"]["A"]["delivery"]["tax"] = amount
            with self.assertRaises(ValueError):
                evaluate(c)
        for changes in [dict(evidence="VERIFIED"),dict(result="BUY"),dict(as_of="yesterday")]:
            with self.assertRaises(ValueError):
                evaluate(dict(template(), **changes))


class IndependentScreens(unittest.TestCase):
    def test_separate_bases_and_one_rupiah_disagreement(self):
        c = policy()
        a = evaluate(c)["offers"]["A"]
        d, f = a["d141"], a["d142"]
        self.assertEqual([d["market"][k] for k in ("p25", "median", "p75")],
                         ["4800000", "5000000", "5200000"])
        self.assertEqual((d["effective_ask"], d["relative_value"], d["status"]),
                         (4600000, "30/23", "BUY_ELIGIBLE"))
        self.assertEqual((a["all_in"], f["objective"]["ceiling"], f["objective"]["reduction"]),
                         (4700000, "4500000", 200000))
        self.assertEqual(f["personal"]["ceiling"], "4700000")
        self.assertTrue(f["relies_on_premium"])
        for threshold, selector, verdicts in [
            (4300000, lambda r: r["d142"]["objective"], "EEN"),
            (4500000, lambda r: r["d142"]["personal"], "EEN"),
            (4700000, lambda r: r["d141"], "EEN"),
            (4900000, lambda r: r["d141"], "NNS"),
        ]:
            for delta, expected in zip((-1, 0, 1), verdicts):
                price(c, "A", threshold + delta)
                a = evaluate(c)["offers"]["A"]
                self.assertEqual(selector(a)["status"], dict(E="BUY_ELIGIBLE", N="NEGOTIATE", S="SKIP")[expected])
                if threshold == 4500000 and delta == 1:
                    self.assertEqual(a["d142"]["personal"]["reduction"], 1)
                    self.assertEqual(a["d141"]["status"], "BUY_ELIGIBLE")
                    self.assertEqual(a["review"], "ABSTAIN")

    def test_three_listings_and_source_independence(self):
        c = policy()
        c["peers"] = c["peers"][2:5]
        a = evaluate(c)["offers"]["A"]
        self.assertEqual(a["d141"]["status"], "ABSTAIN")
        self.assertEqual(a["d142"]["personal"]["status"], "BUY_ELIGIBLE")
        for peer in c["peers"]:
            peer["venue"] = "one feed"
        self.assertEqual(evaluate(c)["offers"]["A"]["d142"]["personal"]["status"], "ABSTAIN")

    def test_independence_and_freshness(self):
        for field, value in [("seller", "PEER   2"), ("seller", "Workshop A"), ("listing_id", "SIM-C2"),
                             ("day", "2026-09-02"), ("day", "2027-01-01"), ("currency", "USD"),
                             ("variant", "Different"), ("grade", "used-fair")]:
            c = policy()
            c["peers"][0][field] = value
            self.assertEqual(evaluate(c)["offers"]["A"]["d141"]["status"], "ABSTAIN")

    def test_hard_veto_before_missing_data_and_wtp(self):
        for key in CHECKS:
            c = policy()
            c["premium"]["A"]["amount"] = 999999999
            c["offers"]["A"]["inspection"][key] = False
            c["offers"]["A"]["delivery"]["tax"] = None
            row = evaluate(c)["offers"]["A"]
            self.assertEqual([row["d141"]["status"], row["d142"]["objective"]["status"],
                              row["d142"]["personal"]["status"], row["review"]], ["SKIP"] * 4)

    def test_wtp_unit_zero_budget_and_stress(self):
        c = policy()
        c["premium"]["A"]["unit"] = "B-602"
        self.assertEqual(evaluate(c)["offers"]["A"]["d142"]["personal"]["status"], "ABSTAIN")
        c = policy()
        c["premium"]["A"]["amount"] = 0
        self.assertEqual(evaluate(c)["offers"]["A"]["d142"]["personal"]["status"], "NEGOTIATE")
        c["premium"]["A"]["amount"] = None
        self.assertEqual(evaluate(c)["offers"]["A"]["d142"]["personal"]["status"], "ABSTAIN")
        c["premium"]["A"]["amount"] = 2000000
        c["buyer"].update(budget=4600000, stress_bps=1000)
        row = evaluate(c)["offers"]["A"]
        self.assertEqual(row["d142"]["personal"]["ceiling"], "4600000")
        self.assertEqual(row["d141"]["before_stress"], "BUY_ELIGIBLE")
        self.assertLess(Fraction(row["d141"]["stressed_value"]), 1)
        self.assertEqual(row["d141"]["status"], "ABSTAIN")

    def test_modes_and_exact_tie_only(self):
        c = economics()
        price(c, "A", 720)
        self.assertEqual(evaluate(c)["answer"]["selected"], ["A", "B"])
        c["buyer"]["mode"] = "Integrated"
        self.assertEqual(evaluate(c)["answer"]["selected"], ["B"])
        self.assertTrue(evaluate(c)["answer"]["preference_used"])
        price(c, "A", 719)
        self.assertEqual(evaluate(c)["answer"]["selected"], ["A"])
        self.assertFalse(evaluate(c)["answer"]["preference_used"])
        c["buyer"]["mode"] = "Qualt"
        c["offers"]["B"]["test"]["value"] = None
        r = evaluate(c)
        self.assertEqual(r["answer"]["selected"], ["B"])
        self.assertIsNone(r["offers"]["B"]["d141"])
        self.assertEqual(r["offers"]["B"]["review"], "ABSTAIN")
        c["offers"]["B"]["preference"]["source"] = None
        self.assertEqual(evaluate(c)["answer"]["selected"], ["N", "A"])
