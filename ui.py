"""Shared display helpers. The calculations live in separate Python files."""

from html import escape

import streamlit as st

from data_utils import inr, processor, storage_label


def symbol(name):
    return f'<i class="symbol" style="--icon:url(/app/static/icons/{name}.svg)"></i>' 


def go_to(page):
    st.session_state.page = page


def navigation():
    with st.sidebar:
        st.html(f'<div class="logo"><span>{symbol("Laptop")}</span>Laptop<b>IQ</b></div>')
        sections = {
            "Workspace": [("Dashboard", "grid_view"), ("Price Predictor", "sell"),
                          ("AI Advisor", "auto_awesome"), ("Compare", "compare_arrows")],
            "Insights": [("Analytics", "bar_chart"), ("Model Performance", "model_training")],
        }
        for group, pages in sections.items():
            st.html(f'<div class="nav-title">{group}</div>')
            for page, icon in pages:
                active = page == st.session_state.page
                st.button(page, icon=f":material/{icon}:", key="nav_" + icon,
                          type="primary" if active else "secondary", width="stretch",
                          on_click=go_to, args=(page,))
        st.html(f"""<div class="source">
            <div>{symbol("Database")} Dataset</div>
            Smartprix India · Dec 2025<br>Historical prices in INR</div>""")


@st.dialog("About the data", icon=":material/database:")
def dataset_info():
    st.write("LaptopIQ uses December 2025 Indian listings collected from Smartprix "
             "by Abhinav Choudhary. The catalogue contains recorded asking prices in INR. "
             "Current offers and availability can differ.")
    st.write("We matched 992 listings to the original specifications to recover precise "
             "screen sizes and two GPU descriptions. Six still lacked graphics data, "
             "leaving 986 listings for training and recommendations.")
    st.write("The price predictor estimates what similar laptops cost in that snapshot. "
             "The advisor uses offline language rules and compares real listings.")
    st.markdown("[Kaggle dataset](https://www.kaggle.com/datasets/githubmasterin/laptops-cleaned-dataset)"
                " · [Source files](https://github.com/abhinavflac/laptops-specs-dataset)")


def heading(page):
    with st.container(horizontal=True, vertical_alignment="center", key="topbar"):
        st.html(f"<h1>{page}</h1>")
        if st.button("Dataset info", icon=":material/database:", key="info_button"):
            dataset_info()


def stats(items, css=""):
    """Render a row of (icon, label, value) cells that wrap on small screens."""
    cells = ""
    for icon, label, value in items:
        cells += f"""<div class="stat">
            <span class="stat-icon">{symbol(icon)}</span>
            <div><div class="stat-label">{escape(label)}</div>
            <div class="stat-value">{escape(str(value))}</div></div></div>"""
    st.html(f'<div class="stats {css}">{cells}</div>')


def section(title, icon):
    st.html(f'<h3 class="section">{symbol(icon)} {escape(title)}</h3>')


def compare_picks(ids):
    st.session_state.choices = ids
    go_to("Compare")


def table(headers, rows, highlight=None):
    """Scrollable on small screens. Each cell is plain text."""
    head = "".join(f"<th>{escape(str(value))}</th>" for value in headers)
    body = ""
    for row in rows:
        cells = "".join(f"<td>{escape(str(value))}</td>" for value in row)
        css = "highlight" if row[0] == highlight else ""
        body += f'<tr class="{css}">{cells}</tr>'
    st.html(f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def listing_cards(rows, notes=None):
    """Show actual dataset prices. Each row keeps its original catalogue index."""
    if rows.empty:
        st.info("No matching listings. Try a higher budget or remove a hardware requirement.")
        return
    columns = st.columns(len(rows))
    for i, row in enumerate(rows.itertuples()):
        with columns[i], st.container(border=True, key=f"panel_pick{i}"):
            note = notes[i] if notes else ""
            tag = "Trade-off" if note else "Meets targets"
            if notes is None:
                tag = row.device_category
            label = "amber" if note else "blue"
            st.html(f"""
                <div class="pick"><div class="rank">
                <span>#{i + 1}</span><span class="tag {label}">{escape(tag)}</span></div>
                <h4>{escape(row.name)}</h4>
                <div class="amount">{inr(row.price)}</div><small>Listed · Dec 2025</small>
                <div class="spec">{symbol("Cpu")}{escape(processor(row))}</div>
                <div class="spec">{symbol("MemoryStick")}{row.ram_gb} GB RAM</div>
                <div class="spec">{symbol("HardDrive")}{storage_label(row.storage_gb)} {row.drive}</div>
                <div class="spec">{symbol("CircuitBoard")}{escape(row.gpu_model)}</div>
                <div class="spec">{symbol("Monitor")}{row.display_size_inch:g}″ · {row.display_width_px} × {row.display_height_px}</div>
                </div>""")
            if note:
                st.caption("Below target for " + note + ".")
    if len(rows) > 1:
        st.button("Compare these laptops", icon=":material/compare_arrows:",
                  on_click=compare_picks, args=(rows.index.tolist(),))
