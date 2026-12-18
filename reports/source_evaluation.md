# Source evaluation

The following judgments combine provider documentation and observed snapshot structure.

## Nobel

- Reliability and coverage. Official Nobel Prize records for people and organizations.
- Intended use. Primary source for award years, prize categories, laureate identity, and available profile fields.
- Readability. Paged JSON with nested names, locations, and prize arrays.
- Cleanliness. Partial dates, structurally absent person fields on organizations, and historical/current country names.
- Longevity. Official endpoint is versioned. Live totals can change, so retain the original JSON pages.
- Snapshot. `20261130T084559389951Z` with 11 manifest entries.

[Source](https://api.nobelprize.org/2.1/laureates)

## World Bank

- Reliability and coverage. Official World Development Indicators population estimates. Country and aggregate entries coexist.
- Intended use. Population denominators for country-level rates; use country codes to distinguish countries from aggregates.
- Readability. ZIP containing an indicator CSV with four pre-header lines, plus metadata CSVs.
- Cleanliness. Wide annual columns, missing observations, and regional or income aggregates.
- Longevity. Official indicator with revision history. Fresh bulk releases can change historic estimates.
- Snapshot. `20261130T084510226363Z` with 4 manifest entries.

[Source](https://data.worldbank.org/indicator/SP.POP.TOTL)

## Wikipedia

- Reliability and coverage. Community-edited comparison source. Coverage depends on editorial attribution and revision.
- Intended use. Independent cross-check only; its country attribution is not directly equivalent to the Nobel API's records.
- Readability. HTML summary and detailed country lists. The summary reports display values and notes.
- Cleanliness. Footnotes, alternative names, ranges, and cross-listing across countries. Counts use a different attribution rule.
- Longevity. Public page and revision history. HTML and numbers may change between revisions.
- Snapshot. `20261130T084512443764Z` with 2 manifest entries.

[Source](https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country)
