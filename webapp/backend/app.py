"""Bonus: a small Flask + vanilla-JS fullstack viewer over the pipeline's outputs.

Read-only: it never recomputes anything, it only serves data/final/nobel_final.csv,
reports/figures/*.png and reports/*.md, the same files the one-command pipeline
(python -m src.pipeline) already produced. The official profile link for each
laureate is built from laureate_id, using the exact URL pattern the Nobel API
itself returns (nobelprize.org/laureate/<id>).

    python -m webapp.backend.app
    (then open http://localhost:5000)
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parents[2]
FINAL_CSV = ROOT / "data/final/nobel_final.csv"
FIGURES_DIR = ROOT / "reports/figures"
REPORTS_DIR = ROOT / "reports"
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
TABLES_DIR = ROOT / "person5/outputs/tables"

# Each required static figure (reports/figures/*.png) has an underlying data
# table the pipeline already wrote under person5/outputs/tables/. The bonus
# dashboard reads those same tables to draw an *interactive* (hover-tooltip)
# version of each chart in-browser — it never changes or replaces the
# required static PNG, which stays the graded deliverable.
CHART_TABLES = {
    1: ["fig1_laureates_per_decade_category_long.csv"],
    2: ["fig2_age_at_award_rows.csv"],
    3: ["fig3_top15_countries_per_10m.csv"],
    4: ["fig4_missing_share_before_after.csv"],
    5: ["fig5_population_2025_before_after.csv"],
    6: ["fig6_main_merge_counts.csv"],
}

FIGURE_FILES = [
    {"file": "01_laureates_per_decade_category.png", "caption": "Laureates per decade by category"},
    {"file": "02_age_at_award_by_category.png", "caption": "Age at award by category"},
    {"file": "03_top15_countries_per10m.png", "caption": "Top 15 countries by laureates per 10 million people"},
    {"file": "04_missing_share_before_after.png", "caption": "Missing values before/after cleaning"},
    {"file": "05_numeric_before_after_cleaning.png", "caption": "A key numeric column before/after cleaning"},
    {"file": "06_matched_vs_only_one_source.png", "caption": "Matched vs. only-one-source rows"},
]
REPORT_FILES = [
    {"file": "validation_report.md", "title": "Validation report"},
    {"file": "personal_twist_report.md", "title": "Personal twist report"},
    {"file": "integration_report.md", "title": "Integration report"},
]

app = Flask(__name__, static_folder=None)


def _clean(value):
    """Make a pandas value JSON-safe (NaN/NaT -> None)."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    return value


def load_final_dataset() -> pd.DataFrame:
    return pd.read_csv(FINAL_CSV, encoding="utf-8")


def official_profile_url(laureate_id) -> str:
    return f"https://www.nobelprize.org/laureate/{int(laureate_id)}"


@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/<path:filename>")
def frontend_assets(filename):
    return send_from_directory(FRONTEND_DIR, filename)


@app.get("/api/meta")
def api_meta():
    if not FINAL_CSV.exists():
        return jsonify({"error": "final dataset not found; run python -m src.pipeline first"}), 404
    df = load_final_dataset()
    return jsonify({
        "years": sorted(int(y) for y in df["award_year"].dropna().unique()),
        "categories": sorted(df["category"].dropna().unique().tolist()),
        "total_rows": len(df),
        "matched_rows": int((df["population_merge_status"] == "matched").sum()),
        "multi_prize_laureates": int(df["is_multiple_prize_laureate"].sum()),
    })


@app.get("/api/laureates")
def api_laureates():
    """Filtered table for the Data Explorer tab."""
    df = load_final_dataset()
    category = request.args.get("category")
    year_min = request.args.get("year_min", type=int)
    year_max = request.args.get("year_max", type=int)
    q = request.args.get("q", "").strip().lower()

    if category:
        df = df[df["category"] == category]
    if year_min is not None:
        df = df[df["award_year"] >= year_min]
    if year_max is not None:
        df = df[df["award_year"] <= year_max]
    if q:
        df = df[df["laureate_name"].str.lower().str.contains(q, na=False)]

    columns = [
        "laureate_prize_id", "laureate_name", "award_year", "category", "laureate_type",
        "country_current_standardized", "age_at_award", "prize_share", "population",
    ]
    rows = df[columns].head(500).to_dict(orient="records")
    rows = [{k: _clean(v) for k, v in row.items()} for row in rows]
    return jsonify({"count": len(df), "rows": rows})


@app.get("/api/year/<int:year>")
def api_year(year: int):
    df = load_final_dataset()
    year_rows = df[df["award_year"] == year]
    by_category: dict[str, list] = {}
    for _, row in year_rows.iterrows():
        entry = {
            "laureate_name": row["laureate_name"],
            "laureate_type": row["laureate_type"],
            "country": _clean(row.get("country_current_standardized")) or _clean(row.get("country_current")),
            "age_at_award": _clean(row.get("age_at_award")),
            "prize_share": row["prize_share"],
            "prize_motivation": _clean(row.get("prize_motivation")),
            "profile_url": official_profile_url(row["laureate_id"]),
        }
        by_category.setdefault(row["category"], []).append(entry)
    return jsonify({"year": year, "by_category": by_category})


@app.get("/api/figures")
def api_figures():
    return jsonify([f for f in FIGURE_FILES if (FIGURES_DIR / f["file"]).exists()])


@app.get("/api/chart-data/<int:fig_num>")
def api_chart_data(fig_num: int):
    """Row data behind figure <fig_num>, for the bonus interactive hover chart."""
    files = CHART_TABLES.get(fig_num)
    if not files:
        return jsonify({"error": "unknown figure number"}), 404
    tables = {}
    for name in files:
        path = TABLES_DIR / name
        if not path.exists():
            return jsonify({"error": f"{name} not found; run python -m src.pipeline first"}), 404
        df = pd.read_csv(path, encoding="utf-8")
        rows = df.to_dict(orient="records")
        rows = [{k: _clean(v) for k, v in row.items()} for row in rows]
        tables[name] = rows
    return jsonify(tables)


@app.get("/figures/<path:filename>")
def figures(filename):
    return send_from_directory(FIGURES_DIR, filename)


@app.get("/api/reports")
def api_reports():
    out = []
    for item in REPORT_FILES:
        path = REPORTS_DIR / item["file"]
        if path.exists():
            out.append({"title": item["title"], "content": path.read_text(encoding="utf-8")})
    return jsonify(out)


def main() -> None:
    app.run(debug=True, port=5000)


if __name__ == "__main__":
    main()
