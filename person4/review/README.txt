Country review decisions - provenance and current handoff

This directory restores the path requested for the Person 4 handoff.
country_review_decisions.csv was copied WITHOUT modification from the existing
person4/country_review_decisions.csv in NobelScope-main.zip.

Verified SHA-256 of the available original and this copy:
f43130cc6da547583d8a71ab3567ae311ef0f574716c695e9c28aa77aab5891e

The archived cleaning_report.md cites a different truncated digest,
3896244ab91c0674..., for a review-path file that is absent from the archive.
The available files do not establish the cause of that historical mismatch.
This restoration does not claim to reproduce that unavailable historical file.
Both locally available NobelScope-main ZIP copies contain the same available CSV.

The recovered decisions were checked by rebuilding the mapping from saved inputs:
all 129 saved mapping targets, World Bank codes and review statuses are reproduced.
Fuzzy candidate names, scores, ranks, threshold flags and review outcomes also
reproduce the 171 saved review rows. Suggestions never authorize a country merge.

Palestine and Tibet remain needs_team_review with no approved target.
Taiwan has no World Bank population equivalent. Yugoslavia is not collapsed to a
single successor. These are documented data limitations, not missing cleaning code.
Do not invent missing countries or approve these pending cases automatically.

Run from the repository root with the existing pinned requirements installed:
  python -m person4.cleaning

Outputs are written under person4/, as expected by person5/settings.py.
For a separate verification output directory:
  python -m person4.cleaning --output-dir work/person4_verification

The generated run_summary.json and cleaning_report.md record actual current input
hashes. Use those for this replay; the archived report describes an earlier run.
The pre-existing root-level decision CSV remains unchanged for traceability.

Person 6 handoff:
  1. Run this stage after Persons 2 and 3 have produced their saved interim inputs.
  2. Use person4/nobel_cleaned.csv and person4/historical_country_mapping.csv.
  3. Person 5 already expects Person 4 outputs directly under person4/.
  4. Final team orchestration/publishing belongs to Person 6. This Person 4 repair
     does not replace src/pipeline.py, config.yaml, or any other member's code.

The detailed verification report supplied with this repair states the exact
environment, test results and any remaining verification limits.
