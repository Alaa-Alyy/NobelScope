import pandas as pd

from src.personal_twist import build_twist_report, run_personal_twist


def test_build_twist_report_counts_window():
    df = pd.DataFrame({
        "award_year": [1990, 2005, 2020],
        "category": ["Physics", "Physics", "Chemistry"],
        "country_current_standardized": ["France", "Japan", "Japan"],
    })
    report = build_twist_report(df, start_year=2000, end_year=2025)
    assert "2 of 3 published prize rows (66.7%)" in report
    assert "| Japan | 2 |" in report
    assert "| Physics | 1 |" in report


def test_run_personal_twist_writes_report(tmp_path):
    final = pd.DataFrame({
        "award_year": [2001, 1950],
        "category": ["Peace", "Literature"],
        "country_current_standardized": ["Norway", "France"],
    })
    final_path = tmp_path / "final.csv"
    final.to_csv(final_path, index=False)
    report_path = tmp_path / "personal_twist_report.md"

    result_path = run_personal_twist(final_input=final_path, report_output=report_path)
    assert result_path == report_path
    text = report_path.read_text(encoding="utf-8")
    assert "1 of 2 published prize rows (50.0%)" in text
