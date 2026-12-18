"""Build reproducible pre-cleaning profiles from verified snapshots."""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .file_readers import read_nobel_page, read_population_csv, read_wikipedia_summary
from .raw_snapshots import verify_manifest

SOURCES = {
    "nobel": ("https://api.nobelprize.org/2.1/laureates",
              "Official Nobel Prize records for people and organizations.",
              "Paged JSON with nested names, locations, and prize arrays.",
              "Partial dates, structurally absent person fields on organizations, and historical/current country names.",
              "Official endpoint is versioned. Live totals can change, so retain the original JSON pages."),
    "world_bank": ("https://data.worldbank.org/indicator/SP.POP.TOTL",
                   "Official World Development Indicators population estimates. Country and aggregate entries coexist.",
                   "ZIP containing an indicator CSV with four pre-header lines, plus metadata CSVs.",
                   "Wide annual columns, missing observations, and regional or income aggregates.",
                   "Official indicator with revision history. Fresh bulk releases can change historic estimates."),
    "wikipedia": ("https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country",
                  "Community-edited comparison source. Coverage depends on editorial attribution and revision.",
                  "HTML summary and detailed country lists. The summary reports display values and notes.",
                  "Footnotes, alternative names, ranges, and cross-listing across countries. Counts use a different attribution rule.",
                  "Public page and revision history. HTML and numbers may change between revisions."),
}


def load_profile_inputs(raw_dir, skiprows=4):
    manifest = verify_manifest(raw_dir)
    frames = {}
    selected = {}
    for source in SOURCES:
        matches = [row for row in manifest if row["source_name"] == source]
        if not matches:
            continue
        latest = max(row["snapshot_id"] for row in matches)
        rows = [row for row in matches if row["snapshot_id"] == latest]
        selected[source] = rows
        if source == "nobel":
            records = []
            for row in sorted(rows, key=lambda entry: entry["file"]):
                page = read_nobel_page((raw_dir / row["file"]).read_bytes())
                if len(page["laureates"]) != int(row["rows"]):
                    raise ValueError(f"Manifest row count differs: {row['file']}")
                records.extend(page["laureates"])
            if len(records) != int(page["meta"]["count"]):
                raise ValueError("The selected Nobel snapshot is incomplete")
            frames[source] = pd.json_normalize(records)
        else:
            reader, extension = (
                (lambda raw: read_population_csv(raw, skiprows), r"^API_SP\.POP\.TOTL.*\.csv$")
                if source == "world_bank" else (read_wikipedia_summary, r"\.html$")
            )
            row, = [entry for entry in rows if re.search(extension, Path(entry["file"]).name, re.I)]
            frames[source] = reader((raw_dir / row["file"]).read_bytes())
            if len(frames[source]) != int(row["rows"]):
                raise ValueError(f"Manifest row count differs: {row['file']}")
    return frames, selected


def profile_frame(source, frame):
    # Treat whitespace-only strings as missing while leaving the input frame unchanged.
    comparable = frame.map(repr)
    missing = frame.isna() | frame.map(lambda value: isinstance(value, str) and not value.strip())
    results = []
    for column in frame:
        series = frame[column]
        present = series[~missing[column]]
        numeric = pd.to_numeric(present, errors="coerce")
        numeric_range = bool(len(numeric) and numeric.notna().all() and
                             (pd.api.types.is_numeric_dtype(series) or re.fullmatch(r"\d{4}", column) or
                              column in {"id", "count_as_displayed"}))
        results.append({
            "source": source, "column": column, "dtype": str(series.dtype),
            "value_types": ", ".join(sorted({type(value).__name__ for value in present})),
            "rows": len(frame), "missing_count": int(missing[column].sum()),
            "missing_pct": 100 * missing[column].mean(),
            "unique_nonmissing": comparable.loc[present.index, column].nunique(),
            "numeric_min": numeric.min() if numeric_range else None,
            "numeric_max": numeric.max() if numeric_range else None,
        })
    return pd.DataFrame(results), int(comparable.duplicated().sum())


def diagnostics(source, frame):
    if source == "nobel":
        prizes = frame["nobelPrizes"].map(len)
        birth = frame["birth.date"].astype("string")
        years = pd.Series([int(prize["awardYear"]) for records in frame["nobelPrizes"] for prize in records])
        partial_dates = birth.str.contains(r"^\d{4}$|-00(?:-|$)", regex=True).sum()
        return [
            f"Repeated laureate IDs beyond first occurrence: {frame['id'].duplicated().sum()}.",
            f"Laureate records with multiple prizes: {(prizes > 1).sum()}. Nested prize entries: {prizes.sum()}. Award years: {years.min()}–{years.max()}.",
            f"Organization records with orgName.en: {frame.get('orgName.en', pd.Series(dtype=object)).notna().sum()}.",
            f"Birth date strings with year-only or a zero month/day: {partial_dates}.",
        ]
    if source == "world_bank":
        years = sorted(c for c in frame if re.fullmatch(r"\d{4}", c))
        tail = [c for c in frame if c.startswith("Unnamed:")]
        examples = ", ".join(f"`{c}`" for c in ("WLD", "HIC", "ARB") if c in set(frame["Country Code"]))
        return [
            f"Year columns: {years[0]}–{years[-1]} ({len(years)}).",
            f"Repeated country/economy codes beyond first occurrence: {frame['Country Code'].duplicated().sum()}.",
            f"Aggregate codes observed: {examples}.",
            f"Unnamed CSV columns preserved for diagnosis: {', '.join(tail) or 'none'}.",
        ]
    counts = frame["count_as_displayed"].astype("string")
    country = frame["country_as_displayed"]
    notes = counts.str.contains(r"\[", regex=True).sum()
    ranges = counts.str.contains(r"\d\s*[-–]\s*\d", regex=True).sum()
    parenthetical = counts.str.contains(r"\(\d+\)", regex=True).sum()
    return [
        f"Repeated display country labels beyond first occurrence: {country.duplicated().sum()}.",
        f"Count cells with note markers: {notes}.",
        f"Count cells with ranges: {ranges}.",
        f"Count cells with a parenthetical value: {parenthetical}.",
    ]


def write_reports(raw_dir, reports, figures, skiprows=4, allow_partial=False):
    frames, selected = load_profile_inputs(raw_dir, skiprows)
    absent = set(SOURCES) - set(frames)
    if absent and not allow_partial:
        raise ValueError("Missing captures: " + ", ".join(sorted(absent)))
    if not frames:
        raise ValueError("No project sources available for profiling")
    reports.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    evaluation = ["# Source evaluation", "",
                  "The following judgments combine provider documentation and observed snapshot structure.", ""]
    quality = ["# Data quality report", "", "## Initial profiling before cleaning", "",
               "Rows use the native grain of each source. Nobel rows are laureates, World Bank rows are countries/economies or aggregates, and Wikipedia rows are display rows in the summary table.", "",
               "Missing means null or whitespace-only. Duplicate counts report occurrences after the first full-row match. Range fields apply to numeric measures and the Nobel ID. See [all column statistics](initial_column_profile.csv).", "",
               "| Source | Rows | Columns | Duplicate rows |", "| --- | ---: | ---: | ---: |"]
    sections = []
    profiles = []
    figure, axes = plt.subplots(len(frames), 1, figsize=(10, 3.5 * len(frames)), squeeze=False)
    for source, (url, reliability, readability, cleanliness, longevity) in SOURCES.items():
        evaluation.extend([f"## {source.replace('_', ' ').title()}", "",
                           f"- Reliability and coverage. {reliability}",
                           f"- Readability. {readability}",
                           f"- Cleanliness. {cleanliness}",
                           f"- Longevity. {longevity}"])
        if source not in frames:
            evaluation.extend(["- Snapshot status. Capture pending.", "", f"[Source]({url})", ""])
            quality.append(f"| {source} | pending | pending | pending |")
            continue
        manifest_rows = selected[source]
        evaluation.extend([
            f"- Snapshot. `{manifest_rows[0]['snapshot_id']}` with {len(manifest_rows)} manifest entries.",
            "", f"[Source]({url})", "",
        ])
        frame = frames[source]
        stats, duplicates = profile_frame(source, frame)
        quality.append(f"| {source} | {len(frame)} | {len(frame.columns)} | {duplicates} |")
        sections.extend(["", f"### {source.replace('_', ' ').title()}", "",
                         f"Snapshot `{manifest_rows[0]['snapshot_id']}`.", ""])
        sections.extend(f"- {finding}" for finding in diagnostics(source, frame))
        top = stats.sort_values(["missing_pct", "column"], ascending=[False, True]).head(8)
        sections.extend(["", "| Column | Missing | Missing % | Unique present |",
                         "| --- | ---: | ---: | ---: |"])
        for row in top.itertuples():
            sections.append(f"| `{row.column}` | {row.missing_count} | {row.missing_pct:.2f} | {row.unique_nonmissing} |")
        axis = axes[list(frames).index(source), 0]
        top.set_index("column")["missing_pct"].plot.barh(ax=axis)
        axis.invert_yaxis()
        axis.bar_label(axis.containers[0], fmt="%.2f%%", padding=4)
        axis.set(xlim=(0, 112), xticks=range(0, 101, 20), title=source.replace("_", " ").title(),
                 xlabel="Missing rows (%)", ylabel="Column")
        profiles.extend(stats.to_dict(orient="records"))
    report_figure = figures / "role1_initial_missingness.png"
    figure.tight_layout()
    figure.savefig(report_figure, dpi=150)
    plt.close(figure)
    quality.extend(sections)
    figure_link = Path(report_figure).relative_to(reports).as_posix()
    quality.extend(["", f"![Top eight columns by missing share in each source]({figure_link})", "",
                    "The figure shows the baseline for cleaning. Before/after comparisons use the same row grain and column definitions where possible.", ""])
    pd.DataFrame(profiles).to_csv(reports / "initial_column_profile.csv", index=False)
    (reports / "data_quality_report.md").write_text("\n".join(quality), encoding="utf-8")
    (reports / "source_evaluation.md").write_text("\n".join(evaluation), encoding="utf-8")
    return frames

