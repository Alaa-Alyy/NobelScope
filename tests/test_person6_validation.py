import pandas as pd
import pytest

from src.validation import run_validation, write_validation_report, ValidationResult


def test_real_data_passes_all_checks():
    result = run_validation()
    failed = [name for name, ok in result.checks.items() if not ok]
    assert failed == []
    assert result.passed
    assert len(result.checks) >= 8


@pytest.fixture
def good_frames(tmp_path):
    integrated = pd.DataFrame({
        "laureate_prize_id": ["1_phy_2000", "2_phy_2000"],
        "laureate_type": ["individual", "individual"],
        "award_year": [2000, 2000],
        "prize_share": ["1/2", "1/2"],
        "prize_share_numeric": [0.5, 0.5],
        "category": ["Physics", "Physics"],
        "population": [100.0, 200.0],
        "population_merge_status": ["matched", "matched"],
        "unmatched_reason": [None, None],
        "birth_year": [1950, 1950],
    })
    transformed = pd.DataFrame({
        "laureate_prize_id": ["1_phy_2000", "2_phy_2000"],
        "age_at_award": ["50", "50"],
    })
    integrated_path = tmp_path / "integrated.csv"
    transformed_path = tmp_path / "transformed.csv"
    integrated.to_csv(integrated_path, index=False)
    transformed.to_csv(transformed_path, index=False)
    return integrated_path, transformed_path


def test_catches_bad_award_year(good_frames, tmp_path):
    integrated_path, transformed_path = good_frames
    df = pd.read_csv(integrated_path)
    df.loc[0, "award_year"] = 1800
    df.to_csv(integrated_path, index=False)

    result = run_validation(integrated_input=integrated_path, transformed_input=transformed_path)
    assert result.checks["award_year_valid"] is False
    assert result.passed is False


def test_catches_duplicate_prize_id(good_frames, tmp_path):
    integrated_path, transformed_path = good_frames
    df = pd.read_csv(integrated_path)
    df.loc[1, "laureate_prize_id"] = df.loc[0, "laureate_prize_id"]
    df.to_csv(integrated_path, index=False)

    result = run_validation(integrated_input=integrated_path, transformed_input=transformed_path)
    assert result.checks["no_duplicate_laureate_prize_id"] is False


def test_catches_invalid_prize_share(good_frames, tmp_path):
    integrated_path, transformed_path = good_frames
    df = pd.read_csv(integrated_path)
    df.loc[0, "prize_share_numeric"] = 0.4
    df.to_csv(integrated_path, index=False)

    result = run_validation(integrated_input=integrated_path, transformed_input=transformed_path)
    assert result.checks["prize_share_valid"] is False


def test_write_validation_report(tmp_path):
    result = ValidationResult(checks={"a": True, "b": False}, details={"a": "ok", "b": "bad"})
    report_path = write_validation_report(result, tmp_path / "validation_report.md")
    text = report_path.read_text(encoding="utf-8")
    assert "FAILED" in text
    assert "`a`" in text and "`b`" in text
