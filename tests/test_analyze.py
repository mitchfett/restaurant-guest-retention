import json
import sqlite3

from src.retention.analyze import run
from src.retention.ingest import SCHEMA


def _db():
    c = sqlite3.connect(":memory:")
    c.executescript(SCHEMA)
    c.executemany("INSERT INTO sales_daily VALUES (?,?,?,?)",
                  [("2026-01-05", 1000.0, 40, 40), ("2026-02-05", 1000.0, 40, 40)])
    c.executemany("INSERT INTO payments VALUES (?,?,?,?,?,?,?)", [
        ("p1", "2026-01-05 12:00", "2026-01-05", "Pick Up", "in_store", 20.0, "Cash"),
        ("p2", "2026-01-05 18:00", "2026-01-05", "Online Pickup", "own_online", 50.0, "Credit"),
        ("p3", "2026-02-05 18:00", "2026-02-05", "Doordash - Delivery", "doordash", 40.0, "Other"),
    ])
    g = [  # id, phone_hash, email_hash, has_phone, has_email, pref, first, last, visits, spend, avg, tip, last_dining, behaviours
        ("a", "h1", None, 1, 0, "", "2026-01-05", "2026-01-05", 1, 30.0, 30.0, 0.1, "TAKE_OUT", "TAKE_OUT"),
        ("b", "h1", "e1", 1, 1, "SUBSCRIBED", "2026-01-05", "2026-02-05", 1, 30.0, 30.0, 0.1, "TAKE_OUT", "TAKE_OUT"),
        ("c", "h2", "e2", 1, 1, "", "2026-01-05", "2026-02-05", 4, 200.0, 50.0, 0.1, "DELIVERY", "DELIVERY"),
        ("d", None, None, 0, 0, "", None, None, 0, 0.0, 0.0, 0.0, "", ""),  # empty profile is ignored
    ]
    c.executemany("INSERT INTO guests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", g)
    return c


def test_shares_and_duplicate_merge():
    public, _ = run(_db())
    assert public["known_guest_share_of_orders_pct"] == 7.5        # 6 known visits / 80 orders
    assert public["duplicate_profiles_merged"] == 1                 # a and b share a phone
    assert public["one_visit_share_pct"] == 0.0                     # merged: a+b = 2 visits, c = 4
    assert public["email_reach_pct"]["subscribed"] == 33.3


def test_public_output_has_no_dollar_amounts():
    public, private = run(_db())
    text = json.dumps(public)
    for dollars in ("260.0", "1000", "2000"):
        assert dollars not in text
    assert "raw" in private and "raw" not in public
