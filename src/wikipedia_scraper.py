"""Responsible Wikipedia table reader with a local HTML cache.

Default behavior is cache-first: it never sends a request when the cached page
already exists. Set refresh=True explicitly only when a new snapshot is needed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import re

import pandas as pd

WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country"
DEFAULT_CACHE_DIR = Path("data/raw/wikipedia_cache")
DEFAULT_CACHE_FILE = "laureates_by_country.html"
DEFAULT_TABLE_INDEX = 4


def get_cached_page(cache_dir: Path = DEFAULT_CACHE_DIR,
                    refresh: bool = False) -> Path:
    """Return cached HTML; fetch once only if missing or refresh is requested."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    html_path = cache_dir / DEFAULT_CACHE_FILE
    metadata_path = cache_dir / "cache_metadata.json"

    if html_path.exists() and not refresh:
        return html_path

    # Network access happens only on explicit refresh or when no cache exists.
    import requests

    response = requests.get(
        WIKIPEDIA_URL,
        headers={"User-Agent": "NobelScope student research project (educational use)"},
        timeout=30,
    )
    response.raise_for_status()
    html_path.write_text(response.text, encoding="utf-8")

    metadata = {
        "source_url": WIKIPEDIA_URL,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "cache_file": html_path.name,
        "http_status": response.status_code,
    }
    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return html_path


def clean_country(country: object) -> str:
    """Remove Wikipedia numeric/named note markers and normalize whitespace."""
    country = str(country)
    country = re.sub(r"\[Note\s*\d+\]|\[\d+\]", "", country, flags=re.I)
    return re.sub(r"\s+", " ", country).strip()


def extract_counts(value: object) -> pd.Series:
    """Parse 'laureates (prizes)' while preserving absent prize counts as NA."""
    value = str(value).replace(",", "")
    match = re.search(r"(\d+)\s*(?:\((\d+)\))?", value)
    if not match:
        return pd.Series({"laureate_count": pd.NA, "prize_count": pd.NA})
    return pd.Series({
        "laureate_count": int(match.group(1)),
        "prize_count": int(match.group(2)) if match.group(2) else pd.NA,
    })


def read_country_table(html_path: Path,
                       table_index: int = DEFAULT_TABLE_INDEX) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (raw_table, extracted_country_counts)."""
    tables = pd.read_html(html_path)
    if table_index >= len(tables):
        raise ValueError(
            f"Expected Wikipedia table index {table_index}, "
            f"but only {len(tables)} tables were found. Review the page structure."
        )

    raw = tables[table_index].copy()
    required = {
        "Country",
        "Number of Nobel laureates (number of Nobel Prizes)",
    }
    if not required.issubset(set(raw.columns)):
        raise ValueError(
            "The selected Wikipedia table has changed. "
            f"Expected columns: {sorted(required)}; found: {list(raw.columns)}"
        )

    extracted = pd.DataFrame()
    extracted["country"] = raw["Country"].apply(clean_country)
    counts = raw["Number of Nobel laureates (number of Nobel Prizes)"].apply(extract_counts)
    extracted[["laureate_count", "prize_count"]] = counts
    extracted = extracted[
        extracted["country"].astype(str).str.strip().str.lower() != "nan"
    ].reset_index(drop=True)
    return raw, extracted


if __name__ == "__main__":
    cache_path = get_cached_page()
    raw_table, country_counts = read_country_table(cache_path)
    output_dir = Path("data/interim")
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_table.to_csv(output_dir / "wikipedia_country_counts_raw.csv", index=False)
    country_counts.to_csv(
        output_dir / "wikipedia_country_counts_cleaned.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(f"Read cached page: {cache_path}")
    print(f"Extracted {len(country_counts)} country rows.")
