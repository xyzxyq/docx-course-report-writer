"""Render the eight displayed geometric cases in latex/results.csv to an editable SVG."""
import csv
from pathlib import Path
import sys


def draw(data):
    radii = ["0.00", "0.29", "0.30", "0.50"]
    values = {(r["半径/m"], r["路径"]): float(r["净间隙/m"]) for r in data}
    if len(data) != 8 or set(values) != {(r, route) for r in radii for route in ("直行", "绕行")}:
        raise ValueError("Expected exactly four radii and two routes")
    lengths = []
    for name in ("直行", "绕行"):
        measured = {float(r["长度/m"]) for r in data if r["路径"] == name}
        if len(measured) != 1 or not 0 < min(measured) < float("inf"):
            raise ValueError(f"{name} must have one positive finite route length")
        lengths.append(f"{measured.pop():.3f} m")
    ink, muted, blue, orange = "#172e45", "#486179", "#006f78", "#af441f"
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="456pt" height="201pt" viewBox="0 0 456 201">',
           '<title>直行和绕行的最小净间隙，接触即判碰撞</title>',
           '<rect width="456" height="201" fill="white"/>',
           '<g font-family="Arial, Noto Sans SC, PingFang SC, sans-serif" font-size="10.5">']

    def label(x, y, text, color=ink, bold=False, anchor="middle"):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                   f'font-weight="{700 if bold else 400}">{text}</text>')

    def x(v):
        if not -0.25 <= v <= 1.1:
            raise ValueError("Value outside this plot's scale")
        return 130 + 200 * v

    label(36, 19, "半径 (m)", bold=True)
    label(215, 19, "最小净间隙 (m)", bold=True)
    out.append(f'<circle cx="363" cy="15" r="3.7" fill="{orange}"/>')
    out.append(f'<rect x="406" y="11" width="8" height="8" fill="{blue}"/>')
    label(382, 19, "直行", orange, True)
    label(429, 19, "绕行", blue, True)
    out.append(f'<rect x="80" y="30" width="{x(0)-80}" height="124" fill="#fff1e8"/>')
    for tick in (-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1):
        color = ink if tick == 0 else "#cedbe3"
        out.append(f'<line id="tick-{tick}" x1="{x(tick)}" x2="{x(tick)}" y1="30" y2="154" '
                   f'stroke="{color}" stroke-width="{1.2 if tick == 0 else 0.6}"/>')
        label(x(tick), 169, f"{tick:.1f}".replace("-", "−"), color=muted, bold=not tick)
    for i, radius in enumerate(radii):
        y = 45 + i * 31
        a, b = (values[radius, route] for route in ("直行", "绕行"))
        label(36, y + 3.6, radius, bold=a == 0)
        out.extend([f'<g id="radius-{radius}">',
                    f'<line x1="{x(a)}" x2="{x(b)}" y1="{y}" y2="{y}" stroke="#9db6c3" stroke-width="2"/>',
                    f'<circle id="direct-{radius}" cx="{x(a)}" cy="{y}" r="4.2" fill="{orange}"/>',
                    f'<rect id="detour-{radius}" x="{x(b)-4}" y="{y-4}" width="8" height="8" fill="{blue}"/>'])
        label(394, y + 3.6, f"{a:.3f}".replace("-", "−"), orange, True, "end")
        label(441, y + 3.6, f"{b:.3f}", blue, True, "end")
        out.append("</g>")
    label(15, 191, "净间隙 ≤ 0 表示接触或重叠。", muted, anchor="start")
    label(441, 191, "两条路径分别长 " + " / ".join(lengths), muted, anchor="end")
    return "\n".join(out + ["</g></svg>"]) + "\n"


if __name__ == "__main__":
    with (Path(__file__).parent / "latex/results.csv").open(encoding="utf-8-sig") as f:
        sys.stdout.buffer.write(draw(list(csv.DictReader(f))).encode())
