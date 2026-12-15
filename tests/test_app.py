"""Check the main Streamlit workflows without opening a browser."""

import unittest

from streamlit.testing.v1 import AppTest

from data_utils import ROOT


def click(app, label):
    button = next(item for item in app.button if item.label == label)
    button.click().run()


def html_content(app):
    return " ".join(item.proto.body for item in app.get("html")
                    if not item.proto.body.startswith("<style>"))


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        self.assertFalse(self.app.exception)
        self.assertIn("Market overview", html_content(self.app))

    def test_advisor_to_comparison(self):
        app = self.app
        click(app, "Ask AI Advisor")
        app.text_area[0].set_value("Gaming between 45 and 80k with 16GB RAM").run()
        click(app, "Find laptops")
        self.assertEqual(app.slider[0].value, 80000)
        self.assertEqual(html_content(app).count('class="pick"'), 3)
        click(app, "Compare these laptops")
        self.assertEqual(len(app.multiselect[0].value), 3)
        before = html_content(app).count("<td>")
        app.toggle[0].set_value(True).run()
        self.assertLess(html_content(app).count("<td>"), before)
        self.assertFalse(app.exception)

    def test_price_changes(self):
        app = self.app
        click(app, "Price Predictor")
        click(app, "Predict price")
        self.assertIn("Estimated price", html_content(app))
        app.selectbox[0].select("Apple").run()
        self.assertNotIn("Estimated price", html_content(app))
        click(app, "Predict price")
        self.assertIn("Estimated price", html_content(app))
        self.assertIn("Listed · Dec 2025", html_content(app))
        self.assertFalse(app.exception)

    def test_no_matches_and_charts(self):
        app = self.app
        click(app, "AI Advisor")
        app.text_area[0].set_value("MacBook under 20k").run()
        click(app, "Find laptops")
        self.assertIn("No matching listings", app.info[0].value)
        click(app, "Analytics")
        app.multiselect[0].select("Apple").run()
        app.multiselect[1].select("Gaming").run()
        self.assertIn("No listings", app.info[0].value)
        click(app, "Model Performance")
        app.selectbox[0].select("Linear Regression").run()
        self.assertIn("RMSE", html_content(app))
        self.assertFalse(app.exception)
