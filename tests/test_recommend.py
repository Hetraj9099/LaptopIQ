import unittest

from data_utils import load_data
from intent import parse_request
from recommend import recommend, shortfalls


class RecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()

    def test_top_three_are_real_and_unique(self):
        needs = parse_request("portable laptop for college and coding under 60k")
        picks = recommend(self.data, needs)
        self.assertEqual(picks.name.nunique(), 3)
        for row in picks.itertuples():
            self.assertLessEqual(row.price, 60000)
            self.assertEqual(row.price, self.data.loc[row.Index, "price"])
            self.assertEqual(shortfalls(row, needs), [])

    def test_explicit_requirements(self):
        needs = parse_request("HP or Lenovo, i5, 16GB RAM and 512GB SSD between 40k and 75k")
        picks = recommend(self.data, needs)
        self.assertEqual(len(picks), 3)
        self.assertTrue(picks.price.between(40000, 75000).all())
        self.assertTrue(picks.brand.isin(["HP", "Lenovo"]).all())
        self.assertTrue(picks.cpu_series.eq("Core i5").all())
        self.assertTrue(picks.ram_gb.ge(16).all())
        self.assertTrue(picks.storage_gb.ge(512).all())
        self.assertTrue(picks.drive.eq("SSD").all())

    def test_gpu_constraints(self):
        picks = recommend(self.data, parse_request("gaming under 1 lakh with RTX 4060"))
        self.assertTrue(len(picks) > 0)
        self.assertTrue(picks.gpu_model.eq("RTX 4060").all())

    def test_small_budget(self):
        needs = parse_request("gaming under 30k")
        picks = recommend(self.data, needs)
        self.assertEqual(len(picks), 3)
        for row in picks.itertuples():
            self.assertIn("dedicated GPU", shortfalls(row, needs))
        self.assertTrue(recommend(self.data, parse_request("gaming under ₹5,000")).empty)
        self.assertTrue(recommend(self.data, parse_request("MacBook under 30k")).empty)
