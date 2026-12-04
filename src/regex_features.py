"""Shared, deterministic pattern features and Wikipedia count parsing."""
import re
import pandas as pd

PATTERNS = {'research_mentions': r'\bresearch\b', 'discovery_mentions': r'\bdiscover\w*\b', 'development_mentions': r'\bdevelop\w*\b', 'theory_mentions': r'\btheor(?:y|ies)\b'}

def remove_wikipedia_footnotes(value):
    if pd.isna(value): return ''
    return ' '.join(re.sub(r'\[\s*(?:note\s*\d+|\d+|[a-z]+|citation needed)\s*\]', '', str(value), flags=re.I).split())

def parse_laureate_and_prize_counts(value):
    s = remove_wikipedia_footnotes(value).replace(',', '')
    m = re.fullmatch(r'(\d+)\s*(?:\((\d+)\))?', s)
    r = re.fullmatch(r'(\d+)\s*[-–—]\s*(\d+)', s)
    return pd.Series(dict(laureate_count=int(m[1]) if m else pd.NA, prize_count=int(m[2]) if m and m[2] else pd.NA, count_min=int(r[1]) if r else int(m[1]) if m else pd.NA, count_max=int(r[2]) if r else int(m[1]) if m else pd.NA, count_status='exact' if m else 'range' if r else 'unparsed'))

def extract_pattern_features(text):
    s = '' if pd.isna(text) else str(text).lower()
    return pd.Series({'word_count':len(re.findall(r'\b\w+\b',s)), **{k:len(re.findall(p,s)) for k,p in PATTERNS.items()}})
