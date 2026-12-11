"""
Download a slice of NYC 311 Service Requests (2020 to present) from NYC Open Data.

Source: https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9
API:    Socrata SODA (no account needed for moderate use; an app token raises the rate limit)

Usage:
    python scripts/download_311.py --start 2025-01-01 --end 2025-12-31
    python scripts/download_311.py --start 2025-01-01 --end 2025-01-31 --out data/raw/sample.csv.gz

Only the standard library is used, so it runs before any pip install.
Pages of 50,000 rows are appended to one gzipped CSV; re-running resumes from
the last page that was written completely.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
# API (back-end) field names. The portal relabelled some columns in 2026
# (Complaint Type -> Problem, Descriptor -> Problem Detail), but the API names stay the same.
COLUMNS = [
    "unique_key", "created_date", "closed_date", "resolution_action_updated_date",
    "agency", "agency_name", "complaint_type", "descriptor", "status",
    "open_data_channel_type", "borough", "incident_zip", "community_board",
    "latitude", "longitude",
]
PAGE = 50_000


def fetch(params: dict, token: str | None, retries: int = 5) -> str:
    url = ENDPOINT + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"X-App-Token": token} if token else {})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception as exc:  # network hiccups, 429s
            wait = 5 * 2 ** attempt
            print(f"  retry {attempt + 1}/{retries} in {wait}s ({exc})", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"giving up on {url}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", required=True, help="first created_date, YYYY-MM-DD")
    ap.add_argument("--end", required=True, help="last created_date, YYYY-MM-DD (inclusive)")
    ap.add_argument("--out", default=None, help="output .csv.gz (default: data/raw/311_<start>_<end>.csv.gz)")
    ap.add_argument("--token", default=os.environ.get("SOCRATA_APP_TOKEN"), help="optional Socrata app token")
    args = ap.parse_args()

    out = Path(args.out or f"data/raw/311_{args.start}_{args.end}.csv.gz")
    out.parent.mkdir(parents=True, exist_ok=True)
    state = out.with_suffix(".progress.json")
    offset = json.loads(state.read_text())["offset"] if state.exists() and out.exists() else 0
    if offset == 0 and out.exists():
        out.unlink()

    where = (f"created_date >= '{args.start}T00:00:00' AND "
             f"created_date <= '{args.end}T23:59:59'")
    total = int(json.loads(fetch_count(where, args.token)))
    print(f"{total:,} requests between {args.start} and {args.end}; starting at row {offset:,}")

    while offset < total:
        text = fetch({"$select": ",".join(COLUMNS), "$where": where, "$order": "unique_key",
                      "$limit": PAGE, "$offset": offset}, args.token)
        rows = list(csv.reader(io.StringIO(text)))
        header, body = rows[0], rows[1:]
        if not body:
            break
        with gzip.open(out, "at", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if offset == 0:
                w.writerow(header)
            w.writerows(body)
        offset += len(body)
        state.write_text(json.dumps({"offset": offset}))
        print(f"  {offset:,} / {total:,}")

    state.unlink(missing_ok=True)
    print(f"done: {out} ({out.stat().st_size / 1e6:.1f} MB)")


def fetch_count(where: str, token: str | None) -> str:
    url = ENDPOINT.replace(".csv", ".json") + "?" + urllib.parse.urlencode(
        {"$select": "count(*) as n", "$where": where})
    req = urllib.request.Request(url, headers={"X-App-Token": token} if token else {})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.dumps(json.loads(r.read().decode("utf-8"))[0]["n"])


if __name__ == "__main__":
    main()
