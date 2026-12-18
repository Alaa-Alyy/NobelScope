"""Bonus: Pandera schema checks on the final published dataset.

This is extra on top of src/validation.py's 12 checks (the course requires at
least 8), not a replacement - it demonstrates the same kind of rules declared
as a reusable schema instead of hand-written if-statements.

    python -m src.schema_check
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

ROOT = Path(__file__).resolve().parents[1]

FINAL_DATASET_SCHEMA = pa.DataFrameSchema({
    "laureate_prize_id": pa.Column(str, unique=True, nullable=False),
    "award_year": pa.Column(int, pa.Check.ge(1901)),
    "category": pa.Column(str, pa.Check.isin([
        "Physics", "Chemistry", "Physiology or Medicine", "Literature", "Peace", "Economic Sciences",
    ])),
    "prize_share_numeric": pa.Column(float, pa.Check.isin([1.0, 0.5, 1 / 3, 0.25])),
    "laureate_type": pa.Column(str, pa.Check.isin(["individual", "organization"])),
    "population": pa.Column(float, pa.Check.ge(0), nullable=True),
})


def run_schema_check(final_input: Path | None = None) -> bool:
    final_path = final_input or (ROOT / "data/final/nobel_final.csv")
    df = pd.read_csv(final_path, encoding="utf-8")
    FINAL_DATASET_SCHEMA.validate(df)
    return True


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-input", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    try:
        run_schema_check(args.final_input)
    except pa.errors.SchemaError as exc:
        print(f"Schema check FAILED:\n{exc}")
        return 1
    print("Schema check PASSED: data/final/nobel_final.csv matches the Pandera schema.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
