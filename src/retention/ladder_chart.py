"""Draw docs/visit_ladder.svg: of 100 first-time guests, how many reach each visit (shares only).

Columns are this store's measured ladder; hollow markers show the path implied by a widely repeated
industry rule of thumb (Jon Taffer, 2017, no published source) for comparison on the same scale.

    python -m src.retention.ladder_chart
"""
from __future__ import annotations

import json

from .ingest import ROOT

BAR, INK, INK2, GRID, BG = "#257de0", "#191919", "#666666", "#e4e7ea", "#ffffff"


def svg() -> str:
    d = json.loads((ROOT / "data" / "processed" / "public_summary.json").read_text(encoding="utf-8"))["visit_ladder"]
    reach, rates, taffer = d["reach_visit_per_100"], d["return_rate_pct"], d["taffer_rule_of_thumb_pct"]
    implied = [100.0]
    for t in taffer:
        implied.append(implied[-1] * t / 100)  # visits 1-4 implied by the rule of thumb

    W, H = 760, 430
    x0, y0, pw, ph = 80, 100, 640, 230
    n = len(reach)
    step = pw / n
    bw = step * 0.56
    cx = lambda i: x0 + i * step + step / 2
    py = lambda v: y0 + ph - ph * v / 100

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Of 100 first-time identified guests, {reach[1]:.0f} come back for a second visit, {reach[2]:.0f} a third, '
           f'{reach[3]:.0f} a fourth and {reach[5]:.0f} a sixth. The chance of returning rises with each visit: '
           f'{", ".join(str(r) + "%" for r in rates)}. A common rule of thumb implies {implied[2]:.0f} reach a third visit; this store sees {reach[2]:.0f}.">',
           f'<rect width="{W}" height="{H}" fill="{BG}"/>',
           '<style>text{font-family:"Segoe UI",system-ui,-apple-system,sans-serif;fill:%s}.s{fill:%s;font-size:12px}'
           '.h{font-size:16px;font-weight:650}.v{font-size:13px;font-weight:650}.r{font-size:12px;font-weight:600}</style>' % (INK, INK2),
           f'<text class="h" x="20" y="30">Of 100 first-time guests, how many come back?</text>',
           f'<text class="s" x="20" y="50">Identified guests first seen before June 2025, so all have had 18+ months to return '
           f'({d["people"]:,} people).</text>',
           f'<text class="s" x="20" y="66">Each visit makes the next more likely; the first return is the hardest.</text>']

    for v in (0, 50, 100):
        out.append(f'<line x1="{x0}" x2="{x0 + pw}" y1="{py(v)}" y2="{py(v)}" stroke="{GRID}"/>')
        out.append(f'<text class="s" x="{x0 - 8}" y="{py(v) + 4}" text-anchor="end">{v}</text>')

    for i, v in enumerate(reach):
        h = ph * v / 100
        out.append(f'<path d="M{cx(i) - bw / 2:.1f},{y0 + ph:.1f} V{y0 + ph - h + 4:.1f} q0,-4 4,-4 H{cx(i) + bw / 2 - 4:.1f} '
                   f'q4,0 4,4 V{y0 + ph:.1f} Z" fill="{BAR}"><title>Visit {i + 1}: {v:.0f} of 100</title></path>')
        lift = 8 if i == 0 or i >= len(implied) else 8 + max(0, ph * (implied[i] - v) / 100) + 8  # clear the marker
        out.append(f'<text class="v" x="{cx(i):.1f}" y="{y0 + ph - h - lift:.1f}" text-anchor="middle">{v:.0f}</text>')
        label = f"{i + 1}st" if i == 0 else f"{i + 1}nd" if i == 1 else f"{i + 1}rd" if i == 2 else f"{i + 1}th"
        out.append(f'<text class="s" x="{cx(i):.1f}" y="{y0 + ph + 18}" text-anchor="middle">{label} visit</text>')

    # return rate between each pair of columns
    out.append(f'<text class="s" x="{x0 - 8}" y="{y0 + ph + 48}" text-anchor="end">Came back</text>')
    for i, r in enumerate(rates):
        x = x0 + (i + 1) * step
        out.append(f'<text class="r" x="{x:.1f}" y="{y0 + ph + 48}" text-anchor="middle">→ {r}%</text>')

    # rule-of-thumb markers (hollow, same scale)
    for i, v in enumerate(implied[1:], start=1):
        out.append(f'<circle cx="{cx(i):.1f}" cy="{py(v):.1f}" r="5.5" fill="{BG}" stroke="{INK}" stroke-width="2">'
                   f'<title>Rule of thumb, visit {i + 1}: {v:.0f} of 100</title></circle>')

    # callout on the first step
    out.append(f'<text class="s" x="{cx(1) + bw / 2 + 10:.1f}" y="{py(reach[1]) - 30:.1f}">60 of 100 never come back.</text>')
    out.append(f'<text class="s" x="{cx(1) + bw / 2 + 10:.1f}" y="{py(reach[1]) - 14:.1f}">That first return is the step to work on.</text>')

    # legend
    ly = H - 22
    out.append(f'<rect x="20" y="{ly - 9}" width="10" height="10" rx="2" fill="{BAR}"/>')
    out.append(f'<text class="s" x="35" y="{ly}">This store, measured (Toast Guestbook)</text>')
    out.append(f'<circle cx="310" cy="{ly - 4}" r="5" fill="{BG}" stroke="{INK}" stroke-width="2"/>')
    out.append(f'<text class="s" x="321" y="{ly}">Industry rule of thumb: 40%, 42%, 70% (Jon Taffer, 2017; no published source)</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    path = ROOT / "docs" / "visit_ladder.svg"
    path.write_text(svg(), encoding="utf-8")
    print(path)
