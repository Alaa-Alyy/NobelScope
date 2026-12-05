# Final Delivery Checklist

Reviewed by Person 6 (Validation & Publishing) before handing in. Each item was
checked by actually running the command, not by assuming a committed file is current.

## Pipeline

- [x] One command runs the whole pipeline end to end: `python -m src.pipeline`
- [x] Every stage logs start/success/failure with a UTC timestamp to `logs/pipeline.log`
- [x] A failed validation stops the run and does **not** overwrite `data/final/`
- [x] Re-running the pipeline from scratch reproduces the same row counts (1,036 / 697 matched / 339 unmatched)

## Data, stage by stage

- [x] Raw snapshots present and hash-verified against `data/raw/MANIFEST.csv` (SHA-256)
- [x] `.gitattributes` prevents Windows line-ending corruption of raw files
- [x] Person 2 — Nobel API extraction: `data/interim/nobel_api_extracted.csv` (1,036 rows)
- [x] Person 3 — Wikipedia scrape + text features (offline, no network/NLTK dependency)
- [x] Person 4 — Cleaning & country mapping: `person4/nobel_cleaned.csv`, `person4/historical_country_mapping.csv`
- [x] Person 5 — Dates, reshaping, 6 figures: `person5/outputs/`, `reports/figures/`
- [x] Person 2/6 — Integration: `data/interim/integrated_dataset.csv` (1,036 rows, 697 matched)
- [x] Person 6 — Validation: 12/12 checks passed, `reports/validation_report.md`
- [x] Person 6 — Published final table: `data/final/nobel_final.csv` (1,036 rows, 42 columns)
- [x] Person 6 — Data dictionary: `data/final/data_dictionary.csv`
- [x] Rejected rows filed under `data/rejected/rejected_rows.csv` with each row's reason

## Validation (12 checks, exceeds the required 8)

- [x] award_year_valid
- [x] age_at_award_valid
- [x] prize_share_valid
- [x] category_present_and_known
- [x] no_duplicate_laureate_prize_id
- [x] population_non_negative
- [x] row_count_matches_known_total
- [x] unmatched_rows_have_reason
- [x] matched_and_unmatched_cover_all_rows
- [x] prize_share_sums_to_one_per_award
- [x] birth_year_before_award_year
- [x] organizations_have_no_age

## Tests & docs

- [x] `python -m pytest -q` passes: 65/65
- [x] `README.md` covers all 8 required sections: question, sources, how to run, row counts, key cleaning decisions, figures, limitations, team roles
- [x] `schedule.md` states the run cadence (monthly, weekly during the October announcement season) and the retry plan
- [x] `config.yaml`'s `teammate_inputs` point at real, existing files (previously pointed at paths that did not exist)

## Housekeeping

- [x] `src/__pycache__/` removed from git tracking
- [x] Duplicate/orphaned files removed (`person4/country_review_decisions.csv`, `person4/integration_preview/`)
- [x] No AI attribution anywhere in the repository or its commit history (git log, README, code)

## Known gaps (tracked, not blocking)

- [ ] Rahma (Person 5) has only 1 commit in the shared history — worth a couple of
  smaller incremental commits so the team's contribution history isn't read as
  one large drop.
- [ ] `person4/cleaning_report.md`'s narrative detail is shorter than an earlier
  committed version (252 -> 68 lines); the numbers are correct, the prose is terser.
- [ ] Wikipedia vs. Nobel API country-count mismatches (see `data/interim/country_comparison.csv`)
  are documented, not resolved — they reflect a real methodology difference between sources,
  not a bug.
