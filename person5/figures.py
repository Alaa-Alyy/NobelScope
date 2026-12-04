"""The six required figures, drawn with pandas plotting on the aggregation tables (Person 5).

Rules from the assignment: title, axis labels with units, sorted categories, chart type matching the
data, no pie charts, numbers from the pipeline only. Figures are saved automatically.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .settings import RATE_MIN_POPULATION, RATE_POPULATION_YEAR, TOP_N  # noqa: E402

DPI = 150
SAVE_KW = {"dpi": DPI, "bbox_inches": "tight", "metadata": {"Software": None}}


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, **SAVE_KW)
    plt.close(fig)
    return path


def fig1_laureates_per_decade(wide: pd.DataFrame, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(13, 6))
    wide.plot.bar(ax=ax, width=0.85, rot=0)
    ax.set(title="Nobel laureates per decade by category, 1901–2026 (2020s = 2020–2026)",
           xlabel="Decade of award year", ylabel="Laureates (prize rows: one laureate × one prize)")
    ax.legend(title="Category (alphabetical)", ncol=3, fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, path)


def fig2_age_by_category(rows: pd.DataFrame, summary: pd.DataFrame, path: Path) -> Path:
    order = summary.sort_values("median")["category"].tolist()
    wide = rows.pivot(index="laureate_prize_id", columns="category", values="age_at_award")[order]
    labels = [f"{c}\n(n={int(summary.set_index('category').loc[c, 'n'])})" for c in order]
    fig, ax = plt.subplots(figsize=(12, 6))
    wide.plot.box(ax=ax, rot=0)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set(title="Age at award by category (people only; sorted by median age)",
           xlabel="Category", ylabel="Age at award (years)")
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, path)


def fig3_top_countries_per_10m(top: pd.DataFrame, path: Path) -> Path:
    data = top.set_index("country")["laureates_per_10m"].sort_values()
    fig, ax = plt.subplots(figsize=(10, 7))
    data.plot.barh(ax=ax, color="#4C72B0")
    for i, (country, value) in enumerate(data.items()):
        n = int(top.set_index("country").loc[country, "unique_laureates"])
        ax.text(value, i, f" {value:.1f} ({n})", va="center", fontsize=8)
    ax.set(title=f"Top {TOP_N} countries by Nobel laureates per 10 million people\n"
                 f"(laureates 1901–2026 by current birth/founding country; population {RATE_POPULATION_YEAR}; "
                 f"countries ≥ {RATE_MIN_POPULATION / 1e6:g} million people)",
           xlabel=f"Laureates per 10 million people ({RATE_POPULATION_YEAR} population)  —  label: rate (laureates)",
           ylabel="Country (World Bank name)")
    ax.set_xlim(0, data.max() * 1.18)
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, path)


def fig4_missing_share(table: pd.DataFrame, path: Path) -> Path:
    shown = table[(table["missing_pct_before"].fillna(0) > 0) | (table["missing_pct_after"] > 0)].copy()
    shown = shown.sort_values(["missing_pct_after", "column"]).set_index("column")
    plot = shown[["missing_pct_before", "missing_pct_after"]].rename(columns={
        "missing_pct_before": "Before cleaning (Person 2 extract)", "missing_pct_after": "After cleaning (Person 4)"})
    fig, ax = plt.subplots(figsize=(11, max(6, 0.32 * len(plot))))
    plot.plot.barh(ax=ax, width=0.8)
    ax.legend(loc="lower right")
    ax.set(title="Share of missing values per column, before and after cleaning (Nobel table, 1,036 prize rows)\n"
                 "Columns with no missing values are omitted; columns added by cleaning have no 'before' bar",
           xlabel="Missing values (% of rows)", ylabel="Column (sorted by % missing after cleaning)")
    ax.set_xlim(0, 105)
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, path)


def fig5_population_before_after(table: pd.DataFrame, year: str, path: Path) -> Path:
    col = f"population_{year}"
    before = table[table["table"].str.startswith("before")][col].dropna().reset_index(drop=True)
    after = table[table["table"].str.startswith("after")][col].dropna().reset_index(drop=True)
    is_before = table["table"].str.startswith("before")
    # only rows that actually have a value in this year are in the box (INX "Not classified" is empty)
    n_agg = int((is_before & (table["entity_type"] != "country") & table[col].notna()).sum())
    data = pd.DataFrame({
        f"Before: raw file\n({len(before)} rows with a {year} value,\nincl. {n_agg} regional/income totals)": before,
        f"After: totals removed\n({len(after)} countries/economies)": after,
    })
    fig, ax = plt.subplots(figsize=(9, 6.5))
    data.plot.box(ax=ax, logy=True, rot=0, showmeans=True)
    ax.set(title=f"World Bank population in {year}, before and after removing regional/income totals",
           xlabel="Table", ylabel=f"Population in {year} (people, log scale)")
    ax.grid(axis="y", alpha=0.3, which="both")
    return _save(fig, path)


def fig6_merge_counts(counts: pd.DataFrame, path: Path) -> Path:
    totals = counts["side"].isin(["matched", "only_world_bank"]) | (
        (counts["side"] == "only_nobel") & (counts["status"] == "all reasons"))
    main = counts[totals].set_index("side")["rows"].reindex(["matched", "only_nobel", "only_world_bank"])
    main.index = [
        "Matched\n(Nobel prize rows\nwith population)",
        "Only Nobel\n(prize rows without\npopulation)",
        "Only World Bank\n(country-years with\nno Nobel prize)",
    ]
    reasons = counts[(counts["side"] == "only_nobel") & (counts["status"] != "all reasons")].set_index("status")["rows"].sort_values()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [1.1, 1]})
    main.plot.bar(ax=ax1, rot=0, color=["#55A868", "#C44E52", "#8172B2"], logy=True)
    for i, v in enumerate(main.values):
        ax1.text(i, v, f"{v:,}", ha="center", va="bottom", fontsize=9)
    ax1.set(title="Main merge: Nobel prize rows × World Bank population\n(key: standardized country + award year)",
            xlabel="Merge outcome", ylabel="Rows (log scale)")
    reasons.plot.barh(ax=ax2, color="#C44E52")
    for i, v in enumerate(reasons.values):
        ax2.text(v, i, f" {v}", va="center", fontsize=9)
    ax2.set(title="Why Nobel prize rows found no population", xlabel="Nobel prize rows", ylabel="Unmatched reason")
    ax2.set_xlim(0, reasons.max() * 1.15)
    fig.tight_layout()
    return _save(fig, path)
