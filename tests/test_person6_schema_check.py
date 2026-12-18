import pandas as pd
import pandera.pandas as pa
import pytest

from src.schema_check import run_schema_check


def test_schema_check_passes_on_real_final_dataset():
    assert run_schema_check() is True


def test_schema_check_catches_bad_award_year(tmp_path):
    df = pd.read_csv("data/final/nobel_final.csv", encoding="utf-8")
    df.loc[0, "award_year"] = 1800
    broken_path = tmp_path / "broken.csv"
    df.to_csv(broken_path, index=False, encoding="utf-8")

    with pytest.raises(pa.errors.SchemaError):
        run_schema_check(final_input=broken_path)
