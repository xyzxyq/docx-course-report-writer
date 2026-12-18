from math import hypot


def point_to_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    x, y = p[0] - a[0], p[1] - a[1]
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return hypot(x, y)
    # 将投影限制在线段内，越界时取最近的端点
    t = min(1.0, max(0.0, (x * dx + y * dy) / length_sq))
    return hypot(x - t * dx, y - t * dy)
