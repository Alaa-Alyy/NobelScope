"""Nobel Prize API v2.1 extraction client with pagination, retries, and offline replay."""
from __future__ import annotations

import argparse
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
import yaml

from .file_readers import read_nobel_page
from .raw_snapshots import save_capture, verify_manifest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENDPOINT = "https://api.nobelprize.org/2.1/laureates"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load project configuration from YAML/JSON without requiring hardcoded paths."""
    path = config_path or (ROOT / "config.yaml")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def configure_utc_logger(log_path: Path | None = None, name: str = "person2") -> logging.Logger:
    """Configure a UTC file and console logger matching the project log format."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    formatter = logging.Formatter("%(asctime)sZ %(levelname)s [%(name)s] %(message)s", "%Y-%m-%dT%H:%M:%S")
    formatter.converter = time.gmtime

    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


@dataclass
class ExtractionStats:
    """Summary metrics and validation outcomes for a Nobel API extraction run."""

    mode: str
    endpoint: str
    snapshot_id: str | None = None
    pages_fetched: int = 0
    records_per_page: list[int] = field(default_factory=list)
    total_records: int = 0
    expected_total: int | None = None
    retries_used: int = 0
    errors: list[str] = field(default_factory=list)
    page_files: list[str] = field(default_factory=list)
    combined_file: str | None = None
    validation_checks: dict[str, bool] = field(default_factory=dict)
    retrieved_at_utc: str = field(default_factory=utc_now_iso)


class NobelAPIClient:
    """Reusable HTTP client for the Nobel Prize API v2.1 using requests."""

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        timeout_seconds: float = 25.0,
        max_attempts: int = 3,
        backoff_seconds: float = 1.5,
        request_delay_seconds: float = 0.25,
        user_agent: str = "NobelDWCourseProject/2.0 (requests)",
        session: requests.Session | None = None,
        logger: logging.Logger | None = None,
        sleep_fn: Any = time.sleep,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be > 0")
        self.endpoint = endpoint.rstrip("?")
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max_attempts
        self.backoff_seconds = backoff_seconds
        self.request_delay_seconds = request_delay_seconds
        self.user_agent = user_agent
        self.session = session or requests.Session()
        self.logger = logger or logging.getLogger("person2.api_fetch")
        self.sleep = sleep_fn

    def request_page(
        self,
        offset: int = 0,
        limit: int = 100,
    ) -> tuple[bytes, dict[str, Any], str, str, int]:
        """Fetch a single Nobel API page with retry, timeout, and rate-limit handling.

        Returns:
            Tuple of (raw_bytes, parsed_payload, effective_url, retrieved_at_utc, retries_used).
        """
        params = {"offset": offset, "limit": limit}
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        retries_used = 0

        for attempt in range(self.max_attempts):
            if attempt == 0 and self.request_delay_seconds > 0 and offset > 0:
                self.sleep(self.request_delay_seconds)

            try:
                self.logger.info(
                    "Nobel API GET offset=%d limit=%d attempt=%d/%d",
                    offset,
                    limit,
                    attempt + 1,
                    self.max_attempts,
                )
                response = self.session.get(
                    self.endpoint,
                    params=params,
                    headers=headers,
                    timeout=self.timeout_seconds,
                )
                if response.status_code in RETRYABLE_STATUS_CODES:
                    raise requests.HTTPError(
                        f"Retryable HTTP {response.status_code} for offset={offset}",
                        response=response,
                    )
                response.raise_for_status()

                raw_bytes = response.content
                payload = read_nobel_page(raw_bytes)
                return raw_bytes, payload, response.url, utc_now_iso(), retries_used

            except requests.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status is not None and status not in RETRYABLE_STATUS_CODES:
                    self.logger.error("Non-retryable HTTP error status=%s offset=%d: %s", status, offset, exc)
                    raise
                if attempt == self.max_attempts - 1:
                    self.logger.error("Exhausted retries after HTTP error status=%s offset=%d", status, offset)
                    raise
                retries_used += 1
                wait = self._compute_retry_wait(attempt, exc.response)
                self.logger.warning(
                    "Transient HTTP %s at offset=%d; retrying in %.2fs",
                    status,
                    offset,
                    wait,
                )
                self.sleep(wait)

            except (requests.Timeout, requests.ConnectionError) as exc:
                if attempt == self.max_attempts - 1:
                    self.logger.error("Exhausted retries after network error at offset=%d: %s", offset, exc)
                    raise
                retries_used += 1
                wait = self.backoff_seconds * (2 ** attempt)
                self.logger.warning(
                    "Transient network error at offset=%d (%s); retrying in %.2fs",
                    offset,
                    type(exc).__name__,
                    wait,
                )
                self.sleep(wait)

            except (json.JSONDecodeError, KeyError, ValueError) as exc:
                self.logger.error("Invalid JSON payload at offset=%d: %s", offset, exc)
                raise ValueError(f"Invalid Nobel API response at offset={offset}: {exc}") from exc

        raise RuntimeError("Unreachable retry loop exit")

    def _compute_retry_wait(self, attempt: int, response: requests.Response | None) -> float:
        base_wait = self.backoff_seconds * (2 ** attempt)
        if response is None:
            return base_wait
        retry_after = response.headers.get("Retry-After", "").strip()
        if retry_after.isdecimal():
            return max(base_wait, float(int(retry_after)))
        return base_wait

    def fetch_all_laureates(
        self,
        page_size: int = 100,
        start_offset: int = 0,
        max_pages: int = 200,
        sample_only: bool = False,
    ) -> tuple[list[tuple[str, bytes, dict[str, Any], str, str]], ExtractionStats]:
        """Paginate through all Nobel laureate pages until complete.

        Guards against infinite loops, missing records, duplicate pages, and count drift.
        """
        if page_size < 1:
            raise ValueError("page_size must be >= 1")
        if start_offset < 0:
            raise ValueError("start_offset must be >= 0")

        stats = ExtractionStats(mode="sample" if sample_only else "live", endpoint=self.endpoint)
        pages: list[tuple[str, bytes, dict[str, Any], str, str]] = []
        seen_offsets: set[int] = set()
        seen_ids: set[str] = set()
        offset = start_offset
        expected_total: int | None = None
        fetched_total = 0

        for page_index in range(1, max_pages + 1):
            if offset in seen_offsets:
                raise ValueError(f"Infinite loop detected: offset {offset} requested twice")
            seen_offsets.add(offset)

            request_url = f"{self.endpoint}?{urlencode({'offset': offset, 'limit': page_size})}"
            raw_bytes, payload, effective_url, stamp, retries = self.request_page(offset=offset, limit=page_size)
            stats.retries_used += retries

            laureates = payload.get("laureates", [])
            meta = payload.get("meta") or {}
            if "count" not in meta:
                raise ValueError(f"Missing meta.count on page {page_index}")
            page_expected = int(meta["count"])

            if expected_total is None:
                expected_total = page_expected
                stats.expected_total = expected_total
            elif page_expected != expected_total:
                raise ValueError(f"Nobel API meta.count changed during pagination: {expected_total} -> {page_expected}")

            page_count = len(laureates)
            if page_count == 0:
                if expected_total == 0 and page_index == 1:
                    pages.append((f"page_{page_index:03}.json", raw_bytes, payload, request_url, stamp))
                    stats.pages_fetched = 1
                    stats.records_per_page.append(0)
                    break
                raise ValueError(f"Empty page received at offset={offset} before reaching total={expected_total}")

            page_ids = [str(item.get("id", "")) for item in laureates]
            if any(not item_id for item_id in page_ids):
                raise ValueError(f"Missing laureate id in page {page_index}")
            overlap = seen_ids.intersection(page_ids)
            if overlap:
                raise ValueError(f"Duplicate laureate IDs across pagination: {sorted(overlap)[:5]}")
            seen_ids.update(page_ids)

            fetched_total += page_count
            stats.pages_fetched += 1
            stats.records_per_page.append(page_count)
            stats.total_records = fetched_total

            filename = f"laureates_{page_index:04}.json"
            pages.append((filename, raw_bytes, payload, request_url, effective_url if effective_url else stamp))

            if sample_only:
                break

            if fetched_total >= expected_total:
                break

            next_link = (payload.get("links") or {}).get("next")
            next_offset = offset + page_count
            if next_link:
                query = parse_qs(urlsplit(next_link).query)
                if "offset" in query:
                    parsed_offset = int(query["offset"][0])
                    if parsed_offset <= offset:
                        raise ValueError(f"Non-advancing next offset {parsed_offset} <= {offset}")
                    next_offset = parsed_offset
            offset = next_offset
        else:
            raise ValueError(f"Pagination exceeded max_pages={max_pages} safety limit")

        if not sample_only and expected_total is not None and fetched_total != expected_total:
            raise ValueError(f"Incomplete extraction: expected {expected_total} records, got {fetched_total}")

        stats.validation_checks = validate_api_pages(
            [page[2] for page in pages],
            expected_total=None if sample_only else expected_total,
        )
        return pages, stats


def validate_api_pages(
    pages: list[dict[str, Any]],
    expected_total: int | None = None,
) -> dict[str, bool]:
    """Run Phase 9 API validation checks over extracted JSON page payloads."""
    if not pages:
        return {
            "valid_json_pages": False,
            "laureate_ids_preserved": False,
            "no_duplicate_laureates": False,
            "pagination_complete": False,
        }

    all_ids: list[str] = []
    offsets: list[int] = []
    meta_counts: set[int] = set()
    valid_pages = True

    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("laureates"), list):
            valid_pages = False
            continue
        meta = page.get("meta") or {}
        if "offset" in meta:
            offsets.append(int(meta["offset"]))
        if "count" in meta:
            meta_counts.add(int(meta["count"]))
        for item in page["laureates"]:
            all_ids.append(str(item.get("id", "")))

    ids_preserved = bool(all_ids) and all(bool(item_id) for item_id in all_ids)
    no_duplicates = len(all_ids) == len(set(all_ids))
    no_duplicate_pages = len(offsets) == len(set(offsets)) if offsets else True
    target = expected_total if expected_total is not None else (next(iter(meta_counts)) if len(meta_counts) == 1 else None)
    pagination_complete = (len(all_ids) == target) if target is not None else True

    return {
        "valid_json_pages": valid_pages,
        "laureate_ids_preserved": ids_preserved,
        "no_duplicate_laureates": no_duplicates,
        "no_duplicate_pages": no_duplicate_pages,
        "pagination_complete": pagination_complete,
    }


def load_cached_nobel_snapshot(raw_dir: Path) -> tuple[str, list[tuple[str, bytes, dict[str, Any]]], ExtractionStats]:
    """Load and verify the latest Nobel API raw snapshot saved by Person 1."""
    manifest = verify_manifest(raw_dir)
    nobel_rows = [row for row in manifest if row["source_name"] == "nobel"]
    if not nobel_rows:
        raise FileNotFoundError(f"No cached Nobel API snapshot found in {raw_dir / 'MANIFEST.csv'}")

    latest_snapshot = max(row["snapshot_id"] for row in nobel_rows)
    selected = sorted(
        (row for row in nobel_rows if row["snapshot_id"] == latest_snapshot),
        key=lambda row: row["file"],
    )

    pages: list[tuple[str, bytes, dict[str, Any]]] = []
    records_per_page: list[int] = []
    expected_total: int | None = None
    total_records = 0

    for row in selected:
        file_path = raw_dir / row["file"]
        raw_bytes = file_path.read_bytes()
        payload = read_nobel_page(raw_bytes)
        count = len(payload["laureates"])
        if count != int(row["rows"]):
            raise ValueError(f"Manifest row count mismatch for {row['file']}: expected {row['rows']}, got {count}")
        expected_total = int(payload["meta"]["count"])
        total_records += count
        records_per_page.append(count)
        pages.append((row["file"], raw_bytes, payload))

    if expected_total is not None and total_records != expected_total:
        raise ValueError(f"Cached Nobel snapshot {latest_snapshot} incomplete: {total_records}/{expected_total}")

    stats = ExtractionStats(
        mode="offline_cached",
        endpoint=DEFAULT_ENDPOINT,
        snapshot_id=latest_snapshot,
        pages_fetched=len(pages),
        records_per_page=records_per_page,
        total_records=total_records,
        expected_total=expected_total,
        retries_used=0,
        page_files=[row["file"] for row in selected],
        retrieved_at_utc=selected[-1]["retrieved_at_utc"],
        validation_checks=validate_api_pages([p[2] for p in pages], expected_total=expected_total),
    )
    return latest_snapshot, pages, stats


def write_combined_raw_json(
    payloads: list[dict[str, Any]],
    output_path: Path,
    source_mode: str,
    snapshot_id: str | None = None,
) -> Path:
    """Write combined raw Nobel API records preserving original JSON objects untouched."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    laureates = [record for page in payloads for record in page.get("laureates", [])]
    first_meta = payloads[0].get("meta", {}) if payloads else {}
    combined = {
        "meta": {
            **first_meta,
            "pages_combined": len(payloads),
            "total_records_combined": len(laureates),
            "source_mode": source_mode,
            "snapshot_id": snapshot_id,
            "generated_at_utc": utc_now_iso(),
        },
        "laureates": laureates,
    }
    output_path.write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def write_api_extraction_report(stats: ExtractionStats, report_path: Path) -> Path:
    """Generate reports/api_extraction_report.md documenting extraction and validation."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    all_passed = bool(stats.validation_checks) and all(stats.validation_checks.values())
    lines = [
        "# Nobel API Extraction Report",
        "",
        "## Run Summary",
        "",
        f"- **Extraction Mode:** `{stats.mode}`",
        f"- **API Endpoint:** `{stats.endpoint}`",
        f"- **Snapshot ID:** `{stats.snapshot_id or 'N/A'}`",
        f"- **Timestamp (UTC):** `{stats.retrieved_at_utc}`",
        f"- **Pages Retrieved:** {stats.pages_fetched}",
        f"- **Total Records Retrieved:** {stats.total_records}",
        f"- **Expected API Total (`meta.count`):** {stats.expected_total}",
        f"- **Retries Used:** {stats.retries_used}",
        f"- **Errors Logged:** {len(stats.errors)}",
        f"- **Combined Raw Output:** `{stats.combined_file or 'N/A'}`",
        f"- **Overall Validation Status:** `{'PASSED' if all_passed else 'FAILED'}`",
        "",
        "## Page Breakdown",
        "",
        "| Page # | File | Records |",
        "| ---: | --- | ---: |",
    ]
    for idx, (fname, count) in enumerate(zip(stats.page_files, stats.records_per_page), start=1):
        lines.append(f"| {idx} | `{fname}` | {count} |")

    lines.extend([
        "",
        "## API Validation Checks",
        "",
        "| Check | Passed |",
        "| --- | --- |",
    ])
    for check_name, passed in stats.validation_checks.items():
        lines.append(f"| `{check_name}` | `{passed}` |")

    if stats.errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {err}" for err in stats.errors)
    else:
        lines.extend(["", "## Errors", "", "- None.", ""])

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def run_api_extraction(
    offline: bool = True,
    live: bool = False,
    sample: bool = False,
    config_path: Path | None = None,
    page_dir: Path | None = None,
    combined_output: Path | None = None,
    report_output: Path | None = None,
) -> tuple[list[dict[str, Any]], ExtractionStats]:
    """Execute Nobel API extraction in offline, live, or sample mode."""
    config = load_config(config_path)
    paths = config["paths"]
    network = config["network"]
    p2_out = config.get("person2_outputs", {})

    raw_dir = ROOT / paths["raw"]
    log_path = ROOT / paths["log"]
    logger = configure_utc_logger(log_path, name="person2.api_fetch")

    combined_path = combined_output or (ROOT / p2_out.get("combined_raw_json", "data/interim/nobel_api_combined_raw.json"))
    report_path = report_output or (ROOT / p2_out.get("api_report_md", "reports/api_extraction_report.md"))

    if sample:
        client = NobelAPIClient(
            endpoint=config["sources"]["nobel"],
            timeout_seconds=float(network.get("timeout_seconds", 25)),
            max_attempts=int(network.get("attempts", 3)),
            backoff_seconds=float(network.get("backoff_seconds", 1.5)),
            request_delay_seconds=float(network.get("request_delay_seconds", 0.25)),
            logger=logger,
        )
        pages, stats = client.fetch_all_laureates(page_size=10, sample_only=True)
        stats.page_files = [p[0] for p in pages]
        logger.info("Nobel sample extraction complete: records=%d", stats.total_records)
        return [p[2] for p in pages], stats

    if live or not offline:
        client = NobelAPIClient(
            endpoint=config["sources"]["nobel"],
            timeout_seconds=float(network.get("timeout_seconds", 25)),
            max_attempts=int(network.get("attempts", 3)),
            backoff_seconds=float(network.get("backoff_seconds", 1.5)),
            request_delay_seconds=float(network.get("request_delay_seconds", 0.25)),
            logger=logger,
        )
        page_size = int(network.get("nobel_page_size", 100))
        pages, stats = client.fetch_all_laureates(page_size=page_size)
        if page_dir is not None:
            page_dir.mkdir(parents=True, exist_ok=True)
            saved_names = []
            for idx, (_, raw_bytes, _, _, _) in enumerate(pages, start=1):
                out_name = f"page_{idx:03}.json"
                (page_dir / out_name).write_bytes(raw_bytes)
                saved_names.append(str((page_dir / out_name).as_posix()))
            stats.page_files = saved_names
        else:
            capture_files = [
                (
                    fname,
                    req_url,
                    utc_now_iso(),
                    raw_bytes,
                    len(payload["laureates"]),
                    f"Laureate JSON objects. Effective URL {eff_url}",
                    "HTTPS GET",
                )
                for fname, raw_bytes, payload, req_url, eff_url in pages
            ]
            snapshot_id = save_capture(raw_dir, "nobel", capture_files)
            stats.snapshot_id = snapshot_id
            stats.page_files = [f"nobel/{snapshot_id}/{fname}" for fname, *_ in pages]

        payloads = [p[2] for p in pages]
        write_combined_raw_json(payloads, combined_path, source_mode="live", snapshot_id=stats.snapshot_id)
        stats.combined_file = combined_path.relative_to(ROOT).as_posix() if combined_path.is_relative_to(ROOT) else str(combined_path)
        write_api_extraction_report(stats, report_path)
        logger.info(
            "Nobel live extraction complete: snapshot=%s pages=%d records=%d",
            stats.snapshot_id,
            stats.pages_fetched,
            stats.total_records,
        )
        return payloads, stats

    # Offline cached snapshot reuse (default)
    snapshot_id, cached_pages, stats = load_cached_nobel_snapshot(raw_dir)
    payloads = [p[2] for p in cached_pages]
    write_combined_raw_json(payloads, combined_path, source_mode="offline_cached", snapshot_id=snapshot_id)
    stats.combined_file = combined_path.relative_to(ROOT).as_posix() if combined_path.is_relative_to(ROOT) else str(combined_path)
    write_api_extraction_report(stats, report_path)
    logger.info(
        "Nobel offline reuse complete: snapshot=%s pages=%d records=%d",
        snapshot_id,
        stats.pages_fetched,
        stats.total_records,
    )
    return payloads, stats


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch or replay Nobel Prize API v2.1 laureates data.")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--offline",
        action="store_true",
        help="Reuse Person 1 verified cached Nobel JSON pages without network calls (default).",
    )
    mode_group.add_argument(
        "--live",
        action="store_true",
        help="Fetch all Nobel API v2.1 pages from the live endpoint and register snapshot in MANIFEST.csv.",
    )
    mode_group.add_argument(
        "--sample",
        action="store_true",
        help="Fetch a 10-record live sample without modifying data/raw or MANIFEST.csv.",
    )
    parser.add_argument("--config", type=Path, default=None, help="Path to config.yaml.")
    parser.add_argument("--page-dir", type=Path, default=None, help="Optional directory to save raw pages on --live.")
    parser.add_argument("--combined-output", type=Path, default=None, help="Optional path for combined raw JSON.")
    parser.add_argument("--report-output", type=Path, default=None, help="Optional path for api_extraction_report.md.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    use_live = bool(args.live)
    use_offline = not use_live and not args.sample
    _, stats = run_api_extraction(
        offline=use_offline,
        live=use_live,
        sample=bool(args.sample),
        config_path=args.config,
        page_dir=args.page_dir,
        combined_output=args.combined_output,
        report_output=args.report_output,
    )
    print(
        f"Nobel API extraction ({stats.mode}): "
        f"pages={stats.pages_fetched}, records={stats.total_records}, "
        f"validation_passed={all(stats.validation_checks.values())}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
