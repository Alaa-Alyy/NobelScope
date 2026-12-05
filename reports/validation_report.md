# Validation Report

Generated (UTC): `2026-12-05T13:48:24.911538+00:00`

**Overall: PASSED** (12/12 checks passed)

| # | Check | Result | Detail |
| --- | --- | --- | --- |
| 1 | `award_year_valid` | PASS | 0 row(s) with award_year < 1901 or missing. |
| 2 | `age_at_award_valid` | PASS | 0 individual row(s) with missing or out-of-range age_at_award (expected 0 < age <= 120). |
| 3 | `prize_share_valid` | PASS | 0 row(s) with prize_share_numeric outside {1, 1/2, 1/3, 1/4}. |
| 4 | `category_present_and_known` | PASS | 0 row(s) with missing or unrecognized category. |
| 5 | `no_duplicate_laureate_prize_id` | PASS | 0 duplicate laureate_prize_id value(s). |
| 6 | `population_non_negative` | PASS | 0 row(s) with a negative population value. |
| 7 | `row_count_matches_known_total` | PASS | Integrated dataset has 1036 row(s); expected 1036. |
| 8 | `unmatched_rows_have_reason` | PASS | 0 of 339 unmatched row(s) are missing an unmatched_reason. |
| 9 | `matched_and_unmatched_cover_all_rows` | PASS | matched=697, unmatched=339, total=1036. |
| 10 | `prize_share_sums_to_one_per_award` | PASS | 0 award(s) (year+category) whose prize_share_numeric does not sum to ~1. |
| 11 | `birth_year_before_award_year` | PASS | 0 row(s) with birth_year after award_year. |
| 12 | `organizations_have_no_age` | PASS | 0 organization row(s) unexpectedly carry an age_at_award value. |
