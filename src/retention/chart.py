"""Draw docs/capture_vs_channels.svg from data/processed/public_summary.json (percentages and indexes only).

Two panels on separate axes (never a dual axis): where sales came from by quarter (store ledger plus
Toast), and new identifiable guests indexed two ways (per in-house order, per in-house sales).

    python -m src.retention.chart
"""
from __future__ import annotations

import json

from .ingest import ROOT

QUARTERS = ["2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]  # full quarters only
# Stack order bottom -> top; colours from the validated categorical palette (adjacent pairs pass CVD checks).
CHANNELS = [("in_store", "Walk-in / pickup", "#257de0"), ("own_delivery_phone", "Phone delivery", "#f2a600"),
            ("online_pickup", "Online pickup", "#00b894"), ("online_delivery", "Online delivery", "#6a4ce2"),
            ("doordash", "DoorDash", "#f47230")]
INK, INK2, GRID, BG = "#191919", "#666666", "#e4e7ea", "#ffffff"
LINES = [("per_in_house_sales", "per $ of in-house sales", INK, ""),
         ("per_in_house_order", "per in-house order", INK2, "5 4")]


def qlabel(x: float, base: float, q: str) -> str:
    """Quarter on the first line; the year under each year's first quarter only."""
    year = f'<text class="s" x="{x:.1f}" y="{base + 32}" text-anchor="middle">{q[:4]}</text>' if q.endswith("Q1") else ""
    return f'<text class="s" x="{x:.1f}" y="{base + 17}" text-anchor="middle">{q[4:]}</text>' + year


def svg() -> str:
    d = json.loads((ROOT / "data" / "processed" / "public_summary.json").read_text(encoding="utf-8"))
    mix = d["sales_share_by_quarter_pct"]
    cap = d["capture_index"]["by_quarter"]
    last = QUARTERS[-1]
    W, H = 960, 465
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Left: share of sales by channel each quarter from 2025 Q1 to 2026 Q3. DoorDash rises from about 20 to '
           f'{mix[last]["doordash"]:.0f}% of sales; online pickup reaches {mix[last]["online_pickup"]:.0f}% and online delivery '
           f'{mix[last]["online_delivery"]:.0f}% as phone delivery and walk-in pickup shrink. Right: new identifiable guests, indexed to mid-2025 = 100, fall to about '
           f'{cap[last]["per_in_house_sales"]} per dollar of in-house sales and {cap[last]["per_in_house_order"]} per in-house order.">',
           f'<rect width="{W}" height="{H}" fill="{BG}"/>',
           '<style>text{font-family:"Segoe UI",system-ui,-apple-system,sans-serif;fill:%s}.s{fill:%s;font-size:12px}'
           '.h{font-size:15px;font-weight:650}.v{font-size:12px;font-weight:600}</style>' % (INK, INK2)]

    # ---- left: 100% stacked bars
    x0, y0, pw, ph = 50, 70, 440, 280
    out.append(f'<text class="h" x="{x0 - 30}" y="30">Where sales came from</text>')
    out.append(f'<text class="s" x="{x0 - 30}" y="50">Share of sales by channel (store ledger + Toast)</text>')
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
                       f'<title>{q} · {name}: {shares.get(c, 0):.0f}% of sales</title></rect>')
            if i in (0, len(QUARTERS) - 1) and v >= 8:
                out.append(f'<text class="v" x="{bx + bw / 2:.1f}" y="{top - h / 2 + 4:.1f}" text-anchor="middle" '
                           f'style="fill:#fff">{shares.get(c, 0):.0f}%</text>')
            top -= h
        out.append(qlabel(bx + bw / 2, y0 + ph, q))
    for j, (c, name, col) in enumerate(CHANNELS):  # two legend rows, three items then two
        lx, ly = x0 + (j % 3) * 150, y0 + ph + 46 + (j // 3) * 20
        out.append(f'<rect x="{lx}" y="{ly}" width="10" height="10" rx="2" fill="{col}"/>')
        out.append(f'<text class="s" x="{lx + 15}" y="{ly + 9}">{name}</text>')

    # ---- right: two indexed lines on one scale (same unit: index, mid-2025 = 100)
    x1, pw2 = 590, 300
    out.append(f'<text class="h" x="{x1 - 30}" y="30">New guests the store can reach again</text>')
    out.append(f'<text class="s" x="{x1 - 30}" y="50">New identifiable guests, index (mid-2025 = 100)</text>')
    ymax = 130
    for v in (0, 50, 100):
        y = y0 + ph - ph * v / ymax
        out.append(f'<line x1="{x1}" x2="{x1 + pw2}" y1="{y}" y2="{y}" stroke="{GRID if v != 100 else "#c4c9ce"}"/>')
        out.append(f'<text class="s" x="{x1 - 8}" y="{y + 4}" text-anchor="end">{v}</text>')
    step2 = pw2 / len(QUARTERS)
    px = lambda i: x1 + i * step2 + step2 / 2
    py = lambda v: y0 + ph - ph * v / ymax
    for i, q in enumerate(QUARTERS):
        out.append(qlabel(px(i), y0 + ph, q))
    ex = px(QUARTERS.index("2026Q1")) - step2 / 2
    out.append(f'<line x1="{ex:.1f}" x2="{ex:.1f}" y1="{y0 - 4}" y2="{y0 + ph}" stroke="{INK2}" stroke-dasharray="3 4"/>')
    out.append(f'<text class="s" x="{ex + 6:.1f}" y="{y0 + 8}">Online ordering launches</text>')
    for key, label, col, dash in LINES:
        pts = " ".join(f"{px(i):.1f},{py(cap[q][key]):.1f}" for i, q in enumerate(QUARTERS))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"'
                   + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
        for i, q in enumerate(QUARTERS):
            out.append(f'<circle cx="{px(i):.1f}" cy="{py(cap[q][key]):.1f}" r="4.5" fill="{col}" stroke="{BG}" stroke-width="2">'
                       f'<title>{q}: {cap[q][key]} {label}</title></circle>')
        v = cap[last][key]
        out.append(f'<text class="v" x="{px(len(QUARTERS) - 1) + 10:.1f}" y="{py(v) + 4:.1f}">{v}</text>')
    # direct series labels, placed in the open space next to each line
    for key, label, col, dash in LINES:
        v = cap["2026Q2"][key]
        dy = -24 if key == "per_in_house_sales" else 22
        out.append(f'<text class="s" x="{px(5):.1f}" y="{py(v) + dy:.1f}" text-anchor="middle" style="fill:{col}">{label}</text>')
    out.append(f'<text class="s" x="{x1}" y="{y0 + ph + 55}">Full quarters only. Source: the store\'s Toast exports and sales ledger.</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    path = ROOT / "docs" / "capture_vs_channels.svg"
    path.write_text(svg(), encoding="utf-8")
    print(path)
