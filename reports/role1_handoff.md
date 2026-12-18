# Role 1 handoff

- Raw inputs live under `data/raw/<source>/<snapshot_id>/`; treat those files as immutable snapshots. `data/raw/MANIFEST.csv` records each file's URL, UTC retrieval time, row count, byte size, and SHA-256 digest.
- To verify the inventory before reading it, run `python -m src.role1 verify`. To regenerate the baseline reports offline, run `python -m src.role1 profile`.
- Role 2 can reuse the dated JSON pages under `data/raw/nobel/` and `read_nobel_page`. The loader returns the full original JSON payload with its `laureates`, `meta` and paging links. Coordinate future captures through the manifest to preserve URLs, UTC receipt times and source bytes.
- Role 3 can reuse the saved HTML under `data/raw/wikipedia/`. `read_wikipedia_summary` returns two display-text columns for profiling. The HTML also includes the detailed country lists. The comparison parser and footnote handling belong with Role 3.
- Roles 4 and 5 can use `reports/initial_column_profile.csv` for baseline counts. Recalculate on the chosen comparison grain if cleaning switches from laureate rows to prize rows.
- Role 5 can read the population CSV via `read_population_csv(path.read_bytes())`. Preserve `Country Code` for joining metadata. The reader returns wide years and does not remove aggregate codes.
- Role 6 can call `verify_manifest` and `write_reports` from the shared pipeline. The paths in the manifest are relative to `data/raw/`. Dated folders group files captured together. The pipeline uses the newest complete capture per source and verifies every recorded file first.
- The two metadata CSVs inside the World Bank ZIP are members extracted exactly as delivered. The ZIP's row count describes the population member. Never sum the ZIP and population CSV rows as independent observations.

## Defense notes

- The four World Bank lines record source metadata before the real header. Without skipping them, pandas either infers the wrong columns or raises a parsing error. The reader also checks that the identifying columns and year fields are present.
- Raw captures enable byte-level verification and offline replay. The manifest associates each relative file path with its retrieval detail, count and hash, so a changed byte is detected before profiling.
- Profiling describes what is present in the source, including gaps and unexpected categories. Validation checks whether data produced later meets explicit project rules.
- A laureate can have two nested awards under the same ID. The initial Nobel row count therefore differs from the later award-level row count.
- Wikipedia counts include footnotes and can vary by affiliation. The World Bank contains aggregates and annual columns. Nobel includes historical country names and organizational records.

