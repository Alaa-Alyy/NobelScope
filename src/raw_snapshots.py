"""Capture dated source bytes and record provenance for offline replay."""
import csv
import hashlib
import io
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from .file_readers import population_members, read_nobel_page, read_population_csv, read_wikipedia_summary

FIELDS = ["file", "source_url", "retrieved_at_utc", "sha256", "rows", "notes",
          "source_name", "download_method", "size_bytes", "snapshot_id"]


def utc_now():
    return datetime.now(timezone.utc)


def read_manifest(raw_dir):
    path = raw_dir / "MANIFEST.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify_manifest(raw_dir):
    # Verify the complete inventory before any downstream reader consumes it.
    rows = read_manifest(raw_dir)
    if not rows:
        raise ValueError("No recorded raw snapshots")
    seen = set()
    for row in rows:
        name = row["file"]
        path = (raw_dir / name).resolve()
        if not path.is_relative_to(raw_dir.resolve()) or path in seen:
            raise ValueError(f"Invalid or repeated manifest path: {name}")
        seen.add(path)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"] or len(raw) != int(row["size_bytes"]):
            raise ValueError(f"Snapshot failed integrity check: {name}")
    actual = {p.resolve() for p in raw_dir.rglob("*") if p.is_file() and p.name != "MANIFEST.csv"}
    if actual != seen:
        raise ValueError("Raw directory contains files absent from the manifest")
    return rows


def get(url, network, agent="NobelDWCourseProject/1.0", delay=0):
    for attempt in range(network["attempts"]):
        if delay:
            time.sleep(delay)
        try:
            with urlopen(Request(url, headers={"User-Agent": agent}), timeout=network["timeout_seconds"]) as response:
                return response.read(), utc_now().isoformat(), response.geturl()
        except (URLError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in {429, 500, 502, 503, 504}:
                raise
            if attempt == network["attempts"] - 1:
                raise
            retry_after = error.headers.get("Retry-After", "") if isinstance(error, HTTPError) else ""
            time.sleep(max(2 ** attempt, int(retry_after) if retry_after.isdecimal() else 0))


def capture_nobel(url, network, sample=False):
    # A sample is deliberately limited to one page and is never a full snapshot.
    limit = 10 if sample else network["nobel_page_size"]
    next_url = url + "?" + urlencode({"offset": 0, "limit": limit})
    pages = []
    visited = set()
    total = None
    fetched = 0
    while next_url:
        if next_url in visited or urlsplit(next_url).netloc != urlsplit(url).netloc:
            raise ValueError(f"Invalid Nobel next page: {next_url}")
        visited.add(next_url)
        body, stamp, effective = get(next_url, network)
        page = read_nobel_page(body)
        count = len(page["laureates"])
        expected = int(page["meta"]["count"])
        if total is None:
            total = expected
        if expected != total or not count:
            raise ValueError("Nobel pagination changed during retrieval")
        fetched += count
        pages.append((f"laureates_{len(pages) + 1:04}.json", next_url, stamp, body, count,
                      f"Laureate JSON objects. Effective URL {effective}", "HTTPS GET"))
        if sample:
            break
        link = page.get("links", {}).get("next")
        next_url = None
        if fetched < total:
            query = parse_qs(urlsplit(link or "").query)
            if query.get("offset") != [str(fetched)] or query.get("limit") != [str(limit)]:
                raise ValueError(f"Unexpected Nobel paging parameters at offset {fetched}")
            # The response can advertise an internal HTTP host. Keep the official HTTPS origin.
            next_url = url + "?" + urlencode({"offset": fetched, "limit": limit})
    if not sample and fetched != total:
        raise ValueError(f"Nobel page count mismatch: expected {total}, got {fetched}")
    return pages


def capture_world_bank(url, network, skiprows):
    body, stamp, effective = get(url, network)
    members, data_name = population_members(body)
    population_rows = len(read_population_csv(members[data_name], skiprows))
    files = [("population.zip", url, stamp, body, population_rows,
              f"Rows in nested population CSV. Effective URL {effective}", "HTTPS GET")]
    for name, raw in members.items():
        basename = Path(name).name
        if name == data_name:
            rows = population_rows
            notes = f"Exact archive member bytes. Header after {skiprows} metadata lines."
        else:
            table = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
            rows = sum(any(cell.strip() for cell in row) for row in table[1:])
            notes = "Exact archive member bytes. Nonblank metadata rows after header."
        files.append((basename, url, stamp, raw, rows, f"{notes} Archive member {name}", "ZIP extraction"))
    return files


def capture_wikipedia(url, network, contact):
    if not contact or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", contact):
        raise ValueError("Set NOBEL_WIKI_CONTACT to the project contact email")
    token = "NobelDWCourseProject"
    agent = f"{token}/1.0 (university data wrangling project; {contact})"
    delay = max(1, network["wikipedia_delay_seconds"])
    robots_url = urljoin(url, "/robots.txt")
    raw_rules, rules_stamp, _ = get(robots_url, network, agent, delay)
    robots = RobotFileParser(robots_url)
    robots.parse(raw_rules.decode("utf-8").splitlines())
    if not robots.can_fetch(token, url):
        raise ValueError("Wikipedia robots.txt disallows this page")
    delay = max(delay, robots.crawl_delay(token) or 0)
    body, stamp, effective = get(url, network, agent, delay)
    count = len(read_wikipedia_summary(body))
    return [
        ("robots.txt", robots_url, rules_stamp, raw_rules, len(raw_rules.splitlines()),
         "Physical robots.txt lines", "HTTPS GET"),
        ("laureates_by_country.html", url, stamp, body, count,
         f"Country summary table rows. Effective URL {effective}", "HTTPS GET"),
    ]


def _as_manifest_int(value):
    """Normalize whole-number manifest counts (e.g. 100.0 or '100.0') to int."""
    if value is None or value == "":
        return ""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else value
    text = str(value).strip()
    try:
        num = float(text)
    except ValueError:
        return value
    return int(num) if num.is_integer() else value


def save_capture(raw_dir, source, files):
    """Publish a complete capture and update the manifest as a single inventory."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    snapshot_id = utc_now().strftime("%Y%m%dT%H%M%S%fZ")
    folder = raw_dir / source / snapshot_id
    previous = read_manifest(raw_dir)
    for row in previous:
        row["rows"] = _as_manifest_int(row.get("rows"))
        row["size_bytes"] = _as_manifest_int(row.get("size_bytes"))
    paths = []
    temp_path = None
    folder.mkdir(parents=True, exist_ok=False)
    try:
        for name, url, stamp, payload, count, notes, method in files:
            path = folder / name
            with path.open("xb") as stream:
                paths.append(path)
                stream.write(payload)
            previous.append(dict(zip(FIELDS, [
                path.relative_to(raw_dir).as_posix(), url, stamp, hashlib.sha256(payload).hexdigest(),
                _as_manifest_int(count), notes, source, method, _as_manifest_int(len(payload)), snapshot_id,
            ])))
        with NamedTemporaryFile("w", encoding="utf-8", newline="", dir=raw_dir, delete=False) as stream:
            temp_path = Path(stream.name)
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(previous)
        os.replace(temp_path, raw_dir / "MANIFEST.csv")
    except BaseException:
        for path in paths:
            path.unlink(missing_ok=True)
        folder.rmdir()
        if temp_path:
            temp_path.unlink(missing_ok=True)
        raise
    return snapshot_id

