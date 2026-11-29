"""Guest retention and lifetime value from the store's Toast data (run `python -m src.retention.ingest` first).

The SQL lives in sql/views.sql and sql/queries.sql; this module runs it and turns the results into shares.

Writes two files:
  data/raw/toast/summary_private.json   every figure, including dollars (local, git-ignored)
  data/processed/public_summary.json     shares, ratios and indexes only (safe to publish)

    python -m src.retention.analyze
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .ingest import DB, RAW, ROOT

AS_OF = "2026-11-28"          # guest list export date
LAPSED_DAYS = 180              # about two typical repeat gaps (see repeat_gap_days)
PARTIAL_QUARTERS = {"2024Q2", "2024Q4", "2026Q4"}  # quarters with partial order or payment data
LEDGER_PARTIAL = {"2023Q3", "2026Q4"}               # opening weeks; current quarter
LADDER_CUTOFF = "2025-06-01"                       # visit ladder: people first seen 18+ months before AS_OF
TAFFER = [40, 42, 70]                               # Jon Taffer's rule of thumb (AskGaryVee, 2017), no published source
BASE_QUARTERS = ("2025Q2", "2025Q3")                # index base: full quarters before DoorDash and online ordering joined Toast
DD_TAKE = (0.20, 0.40)         # owner-reported DoorDash take: ~20% commission, up to ~40% with fees and marketing

SQL_DIR = ROOT / "sql"


def load_queries(path: Path = SQL_DIR / "queries.sql") -> dict[str, str]:
    """Split queries.sql on its "-- name: <key>" headers."""
    out, name = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("-- name:"):
            name = line.split(":", 1)[1].strip()
            out[name] = ""
        elif name:
            out[name] += line + "\n"
    return out


def rows(conn: sqlite3.Connection, sql: str) -> list[dict]:
    cur = conn.execute(sql, {"as_of": AS_OF, "lapsed_days": LAPSED_DAYS, "ladder_cutoff": LADDER_CUTOFF})
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def run(conn: sqlite3.Connection) -> tuple[dict, dict]:
    conn.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
    r = {k: rows(conn, q) for k, q in load_queries().items()}
    w, kg, m = r["window"][0], r["known_guests"][0], r["merged"][0]
    spend = kg["spend"]
    in_store = next(x["avg_payment"] for x in r["ticket_2026"] if x["channel"] == "in_store")
    lap = r["lapsed_regulars"][0]
    l12 = r["last_12m"][0]
    l52 = r["ledger_last_52w"][0]
    total_guests = kg["guests"]
    full = [x for x in r["cohorts"] if x["quarter"] not in PARTIAL_QUARTERS] or r["cohorts"]
    base_cohort = full[0]["new_guests"]  # index new-guest counts to the first full quarter
    pct = lambda a, b: round(100.0 * a / b, 1)

    mix = {}
    for x in r["channel_mix"]:
        mix.setdefault(x["quarter"], {})[x["channel"]] = x
    channel_share = {q: {ch: pct(v["payments"], sum(y["payments"] for y in d.values())) for ch, v in d.items()}
                     for q, d in mix.items()}

    # ---- the store's ledger: sales by channel every quarter, DoorDash included from the start
    split = {}
    for x in r["in_house_split"]:
        split.setdefault(x["quarter"], {})[x["channel"]] = x["amount"]
    sales_share = {}
    for x in r["ledger_quarterly"]:
        q, t = x["quarter"], x["total"]
        row = {"doordash": pct(x["doordash"], t), "uber": pct(x["uber"], t)}
        if q in split and q not in PARTIAL_QUARTERS:  # split in-house sales the way Toast payments split
            s = sum(split[q].values())
            row.update({ch: pct(x["in_house"] * v / s, t) for ch, v in split[q].items()})
        else:
            row["in_house"] = pct(x["in_house"], t)
        sales_share[q] = row
    weekly = {x["quarter"]: (x["in_house"] / x["weeks"], x["total"] / x["weeks"]) for x in r["ledger_quarterly"]}
    per_order = {x["quarter"]: x["new_guests_per_100"] for x in r["capture_by_quarter"]}
    per_sales = {x["quarter"]: x["per_1000"] for x in r["capture_vs_sales"]}

    def base(values: dict, f=lambda v: v) -> float:
        """Average over BASE_QUARTERS, or the earliest quarter when the data doesn't reach them."""
        qs = [q for q in BASE_QUARTERS if q in values] or sorted(values)[:1]
        return sum(f(values[q]) for q in qs) / len(qs) if qs else 1.0

    base_ih, base_tot = base(weekly, lambda v: v[0]) or 1.0, base(weekly, lambda v: v[1]) or 1.0
    b_o, b_s = base(per_order) or 1.0, base(per_sales) or 1.0

    vl = r["visit_ladder"][0]
    reach = [vl["people"], vl["v2"], vl["v3"], vl["v4"], vl["v5"], vl["v6"]]
    ladder = None if not vl["people"] else {
        "cohort": f"people whose first visit was before {LADDER_CUTOFF} (duplicate profiles merged)",
        "people": vl["people"],
        "reach_visit_per_100": [round(100 * n / reach[0], 1) for n in reach],
        "return_rate_pct": [round(100 * b / a) if a else None for a, b in zip(reach, reach[1:])],
        "taffer_rule_of_thumb_pct": TAFFER,
    }

    public = {
        "as_of": AS_OF,
        "window": {"orders_from": w["first_day"], "orders_to": w["last_day"]},
        "notes": [
            "Known guest = a Toast guest profile, created when an order carries a phone number or email "
            "(online orders and phone delivery; walk-in pickup usually not).",
            "Guest spend comes from Toast's lifetime-spend field and may include tax and tip; order totals are net sales.",
            f"Cohort repeat rates are right-censored: newer cohorts have had less time to return. Compare cohorts of similar age.",
            "Quarters marked partial have incomplete order or payment data.",
        ],
        "known_guest_share_of_orders_pct": pct(kg["visits"], w["orders"]),
        "known_visit_ticket_vs_avg_order": round(kg["spend_per_visit"] / (w["net_sales"] / w["orders"]), 2),
        "one_visit_share_pct": round(100 * m["one_visit_share"], 1),
        "repeat_share_pct": round(100 * m["repeat_share"], 1),
        "five_plus_share_pct": round(100 * m["five_plus_share"], 1),
        "duplicate_profiles_merged": total_guests - m["people"],
        "visit_distribution_pct": {x["visits"]: {"guests": pct(x["guests"], m["people"]), "spend": pct(x["spend"], spend)}
                                   for x in r["visit_distribution"]},
        "spend_share_top_10pct_guests": pct(r["spend_deciles"][0]["spend"], spend),
        "spend_share_top_20pct_guests": pct(r["spend_deciles"][0]["spend"] + r["spend_deciles"][1]["spend"], spend),
        "avg_days_between_visits_repeat_guests": round(r["repeat_gap_days"][0]["days"]),
        "recency_pct": {x["days_since_last"]: pct(x["guests"], total_guests) for x in r["recency"]},
        "lapsed_regulars": {"definition": f"2+ visits, none in the last {LAPSED_DAYS} days",
                            "share_of_guests_pct": pct(lap["guests"], total_guests),
                            "share_of_known_guest_spend_pct": pct(lap["spend"], spend)},
        "email_reach_pct": {x["status"]: pct(x["guests"], total_guests) for x in r["email_reach"]},
        "cohorts": [{"quarter": x["quarter"], "partial": x["quarter"] in PARTIAL_QUARTERS,
                     "new_guests_index": round(100 * x["new_guests"] / base_cohort),
                     "email_share_pct": round(100 * x["email_share"]), "subscribed_share_pct": round(100 * x["subscribed_share"]),
                     "repeat_share_pct": round(100 * x["repeat_share"], 1), "min_months_observed": x["min_months_observed"]}
                    for x in r["cohorts"]],
        "new_guests_per_100_non_doordash_orders": [
            {"quarter": x["quarter"], "partial": x["quarter"] in PARTIAL_QUARTERS, "value": round(x["new_guests_per_100"], 1)}
            for x in r["capture_by_quarter"]],
        "channel_share_of_payments_pct": channel_share,
        "avg_ticket_index_2026_vs_in_store": {x["channel"]: round(x["avg_payment"] / in_store, 2) for x in r["ticket_2026"]},
        "doordash_last_12m": {"share_of_sales_pct": pct(l12["doordash"], l12["total"]),
                              "share_of_payments_pct": pct(l12["dd_payments"], l12["payments"]),
                              "fees_as_pct_of_all_sales": [round(t * 100 * l12["doordash"] / l12["total"], 1) for t in DD_TAKE],
                              "take_rates_assumed": list(DD_TAKE)},
        "visit_ladder": ladder,
        "ledger_note": "From the store's own weekly sales ledger (net sales). Uber Eats ran until mid-2024; DoorDash from "
                       "December 2023, on a separate tablet until it was connected to Toast in October 2025. In-house sales "
                       "are split by channel in the same proportions as Toast payments.",
        "sales_share_by_quarter_pct": {q: {"partial": q in LEDGER_PARTIAL, **v} for q, v in sales_share.items()},
        "weekly_sales_index": {q: {"partial": q in LEDGER_PARTIAL, "in_house": round(100 * ih / base_ih),
                                   "total": round(100 * tot / base_tot)} for q, (ih, tot) in weekly.items()},
        "capture_index": {"base": "average of " + " and ".join(BASE_QUARTERS) + " = 100",
                          "by_quarter": {q: {"partial": q in PARTIAL_QUARTERS,
                                             "per_in_house_order": round(100 * per_order[q] / b_o),
                                             "per_in_house_sales": round(100 * per_sales[q] / b_s)}
                                         for q in per_sales if q in per_order}},
        "doordash_last_52w_ledger": None if not l52["total"] else {"share_of_sales_pct": pct(l52["doordash"], l52["total"]),
                                     "fees_as_pct_of_all_sales": [round(t * 100 * l52["doordash"] / l52["total"], 1)
                                                                  for t in DD_TAKE]},
    }
    private = {"public": public, "raw": r,
               "lapsed_regulars_spend": lap["spend"], "lapsed_regulars": lap["guests"],
               "doordash_fees_last_12m": [round(t * l12["doordash"]) for t in DD_TAKE],
               "doordash_fees_last_52w_ledger": [round(t * (l52["doordash"] or 0)) for t in DD_TAKE],
               "one_more_order_from_10pct_of_lapsed_regulars": round(0.10 * lap["guests"] * lap["spend_per_visit"])}
    return public, private


if __name__ == "__main__":
    with sqlite3.connect(DB) as c:
        public, private = run(c)
    (RAW / "summary_private.json").write_text(json.dumps(private, indent=2, default=float), encoding="utf-8")
    out = ROOT / "data" / "processed" / "public_summary.json"
    out.write_text(json.dumps(public, indent=2), encoding="utf-8")
    print(json.dumps(public, indent=2))
