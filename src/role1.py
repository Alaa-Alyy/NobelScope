"""Command line for source acquisition and offline Role 1 profiling."""
import argparse
import json
import logging
import os
import time
from pathlib import Path

from .profiling import write_reports
from .raw_snapshots import (
    capture_nobel, capture_wikipedia, capture_world_bank, read_manifest, save_capture, verify_manifest,
)

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "sample", "verify", "profile"))
    parser.add_argument("--source", choices=("nobel", "world_bank", "wikipedia"), action="append")
    parser.add_argument("--refresh", action="store_true", help="Create a new dated snapshot for the selected sources")
    parser.add_argument("--allow-partial", action="store_true", help="Generate a report while sources are being staged")
    args = parser.parse_args()
    config = json.loads((ROOT / "config.yaml").read_text(encoding="utf-8"))
    paths = {key: ROOT / value for key, value in config["paths"].items()}
    urls = config["sources"]
    network = config["network"]
    skiprows = config["world_bank_metadata_lines"]
    raw = paths["raw"]
    log = paths["log"]
    log.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)sZ %(levelname)s %(message)s", "%Y-%m-%dT%H:%M:%S")
    formatter.converter = time.gmtime
    handler = logging.FileHandler(log, encoding="utf-8")
    handler.setFormatter(formatter)
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    try:
        if args.command == "sample":
            sample, = capture_nobel(urls["nobel"], network, sample=True)
            print(f"Nobel sample: {sample[4]} records. No files added to raw inventory.")
        elif args.command == "capture":
            existing = {row["source_name"] for row in read_manifest(raw)}
            capture = {
                "nobel": lambda: capture_nobel(urls["nobel"], network),
                "world_bank": lambda: capture_world_bank(urls["world_bank"], network, skiprows),
                "wikipedia": lambda: capture_wikipedia(urls["wikipedia"], network,
                                                       os.environ.get("NOBEL_WIKI_CONTACT")),
            }
            if existing:
                verify_manifest(raw)
            failures = []
            for source in dict.fromkeys(args.source or urls):
                if not args.refresh and source in existing:
                    print(f"{source}: using existing snapshot")
                    continue
                try:
                    records = capture[source]()
                    snapshot = save_capture(raw, source, records)
                    logging.info("Capture source=%s snapshot=%s files=%d", source, snapshot, len(records))
                    print(f"{source}: saved {len(records)} files in {snapshot}")
                except Exception as error:
                    logging.exception("Capture failed for %s", source)
                    failures.append(f"{source}: {error}")
            if failures:
                raise ValueError("\n".join(failures))
        elif args.command == "verify":
            rows = verify_manifest(raw)
            print(f"Verified SHA-256 and byte size for {len(rows)} raw files.")
            logging.info("Verified raw files=%d", len(rows))
        else:
            frames = write_reports(raw, paths["reports"], paths["figures"], skiprows, args.allow_partial)
            summary = ", ".join(f"{source}={len(frame)}" for source, frame in frames.items())
            print(f"Offline profiling complete: {summary}")
            logging.info("Offline profiling complete %s", summary)
    except Exception as error:
        logging.exception("Role 1 %s failed", args.command)
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

