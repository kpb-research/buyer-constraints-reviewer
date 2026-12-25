"""New synthetic controls for the public extension; not the private oracle."""
import unittest
from copy import deepcopy
from rd1 import buyer_policy, chat_view, order_cost, utterance


class BuyerPolicy(unittest.TestCase):
    def test_explicit_budget_bound(self):
        text = "Anggaran pembelian saya Rp3,25 juta"
        _, admitted, ask = buyer_policy.extract(text, utterance.assertion_text(text))
        self.assertIsNone(ask)
        self.assertEqual(admitted[0][0], "budget")
        self.assertEqual(admitted[0][2], 3250000)

    def test_seller_price_not_owner_policy(self):
        text = "Seller says purchase budget Rp3,25 juta"
        _, admitted, _ = buyer_policy.extract(text, utterance.assertion_text(text))
        self.assertEqual(admitted, [])

    def test_multiple_budget_requires_clarification(self):
        text = "Anggaran pembelian saya Rp3 juta; anggaran pembelian saya Rp4 juta"
        _, admitted, ask = buyer_policy.extract(text, utterance.assertion_text(text))
        self.assertEqual(admitted, [])
        self.assertTrue(ask)


class OrderCost(unittest.TestCase):
    def setUp(self):
        self.offer = {"currency": "IDR", "price": "3200000"}
        self.rows = {"harga barang": "Rp3200000", "ongkir": "Rp75000",
                     "pajak tambahan": "Rp0", "biaya wajib lain": "Rp25000",
                     "total": "Rp3300000", "jumlah": "1", "tujuan": "Semarang"}

    def test_complete_quote(self):
        quote = order_cost.parse(self.rows, self.offer)
        self.assertEqual(quote["quoted_total"], 3300000)
        self.assertEqual(quote["missing"], [])

    def test_missing_fee_not_zero(self):
        rows = dict(self.rows)
        del rows["pajak tambahan"]
        quote = order_cost.parse(rows, self.offer)
        self.assertIsNone(quote["additional_tax"])
        self.assertIn("pajak tambahan", quote["missing"])

    def test_mismatched_total(self):
        with self.assertRaises(ValueError):
            order_cost.parse(dict(self.rows, total="Rp3200000"), self.offer)

    def test_mismatched_item_price(self):
        with self.assertRaises(ValueError):
            order_cost.parse(dict(self.rows, **{"harga barang": "Rp3100000"}), self.offer)

    def test_multiple_units_not_one_unit_quote(self):
        with self.assertRaises(ValueError):
            order_cost.parse(dict(self.rows, jumlah="2"), self.offer)

    def test_address_not_accepted(self):
        with self.assertRaises(ValueError):
            order_cost.parse(dict(self.rows, tujuan="Jl. Contoh 10"), self.offer)


class CompactProjection(unittest.TestCase):
    def test_projection_keeps_revision_and_strips_raw_payload(self):
        case = {"case_id": "SYN-C1", "revision_id": 5, "parent_revision_id": 4,
                "result_digest": "synthetic-digest", "status": "held",
                "documents": ["fictional raw document"], "original_turns": ["fictional private words"],
                "decision_view": {"status": "held", "cards": [
                    {"offer_id": "SYN-A", "price": 3200000, "raw_body": "fictional raw body",
                     "checks": [{"id": "rule-1", "unit": "g", "observed": [1200], "raw_report": "fictional raw"}]}]}}
        snapshot = deepcopy(case)
        projected = chat_view.compact(case)
        self.assertEqual(case, snapshot)
        self.assertEqual(projected["revision_id"], 5)
        self.assertEqual(projected["result_digest"], "synthetic-digest")
        self.assertNotIn("documents", projected)
        self.assertNotIn("original_turns", projected)
        card = projected["decision_view"]["cards"][0]
        self.assertNotIn("raw_body", card)
        self.assertNotIn("raw_report", card["checks"][0])
        self.assertEqual(card["checks"][0]["observed"], [1200])

    def test_schema_decoration_does_not_mutate_registered_schema(self):
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        snapshot = deepcopy(schema)
        result = chat_view.input_schema(schema)
        self.assertEqual(schema, snapshot)
        self.assertEqual(result["properties"]["response_view"]["enum"], ["chat"])


if __name__ == "__main__":
    unittest.main()
