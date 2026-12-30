"""Generate the README figure from the nominal short-step traces."""

import csv
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build"


def read_trace(direction):
    with (BUILD / f"data/micro_{direction}_00.csv").open() as handle:
        rows = [
            (float(r["t"]), float(r["x"]))
            for r in csv.DictReader(handle)
            if float(r["t"]) >= 0
        ]
    origin = rows[0][1]
    return [(t, 1000 * (x - origin)) for t, x in rows]


def point(t, x):
    return 90 + 160 * t, 250 - 3.1 * x


def render():
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460" role="img" aria-labelledby="title desc">
<title id="title">gpTARS MK1 fixed-sole simulation</title>
<desc id="desc">Forward and reverse torso displacement for three simulated short steps, in millimetres.</desc>
<rect width="1200" height="460" rx="20" fill="#f2f6fc"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#10233c">
<text x="44" y="62" font-size="38" font-weight="700" letter-spacing="-1">gpTARS <tspan fill="#175aff">MK1</tspan></text>
<text x="1152" y="58" font-size="17" text-anchor="end" letter-spacing="2">FIXED SOLE   /   SIMULATION</text>
<g font-size="17" fill="#495c77">"""
    ]
    for v in (40, 20, 0, -20, -40):
        y = point(0, v)[1]
        color = "#95a9c7" if v == 0 else "#d9e2ef"
        svg.append(
            f'<path d="M90 {y}H1050" stroke="{color}"/><text x="72" y="{y + 6}" text-anchor="end">{v}</text>'
        )
    for t in range(7):
        x = point(t, 0)[0]
        svg.append(
            f'<path d="M{x} 126V374" stroke="#d9e2ef"/><text x="{x}" y="408" text-anchor="middle">{t} s</text>'
        )
    svg.append('<text x="90" y="104">Travel (mm)</text></g>')
    for direction, color in [("walk", "#175aff"), ("reverse", "#203759")]:
        trace = read_trace(direction)
        sample = [r for r in trace if r[0] <= 6]
        path = " ".join("%.1f,%.1f" % point(t, x) for t, x in sample[::4])
        end = sample[-1][1]
        x, y = point(6, end)
        svg.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" points="{path}"/>'
        )
        svg.append(
            f'<circle cx="{x}" cy="{y:.1f}" r="6" fill="{color}"/><text x="1070" y="{y + 7:.1f}" fill="{color}" font-size="22" font-weight="bold">{end:+.1f}</text>'
        )
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    (BUILD / "trace.svg").write_text(render(), encoding="utf-8")
    print("build/trace.svg")
