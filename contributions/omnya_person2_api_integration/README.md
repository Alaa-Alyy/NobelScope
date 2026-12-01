# Omnya — Person 2 (API & Integration Lead) Individual Contribution

This folder preserves Omnya's standalone Person 2 deliverables for **Project 4 — Nobel Prizes & Laureates Dataset**:

- `src/api_fetch.py` — Nobel API v2.1 client (`NobelAPIClient`) using `requests` with pagination, timeouts, exponential backoff retries, rate-limit handling, offline cached snapshot replay, and `reports/api_extraction_report.md`.
- `src/nobel_api_transform.py` — Nested JSON-to-CSV transformation producing one row per laureate-prize (`data/interim/nobel_api_extracted.csv`, 1,036 rows from 1,028 laureates), preserving organizations vs individuals, multiple-prize laureates, and historical vs current countries.
- `src/integration.py` — Integration with World Bank population on `(standardized_country, award_year)`, Wikipedia country comparison (`data/interim/country_comparison.csv`), unmatched record retention (`data/interim/merge_unmatched_records.csv`), and detailed reporting (`reports/integration_report.md`).
- `tests/test_person2_api_and_integration.py` — 13 unit and integration tests covering API pagination, retries, transformations, organization handling, multi-prize records, missing values, duplicate key detection, and Wikipedia comparison.
- `reports/` & `data/interim/` — Generated Person 2 reports and interim CSV deliverables. (The 7.2 MB combined raw JSON is generated at the repository root `data/interim/nobel_api_combined_raw.json` via `python -m src.api_fetch --offline` to avoid duplicating large raw JSON in Git.)
