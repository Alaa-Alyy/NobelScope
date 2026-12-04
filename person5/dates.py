"""Date parsing and age at award (Person 5).

Formats (explicit, no guessing): the Nobel API writes dates as ``YYYY-MM-DD``; an unknown month/day
is written as ``00`` (e.g. ``1948-00-00`` = only the year is known).

* precision ``day``   — full date, parsed with ``datetime.date`` (invalid calendar dates are rejected).
* precision ``month`` — ``YYYY-MM-00``.
* precision ``year``  — ``YYYY-00-00``.
* ``missing``         — empty.
* ``invalid``         — any other text, or an impossible date (month 13, 30 February...).

Time zones: these are calendar dates without a time of day. Converting them to UTC would invent a
time (and could shift the day), so they are stored as ISO dates and no time-zone conversion is
applied. Only the log timestamps are in UTC.

Age at award is computed from the birth date and the award date (``date_awarded``):
* ``exact``          — both full dates: completed years on the award date.
* ``approximate``    — one side known only by year/month: ``age_at_award`` = award year − birth year
  (the usual convention), with ``age_at_award_min``/``max`` giving the possible range (±1 year).
* ``not_applicable`` — organizations.
* ``not_computable`` — a person without a usable birth date.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

import pandas as pd

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


@dataclass(frozen=True)
class ParsedDate:
    raw: str | None
    year: int | None
    month: int | None
    day: int | None
    precision: str  # day | month | year | missing | invalid
    issue: str | None = None

    @property
    def value(self) -> date | None:
        return date(self.year, self.month, self.day) if self.precision == "day" else None

    @property
    def iso(self) -> str | None:
        if self.precision == "day":
            return self.value.isoformat()
        if self.precision == "month":
            return f"{self.year:04d}-{self.month:02d}"
        if self.precision == "year":
            return f"{self.year:04d}"
        return None


def parse_partial_date(raw: Any) -> ParsedDate:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)) or (isinstance(raw, str) and not raw.strip()):
        return ParsedDate(None, None, None, None, "missing")
    text = str(raw).strip()
    m = DATE_RE.fullmatch(text)
    if not m:
        return ParsedDate(text, None, None, None, "invalid", "not in YYYY-MM-DD format")
    y, mo, d = (int(g) for g in m.groups())
    if y == 0:
        return ParsedDate(text, None, None, None, "invalid", "year 0000")
    if mo == 0 and d == 0:
        return ParsedDate(text, y, None, None, "year", "month and day unknown (YYYY-00-00)")
    if mo == 0:
        return ParsedDate(text, None, None, None, "invalid", "day given without month")
    if not 1 <= mo <= 12:
        return ParsedDate(text, None, None, None, "invalid", f"month {mo:02d} out of range")
    if d == 0:
        return ParsedDate(text, y, mo, None, "month", "day unknown (YYYY-MM-00)")
    try:
        date(y, mo, d)
    except ValueError as exc:
        return ParsedDate(text, None, None, None, "invalid", f"impossible calendar date ({exc})")
    return ParsedDate(text, y, mo, d, "day")


def _completed_years(birth: tuple[int, int, int], ref: tuple[int, int, int]) -> int:
    return ref[0] - birth[0] - ((ref[1], ref[2]) < (birth[1], birth[2]))


def age_bounds(birth: ParsedDate, ref: ParsedDate) -> tuple[int | None, int | None]:
    """Smallest and largest possible completed age given what is known of both dates."""
    if birth.year is None or ref.year is None:
        return None, None

    def corners(p: ParsedDate) -> list[tuple[int, int, int]]:
        if p.precision == "day":
            return [(p.year, p.month, p.day)]
        if p.precision == "month":
            return [(p.year, p.month, 1), (p.year, p.month, 31)]
        return [(p.year, 1, 1), (p.year, 12, 31)]

    ages = [_completed_years(b, r) for b in corners(birth) for r in corners(ref)]
    return min(ages), max(ages)


def age_at_award(birth: ParsedDate, ref: ParsedDate, laureate_type: str) -> dict[str, Any]:
    if laureate_type == "organization":
        return {"age_at_award": None, "age_at_award_min": None, "age_at_award_max": None,
                "age_status": "not_applicable", "age_basis": "organization"}
    if birth.year is None:
        return {"age_at_award": None, "age_at_award_min": None, "age_at_award_max": None,
                "age_status": "not_computable", "age_basis": f"birth date {birth.precision}"}
    lo, hi = age_bounds(birth, ref)
    if birth.precision == "day" and ref.precision == "day":
        return {"age_at_award": lo, "age_at_award_min": lo, "age_at_award_max": hi,
                "age_status": "exact", "age_basis": "full birth date and full award date"}
    basis = []
    if birth.precision != "day":
        basis.append(f"birth date known to the {birth.precision} only")
    if ref.precision != "day":
        basis.append(f"award reference known to the {ref.precision} only")
    return {"age_at_award": ref.year - birth.year, "age_at_award_min": lo, "age_at_award_max": hi,
            "age_status": "approximate", "age_basis": "; ".join(basis) + " (age = award year - birth year, may be 1 too high)"}


def award_reference(date_awarded: Any, award_year: Any) -> tuple[ParsedDate, str | None]:
    """Date used for the age. ``date_awarded`` is accepted when its year is the award year or the next
    year (prizes reserved and awarded the following year). Otherwise it contradicts ``award_year``,
    is not used, and only the award year is known."""
    parsed = parse_partial_date(date_awarded)
    year = int(award_year)
    if parsed.precision == "day" and parsed.year in (year, year + 1):
        note = None if parsed.year == year else "awarded in the year after award_year (reserved prize)"
        return parsed, note
    issue = (f"date_awarded {parsed.raw} contradicts award_year {year}" if parsed.year is not None
             else f"date_awarded {parsed.precision}")
    return ParsedDate(str(year), year, None, None, "year", issue), issue
