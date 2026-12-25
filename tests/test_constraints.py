"""Fresh public synthetic controls; not the private receiver oracle."""
import unittest
from rd1 import amounts, device_weight, ram, typed, utterance

class BuyerConstraints(unittest.TestCase):
    def test_exact_grouped_mass(self):
        self.assertEqual(device_weight.grams("1.234 g"), 1234)
        self.assertEqual(device_weight.grams("1,25 kg"), 1250)
    def test_no_approximate_mass(self):
        self.assertIsNone(device_weight.grams("around 1 kg"))
        self.assertIsNone(device_weight.grams("0 g"))
    def test_direct_buyer_limit(self):
        bound, ask = device_weight.limit("Saya butuh laptop, berat maksimal 1.25 kg")
        self.assertEqual(bound[0], 1250)
        self.assertIsNone(ask)
    def test_shipping_weight_not_device_weight(self):
        bound, ask = device_weight.limit("berat paket maksimal 2 kg")
        self.assertIsNone(bound)
        self.assertTrue(ask)
    def test_scope_preserving_operand_edit(self):
        r = dict(id="rule-1", field="ram", subject="offer", unit="GB", protocol=None,
                 predicate="gte", applies_to="offer-a", value=24, active=True)
        self.assertTrue(ram.same_slot(r, dict(r, value=32)))
        self.assertFalse(ram.same_slot(r, dict(r, value=32, applies_to="offer-b")))
        self.assertFalse(ram.same_slot(r, dict(r, predicate="lte")))
    def test_direct_ram_comparator(self):
        self.assertEqual(ram.directions("RAM minimal 32 GB"), {"gte"})
        self.assertEqual(ram.directions("RAM maksimal 48 GB"), {"lte"})
    def test_typed_comparator_mismatch_refused(self):
        r = dict(field="ram", unit="GB", predicate="lte", value=32, quote="RAM minimal 32 GB")
        with self.assertRaises(ValueError):
            amounts.validate_number(r, "RAM minimal 32 GB")
    def test_typed_value_mismatch_refused(self):
        r = dict(field="ram", unit="GB", predicate="gte", value=64, quote="RAM minimal 32 GB")
        with self.assertRaises(ValueError):
            amounts.validate_number(r, "RAM minimal 32 GB")
    def test_exact_amount(self):
        self.assertEqual(amounts.amount(amounts.PRICE.fullmatch("Rp1,75 juta")), 1_750_000)
    def test_no_boolean_numeric_coercion(self):
        self.assertFalse(typed.equal(True, 1))
        self.assertTrue(typed.equal(32, 32.0))
    def test_seller_is_not_buyer(self):
        self.assertFalse(utterance.supported("Seller says RAM minimal 48 GB", "RAM minimal 48 GB"))
        self.assertTrue(utterance.supported("Saya butuh RAM minimal 48 GB", "RAM minimal 48 GB"))
    def test_scope_confirmation_explicit(self):
        self.assertTrue(utterance.scope_reply("untuk semua penawaran"))
        self.assertFalse(utterance.scope_reply("mungkin"))

if __name__ == "__main__":
    unittest.main()
