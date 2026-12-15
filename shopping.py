"""Interactive tools for price estimation, recommendations and comparison."""

import joblib
import pandas as pd
import streamlit as st

from data_utils import FEATURES, ROOT, inr, processor, storage_label
from intent import parse_request
from recommend import recommend, shortfalls
from ui import listing_cards, section, stats, table


@st.cache_resource
def load_model():
    return joblib.load(ROOT / "models/best_model.joblib")


def choose(label, values, preferred, display=str):
    options = sorted(set(values))
    default = options.index(preferred) if preferred in options else 0
    return st.selectbox(label, options, index=default, format_func=display)


def predictor(data, report):
    st.caption("Estimate a price using hardware specifications. Options reflect the selected brand’s catalogue.")
    with st.container(border=True, key="panel_specs"):
        section("Laptop specifications", "Cpu")
        left, middle, right = st.columns(3)
        with left:
            brand = choose("Brand", data.brand, "Lenovo")
            brand_data = data[data.brand == brand]
            series = choose("Processor series", brand_data.cpu_series, "Core i5")
            chips = brand_data[brand_data.cpu_series == series]
            cores = choose("CPU cores", chips.cpu_core_count, 8)
        with middle:
            kind = choose("Laptop type", brand_data.device_category, "Thin & Light")
            ram = choose("RAM", brand_data.ram_gb, 16, lambda n: f"{n} GB")
            disk = choose("Storage", brand_data.storage_gb, 512, storage_label)
        with right:
            vram = choose("Graphics", brand_data.gpu_vram_gb, 0,
                          lambda n: f"Dedicated · {n} GB VRAM" if n else "Integrated")
            screen = choose("Screen size", brand_data.display_size_inch, 15.6,
                            lambda n: f"{n:g} inches")
            displays = brand_data[brand_data.display_size_inch == screen]
            resolutions = list(zip(displays.display_width_px, displays.display_height_px))
            width, height = choose("Resolution", resolutions, (1920, 1080),
                                   lambda size: f"{size[0]} × {size[1]}")
        clicked = st.button("Predict price", type="primary", icon=":material/sell:")
    # Use the same column order as train.py.
    inputs = [brand, kind, series, cores, ram, disk, screen, width, height, vram]
    if clicked:
        st.session_state.predicted_specs = inputs
    if st.session_state.get("predicted_specs") != inputs:
        st.caption("Changing a specification clears the previous result. "
                   "The model does not check whether a configuration is sold.")
        return

    specs = pd.DataFrame([inputs], columns=FEATURES)
    estimate = load_model().predict(specs)[0]
    winner = report["best_model"]
    mae = report["metrics"][winner]["mae"]
    st.html(f"""<div class="result"><p>Estimated price · December 2025 model</p>
        <div class="amount">{inr(estimate)}</div>
        <small>{winner} · Average absolute error on held-out listings {inr(mae)}.
        This estimate is not a live store quote.</small></div>""")
    same = brand_data[FEATURES].eq(specs.iloc[0]).all(axis=1)
    if not same.any():
        st.caption("This combination does not occur in the dataset. The estimate may be less reliable.")
    # Sort real listings by how many of the selected features match.
    counts = brand_data[FEATURES].eq(specs.iloc[0]).sum(axis=1)
    closest = brand_data.loc[counts.nlargest(3).index]
    section("Similar listings", "Laptop")
    st.caption("These recorded prices come from the closest configurations of the selected brand.")
    listing_cards(closest)


def advisor(data):
    st.caption("Describe your needs in English. The offline advisor uses keywords and simple rules to rank listings.")
    example = "I need a lightweight laptop for college and coding."
    previous = st.session_state.get("request", (example, 60000))
    with st.container(border=True, key="panel_ask"):
        section("What will you use your laptop for?", "Sparkles")
        question = st.text_area("Your requirements", value=previous[0], height=92,
                                placeholder="Gaming and video editing under ₹90,000, with 16 GB RAM",
                                label_visibility="collapsed", max_chars=500)
        needs = parse_request(question)
        cap = previous[1]
        if needs["budget"] is None:
            cap = st.slider("Maximum budget", 10000, 610000, cap, 5000, format="₹%d")
            needs["budget"] = cap
        else:
            amount = needs["budget"]
            st.slider("Maximum budget from your message", 0, max(610000, amount),
                      amount, 1, format="₹%d", disabled=True)
        clicked = st.button("Find laptops", type="primary", icon=":material/auto_awesome:")
    if not question.strip():
        st.info("Add a use case such as study, coding, gaming, design or office work.")
        return
    if clicked:
        st.session_state.request = (question, cap)
    if st.session_state.get("request") != (question, cap):
        st.caption("Try “Gaming and coding under 80k” or “HP or Dell for Excel, 16 GB RAM, ₹45,000 to ₹60,000”.")
        return
    if needs["min_budget"] and needs["min_budget"] > needs["budget"]:
        st.warning("Your minimum exceeds the slider limit. Increase the limit or give a price range.")
        return

    show_targets(needs)
    picks = recommend(data, needs)
    notes = [", ".join(shortfalls(row, needs)) for row in picks.itertuples()]
    section("Recommended laptops", "Laptop")
    if not picks.empty:
        st.caption("Ranked by hardware fit and value. Prices are from the December 2025 catalogue.")
        if len(picks) < 3:
            st.info("Fewer than three distinct laptops meet all your filters.")
        if all(notes):
            st.warning("No listing meets every suggested target within these limits. "
                       "Here are the closest options. Check the trade-offs before choosing.")
    listing_cards(picks, notes)
    with st.expander("How the advisor works"):
        st.write("The advisor looks for activities, brands, a price range and common hardware terms. "
                 "If no activity is recognized it starts with everyday use. Mixed uses take the "
                 "higher hardware target. Screen size is a rough guide to portability.")
        st.write("A budget, recognized brand and explicit memory or storage minimum are filters. "
                 "The advisor then penalizes missing targets, especially a missing dedicated GPU. "
                 "It rewards useful features, higher source ratings and lower prices. "
                 "These are shopping guidelines, not app or game compatibility tests.")


def show_targets(needs):
    cpu = {"Entry": "Core i3 / Ryzen 3", "Mid-range": "Core i5 / Ryzen 5",
           "High-end": "Core i7 / Ryzen 7"}
    uses = " + ".join(needs["uses"])
    budget = "Up to " + inr(needs["budget"])
    if needs["min_budget"]:
        budget = inr(needs["min_budget"]) + " – " + inr(needs["budget"])
    details = [uses, budget]
    if needs["brands"]:
        details.append(" or ".join(needs["brands"]))
    if needs["avoid_brands"]:
        details.append("Excluding " + ", ".join(needs["avoid_brands"]))
    if needs["portable"]:
        details.append("Target ≤ 14.5″")
    if needs["cpu_name"]:
        details.append("CPU filter " + needs["cpu_name"])
    if needs["gpu_name"]:
        details.append(needs["gpu_name"])
    section("Recommended hardware", "Cpu")
    st.caption(" · ".join(details))
    gpu = "Dedicated" if needs["dedicated"] else "Integrated"
    stats([("Cpu", "CPU tier", needs["cpu"]),
           ("MemoryStick", "RAM", f"{needs['ram']} GB"),
           ("HardDrive", "Storage", storage_label(needs["storage"])),
           ("CircuitBoard", "Graphics", gpu)], css="targets")
    st.caption("Aim for " + cpu[needs["cpu"]] + " or a comparable processor. "
               "Memory and storage figures are suggested minimums.")


def compare(data):
    st.caption("Choose two or three models. All prices are recorded listings from December 2025.")
    if "choices" not in st.session_state:
        st.session_state.choices = [1, 2, 4]
    # Include the configuration and price to distinguish similarly named models.
    labels = {}
    for row in data.itertuples():
        labels[row.Index] = (f"{row.name} · {row.cpu_series} · {row.ram_gb} GB / "
                             f"{storage_label(row.storage_gb)} · {inr(row.price)}")
    selected = st.multiselect("Search by brand or model", sorted(labels, key=labels.get),
                              default=st.session_state.choices, format_func=labels.get,
                              max_selections=3, placeholder="Type a laptop name")
    st.session_state.choices = selected
    if len(selected) < 2:
        st.info("Select at least two laptops to compare their specifications.")
        return
    different = st.toggle("Show differences only")
    laptops = list(data.loc[selected].itertuples())
    rows = [
        ["Listed price"] + [inr(r.price) for r in laptops],
        ["Laptop type"] + [r.device_category for r in laptops],
        ["Processor"] + [processor(r) for r in laptops],
        ["CPU cores"] + [r.cpu_core_count for r in laptops],
        ["RAM"] + [f"{r.ram_gb} GB" for r in laptops],
        ["Storage"] + [f"{storage_label(r.storage_gb)} {r.drive}" for r in laptops],
        ["Graphics"] + [r.gpu_model for r in laptops],
        ["Dedicated VRAM"] + [f"{r.gpu_vram_gb} GB" if r.gpu_vram_gb else "None" for r in laptops],
        ["Display"] + [f"{r.display_size_inch:g} inches" for r in laptops],
        ["Resolution"] + [f"{r.display_width_px} × {r.display_height_px}" for r in laptops],
        ["Operating system"] + [r.os_name for r in laptops],
        ["Warranty"] + [f"{r.warranty_years} yr" for r in laptops],
    ]
    if different:
        rows = [row for row in rows if len(set(row[1:])) > 1]
    table(["Specification"] + [r.name for r in laptops], rows, highlight="Listed price")
    if not rows:
        st.info("These listings match on every displayed specification.")
    prices = [r.price for r in laptops]
    st.caption(f"Difference between highest and lowest listed prices · {inr(max(prices) - min(prices))}")
