"""Read the store's own weekly sales ledger (an Excel workbook kept since opening).

The ledger splits each week's sales into in-house (the POS total before DoorDash was connected,
the POS total minus DoorDash after), Uber Eats and DoorDash. It fills the gap in the Toast data:
DoorDash ran on a separate tablet until October 2025, so Toast doesn't see it before then.

Only the week start and the three sales columns are read. Wage columns are never loaded.
Hand-typed week dates sometimes carry the wrong year; each week is taken as the previous week + 7
days whenever the typed date is off by more than a few days.

File: data/raw/ledger/*.xlsx (git-ignored). Needs openpyxl.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

COLUMNS = {"POS": "in_house", "Uber Sales": "uber", "DD Sales": "doordash"}


def num(v) -> float:
    return float(v) if isinstance(v, (int, float)) else 0.0


def ledger_rows(path: Path) -> list[tuple[str, float, float, float]]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    out: list[tuple[str, float, float, float]] = []
    prev: date | None = None
    for ws in wb.worksheets:
        cols: dict[str, int] | None = None
        for r in ws.iter_rows(values_only=True):
            cells = [str(x).strip() if x is not None else "" for x in r]
            if "POS" in cells:
                cols = {COLUMNS[c]: i for i, c in enumerate(cells) if c in COLUMNS}
                continue
            if not cols or not r or not isinstance(r[0], datetime):
                continue
            week = r[0].date()
            if prev and abs((week - (prev + timedelta(7))).days) > 3:
                week = prev + timedelta(7)  # typo in the hand-typed date
            prev = week
            get = lambda k: num(r[cols[k]]) if k in cols and cols[k] < len(r) else 0.0
            out.append((week.isoformat(), get("in_house"), get("uber"), get("doordash")))
    return out
