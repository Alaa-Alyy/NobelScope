"""Paths and analysis constants for Person 5.

Two supported layouts, detected automatically:

* ``handoff``: ``person5/`` inside the handoff folder, next to ``person1_to_3/``, ``person4/`` and
  ``handoff_manifest.csv`` (inputs are checksum-verified against that manifest).
* ``repository``: ``person5/`` at the team repository root, next to ``person4/`` (Person 4 outputs),
  ``data/interim/`` (Persons 2-3 outputs) and ``data/raw/`` (verified against ``data/raw/MANIFEST.csv``).
"""
from __future__ import annotations

import csv
from pathlib import Path

from . import PROJECT_ROOT

ROOT = PROJECT_ROOT
P5_DIR = Path(__file__).resolve().parent
BASE = P5_DIR.parent
DEFAULT_OUT_DIR = P5_DIR / "outputs"
LOG_PATH = P5_DIR / "logs" / "transformation.log"
PROJECT_CONFIG = ROOT / "config.yaml"
RAW_DIR = ROOT / "data" / "raw"

if (BASE / "person1_to_3").is_dir() and (BASE / "handoff_manifest.csv").exists():
    LAYOUT = "handoff"
    HANDOFF = BASE
    HANDOFF_MANIFEST = BASE / "handoff_manifest.csv"
    P4 = BASE / "person4"
    NOBEL_EXTRACTED = BASE / "person1_to_3" / "nobel_api_extracted.csv"
    POPULATION_RAW_SNAPSHOT = BASE / "person1_to_3" / "world_bank_population_raw_snapshot.csv"
    WIKIPEDIA_CLEANED = BASE / "person1_to_3" / "wikipedia_country_counts_cleaned.csv"
elif (BASE / "person4" / "nobel_cleaned.csv").exists() and (BASE / "data" / "interim").is_dir():
    LAYOUT = "repository"
    HANDOFF = None
    HANDOFF_MANIFEST = None
    P4 = BASE / "person4"
    NOBEL_EXTRACTED = BASE / "data" / "interim" / "nobel_api_extracted.csv"
    WIKIPEDIA_CLEANED = BASE / "data" / "interim" / "wikipedia_country_counts_cleaned.csv"
    # Latest World Bank population snapshot recorded in data/raw/MANIFEST.csv
    _rows = [r for r in csv.DictReader((RAW_DIR / "MANIFEST.csv").open(encoding="utf-8"))
             if r["source_name"] == "world_bank" and Path(r["file"]).name.startswith("API_SP.POP.TOTL")]
    POPULATION_RAW_SNAPSHOT = RAW_DIR / max(_rows, key=lambda r: r["snapshot_id"])["file"]
else:
    raise RuntimeError(f"Unknown layout around {P5_DIR}: expected the handoff folder or the team repository")

NOBEL_CLEANED = P4 / "nobel_cleaned.csv"
POPULATION_COUNTRIES_WIDE = P4 / "world_bank_population_countries_wide.csv"
WB_ENTITY_CLASSIFICATION = P4 / "world_bank_entity_classification.csv"
COUNTRY_MAPPING = P4 / "historical_country_mapping.csv"
MISSING_SHARE_P4 = P4 / "missing_share_before_after.csv"

WORLD_BANK_SKIPROWS = 4

# Figure 3: laureates per 10 million people
RATE_POPULATION_YEAR = 2025          # denominator: population in the latest World Bank year (complete for all 217 countries)
RATE_MIN_POPULATION = 1_000_000      # ranking only among countries with >= 1 million people (micro-states make per-capita rates unstable)
TOP_N = 15

# Figure 5: main numeric column before/after cleaning (proposal in the handoff README)
FIGURE5_YEAR = "2025"

# Age plausibility band for flagging (not for removing) values
AGE_FLAG_MIN, AGE_FLAG_MAX = 15, 100


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()
