"""Exercise the advisor's language rules without a network or the full app."""

import unittest

from intent import parse_request


class IntentTests(unittest.TestCase):
    def test_price_formats(self):
        for text, expected in [
            ("under ₹60,000", 60000), ("Rs.45,500", 45500), ("INR 1,25,000", 125000),
            ("budget 75000", 75000), ("up to 60K", 60000), ("1.2 lakh", 120000),
            ("1.5L", 150000), ("Rs 1 lac", 100000), ("70 thousand", 70000),
            ("gaming 40000rs", 40000), ("5000", 5000), ("60kinr", 60000),
            ("at least 16 GB RAM, max 65k", 65000), ("no more than 50k", 50000),
        ]:
            with self.subTest(text=text):
                self.assertEqual(parse_request(text)["budget"], expected)

    def test_budget_ranges(self):
        for text, minimum, maximum in [
            ("40k-65k", 40000, 65000), ("between 45 and 55k", 45000, 55000),
            ("₹45,000 to ₹60,000", 45000, 60000), ("1 to 1.5 lakhs", 100000, 150000),
            ("above Rs. 50000", 50000, None), ("1 lakh max", None, 100000),
        ]:
            with self.subTest(text=text):
                result = parse_request(text)
                self.assertEqual((result["min_budget"], result["budget"]), (minimum, maximum))

    def test_hardware_is_not_money(self):
        self.assertIsNone(parse_request("2025 model with 1024 GB SSD")["budget"])
        compact = parse_request("16GBRAM 1TBSSD 40K")
        self.assertEqual(compact["explicit_ram"], 16)
        self.assertEqual(compact["explicit_storage"], 1024)
        self.assertTrue(compact["ssd"])
        result = parse_request("For 4K video editing with RTX 4060, 16 GB RAM and 1 TB SSD")
        self.assertIsNone(result["budget"])
        self.assertEqual(result["explicit_ram"], 16)
        self.assertEqual(result["explicit_storage"], 1024)
        self.assertTrue(result["dedicated"])

    def test_portable_mixed_use(self):
        result = parse_request("Lightweight laptop for college and coding under ₹60,000")
        self.assertEqual(set(result["uses"]), {"Study", "Coding"})
        self.assertTrue(result["portable"])
        self.assertEqual(result["ram"], 16)
        self.assertEqual(result["storage"], 512)
        self.assertEqual(result["cpu"], "Mid-range")
        self.assertFalse(result["dedicated"])

    def test_graphics_and_design(self):
        self.assertEqual(parse_request("light gaming and photo editing")["uses"], ["Light gaming", "Design"])
        self.assertFalse(parse_request("light gaming like Valorant")["dedicated"])
        self.assertTrue(parse_request("gaming and programming")["dedicated"])
        self.assertTrue(parse_request("I want an RTX3050")["dedicated"])
        self.assertTrue(parse_request("video editing")["dedicated"])
        self.assertFalse(parse_request("video editing without a dedicated GPU")["dedicated"])
        self.assertEqual(parse_request("training ML models")["cpu"], "High-end")

    def test_negative_phrases(self):
        result = parse_request("Studying and coding, not gaming or video editing. Avoid HP or Dell.")
        self.assertEqual(set(result["uses"]), {"Study", "Coding"})
        self.assertFalse(result["dedicated"])
        self.assertEqual(result["brands"], [])
        self.assertEqual(set(result["avoid_brands"]), {"HP", "Dell"})
        self.assertEqual(parse_request("I don’t need gaming, just Excel")["uses"], ["Office"])

    def test_storage_and_brands(self):
        result = parse_request("Asus or Lenovo, 32GB RAM, 512 GB SSD, no MSI")
        self.assertEqual(set(result["brands"]), {"Asus", "Lenovo"})
        self.assertEqual(result["avoid_brands"], ["MSI"])
        self.assertEqual(result["ram"], 32)
        self.assertEqual(result["explicit_storage"], 512)
        self.assertIsNone(parse_request("128GB SSD")["explicit_ram"])
        self.assertEqual(parse_request("MacBook for Microsoft Office")["brands"], ["Apple"])

    def test_unknown_request(self):
        result = parse_request("")
        self.assertEqual(result["uses"], ["Everyday"])
        self.assertIsNone(result["budget"])
        self.assertIsNone(result["explicit_ram"])
        self.assertIsNone(result["explicit_storage"])


if __name__ == "__main__":
    unittest.main()
