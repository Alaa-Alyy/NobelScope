"""Text cleaning, keyword extraction and lemmatization for Nobel motivations."""
from __future__ import annotations

import re
from collections import Counter
import pandas as pd

STOP_WORDS = {
    "the", "and", "for", "with", "from",
    "that", "was", "his", "her", "their",
    "which", "this", "its", "has", "have",
    "into", "are", "been", "who", "of"
}
LEMMATIZED_STOP_WORDS = {
    "from", "on", "an", "by", "a", "in", "as", "because",
    "has", "had", "have", "the", "also", "into", "was",
    "their", "they", "at", "for", "that", "after", "being",
    "with", "her", "this", "were", "them", "of", "about",
    "to", "upon", "before", "his", "been", "between",
    "through", "its", "while", "who", "and", "which", "are"
}

def clean_motivation(text: object) -> str:
    if pd.isna(text):
        return ""
    text = str(text).lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return text.strip()


def extract_keywords(text: str, stop_words: set[str] | None = None) -> list[str]:
    stop_words = STOP_WORDS if stop_words is None else stop_words
    words = re.findall(r"\b[a-z]{3,}\b", text)
    return [word for word in words if word not in stop_words]


def lemmatize_text(text: object) -> str:
    """Uses WordNet's default noun lemmatization, matching the notebook."""
    if not isinstance(text, str):
        return ""
    from nltk.stem import WordNetLemmatizer
    lemmatizer = WordNetLemmatizer()
    words = re.findall(r"[a-z]{3,}", text.lower())
    return " ".join(lemmatizer.lemmatize(word) for word in words)


def build_text_features(api_df: pd.DataFrame) -> pd.DataFrame:
    """Create the notebook's text columns without changing the input DataFrame."""
    required = {"laureate_prize_id", "laureate_name", "award_year",
                "category", "prize_motivation"}
    missing = required - set(api_df.columns)
    if missing:
        raise ValueError(f"Missing required API columns: {sorted(missing)}")

    result = api_df.copy()
    result["motivation_clean"] = result["prize_motivation"].apply(clean_motivation)
    result["keywords"] = result["motivation_clean"].apply(extract_keywords)
    result["motivation_lemmatized"] = result["motivation_clean"].apply(lemmatize_text)

    def features(text: str) -> pd.Series:
        return pd.Series({
            "word_count": len(re.findall(r"\b\w+\b", text)),
            "research_mentions": len(re.findall(r"\bresearch\b", text)),
            "discovery_mentions": len(re.findall(r"\bdiscover\w*\b", text)),
            "development_mentions": len(re.findall(r"\bdevelop\w*\b", text)),
            "theory_mentions": len(re.findall(r"\btheory\b", text)),
        })

    result = pd.concat(
        [result, result["motivation_clean"].apply(features)], axis=1
    )
    result["keywords_lemmatized"] = result["motivation_lemmatized"].apply(
    lambda text: ", ".join(
        word for word in re.findall(r"[a-z]{3,}", str(text).lower())
        if word not in LEMMATIZED_STOP_WORDS
    )
)
    return result


def top_keywords(text_series: pd.Series, n: int = 20) -> pd.DataFrame:
    all_words = []
    for text in text_series.fillna("").astype(str):
        all_words.extend(extract_keywords(text))
    counts = Counter(all_words)
    return pd.DataFrame(counts.most_common(n), columns=["Keyword", "Frequency"])
