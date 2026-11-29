"""Load Toast exports into a local SQLite database, removing personal data on the way in.

Reads, from data/raw/toast/ (git-ignored):
  PaymentDetails_*.csv      one row per payment, every order including walk-ins
  SalesSummary_*.zip        Toast's sales summary; we keep "Sales by day.csv"
  guest-list*.zip / *.csv   Toast Guestbook export: one row per known guest
and, from data/raw/ledger/, the store's weekly sales ledger (see ledger.py), if present.

What is kept and what is dropped:
  - Names, card last-4 digits and card brand are never loaded.
  - Phone and email are replaced by a salted SHA-256 hash (used only to spot duplicate
    profiles). The salt lives in data/raw/toast/.salt and never leaves this machine.
  - Toast's own random guest ID (guestGuid) is kept as the guest key.
Overlapping export files are fine: rows are keyed and re-loading replaces them.

    python -m src.retention.ingest
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import secrets
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "toast"
DB = ROOT / "database" / "toast.db"
LOCAL = ZoneInfo("America/Vancouver")

SCHEMA = """
CREATE TABLE IF NOT EXISTS payments (
    payment_id    TEXT PRIMARY KEY,
    order_ts      TEXT NOT NULL,      -- local time, YYYY-MM-DD HH:MM
    order_day     TEXT NOT NULL,
    dining_option TEXT,
    channel       TEXT,               -- grouped dining option, see CHANNEL
    amount        REAL,
    pay_type      TEXT                -- Credit / Cash / Gift Card / Other (Other = paid through DoorDash)
);
CREATE TABLE IF NOT EXISTS sales_daily (
    day        TEXT PRIMARY KEY,
    net_sales  REAL,
    orders     INTEGER,
    guests     INTEGER
);
CREATE TABLE IF NOT EXISTS guests (
    guest_id        TEXT PRIMARY KEY,  -- Toast guestGuid (random, not personal)
    phone_hash      TEXT,
    email_hash      TEXT,
    has_phone       INTEGER,
    has_email       INTEGER,
    email_pref      TEXT,              -- SUBSCRIBED / UNSUBSCRIBED / '' (never asked)
    first_visit_day TEXT,
    last_visit_day  TEXT,
    total_visits    INTEGER,
    lifetime_spend  REAL,
    avg_spend       REAL,
    avg_tip_pct     REAL,
    last_dining     TEXT,
    dining_behaviors TEXT
);
CREATE TABLE IF NOT EXISTS sales_weekly (  -- the store's own ledger; covers DoorDash before Toast did
    week_start TEXT PRIMARY KEY,
    in_house   REAL,
    uber       REAL,
    doordash   REAL
);
CREATE TABLE IF NOT EXISTS load_log (file TEXT PRIMARY KEY, rows INTEGER, loaded_at TEXT);
"""

CHANNEL = {
    "Pick Up": "in_store", "Dine In": "in_store", "Curbside": "in_store",
    "Delivery": "own_delivery_phone",
    "Online Pickup": "own_online", "Online Delivery": "own_online",
    "Doordash - Delivery": "doordash", "Doordash - Takeout": "doordash",
    "E-Gift Cards": "gift_card",
}


def salt() -> bytes:
    path = RAW / ".salt"
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip().encode()


def hash_id(value: str, key: bytes, kind: str) -> str | None:
    v = (value or "").strip().lower()
    if kind == "phone":
        v = re.sub(r"\D", "", v)[-10:]
    if not v:
        return None
    return hashlib.sha256(key + kind.encode() + b":" + v.encode()).hexdigest()[:16]


def to_float(s: str) -> float | None:
    s = re.sub(r"[$,\s]", "", s or "")
    return float(s) if s and s.lower() != "null" else None


def utc_to_local_day(s: str) -> str | None:
    if not s or s.strip().lower() == "null":
        return None
    ts = datetime.fromisoformat(s.replace("Z", "")).replace(tzinfo=timezone.utc)
    return ts.astimezone(LOCAL).date().isoformat()


def payment_rows(fh) -> list[tuple]:
    out = []
    for r in csv.DictReader(fh):
        ts = datetime.strptime(r["Order Date"].strip(), "%Y-%m-%d %H:%M")
        opt = r["Dining Option"].strip()
        out.append((r["Payment Id"].strip(), ts.strftime("%Y-%m-%d %H:%M"), ts.date().isoformat(),
                    opt, CHANNEL.get(opt, "other"), to_float(r["Amount"]), r["Type"].strip()))
    return out


def sales_rows(fh) -> list[tuple]:
    out = []
    for r in csv.DictReader(fh):
        d = r["yyyyMMdd"].strip()
        out.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", to_float(r["Net sales"]),
                    int(float(r["Total orders"])), int(float(r["Total guests"] or 0))))
    return out


def guest_rows(fh, key: bytes) -> list[tuple]:
    out = []
    for r in csv.DictReader(fh):
        phone, email = r.get("phone1", ""), r.get("email1", "")
        out.append((
            r["guestGuid"].strip(), hash_id(phone, key, "phone"), hash_id(email, key, "email"),
            int(bool(phone.strip())), int(bool(email.strip())), r.get("email1MarketingPreference", "").strip(),
            utc_to_local_day(r["firstVisitDate"]), utc_to_local_day(r["lastVisitDate"]),
            int(to_float(r["totalVisits"]) or 0), to_float(r["lifetimeSpend"]), to_float(r["averageSpend"]),
            to_float(r["averageTipPercentage"]), r.get("lastDiningBehavior", "").strip(),
            r.get("diningBehaviors", "").strip(),
        ))
    return out


def text(data: bytes) -> io.StringIO:
    return io.StringIO(data.decode("utf-8-sig"), newline="")


def load(conn: sqlite3.Connection, raw: Path = RAW) -> dict[str, int]:
    conn.executescript(SCHEMA)
    key = salt()
    counts: dict[str, int] = {}

    def log(name: str, rows: list, sql: str):
        conn.executemany(sql, rows)
        conn.execute("INSERT OR REPLACE INTO load_log VALUES (?,?,datetime('now'))", (name, len(rows)))
        counts[name] = len(rows)

    for f in sorted(raw.glob("PaymentDetails_*.csv")):
        with f.open(encoding="utf-8-sig", newline="") as fh:
            log(f.name, payment_rows(fh), "INSERT OR REPLACE INTO payments VALUES (?,?,?,?,?,?,?)")
    for f in sorted(raw.glob("SalesSummary_*.zip")):
        with zipfile.ZipFile(f) as z:
            log(f.name, sales_rows(text(z.read("Sales by day.csv"))), "INSERT OR REPLACE INTO sales_daily VALUES (?,?,?,?)")
    guest_files = sorted(raw.glob("guest-list*.zip"))
    if guest_files:
        conn.execute("DELETE FROM guests")  # the guest list is a snapshot, not a log
        with zipfile.ZipFile(guest_files[-1]) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            log(guest_files[-1].name, guest_rows(text(z.read(name)), key),
                "INSERT OR REPLACE INTO guests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    for f in sorted((raw.parent / "ledger").glob("*.xlsx")):
        from .ledger import ledger_rows
        log(f.name, ledger_rows(f), "INSERT OR REPLACE INTO sales_weekly VALUES (?,?,?,?)")
    conn.commit()
    return counts


if __name__ == "__main__":
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as c:
        for name, n in load(c).items():
            print(f"{n:>6}  {name}")
        for t in ("payments", "sales_daily", "guests", "sales_weekly"):
            print(f"{t}: {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} rows")
