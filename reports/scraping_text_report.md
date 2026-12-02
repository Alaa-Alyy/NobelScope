
# Scraping & Text Processing Report
## Person 3 — Scraping & Text Lead

### 1. Wikipedia Scraping

- Source: Wikipedia — List of Nobel laureates by country.
- Used a previously downloaded HTML snapshot.
- Extracted the relevant table using pandas read_html.
- Selected the table containing country names and Nobel laureate counts.

### 2. Wikipedia Data Cleaning

- Removed footnote markers.
- Extracted laureate counts and prize counts using regular expressions.
- Removed one completely blank row.
- Final number of country records: 83.
- Missing laureate_count values: 0.
- Missing prize_count values: 79.
- Missing prize counts were preserved because the source did not provide them.
- No duplicate country names were found.

### 3. Nobel Motivation Text Processing

- Source: Nobel API extracted dataset.
- Number of prize records processed: 1,036.
- Converted motivation text to lowercase.
- Removed punctuation and normalized whitespace.
- Preserved the original prize_motivation column.
- Created motivation_clean.

### 4. Keyword Extraction and Lemmatization

- Extracted words using regular expressions.
- Applied a manually defined stop-word list.
- Used NLTK WordNetLemmatizer.
- Created motivation_lemmatized.
- Created keywords_lemmatized while preserving original keywords.

### 5. Text Features

The following features were generated:

- word_count
- research_mentions
- discovery_mentions
- development_mentions
- theory_mentions

### 6. Top 20 Lemmatized Keywords

The following table shows the 20 most frequent keywords
after lemmatization and stop-word filtering.

| Keyword | Frequency |
|---|---:|
| discovery | 383 |
| concerning | 124 |
| work | 113 |
| development | 110 |
| contribution | 87 |
| theory | 80 |
| structure | 70 |
| method | 59 |
| peace | 53 |
| analysis | 49 |
| effort | 49 |
| recognition | 48 |
| economic | 45 |
| cell | 44 |
| human | 44 |
| chemical | 43 |
| new | 41 |
| system | 40 |
| study | 39 |
| research | 39 |

### 7. Deliverables

- wikipedia_country_counts_raw.csv
- wikipedia_country_counts_cleaned.csv
- text_features.csv
- top_20_keywords_lemmatized.csv
- scraping_text_report.md

### 8. Notes and Limitations

- Missing prize_count values were not estimated or filled.
- WordNetLemmatizer was used with its default noun-based behavior.
- Stop words were manually selected.
- The Wikipedia HTML file was a previously downloaded snapshot,
  not a live scrape during this processing step.
