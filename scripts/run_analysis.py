"""
Run every query in sql/ against data/nyc311.db, save the results to results/,
and draw the charts used in the README to docs/.

    python scripts/run_analysis.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "nyc311.db"
SQL = ROOT / "sql"
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"

INK, PANEL, LINE, TEXT, MUTED = "#16222D", "#1C2A37", "#2B3D4D", "#DCE3E9", "#8C9DAB"
AMBER, RED, STEEL, GREEN = "#F0B23E", "#E5534B", "#6FA8DC", "#4FB286"


def style(ax, title: str, note: str | None = None) -> None:
    ax.set_facecolor(INK)
    ax.figure.set_facecolor(INK)
    for s in ax.spines.values():
        s.set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="x", color=LINE, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title(title, loc="left", color=TEXT, fontsize=13, fontweight="bold", pad=22)
    if note:
        ax.text(0, 1.02, note, transform=ax.transAxes, color=MUTED, fontsize=9)


def run_all(con) -> dict[str, pd.DataFrame]:
    RESULTS.mkdir(exist_ok=True)
    out = {}
    for f in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(f.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTS / f"{f.stem}.csv", index=False)
        out[f.stem] = df
        print(f"\n== {f.stem}\n{df.head(15).to_string(index=False)}")
    return out


def charts(r: dict[str, pd.DataFrame]) -> None:
    DOCS.mkdir(exist_ok=True)

    ag = r["03_resolution_by_agency"].sort_values("median_hours")

    def human(h: float) -> str:
        return f"{h:.1f} h" if h < 24 else f"{h / 24:.0f} d" if h >= 240 else f"{h / 24:.1f} d"

    fig, ax = plt.subplots(figsize=(10, 0.42 * len(ag) + 1.4))
    hours = ag["median_hours"]
    ax.barh(ag["agency"], hours, color=[RED if h >= 24 * 7 else (AMBER if h >= 24 else STEEL) for h in hours])
    for y, (h, p90) in enumerate(zip(hours, ag["p90_hours"])):
        ax.text(h * 1.08, y, f"{human(h)}   (p90 {human(p90)})", va="center", color=TEXT, fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xticks([1, 24, 24 * 7, 24 * 30, 24 * 365], ["1 hour", "1 day", "1 week", "1 month", "1 year"])
    ax.minorticks_off()
    ax.set_xlim(0.5, hours.max() * 12)
    style(ax, "Median time to close a 311 request, by agency (2025)",
          "Log scale. Closed requests with a plausible duration. p90 = 9 in 10 requests closed by then.")
    fig.tight_layout()
    fig.savefig(DOCS / "resolution_by_agency.png", dpi=160)
    plt.close(fig)

    tc = r["02_top_complaints"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.barh(tc["complaint_type"], tc["requests"] / 1000, color=STEEL)
    for y, (n, s) in enumerate(zip(tc["requests"], tc["share_pct"])):
        ax.text(n / 1000, y, f"  {n / 1000:,.0f}k  ({s:.1f}%)", va="center", color=TEXT, fontsize=8.5)
    style(ax, "The 15 most common 311 problems (2025)", "Thousands of requests and share of all requests.")
    ax.set_xlim(0, tc["requests"].max() / 1000 * 1.3)
    fig.tight_layout()
    fig.savefig(DOCS / "top_problems.png", dpi=160)
    plt.close(fig)

    wh = r["07_weekday_hour"].pivot(index="weekday", columns="hour", values="requests").fillna(0)
    fig, ax = plt.subplots(figsize=(11, 3.6))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("amber", [PANEL, "#3C4A4A", "#9C7A33", AMBER])
    ax.imshow(wh.values, aspect="auto", cmap=cmap)
    ax.set_yticks(range(7), ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)])
    style(ax, "When New Yorkers call 311 (2025)", "Requests by weekday and hour of creation.")
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(DOCS / "weekday_hour.png", dpi=160)
    plt.close(fig)


def main() -> None:
    con = sqlite3.connect(DB)
    r = run_all(con)
    charts(r)
    print("\nresults/ and docs/ updated")


if __name__ == "__main__":
    main()
