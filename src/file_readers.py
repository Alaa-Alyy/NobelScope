"""Read raw source bytes into lossless or explicitly derived profiling views."""
import io
import json
import re
from zipfile import ZipFile

import pandas as pd
from bs4 import BeautifulSoup


def read_population_csv(raw, skiprows=4):
    # Keep the four World Bank metadata lines out of the inferred header.
    frame = pd.read_csv(io.BytesIO(raw), skiprows=skiprows, keep_default_na=False, na_values=[""])
    required = {"Country Name", "Country Code", "Indicator Name", "Indicator Code"}
    if not required.issubset(frame) or not any(re.fullmatch(r"\d{4}", c) for c in frame):
        raise ValueError("World Bank header or year columns not found")
    return frame


def population_members(raw):
    # Select the indicator member by its stable code; archive order can vary.
    with ZipFile(io.BytesIO(raw)) as archive:
        members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        data = [n for n in members if n.rsplit("/", 1)[-1].startswith("API_SP.POP.TOTL")]
        if len(data) != 1:
            raise ValueError("Expected one SP.POP.TOTL CSV inside the archive")
        return {n: archive.read(n) for n in members}, data[0]


def read_nobel_page(raw):
    payload = json.loads(raw)
    records = payload["laureates"]
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError("Invalid Nobel laureates page")
    return payload


def read_wikipedia_summary(raw):
    soup = BeautifulSoup(raw, "html.parser")
    for table in soup.select("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        header = rows[0].get_text(" ", strip=True)
        caption = table.find("caption")
        if "Country" not in header or "Number of Nobel laureates" not in header:
            if not caption or "Number of Nobel laureates by country" not in caption.get_text(" ", strip=True):
                continue
        records = []
        for row in rows[1:]:
            cells = row.find_all(["th", "td"], recursive=False)
            if len(cells) >= 2:
                records.append({
                    "country_as_displayed": cells[0].get_text(" ", strip=True),
                    "count_as_displayed": cells[1].get_text(" ", strip=True),
                })
        if records:
            return pd.DataFrame(records)
    raise ValueError("Wikipedia country summary table not found in saved HTML")

