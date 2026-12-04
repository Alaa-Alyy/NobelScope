# Visualization notes

One finding (1–2 sentences) under each figure. Figures and numbers are produced by `python -m person5.run`; each figure's data is in `tables/`.

## Figure 1 — Laureates per decade by category (grouped bars)

![Figure 1](figures/01_laureates_per_decade_category.png)

Data: `tables/fig1_laureates_per_decade_category_wide.csv`

**Finding.** The busiest complete decade is the 2000s (123 laureate awards) and the quietest is the 1910s (40); counts grow over time mainly because science prizes are shared more often. Economic Sciences starts only in 1969, and the 2020s cover 2020–2026 only.

## Figure 2 — Age at award by category (box plots)

![Figure 2](figures/02_age_at_award_by_category.png)

Data: `tables/fig2_age_at_award_rows.csv, fig2_age_at_award_summary.csv`

**Finding.** Physics laureates are the youngest at award (median 56 years) and Literature laureates the oldest (median 67); ages range from 17 to 97. 26 of 1005 ages are approximate (±1 year) because a date is known only by year.

## Figure 3 — Top 15 countries by laureates per 10 million people (horizontal bars)

![Figure 3](figures/03_top15_countries_per10m.png)

Data: `tables/fig3_top15_countries_per_10m.csv (all countries: fig3_country_laureates_per_10m.csv)`

**Finding.** Sweden leads with 28.3 laureates per 10 million people, while United States, which has the most laureates (306), ranks 15 once population is taken into account. Countries under 1 million people are not ranked.

## Figure 4 — Share of missing values per column, before and after cleaning (horizontal bars)

![Figure 4](figures/04_missing_share_before_after.png)

Data: `tables/fig4_missing_share_before_after.csv`

**Finding.** 25 original columns have missing values and their shares are identical before and after cleaning, because cleaning imputed nothing; the largest gaps are structural (person fields on organizations and vice versa, death fields for living laureates).

## Figure 5 — Main numeric column before and after cleaning: World Bank population 2025 (box plot (log scale))

![Figure 5](figures/05_numeric_before_after_cleaning.png)

Data: `tables/fig5_population_2025_before_after.csv`

**Finding.** Before cleaning the largest 2025 value is World (8.22 billion), a total that is not a country; after removing the 49 non-country rows (48 totals with a 2025 value plus the empty 'Not classified' row) the maximum is India (1.46 billion) and the median falls from 10.9 to 6.5 million. The change comes only from removing those rows; no country value changed.

## Figure 6 — Rows matched in the main merge vs found in only one source (bar chart)

![Figure 6](figures/06_matched_vs_only_one_source.png)

Data: `tables/fig6_main_merge_counts.csv`

**Finding.** 697 of 1036 prize rows (67.3%) received a same-year population; 332 of the 339 unmatched rows are prizes outside World Bank coverage (1960–2025), not naming problems. Most World Bank country-years (13,897) have no Nobel prize, as expected.
