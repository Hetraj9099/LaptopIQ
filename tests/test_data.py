import unittest

from data_utils import FEATURES, inr, load_data, processor, storage_label


class DataTests(unittest.TestCase):
    def test_catalog(self):
        data = load_data()
        self.assertEqual(len(data), 986)
        self.assertEqual(data.brand.nunique(), 19)
        self.assertTrue(data.model.is_unique)
        self.assertFalse(data[FEATURES + ["drive", "price"]].isna().any().any())
        self.assertTrue(data.price.between(12490, 605990).all())
        self.assertTrue((data.display_size_inch == 15.6).any())
        self.assertTrue((data.gpu_vram_gb.eq(0) == data.gpu_type.eq("Integrated")).all())
        self.assertEqual(data.price.median(), 67990)
        self.assertEqual(processor(data.iloc[0]), "Intel Core Ultra 7 255HX")

    def test_display_units(self):
        self.assertEqual(inr(125000), "₹1,25,000")
        self.assertEqual(inr(605990.12), "₹6,05,990")
        self.assertEqual(inr(999), "₹999")
        self.assertEqual(storage_label(512), "512 GB")
        self.assertEqual(storage_label(2048), "2 TB")
