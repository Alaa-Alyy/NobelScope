"""Regex-based parsing and text pattern features used by Person 3."""
from __future__ import annotations

import re
import pandas as pd


def remove_wikipedia_footnotes(value: object) -> str:
    """Remove markers such as [1] and [Note 2], then normalize spaces."""
    value = str(value)
    value = re.sub(r"\[Note\s*\d+\]|\[\d+\]", "", value, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", value).strip()


def parse_laureate_and_prize_counts(value: object) -> pd.Series:
    """Parse a value like '12 (13)' into laureate_count=12, prize_count=13."""
    value = str(value).replace(",", "")
    match = re.search(r"(\d+)\s*(?:\((\d+)\))?", value)
    if not match:
        return pd.Series({"laureate_count": pd.NA, "prize_count": pd.NA})
    return pd.Series({
        "laureate_count": int(match.group(1)),
        "prize_count": int(match.group(2)) if match.group(2) else pd.NA,
    })


def extract_pattern_features(text: object) -> pd.Series:
    """Count selected literal/word-family patterns in cleaned motivation text."""
    text = "" if pd.isna(text) else str(text).lower()
    return pd.Series({
        "word_count": len(re.findall(r"\b\w+\b", text)),
        "research_mentions": len(re.findall(r"\bresearch\b", text)),
        "discovery_mentions": len(re.findall(r"\bdiscover\w*\b", text)),
        "development_mentions": len(re.findall(r"\bdevelop\w*\b", text)),
        "theory_mentions": len(re.findall(r"\btheory\b", text)),
    })


if __name__ == "__main__":
    examples = ["Country [1]", "Country [Note 2]", "12 (13)"]
    for item in examples:
        print(item, "->", remove_wikipedia_footnotes(item))
    print(parse_laureate_and_prize_counts("12 (13)"))
    print(extract_pattern_features("Research led to discoveries and development of a theory."))
