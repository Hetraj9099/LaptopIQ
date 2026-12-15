"""Check the split, scores, model selection and saved pipeline with real listings."""

import json
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from data_utils import FEATURES, load_data
from train import save_models, split_data, train_models


class TrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()
        cls.model, cls.report, cls.predictions = train_models(cls.data)

    def test_holdout_has_unseen_configurations(self):
        train, test = split_data(self.data)
        self.assertNotIn("price", FEATURES)
        self.assertEqual(len(train) + len(test), len(self.data))
        self.assertTrue(train.merge(test, on=FEATURES).empty)
        np.testing.assert_array_equal(test["price"], self.predictions["actual"])

    def test_scores_and_winner(self):
        metrics = self.report["metrics"]
        self.assertEqual(len(metrics), 3)
        actual = self.predictions["actual"]
        for name, scores in metrics.items():
            error = self.predictions[name] - actual
            self.assertAlmostEqual(scores["mae"], abs(error).mean())
            self.assertAlmostEqual(scores["rmse"], np.sqrt((error ** 2).mean()))
            r2 = 1 - (error ** 2).sum() / ((actual - actual.mean()) ** 2).sum()
            self.assertAlmostEqual(scores["r2"], r2)
        best = self.report["best_model"]
        self.assertEqual(metrics[best]["mae"], min(m["mae"] for m in metrics.values()))

    def test_saved_model_predicts_in_rupees(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            save_models(self.model, self.report, self.predictions, folder)
            loaded = joblib.load(folder / "best_model.joblib")
            estimates = loaded.predict(self.data[FEATURES])
            self.assertTrue(np.all(np.isfinite(estimates) & (estimates > 0)))
            np.testing.assert_allclose(estimates, self.model.predict(self.data[FEATURES]))
            report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
            predictions = pd.read_csv(folder / "predictions.csv")
            self.assertEqual(report, self.report)
            self.assertEqual(len(predictions), report["test_rows"])


if __name__ == "__main__":
    unittest.main()
