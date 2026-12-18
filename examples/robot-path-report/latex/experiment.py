"""Two specified polylines against closed axis-aligned rectangles, in metres."""
import csv
from math import dist, hypot, isclose
from pathlib import Path

from projection import point_to_segment

BOXES = [(2, .3, 6, 1.4), (2, -1.4, 6, -.3)]
ROUTES = {"直行": [(0, 0), (8, 0)], "绕行": [(0, 0), (1.5, 2.6), (6.5, 2.6), (8, 0)]}
EPSILON = 1e-9


def clearance(a, b, box):
    x0, y0, x1, y1 = box
    lo, hi = 0., 1.
    for start, end, low, high in zip(a, b, box[:2], box[2:]):
        if start == end:
            if not low <= start <= high:
                break
        else:
            t0, t1 = sorted(((low - start) / (end - start), (high - start) / (end - start)))
            lo, hi = max(lo, t0), min(hi, t1)
            if lo > hi:
                break
    else:
        return 0.
    endpoints = [hypot(max(x0-x, 0, x-x1), max(y0-y, 0, y-y1)) for x, y in (a, b)]
    corners = [point_to_segment((x, y), a, b) for x in (x0, x1) for y in (y0, y1)]
    return min(*endpoints, *corners)


def evaluate(path):
    edges = list(zip(path, path[1:]))
    length = sum(dist(a, b) for a, b in edges)
    return length, min(clearance(a, b, box) for a, b in edges for box in BOXES)


def main():
    assert clearance((3, 0), (3, 2), BOXES[0]) == 0
    assert clearance((2, .3), (2, .3), BOXES[0]) == 0
    assert isclose(point_to_segment((3, 4), (0, 0), (0, 0)), 5)
    assert isclose(point_to_segment((-1, 0), (0, 0), (8, 0)), 1)
    assert isclose(evaluate(ROUTES["直行"])[1], .3)
    assert isclose(evaluate(ROUTES["绕行"])[1], 3.1 / hypot(1.5, 2.6))
    rows = []
    for name, route in ROUTES.items():
        length, gap = evaluate(route)
        for r in (0., .29, .30, .50):
            margin = gap - r
            rows.append([name, f"{r:.2f}", f"{length:.3f}", f"{gap:.3f}",
                         f"{margin:.3f}", "可通行" if margin > EPSILON else "碰撞"])
    assert [r[-1] for r in rows] == ["可通行"] * 2 + ["碰撞"] * 2 + ["可通行"] * 4
    root = Path(__file__).parent
    with (root / "results.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([["路径", "半径/m", "长度/m", "最小中心距/m", "净间隙/m", "判定"], *rows])
    with (root / "results.tex").open("w", encoding="utf-8") as f:
        for i, row in enumerate(rows):
            if i == 4:
                print(r"\addlinespace[3pt]", file=f)
            print(" & ".join(row) + r" \\", file=f)


if __name__ == "__main__":
    main()
