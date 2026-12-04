"""Remove repeated prize records, never all rows for a repeated laureate."""
import pandas as pd


def deduplicate(frame):
    clean = frame.copy()
    rejected = []
    for keys, reason in [(None, 'exact_row_duplicate'),
                         (['laureate_prize_id'], 'duplicate_laureate_prize_id'),
                         (['laureate_id', 'prize_id'], 'duplicate_laureate_and_prize')]:
        mask = clean.duplicated(subset=keys, keep='first')
        removed = clean.loc[mask].copy()
        removed['reject_reason'] = reason
        rejected.append(removed)
        clean = clean.loc[~mask].copy()
    return clean, pd.concat(rejected)


def possible_person_duplicates(frame):
    people = frame.loc[frame.laureate_type.eq('individual')].copy()
    people['normalized_name'] = people.laureate_name.str.casefold().str.replace(r'\s+', ' ', regex=True).str.strip()
    valid = people.birth_date.notna() & people.normalized_name.notna()
    groups = people.loc[valid].groupby(['normalized_name', 'birth_date']).laureate_id.transform('nunique')
    return people.loc[groups[groups.gt(1)].index]
