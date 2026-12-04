"""Suggestions only: a similarity score never authorizes a country merge."""
import re
import unicodedata
from difflib import SequenceMatcher
import pandas as pd


def normalize(value):
    text = unicodedata.normalize('NFKD', str(value)).encode('ascii', 'ignore').decode().casefold()
    words = re.sub(r'[^a-z0-9]+', ' ', text).split()
    expansions = {'rep': 'republic', 'dem': 'democratic', 'st': 'saint', 'sts': 'states', 'fed': 'federated'}
    if words[:1] == ['the']:
        words = words[1:]
    return ' '.join(expansions.get(word, word) for word in words)


def similarity(left, right):
    a, b = normalize(left), normalize(right)
    words_a, words_b = set(a.split()), set(b.split())
    overlap = len(words_a & words_b) / len(words_a | words_b) if words_a | words_b else 0
    return max(SequenceMatcher(None, a, b).ratio(), overlap)


def suggest(mapping, countries, threshold=0.85):
    rows = []
    for row in mapping.to_dict('records'):
        name = row['source_country']
        if name in countries:
            continue
        candidates = sorted(countries, key=lambda c: (-similarity(name, c), c))[:3]
        for rank, candidate in enumerate(candidates, 1):
            score = similarity(name, candidate)
            rows.append(dict(source_country=name, rank=rank, candidate_world_bank_name=candidate,
                             similarity=round(score, 4), above_suggest_threshold=score >= threshold,
                             review_outcome='accepted' if candidate == row['standard_country'] else 'rejected',
                             reviewed_mapping=row['standard_country'],
                             note='Decision comes from reviewed table; scores are suggestions only.'))
    return pd.DataFrame(rows)
