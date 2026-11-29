from datetime import datetime

import openpyxl

from src.retention.ledger import ledger_rows


def test_ledger_reads_sales_only_and_fixes_typed_years(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Weekly Comps"])
    ws.append(["TR", "To", "POS", "Uber Sales", "DD Sales", "Total Sales", "Up/Down %", "Wages", "Wage %"])
    ws.append([datetime(2025, 3, 10), datetime(2025, 3, 16), 7000.0, None, 2000.0, 9000.0, None, 3000.0, 0.33])
    ws.append([datetime(2024, 3, 17), datetime(2025, 3, 23), 7100.0, None, "Okay.", 7100.0, None, 3100.0, 0.44])
    path = tmp_path / "ledger.xlsx"
    wb.save(path)
    rows = ledger_rows(path)
    assert rows == [("2025-03-10", 7000.0, 0.0, 2000.0), ("2025-03-17", 7100.0, 0.0, 0.0)]  # typed year fixed, note ignored
    assert all(3000.0 not in r and 3100.0 not in r for r in rows)  # wages never read
