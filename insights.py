"""Home dashboard and charts using the same data and saved evaluation results."""

import pandas as pd
import streamlit as st

from charts import brand_share, median_prices, prediction_plot, price_distribution
from data_utils import ROOT, inr
from ui import go_to, section, stats, table


def plot(figure):
    st.pyplot(figure, width="stretch", dpi=160, bbox_inches=None, transparent=True)


def market_charts(data):
    left, right = st.columns(2)
    with left, st.container(border=True, key="panel0"):
        section("Price distribution", "ChartNoAxesColumn")
        plot(price_distribution(data))
    with right, st.container(border=True, key="panel1"):
        section("Brand share", "Layers")
        plot(brand_share(data))


def dashboard(data, report):
    with st.container(key="hero"):
        st.html("""<div class="hero-text">
            <h2>Find your ideal <span>laptop</span></h2>
            <p>Get personalized recommendations for your budget or predict a laptop’s price from its specs.</p>
            </div>""")
        with st.container(horizontal=True):
            st.button("Ask AI Advisor", type="primary", icon=":material/auto_awesome:",
                      on_click=go_to, args=("AI Advisor",))
            st.button("Predict price", icon=":material/sell:",
                      on_click=go_to, args=("Price Predictor",))
    best = report["metrics"][report["best_model"]]
    stats([("Laptop", "Laptops", len(data)),
           ("Layers", "Brands", data.brand.nunique()),
           ("IndianRupee", "Median price", inr(data.price.median())),
           ("BrainCircuit", "Model R²", f"{best['r2']:.3f}")])
    with st.container(horizontal=True, vertical_alignment="center", key="overview"):
        st.html("<h2>Market overview</h2>")
        st.button("View analytics", icon=":material/arrow_forward:", icon_position="right",
                  type="tertiary", on_click=go_to, args=("Analytics",))
    market_charts(data)
    st.caption("Smartprix India · December 2025 listings. Current prices and availability may differ.")


def analytics(data):
    st.caption("Explore listed prices in the December 2025 catalogue. Filters apply to every chart.")
    with st.container(border=True, key="panel2"):
        left, right = st.columns(2)
        brands = left.multiselect("Brands", sorted(data.brand.unique()), placeholder="All brands")
        types = right.multiselect("Laptop types", sorted(data.device_category.unique()), placeholder="All types")
        low, high = st.slider("Listed price range", 10000, 610000, (10000, 610000),
                              step=5000, format="₹%d")
    selected = data[data.price.between(low, high)]
    if brands:
        selected = selected[selected.brand.isin(brands)]
    if types:
        selected = selected[selected.device_category.isin(types)]
    if selected.empty:
        st.info("No listings match those filters. Broaden the price range or remove a filter.")
        return
    stats([("Laptop", "Listings", len(selected)),
           ("Layers", "Brands", selected.brand.nunique()),
           ("IndianRupee", "Median price", inr(selected.price.median())),
           ("Tag", "Lowest price", inr(selected.price.min()))])
    market_charts(selected)
    left, right = st.columns(2)
    with left, st.container(border=True, key="panel3"):
        section("Median price by RAM", "MemoryStick")
        plot(median_prices(selected, "ram_gb"))
    with right, st.container(border=True, key="panel4"):
        section("Median price by type", "Laptop")
        plot(median_prices(selected, "device_category"))
    st.caption("In the chart labels, k means thousand and L means lakh. Each price band excludes its upper limit.")
    with st.expander("Browse matching listings"):
        names = selected[["name", "price", "cpu_series", "ram_gb", "storage_gb", "gpu_model"]].copy()
        names.columns = ["Laptop", "Listed price", "CPU", "RAM (GB)", "Storage (GB)", "Graphics"]
        names["Listed price"] = names["Listed price"].map(inr)
        st.dataframe(names, hide_index=True, width="stretch")


def performance(report):
    winner = report["best_model"]
    scores = report["metrics"]
    st.caption(f"Compared on the same {report['test_rows']} held-out listings. "
               "The model with the lowest mean absolute error was saved.")
    st.html(f"""<div class="result"><p>Selected model</p><div class="amount">{winner}</div>
        <small>Trained on {report['train_rows']} listings for evaluation, then refitted on all
        {report['total_rows']} listings for price prediction.</small></div>""")
    rows = []
    for name, values in scores.items():
        rows.append([name, inr(values["mae"]), inr(values["rmse"]), f"{values['r2']:.4f}"])
    table(["Regressor", "MAE ↓", "RMSE ↓", "R² ↑"], rows, highlight=winner)
    left, right = st.columns([1.2, 1])
    with left, st.container(border=True, key="panel5"):
        section("Estimated vs. listed price", "ChartNoAxesColumn")
        models = list(scores)
        name = st.selectbox("Model", models, index=models.index(winner), label_visibility="collapsed")
        results = pd.read_csv(ROOT / "models/predictions.csv")
        plot(prediction_plot(results, name))
        st.caption("Each dot is one held-out laptop. Dots on the green line are exact predictions.")
    with right, st.container(border=True, key="panel6"):
        section("Reading the results", "BookOpen")
        st.markdown("**MAE** is the average size of a price error, in rupees. Lower is better.")
        st.markdown("**RMSE** gives large mistakes more weight. Lower is better.")
        st.markdown("**R²** measures how much of the variation in prices the model explains. "
                    "Closer to 1 is better. It is not a percentage of correct prices.")
        st.markdown("**Evaluation** used an 80/20 split of unique hardware configurations. "
                    "Identical inputs stay in the same group to prevent overlap.")
        st.caption("Scores come from one split used for model selection. Performance may differ "
                   "on newer laptops or uncommon configurations.")
