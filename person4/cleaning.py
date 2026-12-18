"""Replay Person 4 from saved inputs. Run: python -m person4.cleaning.

Default outputs match Person 5's repository layout. Use --output-dir for an
isolated verification run. Raw and other members' outputs are read-only.
"""
from pathlib import Path
import argparse
import hashlib
import json
import pandas as pd
from .deduplication import deduplicate, possible_person_duplicates
from .fuzzy_matching import suggest

ROOT = Path(__file__).resolve().parents[1]
PERSON = ['full_name', 'known_name', 'gender', 'birth_date', 'birth_year', 'birth_city',
          'birth_city_current', 'birth_country', 'birth_country_historical', 'birth_country_current']
ORG = ['organization_name', 'founded_date', 'founded_city', 'founded_country_historical', 'founded_country_current']
REQUIRED = ['laureate_prize_id', 'laureate_id', 'prize_id', 'laureate_type', 'laureate_name',
            'award_year', 'category', 'category_code', 'prize_status', 'prize_motivation',
            'prize_share', 'prize_share_numeric', 'laureate_prize_count', 'is_multiple_prize_laureate']


def read(path, **kwargs):
    return pd.read_csv(path, encoding='utf-8', **kwargs)


def build_mapping(nobel, wiki, countries, decisions):
    if decisions.source_country.duplicated().any():
        raise ValueError('Duplicate country review decisions')
    decision_map = decisions.fillna('').set_index('source_country').to_dict('index')
    current = nobel.country_current.value_counts()
    historical = nobel.country_historical.value_counts()
    wc = wiki.country.value_counts()
    names = sorted(set(current.index) | set(historical.index) | set(wc.index))
    rows = []
    for name in names:
        seen = []
        if name in current: seen.append('nobel_country_current')
        if name in historical and (nobel.country_historical.eq(name) & nobel.country_current.ne(name)).any():
            seen.append('nobel_country_historical')
        if name in wc: seen.append('wikipedia')
        observations = nobel.loc[nobel.country_historical.eq(name) & nobel.country_current.ne(name), 'country_current'].value_counts()
        standard, status, method, proposal, notes = '', 'needs_team_review', 'unresolved', '', ''
        if name in countries:
            standard, status, method = name, 'approved', 'exact_world_bank_name'
        elif name in decision_map:
            d = decision_map[name]
            notes, proposal = d['reason'], d['proposed_standard_country']
            action = d['decision']
            if action == 'alias':
                if d['standard_country'] not in countries:
                    raise ValueError(f'Approved alias has no World Bank country: {name}')
                standard, status, method = d['standard_country'], 'approved', 'reviewed_alias'
            elif action == 'no_world_bank_equivalent':
                standard, status, method = d['standard_country'], 'approved_no_world_bank_equivalent', 'reviewed_no_world_bank_equivalent'
            elif action in ('needs_team_review', 'no_current_equivalent'):
                status, method = action, 'reviewed_' + action
            else:
                raise ValueError(f'Unknown review decision: {action}')
        elif len(observations) == 1:
            target = observations.index[0]
            target_decision = decision_map.get(target, {})
            standard = target if target in countries else target_decision.get('standard_country', '')
            if standard in countries:
                status, method = 'approved', 'nobel_api_countryNow_unambiguous'
            else:
                standard = ''
        elif len(observations) > 1:
            status, method = 'resolved_per_record', 'nobel_api_countryNow_per_record'
        is_historical = bool(len(observations))
        name_type = ('current_and_historical' if is_historical else 'current') if name in current or name in wc else 'historical'
        rows.append(dict(source_country=name, name_type=name_type,
                         seen_in='; '.join(seen), nobel_current_rows=int(current.get(name, 0)),
                         nobel_historical_rows=int(observations.sum()), wikipedia_rows=int(wc.get(name, 0)),
                         standard_country=standard, wb_country_code=countries.get(standard, ''), method=method,
                         review_status=status, proposed_standard_country=proposal,
                         current_countries_observed='; '.join(f'{k} ({v})' for k, v in observations.items()), notes=notes))
    return pd.DataFrame(rows)


def run(root=ROOT, output_dir=None, threshold=None):
    if threshold is None:
        from src.api_fetch import load_config
        threshold = load_config().get('thresholds', {}).get('fuzzy_match_threshold', 0.85)
    if not 0 <= threshold <= 1:
        raise ValueError('fuzzy threshold must be between 0 and 1')
    root = Path(root).resolve()
    out = Path(output_dir).resolve() if output_dir else root / 'person4'
    # Never allow a caller to overwrite any source directory.
    protected = [root / 'data', root / 'src', root / 'person5', root / 'reports']
    if any(out == p or out.is_relative_to(p) for p in protected):
        raise ValueError('Output directory overlaps another team member or source data')
    from src.raw_snapshots import verify_manifest
    manifest = verify_manifest(root / 'data/raw')
    population_rows = [r for r in manifest if Path(r['file']).name.startswith('API_SP.POP.TOTL')]
    selected = max(population_rows, key=lambda r: r['snapshot_id'])
    pop_path = root / 'data/raw' / selected['file']
    meta_paths = list(pop_path.parent.glob('Metadata_Country*.csv'))
    if len(meta_paths) != 1:
        raise ValueError('Expected exactly one matching World Bank metadata file')
    nobel_path = root / 'data/interim/nobel_api_extracted.csv'
    wiki_path = root / 'data/interim/wikipedia_country_counts_cleaned.csv'
    wiki_raw_path = root / 'data/interim/wikipedia_country_counts_raw.csv'
    decisions_path = root / 'person4/review/country_review_decisions.csv'
    original, wiki, wiki_raw = read(nobel_path), read(wiki_path), read(wiki_raw_path)
    nobel = original.copy()
    population, metadata = read(pop_path, skiprows=4), read(meta_paths[0])
    if metadata['Country Code'].duplicated().any():
        raise ValueError('World Bank metadata codes must be unique')
    changes, rejects = [], []

    def change(source, record, column, before, after, rule, step, reason=''):
        changes.append(dict(change_id=f'P4-{len(changes)+1:05d}', step=step, source=source, record_id=record,
                            column=column, rule=rule, before=before, after=after, reason=reason or rule))

    def reject(source, path, index, row, reason):
        record = row.get('laureate_prize_id', row.get('Country Code', row.get('Country', index)))
        values = {k: (None if pd.isna(v) else v) for k, v in row.items() if k != 'reject_reason'}
        rejects.append(dict(source=source, source_file=path.relative_to(root).as_posix(),
                            source_row_number=int(index)+1, record_id=record, reject_reason=reason,
                            rule_detail=reason, record_json=json.dumps(values, ensure_ascii=False, default=str)))

    # Normalize only actual surrounding whitespace; do not invent missing values.
    for col in nobel.select_dtypes(include='object'):
        for idx, value in nobel[col].dropna().items():
            after = value.strip()
            if after != value:
                change('nobel', nobel.at[idx, 'laureate_prize_id'], col, value, after, 'strip_whitespace', '1_missing_policy')
                nobel.at[idx, col] = after if after else pd.NA
    bad = nobel[REQUIRED].isna().any(axis=1)
    for idx, row in nobel.loc[bad].iterrows():
        reject('nobel', nobel_path, idx, row, 'required_field_missing')
    nobel = nobel.loc[~bad].copy()
    # Invalid essential values cannot enter a prize-grain dataset silently.
    year = pd.to_numeric(nobel.award_year, errors='coerce')
    invalid = (year.isna() | year.lt(1901) | year.mod(1).ne(0)
               | ~nobel.prize_share.isin(['1', '1/2', '1/3', '1/4'])
               | ~nobel.laureate_type.isin(['individual', 'organization']))
    for idx, row in nobel.loc[invalid].iterrows():
        reject('nobel', nobel_path, idx, row, 'invalid_required_value')
    nobel = nobel.loc[~invalid].copy()
    for kind, fields in [('organization', PERSON), ('individual', ORG)]:
        for col in fields:
            mask = nobel.laureate_type.eq(kind) & nobel[col].notna()
            for idx in nobel.index[mask]:
                change('nobel', nobel.at[idx, 'laureate_prize_id'], col, nobel.at[idx, col], '', 'structural_null', '1_missing_policy')
            nobel.loc[mask, col] = pd.NA
    nobel, dupes = deduplicate(nobel)
    for idx, row in dupes.iterrows():
        reject('nobel', nobel_path, idx, row, row.reject_reason)

    meta = metadata.set_index('Country Code').fillna('').to_dict('index')
    classifications, keep = [], []
    for idx, row in population.iterrows():
        code = row['Country Code']
        m = meta.get(code)
        country = m is not None and bool(str(m.get('Region', '')).strip())
        entity = 'country' if country else ('aggregate' if m is not None else 'unclassified')
        classifications.append({'Country Code': code, 'Country Name': row['Country Name'], 'entity_type': entity,
                                'Region': m.get('Region', '') if m else '', 'IncomeGroup': m.get('IncomeGroup', '') if m else ''})
        if country:
            keep.append(idx)
        else:
            reason = 'world_bank_regional_or_income_aggregate' if m else 'world_bank_code_not_in_country_metadata'
            reject('world_bank', pop_path, idx, row, reason)
            change('world_bank', code, '*', row['Country Name'], 'moved to rejected_rows.csv', reason, '3_world_bank_entities')
    pop_clean = population.loc[keep].copy()
    for col in ['Region', 'IncomeGroup']:
        pop_clean[col] = pop_clean['Country Code'].map(lambda code: meta[code].get(col, ''))
    for col in population.columns:
        if col.startswith('Unnamed:') and population[col].isna().all():
            pop_clean = pop_clean.drop(columns=col)
            change('world_bank', '*', col, f'{len(population)} empty cells', 'column dropped', 'drop_empty_column', '3_world_bank_entities')
    countries = dict(zip(pop_clean['Country Name'], pop_clean['Country Code']))
    mapping = build_mapping(nobel, wiki, countries, read(decisions_path))
    lookup = mapping.fillna('').set_index('source_country').to_dict('index')
    for col in ['country_current_standardized', 'country_iso3', 'country_mapping_status', 'country_missing_reason']:
        nobel[col] = ''
    for idx, row in nobel.iterrows():
        country = row.country_current
        if pd.isna(country):
            reason = 'individual_has_no_birthplace_in_source' if row.laureate_type == 'individual' else 'organization_has_no_founding_country_in_source'
            nobel.at[idx, 'country_mapping_status'] = 'missing_country'
            nobel.at[idx, 'country_missing_reason'] = reason
            change('nobel', row.laureate_prize_id, 'country_missing_reason', '', reason, 'flag_missing_country', '5_country_standardization')
        else:
            entry = lookup[country]
            nobel.at[idx, 'country_mapping_status'] = entry['review_status']
            if entry['review_status'] in ('approved', 'approved_no_world_bank_equivalent'):
                nobel.at[idx, 'country_current_standardized'] = entry['standard_country']
                nobel.at[idx, 'country_iso3'] = entry['wb_country_code']
                if entry['standard_country'] != country:
                    change('nobel', row.laureate_prize_id, 'country_current_standardized', country, entry['standard_country'], 'reviewed_alias', '5_country_standardization', entry['notes'])

    # Person 3 owns Wikipedia parsing; account for the omitted total without modifying it.
    for idx, row in wiki_raw.iterrows():
        if row.isna().all():
            reject('wikipedia', wiki_raw_path, idx, row, 'blank_separator_row')
        elif str(row.country_as_displayed).strip().casefold() in ('total', 'world', 'overall'):
            reject('wikipedia', wiki_raw_path, idx, row, 'wikipedia_total_row')
    wiki_rejected = sum(r['source'] == 'wikipedia' for r in rejects)
    if len(wiki_raw) != len(wiki) + wiki_rejected:
        raise ValueError('Unexplained Wikipedia row difference; review Person 3 handoff')
    change_cols = ['change_id', 'step', 'source', 'record_id', 'column', 'rule', 'before', 'after', 'reason']
    change_log = pd.DataFrame(changes, columns=change_cols)
    rejected = pd.DataFrame(rejects, columns=['source', 'source_file', 'source_row_number', 'record_id', 'reject_reason', 'rule_detail', 'record_json'])
    reconciliation = pd.DataFrame([dict(source=s, input_rows=a, cleaned_rows=b,
                                        rejected_rows=sum(r['source'] == s for r in rejects),
                                        reconciles=a == b + sum(r['source'] == s for r in rejects))
                                   for s, a, b in [('nobel', len(original), len(nobel)), ('world_bank', len(population), len(pop_clean)), ('wikipedia', len(wiki_raw), len(wiki))]])
    if not reconciliation.reconciles.all():
        raise ValueError('Row reconciliation failed')
    policy_path = root / 'person4/missing_value_policy.csv'
    policy = read(policy_path)
    policy['imputed_values'] = 0
    for idx, row in policy.iterrows():
        col = row['column']
        # Treat generated empty strings exactly like source nulls.
        missing = nobel[col].isna() | nobel[col].eq('')
        before = original[col].isna() if col in original else None
        policy.at[idx, 'missing_before'] = int(before.sum()) if before is not None else float('nan')
        policy.at[idx, 'missing_after'] = int(missing.sum())
        policy.at[idx, 'missing_pct_before'] = round(before.mean()*100, 2) if before is not None else float('nan')
        policy.at[idx, 'missing_pct_after'] = round(missing.mean()*100, 2)
        for kind, field in [('individual', 'missing_after_individuals'), ('organization', 'missing_after_organizations')]:
            policy.at[idx, field] = int((missing & nobel.laureate_type.eq(kind)).sum())
    shares = policy[['column', 'missing_pct_before', 'missing_pct_after']].copy()
    multi = nobel.loc[nobel.groupby('laureate_id').prize_id.transform('nunique').gt(1)]
    summary = change_log.groupby(['step', 'source', 'column', 'rule'], sort=True, dropna=False).agg(
        rows_affected=('record_id', 'size'), before_example=('before', 'first'), after_example=('after', 'first'), example_record_id=('record_id', 'first')).reset_index()
    for rule in ['exact_row_duplicate', 'duplicate_laureate_prize_id', 'duplicate_laureate_and_prize']:
        summary.loc[len(summary)] = ['2_deduplication', 'nobel', '*', rule,
                                     int(dupes.reject_reason.eq(rule).sum()), '', '', '']
    summary = summary.sort_values(['step', 'source', 'column', 'rule']).reset_index(drop=True)
    review = mapping.loc[~mapping.review_status.eq('approved')].copy()
    input_paths = [nobel_path, wiki_path, wiki_raw_path, pop_path, meta_paths[0], decisions_path, policy_path]
    hashes = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in input_paths}
    reconciliation['input_file'] = [nobel_path.relative_to(root).as_posix(), pop_path.relative_to(root).as_posix(), wiki_raw_path.relative_to(root).as_posix()]
    reconciliation['cleaned_file'] = ['nobel_cleaned.csv', 'world_bank_population_countries_wide.csv',
                                      'data/interim/wikipedia_country_counts_cleaned.csv (Person 3, unchanged)']
    reconciliation = reconciliation[['source', 'input_file', 'input_rows', 'cleaned_rows', 'rejected_rows', 'cleaned_file', 'reconciles']]
    out.mkdir(parents=True, exist_ok=True)
    # birth_year is whole-number-or-missing (NaN for organizations); keep it a clean
    # integer in the published CSV instead of a float ("1943" not "1943.0").
    nobel['birth_year'] = nobel['birth_year'].astype('Int64')
    multi_summary = multi.groupby(['laureate_id', 'laureate_name'], sort=True).agg(prize_rows=('prize_id', 'size'), prizes=('prize_id', lambda x: '; '.join(sorted(x)))).reset_index()
    outputs = {'nobel_cleaned': nobel, 'world_bank_population_countries_wide': pop_clean,
               'world_bank_entity_classification': pd.DataFrame(classifications).sort_values('Country Code'),
               'historical_country_mapping': mapping, 'fuzzy_match_review': suggest(mapping, countries, threshold),
               'change_log': change_log, 'cleaning_changelog': summary, 'rejected_rows': rejected,
               'row_reconciliation': reconciliation, 'missing_value_policy': policy, 'missing_share_before_after': shares,
               'multi_prize_laureates': multi_summary, 'possible_person_duplicates': possible_person_duplicates(nobel), 'team_review_cases': review}
    for name, frame in outputs.items():
        frame.to_csv(out / f'{name}.csv', index=False, encoding='utf-8')
    report = {'rows': reconciliation.to_dict('records'), 'changes': len(changes), 'imputed_values': 0,
              'multi_prize_laureates': int(multi.laureate_id.nunique()), 'multi_prize_rows': len(multi),
              'country_status': nobel.country_mapping_status.value_counts().to_dict(),
              'mapping_status': mapping.review_status.value_counts().to_dict(), 'input_sha256': hashes,
              'fuzzy_threshold': threshold, 'raw_manifest_verified': True}
    (out / 'run_summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (out / 'cleaning_report.md').write_text('# Person 4 cleaning replay\n\nGenerated by `python -m person4.cleaning`.\n\n'
        'No imputation. One row per laureate-prize. Fuzzy scores suggest only; reviewed decisions authorize aliases. '
        'Historical split territories use the per-record current country. Raw snapshots are manifest-verified. '
        'Partial dates remain unchanged for Person 5.\n\n```json\n' + json.dumps(report, indent=2) + '\n```\n\n'
        'Remaining review: Palestine, Tibet; Yugoslavia has no single successor; Taiwan has no World Bank population. '
        'Missing birth/founding countries remain null. This stage does not wire the team-wide pipeline.\n', encoding='utf-8')
    return outputs, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--fuzzy-threshold', type=float, default=None)
    args = parser.parse_args()
    if args.fuzzy_threshold is not None and not 0 <= args.fuzzy_threshold <= 1:
        parser.error('fuzzy-threshold must be between 0 and 1')
    _, report = run(output_dir=args.output_dir, threshold=args.fuzzy_threshold)
    print(json.dumps({k: v for k, v in report.items() if k != 'input_sha256'}, indent=2))


if __name__ == '__main__':
    main()
