"""Bronze: download every public source exactly as published.

    python pipeline/fetch_sources.py            # download all sources into data/raw/
    python pipeline/fetch_sources.py --check    # re-download, report what changed, exit 1 if anything did

StatCan tables come from the Web Data Service "full table CSV" endpoint, which answers with the
address of a zip holding the table and its metadata. Bank of Canada series come from Valet as
JSON. Each file is kept byte for byte in data/raw/ and data/sources.json records its URL, size
and SHA-256, so every figure downstream traces to a file the publisher can be asked about.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import BOC_SERIES, BOC_VALET, FIRST_YEAR, STATCAN_TABLES, STATCAN_WDS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "sources.json"
USER_AGENT = "canada-rental-housing-monitor/1.0 (portfolio research)"


def get(url: str, tries: int = 4) -> bytes:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=180) as resp:
                return resp.read()
        except Exception as exc:  # network hiccups: back off, then give up loudly
            if attempt == tries - 1:
                raise RuntimeError(f"could not download {url}: {exc}") from exc
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_all() -> dict[str, dict]:
    entries: dict[str, dict] = {}
    for pid in sorted({t["pid"] for t in STATCAN_TABLES.values()}):
        answer = json.loads(get(STATCAN_WDS.format(pid=pid)))
        if answer.get("status") != "SUCCESS":
            raise RuntimeError(f"StatCan WDS refused table {pid}: {answer}")
        url = answer["object"]
        data = get(url)
        name = f"statcan_{pid}.zip"
        entries[name] = {"url": url, "bytes": len(data), "sha256": sha256(data), "_data": data}
        print(f"  {name}: {len(data):,} bytes")
    for key, spec in BOC_SERIES.items():
        url = BOC_VALET.format(series=spec["series"], start=FIRST_YEAR)
        data = get(url)
        name = f"boc_{spec['series']}.json"
        entries[name] = {"url": url, "bytes": len(data), "sha256": sha256(data), "_data": data}
        print(f"  {name}: {len(data):,} bytes ({key})")
    return entries


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report changes against the manifest")
    args = ap.parse_args()

    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"files": {}}
    entries = fetch_all()
    changed = [n for n, e in entries.items() if old["files"].get(n, {}).get("sha256") != e["sha256"]]

    if args.check and not changed:
        print("No source has changed.")
        return 0

    RAW.mkdir(parents=True, exist_ok=True)
    for name, e in entries.items():
        (RAW / name).write_bytes(e.pop("_data"))
    MANIFEST.write_text(json.dumps({
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": entries,
    }, indent=2) + "\n")
    print(f"Changed: {', '.join(changed) if changed else 'nothing'}")
    return 1 if (args.check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
