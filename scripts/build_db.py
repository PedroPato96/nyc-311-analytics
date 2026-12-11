"""
Clean the raw NYC 311 extracts and load them into SQLite.

    python scripts/build_db.py            # data/raw/311_*.csv.gz -> data/nyc311.db

Reads the gzipped CSVs in chunks (the full year is ~3.7M rows), so it runs in a
few GB of RAM. Nothing is dropped: every row keeps a `quality_flag` that says
whether its resolution time can be trusted, and the analysis filters on it.

quality_flag values
    ok                     closed, with a plausible duration
    open                   no closed date yet
    closed_before_created  closed_date earlier than created_date
    instant_close          closed in under 1 minute (auto-closed or duplicate)
    over_1_year            took more than 365 days (stale records)
"""

from __future__ import annotations

import glob
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "nyc311.db"
CHUNK = 200_000

BOROUGHS = {"MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"}


def clean(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame()
    out["unique_key"] = pd.to_numeric(df["unique_key"], errors="coerce").astype("Int64")
    created = pd.to_datetime(df["created_date"], errors="coerce")
    closed = pd.to_datetime(df["closed_date"], errors="coerce")
    out["created_at"] = created.dt.strftime("%Y-%m-%d %H:%M:%S")
    out["closed_at"] = closed.dt.strftime("%Y-%m-%d %H:%M:%S")
    out["created_month"] = created.dt.strftime("%Y-%m")
    out["created_dow"] = created.dt.dayofweek          # 0 = Monday
    out["created_hour"] = created.dt.hour

    for col in ("agency", "agency_name", "complaint_type", "descriptor", "status",
                "open_data_channel_type", "community_board"):
        s = df[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        out[col] = s.where(s != "", None)
    # complaint types come in mixed case over the years ("Noise - Residential" vs "NOISE - RESIDENTIAL")
    out["complaint_type"] = out["complaint_type"].str.title()
    out = out.rename(columns={"open_data_channel_type": "channel"})

    b = df["borough"].astype("string").str.strip().str.upper()
    out["borough"] = b.where(b.isin(BOROUGHS), None)
    z = df["incident_zip"].astype("string").str.extract(r"^(\d{5})", expand=False)
    out["zip"] = z
    out["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    out["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

    hours = (closed - created).dt.total_seconds() / 3600
    out["resolution_hours"] = hours
    flag = pd.Series("ok", index=df.index)
    flag[closed.isna()] = "open"
    flag[hours < 0] = "closed_before_created"
    flag[(hours >= 0) & (hours < 1 / 60)] = "instant_close"
    flag[hours > 24 * 365] = "over_1_year"
    out["quality_flag"] = flag
    return out


def main() -> None:
    files = sorted(glob.glob(str(RAW / "*.csv.gz")))
    if not files:
        sys.exit(f"No files in {RAW}. Run scripts/download_311.py first.")
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    total = 0
    for f in files:
        for chunk in pd.read_csv(f, dtype=str, chunksize=CHUNK, keep_default_na=False):
            # monthly extracts concatenated into one gzip repeat the header line
            chunk = chunk[chunk["unique_key"] != "unique_key"]
            c = clean(chunk)
            c.to_sql("requests", con, if_exists="append", index=False)
            total += len(c)
        print(f"{Path(f).name}: loaded, {total:,} rows so far")
    con.executescript("""
        CREATE INDEX ix_month   ON requests(created_month);
        CREATE INDEX ix_agency  ON requests(agency);
        CREATE INDEX ix_type    ON requests(complaint_type);
        CREATE INDEX ix_flag    ON requests(quality_flag);
        CREATE INDEX ix_borough ON requests(borough);
    """)
    dups = con.execute("SELECT COUNT(*) - COUNT(DISTINCT unique_key) FROM requests").fetchone()[0]
    print(f"done: {total:,} rows, {dups:,} duplicate keys -> {DB}")
    con.close()


if __name__ == "__main__":
    main()
