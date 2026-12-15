"""Matplotlib figures for the dashboard, analytics and model evaluation."""

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from data_utils import inr


PALETTE = ["#397FFF", "#23C6CD", "#9574FF", "#FFAC5A", "#ED729C", "#516788"]
MUTED = "#A6B8D4"
WHITE = "#EFF5FF"


def canvas(width=5.4, height=2.85):
    fig = Figure(figsize=(width, height), facecolor="none")
    ax = fig.subplots()
    ax.set_facecolor("none")
    ax.spines[:].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=9.5, length=0, pad=8)
    ax.grid(axis="y", color="#293955", linestyle="--", linewidth=0.75)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    return fig, ax


def price_distribution(data):
    bins = [0, 30000, 50000, 70000, 100000, 150000, np.inf]
    names = ["<₹30k", "₹30–50k", "₹50–70k", "₹70k–1L", "₹1–1.5L", "₹1.5L+"]
    groups = pd.cut(data.price, bins=bins, labels=names, right=False)
    counts = groups.value_counts(sort=False)
    fig, ax = canvas()
    bars = ax.bar(names, counts, width=0.64, color="#387FFF")
    ax.bar_label(bars, padding=6, color=WHITE, fontsize=10, fontweight="medium")
    ax.set_ylim(0, counts.max() * 1.21)
    ax.tick_params(axis="x", labelsize=8.8)
    ax.margins(x=0.025)
    fig.subplots_adjust(left=.08, right=.99, top=.96, bottom=.13)
    return fig


def brand_share(data):
    counts = data.brand.value_counts()
    if len(counts) > 6:
        remainder = counts.iloc[5:].sum()
        counts = counts.head(5).copy()
        counts["Other"] = remainder
    fig = Figure(figsize=(5.4, 2.85), facecolor="none")
    ax = fig.add_axes([0, 0.02, 0.5, .96])
    ax.pie(counts, colors=PALETTE, startangle=90, counterclock=False,
           wedgeprops={"width": .29, "edgecolor": "#101b2f", "linewidth": 2.5})
    ax.text(0, .065, len(data), ha="center", color=WHITE, fontsize=21, weight="bold")
    ax.text(0, -.2, "Laptops", ha="center", color=MUTED, fontsize=10)
    for i, (name, number) in enumerate(counts.items()):
        y = .5 + ((len(counts) - 1) / 2 - i) * .14
        fig.text(.55, y, "●", color=PALETTE[i], fontsize=11, va="center")
        fig.text(.605, y, name, color=WHITE, fontsize=10.7, va="center")
        fig.text(.965, y, f"{100 * number / len(data):.1f}%", color=MUTED,
                 fontsize=10.7, va="center", ha="right")
    return fig


def median_prices(data, field):
    medians = data.groupby(field).price.median().sort_index()
    fig, ax = canvas()
    labels = [str(item) + (" GB" if field == "ram_gb" else "") for item in medians.index]
    bars = ax.barh(range(len(labels)), medians, height=.58, color="#26BDCE")
    ax.set_yticks(range(len(labels)), labels)
    ax.bar_label(bars, labels=[inr(p) for p in medians], color=WHITE, padding=6, fontsize=9)
    ax.set_xlim(0, medians.max() * 1.34)
    ax.grid(False)
    ax.set_xticks([])
    fig.tight_layout()
    return fig


def prediction_plot(results, name):
    fig, ax = canvas(6.0, 3.8)
    actual = results["actual"] / 100000
    predicted = results[name] / 100000
    limit = max(actual.max(), predicted.max()) * 1.04
    ax.plot([0, limit], [0, limit], color="#35D8B8", linestyle="--", linewidth=1.4)
    ax.scatter(actual, predicted, color="#498EFF", alpha=.72, s=22, edgecolors="none")
    ax.set_xlabel("Listed price (₹ lakh)", color=MUTED, labelpad=9)
    ax.set_ylabel("Estimated price (₹ lakh)", color=MUTED, labelpad=9)
    ax.set_xlim(0, limit)
    ax.set_ylim(min(0, predicted.min()), limit)
    fig.tight_layout()
    return fig
