"""Start LaptopIQ with python -m streamlit run app.py."""

import json

import streamlit as st

from data_utils import ROOT, load_data
from ui import heading, navigation


st.set_page_config(page_title="LaptopIQ", page_icon=":material/laptop_windows:",
                   layout="wide", initial_sidebar_state="auto")
st.html(ROOT / "assets/style.css")


@st.cache_data
def get_catalog():
    return load_data()


def main():
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    navigation()
    page = st.session_state.page
    heading(page)
    data = get_catalog()
    report = json.loads((ROOT / "models/report.json").read_text(encoding="utf-8"))

    if page in ["Dashboard", "Analytics", "Model Performance"]:
        from insights import analytics, dashboard, performance
        if page == "Dashboard":
            dashboard(data, report)
        elif page == "Analytics":
            analytics(data)
        else:
            performance(report)
    else:
        from shopping import advisor, compare, predictor
        if page == "Price Predictor":
            predictor(data, report)
        elif page == "AI Advisor":
            advisor(data)
        else:
            compare(data)


if __name__ == "__main__":
    main()
