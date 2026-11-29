import json

from src.retention.export_bi import SRC, tables, write


def test_export_is_public_shares_only(tmp_path):
    t = tables(json.loads(SRC.read_text(encoding="utf-8")))
    paths = write(t, tmp_path)
    assert {p.stem for p in paths} >= {"dim_quarter", "sales_share_by_channel", "visit_ladder", "kpis"}
    text = " ".join(p.read_text(encoding="utf-8") for p in paths if p.suffix == ".csv").lower()
    assert (tmp_path / "powerbi.xlsx").exists()
    for banned in ("@", "phone_hash", "email_hash", "wage", "lifetime_spend"):
        assert banned not in text


def test_every_quarter_joins_to_dim_quarter():
    t = tables(json.loads(SRC.read_text(encoding="utf-8")))
    dim = {r["quarter"] for r in t["dim_quarter"]}
    for name, rows in t.items():
        for r in rows:
            if "quarter" in r:
                assert r["quarter"] in dim, name


def test_split_quarters_sum_to_100():
    t = tables(json.loads(SRC.read_text(encoding="utf-8")))
    by_q = {}
    for r in t["sales_share_by_channel"]:
        by_q[r["quarter"]] = by_q.get(r["quarter"], 0) + r["share_pct"]
    assert all(abs(v - 100) < 0.6 for v in by_q.values()), by_q
