"""Draw docs/capture_vs_channels.svg from data/processed/public_summary.json (percentages only).

Two panels on separate axes (never a dual axis): channel mix of payments, and new identifiable
guests per 100 non-DoorDash orders, by quarter.

    python -m src.retention.chart
"""
from __future__ import annotations

import json

from .ingest import ROOT

QUARTERS = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]  # full quarters only
# Stack order bottom -> top; colours from the validated categorical palette (adjacent pairs pass CVD checks).
CHANNELS = [("in_store", "In store / pickup", "#257de0"), ("own_delivery_phone", "Phone delivery", "#f2a600"),
            ("own_online", "Own online ordering", "#00b894"), ("doordash", "DoorDash", "#f47230")]
INK, INK2, GRID, BG = "#191919", "#666666", "#e4e7ea", "#ffffff"
EVENTS = [("2025Q4", "DoorDash connected to Toast"), ("2026Q1", "Online ordering launches")]


def qlabel(x: float, base: float, q: str) -> str:
    """Quarter on the first line; the year under each year's first quarter only."""
    year = f'<text class="s" x="{x:.1f}" y="{base + 32}" text-anchor="middle">{q[:4]}</text>' if q.endswith("Q1") else ""
    return f'<text class="s" x="{x:.1f}" y="{base + 17}" text-anchor="middle">{q[4:]}</text>' + year


def svg() -> str:
    d = json.loads((ROOT / "data" / "processed" / "public_summary.json").read_text(encoding="utf-8"))
    mix = d["channel_share_of_payments_pct"]
    cap = {x["quarter"]: x["value"] for x in d["new_guests_per_100_non_doordash_orders"]}
    W, H = 960, 445
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Left: share of payments recorded in Toast by channel each quarter from 2025 Q1 to 2026 Q3. DoorDash has run since 2023 but '
           f'appears in Toast only from 2025 Q4, at about 20% of payments; own online ordering grows to 14% as phone delivery falls. Right: new identifiable guests per 100 non-DoorDash orders falls '
           f'from {cap["2025Q1"]} in 2025 Q1 to about 11 from 2025 Q4 on.">',
           f'<rect width="{W}" height="{H}" fill="{BG}"/>',
           '<style>text{font-family:"Segoe UI",system-ui,-apple-system,sans-serif;fill:%s}.s{fill:%s;font-size:12px}'
           '.h{font-size:15px;font-weight:650}.v{font-size:12px;font-weight:600}</style>' % (INK, INK2)]

    # ---- left: 100% stacked bars
    x0, y0, pw, ph = 50, 70, 440, 280
    out.append(f'<text class="h" x="{x0 - 30}" y="30">How orders reached the store</text>')
    out.append(f'<text class="s" x="{x0 - 30}" y="50">Share of payments by channel. DoorDash recorded in Toast from Q4 2025</text>')
    for pctv in (0, 50, 100):
        y = y0 + ph - ph * pctv / 100
        out.append(f'<line x1="{x0}" x2="{x0 + pw}" y1="{y}" y2="{y}" stroke="{GRID}"/>')
        out.append(f'<text class="s" x="{x0 - 8}" y="{y + 4}" text-anchor="end">{pctv}%</text>')
    step = pw / len(QUARTERS); bw = step * 0.62
    for i, q in enumerate(QUARTERS):
        bx = x0 + i * step + (step - bw) / 2
        shares = mix[q]; total = sum(shares.get(c, 0) for c, _, _ in CHANNELS)
        top = y0 + ph
        for c, name, col in CHANNELS:
            v = shares.get(c, 0) / total * 100
            if v <= 0:
                continue
            h = ph * v / 100
            out.append(f'<rect x="{bx:.1f}" y="{top - h + 1:.1f}" width="{bw:.1f}" height="{max(h - 2, 0.5):.1f}" fill="{col}">'
                       f'<title>{q} · {name}: {shares.get(c, 0):.0f}%</title></rect>')
            if i == len(QUARTERS) - 1 and v >= 8:
                out.append(f'<text class="v" x="{bx + bw / 2:.1f}" y="{top - h / 2 + 4:.1f}" text-anchor="middle" '
                           f'style="fill:#fff">{shares.get(c, 0):.0f}%</text>')
            top -= h
        out.append(qlabel(bx + bw / 2, y0 + ph, q))
        if q == "2025Q4":  # DoorDash ran on a separate tablet before this; it was not missing, just unrecorded
            out.append(f'<line x1="{bx - (step - bw) / 2:.1f}" x2="{bx - (step - bw) / 2:.1f}" y1="{y0 - 4}" y2="{y0 + ph}" '
                       f'stroke="{INK2}" stroke-dasharray="3 4"/>')
    # legend
    lx = x0
    for c, name, col in CHANNELS:
        out.append(f'<rect x="{lx}" y="{y0 + ph + 46}" width="10" height="10" rx="2" fill="{col}"/>')
        out.append(f'<text class="s" x="{lx + 15}" y="{y0 + ph + 55}">{name}</text>')
        lx += 15 + len(name) * 6.6 + 18

    # ---- right: line
    x1, pw2 = 590, 330
    out.append(f'<text class="h" x="{x1 - 30}" y="30">New guests the store can reach again</text>')
    out.append(f'<text class="s" x="{x1 - 30}" y="50">New known guests per 100 non-DoorDash orders</text>')
    ymax = 25
    for v in (0, 10, 20):
        y = y0 + ph - ph * v / ymax
        out.append(f'<line x1="{x1}" x2="{x1 + pw2}" y1="{y}" y2="{y}" stroke="{GRID}"/>')
        out.append(f'<text class="s" x="{x1 - 8}" y="{y + 4}" text-anchor="end">{v}</text>')
    step2 = pw2 / len(QUARTERS)
    px = lambda i: x1 + i * step2 + step2 / 2
    py = lambda v: y0 + ph - ph * v / ymax
    for i, q in enumerate(QUARTERS):
        out.append(qlabel(px(i), y0 + ph, q))
    for q, label in EVENTS:
        i = QUARTERS.index(q); ex = px(i) - step2 / 2
        out.append(f'<line x1="{ex:.1f}" x2="{ex:.1f}" y1="{y0 - 4}" y2="{y0 + ph}" stroke="{INK2}" stroke-dasharray="3 4"/>')
    out.append(f'<text class="s" x="{px(3) - step2 / 2 - 6:.1f}" y="{y0 + 8}" text-anchor="end">DoorDash connected to Toast →</text>')
    out.append(f'<text class="s" x="{px(4) - step2 / 2 + 6:.1f}" y="{y0 + 26}">← Online ordering launches</text>')
    pts = " ".join(f"{px(i):.1f},{py(cap[q]):.1f}" for i, q in enumerate(QUARTERS))
    out.append(f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
    for i, q in enumerate(QUARTERS):
        out.append(f'<circle cx="{px(i):.1f}" cy="{py(cap[q]):.1f}" r="4.5" fill="{INK}" stroke="{BG}" stroke-width="2">'
                   f'<title>{q}: {cap[q]} per 100</title></circle>')
    for i in (0, len(QUARTERS) - 1):
        q = QUARTERS[i]
        out.append(f'<text class="v" x="{px(i):.1f}" y="{py(cap[q]) - 12:.1f}" text-anchor="middle">{cap[q]:.0f}</text>')
    out.append(f'<text class="s" x="{x1}" y="{y0 + ph + 55}">Full quarters only. Source: the store\'s Toast exports.</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    path = ROOT / "docs" / "capture_vs_channels.svg"
    path.write_text(svg(), encoding="utf-8")
    print(path)
