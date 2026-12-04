"""Unit and integration tests for Person 2 (API Extraction & Data Integration)."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests

from src.api_fetch import (
    NobelAPIClient,
    load_cached_nobel_snapshot,
    validate_api_pages,
)
from src.integration import (
    compare_with_wikipedia,
    detect_duplicate_population_keys,
    merge_nobel_with_population,
)
from src.nobel_api_transform import (
    classify_laureate_type,
    transform_laureates_to_dataframe,
    validate_transformed_nobel,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _make_mock_response(status_code: int, payload: dict | None = None, headers: dict | None = None, url: str = "https://api.nobelprize.org/2.1/laureates") -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.headers = headers or {}
    resp.url = url
    body = json.dumps(payload or {}).encode("utf-8")
    resp.content = body
    if status_code >= 400:
        err = requests.HTTPError(f"HTTP {status_code}", response=resp)
        resp.raise_for_status.side_effect = err
    else:
        resp.raise_for_status.return_value = None
    return resp


def _sample_individual(
    lid: str = "6",
    name: str = "Marie Curie, née Skłodowska",
    birth_country: str = "Russian Empire",
    birth_country_now: str = "Poland",
    prizes: list[dict] | None = None,
) -> dict:
    if prizes is None:
        prizes = [
            {
                "awardYear": "1903",
                "category": {"en": "Physics"},
                "portion": "1/4",
                "dateAwarded": "1903-11-12",
                "prizeStatus": "received",
                "motivation": {"en": "in recognition of the extraordinary services they have rendered by their joint researches on the radiation phenomena"},
                "prizeAmount": 141358,
                "prizeAmountAdjusted": 9629677,
                "sortOrder": "3",
                "links": [{"rel": "nobelPrize", "href": "https://api.nobelprize.org/2/nobelPrize/phy/1903"}],
                "affiliations": [{"name": {"en": "Sorbonne University"}, "countryNow": {"en": "France"}}],
            },
            {
                "awardYear": "1911",
                "category": {"en": "Chemistry"},
                "portion": "1",
                "dateAwarded": "1911-11-07",
                "prizeStatus": "received",
                "motivation": {"en": "in recognition of her services to the advancement of chemistry by the discovery of the elements radium and polonium"},
                "prizeAmount": 140695,
                "prizeAmountAdjusted": 9200000,
                "sortOrder": "1",
                "links": [{"rel": "nobelPrize", "href": "https://api.nobelprize.org/2/nobelPrize/che/1911"}],
                "affiliations": [{"name": {"en": "Sorbonne University"}, "countryNow": {"en": "France"}}],
            },
        ]
    return {
        "id": lid,
        "knownName": {"en": name},
        "fullName": {"en": name},
        "gender": "female",
        "birth": {
            "date": "1867-11-07",
            "year": "1867",
            "place": {
                "city": {"en": "Warsaw"},
                "cityNow": {"en": "Warsaw"},
                "country": {"en": birth_country},
                "countryNow": {"en": birth_country_now},
            },
        },
        "death": {
            "date": "1934-07-04",
            "place": {
                "city": {"en": "Sallanches"},
                "country": {"en": "France"},
                "countryNow": {"en": "France"},
            },
        },
        "wikidata": {"id": "Q7186"},
        "wikipedia": {"slug": "Marie_Curie"},
        "nobelPrizes": prizes,
    }


def _sample_org(lid: str = "482", use_top_level_country: bool = False, with_country: bool = True) -> dict:
    org = {
        "id": lid,
        "orgName": {"en": "International Committee of the Red Cross" if not use_top_level_country else "National Dialogue Quartet"},
        "acronym": "ICRC" if not use_top_level_country else None,
        "nobelPrizes": [
            {
                "awardYear": "1917",
                "category": {"en": "Peace"},
                "portion": "1",
                "prizeStatus": "received",
                "motivation": {"en": "for humanitarian work"},
                "prizeAmount": 120000,
                "prizeAmountAdjusted": 5000000,
                "links": [{"rel": "nobelPrize", "href": "https://api.nobelprize.org/2/nobelPrize/pea/1917"}],
            }
        ],
    }
    if with_country:
        if use_top_level_country:
            org["foundedCountryNow"] = {"en": "Tunisia"}
        else:
            org["founded"] = {
                "date": "1863-02-09",
                "place": {
                    "city": {"en": "Geneva"},
                    "country": {"en": "Switzerland"},
                    "countryNow": {"en": "Switzerland"},
                },
            }
    return org


# ---------------------------------------------------------------------------
# API Pagination, Retry, and Offline Snapshot Tests
# ---------------------------------------------------------------------------

def test_api_pagination_fetches_all_pages() -> None:
    page1 = {
        "meta": {"offset": 0, "limit": 2, "count": 5},
        "links": {"next": "https://api.nobelprize.org/2.1/laureates?offset=2&limit=2"},
        "laureates": [{"id": "1"}, {"id": "2"}],
    }
    page2 = {
        "meta": {"offset": 2, "limit": 2, "count": 5},
        "links": {"next": "https://api.nobelprize.org/2.1/laureates?offset=4&limit=2"},
        "laureates": [{"id": "3"}, {"id": "4"}],
    }
    page3 = {
        "meta": {"offset": 4, "limit": 2, "count": 5},
        "links": {},
        "laureates": [{"id": "5"}],
    }
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [
        _make_mock_response(200, page1),
        _make_mock_response(200, page2),
        _make_mock_response(200, page3),
    ]

    client = NobelAPIClient(session=session, request_delay_seconds=0, sleep_fn=lambda _: None)
    pages, stats = client.fetch_all_laureates(page_size=2)

    assert stats.pages_fetched == 3
    assert stats.records_per_page == [2, 2, 1]
    assert stats.total_records == 5
    assert all(stats.validation_checks.values())
    assert [p[0] for p in pages] == ["laureates_0001.json", "laureates_0002.json", "laureates_0003.json"]


def test_api_pagination_prevents_infinite_loop() -> None:
    bad_page = {
        "meta": {"offset": 0, "limit": 2, "count": 4},
        "links": {"next": "https://api.nobelprize.org/2.1/laureates?offset=0&limit=2"},
        "laureates": [{"id": "1"}, {"id": "2"}],
    }
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _make_mock_response(200, bad_page)

    client = NobelAPIClient(session=session, request_delay_seconds=0, sleep_fn=lambda _: None)
    with pytest.raises(ValueError, match="Non-advancing next offset"):
        client.fetch_all_laureates(page_size=2)


def test_api_pagination_detects_duplicate_laureates() -> None:
    page1 = {
        "meta": {"offset": 0, "limit": 2, "count": 4},
        "links": {"next": "https://api.nobelprize.org/2.1/laureates?offset=2&limit=2"},
        "laureates": [{"id": "1"}, {"id": "2"}],
    }
    page2 = {
        "meta": {"offset": 2, "limit": 2, "count": 4},
        "links": {},
        "laureates": [{"id": "2"}, {"id": "3"}],
    }
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [_make_mock_response(200, page1), _make_mock_response(200, page2)]

    client = NobelAPIClient(session=session, request_delay_seconds=0, sleep_fn=lambda _: None)
    with pytest.raises(ValueError, match="Duplicate laureate IDs"):
        client.fetch_all_laureates(page_size=2)


def test_api_retries_on_429_and_timeout_then_succeeds() -> None:
    ok_payload = {"meta": {"offset": 0, "limit": 10, "count": 1}, "laureates": [{"id": "99"}]}
    sleep_calls: list[float] = []
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [
        _make_mock_response(429, headers={"Retry-After": "2"}),
        requests.Timeout("timed out"),
        _make_mock_response(200, ok_payload),
    ]

    client = NobelAPIClient(
        session=session,
        max_attempts=3,
        backoff_seconds=1.0,
        request_delay_seconds=0,
        sleep_fn=sleep_calls.append,
    )
    _, payload, _, _, retries = client.request_page(offset=0, limit=10)

    assert payload["laureates"][0]["id"] == "99"
    assert retries == 2
    assert sleep_calls == [2.0, 2.0]


def test_api_does_not_retry_on_404() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _make_mock_response(404)

    client = NobelAPIClient(session=session, max_attempts=3, request_delay_seconds=0, sleep_fn=lambda _: None)
    with pytest.raises(requests.HTTPError):
        client.request_page(offset=0, limit=10)
    assert session.get.call_count == 1


def test_validate_api_pages_detects_missing_records() -> None:
    pages = [{"meta": {"offset": 0, "count": 3}, "laureates": [{"id": "1"}, {"id": "2"}]}]
    checks = validate_api_pages(pages, expected_total=3)
    assert checks["pagination_complete"] is False


def test_cached_person1_nobel_snapshot_is_valid() -> None:
    raw_dir = PROJECT_ROOT / "data/raw"
    snapshot_id, pages, stats = load_cached_nobel_snapshot(raw_dir)
    assert snapshot_id == "20261130T084559389951Z"
    assert stats.pages_fetched == 11
    assert stats.total_records == 1028
    assert len(pages) == 11
    assert all(stats.validation_checks.values())


# ---------------------------------------------------------------------------
# JSON Transformation, Organizations, and Multiple-Prize Tests
# ---------------------------------------------------------------------------

def test_transform_preserves_multiple_prizes_and_shares() -> None:
    marie = _sample_individual()
    df = transform_laureates_to_dataframe([marie])

    assert len(df) == 2
    assert set(df["prize_id"]) == {"phy_1903", "che_1911"}
    assert set(df["laureate_prize_id"]) == {"6_phy_1903", "6_che_1911"}
    assert df["laureate_id"].tolist() == ["6", "6"]
    assert df["is_multiple_prize_laureate"].all()
    assert df["laureate_prize_count"].tolist() == [2, 2]
    assert df.loc[df["award_year"] == 1903, "prize_share"].iloc[0] == "1/4"
    assert df["birth_country_historical"].iloc[0] == "Russian Empire"
    assert df["birth_country_current"].iloc[0] == "Poland"


def test_transform_identifies_organizations_separately() -> None:
    ind = _sample_individual(lid="10", prizes=[_sample_individual()["nobelPrizes"][0]])
    org_place = _sample_org(lid="482", use_top_level_country=False, with_country=True)
    org_top = _sample_org(lid="925", use_top_level_country=True, with_country=True)
    org_none = _sample_org(lid="881", use_top_level_country=False, with_country=False)

    assert classify_laureate_type(ind) == "individual"
    assert classify_laureate_type(org_place) == "organization"

    df = transform_laureates_to_dataframe([ind, org_place, org_top, org_none])
    assert len(df) == 4
    orgs = df[df["laureate_type"] == "organization"]
    assert len(orgs) == 3
    assert orgs["gender"].isna().all()
    assert orgs["full_name"].isna().all()
    assert orgs["organization_name"].notna().all()
    assert orgs.loc[orgs["laureate_id"] == "482", "country_current"].iloc[0] == "Switzerland"
    assert orgs.loc[orgs["laureate_id"] == "925", "country_current"].iloc[0] == "Tunisia"
    assert pd.isna(orgs.loc[orgs["laureate_id"] == "881", "country_current"].iloc[0])

    checks = validate_transformed_nobel(df, expected_prize_count=4)
    assert all(checks.values())


# ---------------------------------------------------------------------------
# Integration, Missing Country/Population, Duplicate Keys, and Wikipedia Tests
# ---------------------------------------------------------------------------

def test_integration_merges_on_country_and_year_not_country_alone() -> None:
    nobel = pd.DataFrame([
        {"laureate_prize_id": "1_phy_2000", "laureate_id": "1", "laureate_type": "individual", "country_current": "USA", "country_historical": "USA", "award_year": 2000},
        {"laureate_prize_id": "2_che_2010", "laureate_id": "2", "laureate_type": "individual", "country_current": "USA", "country_historical": "USA", "award_year": 2010},
        {"laureate_prize_id": "3_pea_1950", "laureate_id": "3", "laureate_type": "individual", "country_current": "USA", "country_historical": "USA", "award_year": 1950},
    ])
    pop = pd.DataFrame([
        {"country": "United States", "year": 2000, "population": 282000000},
        {"country": "United States", "year": 2010, "population": 309000000},
    ])
    mapping = pd.DataFrame([
        {"raw_country": "USA", "standard_country": "United States"},
    ])

    merged, unmatched, stats, _ = merge_nobel_with_population(nobel, pop, mapping_df=mapping, strict_duplicates=True)

    assert stats["nobel_rows_before"] == 3
    assert stats["nobel_rows_after"] == 3
    assert merged.loc[merged["laureate_prize_id"] == "1_phy_2000", "population"].iloc[0] == 282000000
    assert merged.loc[merged["laureate_prize_id"] == "2_che_2010", "population"].iloc[0] == 309000000
    # 1950 must NOT match 2000 or 2010 population
    row_1950 = merged.loc[merged["laureate_prize_id"] == "3_pea_1950"].iloc[0]
    assert pd.isna(row_1950["population"])
    assert row_1950["population_merge_status"] == "unmatched_year_out_of_wb_range"
    assert len(unmatched) == 1


def test_integration_retains_missing_country_and_missing_population() -> None:
    nobel = pd.DataFrame([
        {"laureate_prize_id": "10_pea_2012", "laureate_id": "10", "laureate_type": "organization", "country_current": None, "award_year": 2012},
        {"laureate_prize_id": "11_lit_2012", "laureate_id": "11", "laureate_type": "individual", "country_current": None, "award_year": 2012},
        {"laureate_prize_id": "12_phy_2012", "laureate_id": "12", "laureate_type": "individual", "country_current": "France", "award_year": 2012},
        {"laureate_prize_id": "13_med_2012", "laureate_id": "13", "laureate_type": "individual", "country_current": "Atlantis", "award_year": 2012},
    ])
    pop = pd.DataFrame([
        {"country": "France", "year": 2012, "population": None},
    ])

    merged, unmatched, stats, issues = merge_nobel_with_population(nobel, pop, strict_duplicates=True)

    assert len(merged) == 4
    assert stats["matched_count"] == 0
    assert len(unmatched) == 4
    assert issues["missing_country_rows"] == 2
    assert issues["organization_missing_country_rows"] == 1
    statuses = dict(zip(merged["laureate_prize_id"], merged["population_merge_status"]))
    assert statuses["10_pea_2012"] == "unmatched_organization_no_country"
    assert statuses["11_lit_2012"] == "unmatched_missing_country"
    assert statuses["12_phy_2012"] == "matched_missing_population_value"
    assert statuses["13_med_2012"] == "unmatched_country_mismatch"


def test_integration_detects_and_rejects_duplicate_population_keys() -> None:
    nobel = pd.DataFrame([
        {"laureate_prize_id": "1_phy_2000", "laureate_id": "1", "laureate_type": "individual", "country_current": "France", "award_year": 2000},
    ])
    pop_dup = pd.DataFrame([
        {"country": "France", "year": 2000, "population": 60000000},
        {"country": "France ", "year": 2000, "population": 60000001},
    ])

    dups = detect_duplicate_population_keys(pop_dup)
    assert len(dups) == 2

    with pytest.raises(ValueError, match="Duplicate population merge keys"):
        merge_nobel_with_population(nobel, pop_dup, strict_duplicates=True)

    # Non-strict mode deduplicates safely without multiplying Nobel rows
    merged, _, stats, issues = merge_nobel_with_population(nobel, pop_dup, strict_duplicates=False)
    assert len(merged) == 1
    assert stats["nobel_rows_before"] == stats["nobel_rows_after"] == 1
    assert issues["duplicate_population_keys"] == 2


def test_wikipedia_comparison_counts_unique_laureates_not_prize_rows() -> None:
    nobel = pd.DataFrame([
        {"laureate_prize_id": "6_phy_1903", "laureate_id": "6", "country_current": "Poland"},
        {"laureate_prize_id": "6_che_1911", "laureate_id": "6", "country_current": "Poland"},
        {"laureate_prize_id": "1_phy_2000", "laureate_id": "1", "country_current": "France"},
        {"laureate_prize_id": "2_lit_2010", "laureate_id": "2", "country_current": "Peru"},
    ])
    wiki = pd.DataFrame([
        {"country": "Poland", "wikipedia_count": 1, "wikipedia_count_raw": "1"},
        {"country": "France", "wikipedia_count": 5, "wikipedia_count_raw": "5"},
        {"country": "Yugoslavia", "wikipedia_count": 1, "wikipedia_count_raw": "1"},
    ])

    comp, wiki_stats = compare_with_wikipedia(nobel, wiki)
    by_country = comp.set_index("country")

    assert by_country.loc["Poland", "our_unique_laureates"] == 1
    assert by_country.loc["Poland", "our_prize_rows"] == 2
    assert by_country.loc["Poland", "difference"] == 0
    assert by_country.loc["Poland", "match_status"] == "exact_match"

    assert by_country.loc["France", "match_status"] == "count_mismatch"
    assert by_country.loc["France", "difference"] == -4

    assert by_country.loc["Peru", "match_status"] == "only_in_our_data"
    assert by_country.loc["Yugoslavia", "match_status"] == "only_in_wikipedia"
    assert wiki_stats["multi_prize_extra_rows"] == 1


def test_manifest_serializes_whole_number_rows_as_integers(tmp_path: Path) -> None:
    from src.raw_snapshots import read_manifest, save_capture

    raw_dir = tmp_path / "raw"
    save_capture(
        raw_dir,
        "nobel",
        [("sample.json", "https://example.org/nobel", "2026-12-04T00:00:00+00:00", b"{}", 100.0, "notes", "HTTPS GET")],
    )
    rows = read_manifest(raw_dir)
    assert len(rows) == 1
    assert rows[0]["rows"] == "100"
    assert int(rows[0]["rows"]) == 100


def test_wikipedia_range_not_labeled_exact_match() -> None:
    nobel = pd.DataFrame([
        {"laureate_prize_id": "10_che_1986", "laureate_id": "10", "country_current": "Taiwan"},
    ])
    wiki = pd.DataFrame([
        {"country": "Taiwan", "wikipedia_count": 1, "wikipedia_count_raw": "1–6[Note 4]"},
    ])
    comp, _ = compare_with_wikipedia(nobel, wiki)
    row = comp.set_index("country").loc["Taiwan"]
    assert row["wikipedia_count_raw"] == "1–6[Note 4]"
    assert row["match_status"] == "ambiguous_wikipedia_range"


