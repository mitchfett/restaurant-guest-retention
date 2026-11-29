"""Write tidy CSVs for a Power BI (or Tableau / Looker Studio) dashboard.

Reads only data/processed/public_summary.json, so every file holds shares, ratios and indexes:
no dollar figures, no guest rows, nothing from the private summary. Safe to commit.

    python -m src.retention.export_bi      # -> exports/powerbi/*.csv

Every quarterly table joins to dim_quarter on `quarter`. See docs/powerbi.md for the build guide.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .ingest import ROOT

SRC = ROOT / "data" / "processed" / "public_summary.json"
OUT = ROOT / "exports" / "powerbi"

CHANNEL_LABELS = {
    "in_store": "In store",
    "own_delivery_phone": "Phone delivery",
    "own_online": "Online ordering",
    "online_pickup": "Online pickup",
    "online_delivery": "Online delivery",
    "doordash": "DoorDash",
    "uber": "Uber Eats",
    "gift_card": "Gift card",
    "in_house": "In-house (not split)",
}
CHANNEL_ORDER = list(CHANNEL_LABELS)  # fixed order, so colours stay with the channel


def _quarter_sort(q: str) -> int:
    return int(q[:4]) * 10 + int(q[-1])


def tables(d: dict) -> dict[str, list[dict]]:
    """Turn the public summary into long-format tables (one row per quarter x measure)."""
    t: dict[str, list[dict]] = {}

    def channel_rows(src: dict, partial_of) -> list[dict]:
        rows = []
        for q, shares in src.items():
            for ch, v in shares.items():
                if ch == "partial" or (v == 0 and ch == "uber"):
                    continue
                rows.append({"quarter": q, "channel": CHANNEL_LABELS.get(ch, ch),
                             "channel_sort": CHANNEL_ORDER.index(ch) if ch in CHANNEL_ORDER else 99,
                             "share_pct": v, "partial": partial_of(q, shares)})
        return rows

    t["sales_share_by_channel"] = channel_rows(d["sales_share_by_quarter_pct"], lambda q, s: s.get("partial", False))
    partial_q = {c["quarter"] for c in d["cohorts"] if c["partial"]} | {
        r["quarter"] for r in d["new_guests_per_100_non_doordash_orders"] if r["partial"]}
    t["payment_share_by_channel"] = channel_rows(d["channel_share_of_payments_pct"], lambda q, s: q in partial_q)

    t["weekly_sales_index"] = [
        {"quarter": q, "series": s, "index": v[k], "partial": v["partial"]}
        for q, v in d["weekly_sales_index"].items()
        for k, s in (("in_house", "In-house sales"), ("total", "Total sales incl. delivery apps"))]

    t["capture_index"] = [
        {"quarter": q, "series": s, "index": v[k], "partial": v["partial"]}
        for q, v in d["capture_index"]["by_quarter"].items()
        for k, s in (("per_in_house_sales", "New guests per $ in-house sales"),
                     ("per_in_house_order", "New guests per in-house order"))]

    t["new_guests_per_100_orders"] = [
        {"quarter": r["quarter"], "new_guests_per_100_orders": r["value"], "partial": r["partial"]}
        for r in d["new_guests_per_100_non_doordash_orders"]]

    t["cohorts"] = [dict(c) for c in d["cohorts"]]

    ladder = d["visit_ladder"]
    rates = [None] + ladder["return_rate_pct"]
    rule = [None] + ladder["taffer_rule_of_thumb_pct"]
    t["visit_ladder"] = [
        {"visit": i + 1, "reach_per_100": reach, "return_rate_to_this_visit_pct": rates[i],
         "rule_of_thumb_pct": rule[i] if i < len(rule) else None}
        for i, reach in enumerate(ladder["reach_visit_per_100"])]

    t["visit_distribution"] = [
        {"visits": k, "visits_sort": i, "share_of_guests_pct": v["guests"], "share_of_spend_pct": v["spend"]}
        for i, (k, v) in enumerate(d["visit_distribution_pct"].items())]

    order = ["0-30", "31-90", "91-180", "181-365", "365+"]
    t["recency"] = [{"days_since_last_visit": k, "sort": order.index(k), "share_of_guests_pct": d["recency_pct"][k]}
                    for k in order if k in d["recency_pct"]]

    t["email_reach"] = [{"status": k, "share_of_guests_pct": v} for k, v in d["email_reach_pct"].items()]

    lap, dd = d["lapsed_regulars"], d["doordash_last_52w_ledger"]
    t["kpis"] = [
        {"kpi": "First-time guests who never return", "value": round(100 - ladder["return_rate_pct"][0], 1), "unit": "%"},
        {"kpi": "Known guests with one visit", "value": d["one_visit_share_pct"], "unit": "%"},
        {"kpi": "Spend from top 10% of guests", "value": d["spend_share_top_10pct_guests"], "unit": "%"},
        {"kpi": "Days between visits (repeat guests)", "value": d["avg_days_between_visits_repeat_guests"], "unit": "days"},
        {"kpi": "Lapsed regulars, share of guests", "value": lap["share_of_guests_pct"], "unit": "%"},
        {"kpi": "Lapsed regulars, share of guest spend", "value": lap["share_of_known_guest_spend_pct"], "unit": "%"},
        {"kpi": "Guests subscribed to email", "value": d["email_reach_pct"].get("subscribed"), "unit": "%"},
        {"kpi": "DoorDash share of sales, last 52 weeks", "value": dd["share_of_sales_pct"], "unit": "%"},
        {"kpi": "DoorDash fees as % of all sales (low)", "value": dd["fees_as_pct_of_all_sales"][0], "unit": "%"},
        {"kpi": "DoorDash fees as % of all sales (high)", "value": dd["fees_as_pct_of_all_sales"][1], "unit": "%"},
    ]

    quarters = sorted({r["quarter"] for name, rows in t.items() for r in rows if "quarter" in r}, key=_quarter_sort)
    t["dim_quarter"] = [{"quarter": q, "year": int(q[:4]), "q": int(q[-1]), "sort": _quarter_sort(q),
                         "label": f"Q{q[-1]} {q[:4]}"} for q in quarters]
    return t


def write(t: dict[str, list[dict]], out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in t.items():
        p = out / f"{name}.csv"
        cols = list(dict.fromkeys(k for r in rows for k in r))
        with p.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        paths.append(p)
    paths.append(write_workbook(t, out / "powerbi.xlsx"))
    return paths


def write_workbook(t: dict[str, list[dict]], path: Path) -> Path:
    """Same tables, one sheet each, so Power BI's Excel connector can load them all in one step."""
    from openpyxl import Workbook

    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in t.items():
        ws = wb.create_sheet(name[:31])
        cols = list(dict.fromkeys(k for r in rows for k in r))
        ws.append(cols)
        for r in rows:
            ws.append([r.get(c) for c in cols])
    wb.save(path)
    return path


PRIVATE_OUT = ROOT / "data" / "raw" / "private_powerbi" / "weekly_sales_private.xlsx"  # git-ignored
WEEKLY_TARGET = 9900  # current weekly sales target; edit the column in Power BI if it changed over time


def write_private(db: Path | None = None, path: Path = PRIVATE_OUT) -> Path:
    """Weekly sales in dollars from the store's ledger, for the owner's own use only.

    Writes under data/raw/ (git-ignored). Never publish, commit or upload this file to a shared workspace.
    """
    import sqlite3

    from openpyxl import Workbook

    from .ingest import DB

    con = sqlite3.connect(db or DB)
    rows = con.execute("SELECT week_start, in_house, doordash, uber FROM sales_weekly ORDER BY week_start").fetchall()
    con.close()

    wb = Workbook()
    wide = wb.active
    wide.title = "weekly_sales"
    wide.append(["week_start", "in_house", "doordash", "uber_eats", "total", "weekly_target", "apps_share_pct"])
    long = wb.create_sheet("weekly_sales_by_channel")
    long.append(["week_start", "channel", "sales"])
    from datetime import date
    for wk, ih, dd, ub in rows:
        d = date.fromisoformat(wk)
        total = ih + dd + ub
        wide.append([d, round(ih, 2), round(dd, 2), round(ub, 2), round(total, 2), WEEKLY_TARGET,
                     round(100 * (dd + ub) / total, 1) if total else None])
        for ch, v in (("In-house", ih), ("DoorDash", dd), ("Uber Eats", ub)):
            long.append([d, ch, round(v, 2)])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


if __name__ == "__main__":
    import sys

    if "--private" in sys.argv:
        print(write_private().relative_to(ROOT), "(private: dollar figures, keep local)")
    else:
        for p in write(tables(json.loads(SRC.read_text(encoding="utf-8")))):
            print(p.relative_to(ROOT))
