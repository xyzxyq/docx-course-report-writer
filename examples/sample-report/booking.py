"""Small, reproducible interval examples. All times count minutes from midnight."""


def overlap_minutes(start, end, booked_start, booked_end):
    if start >= end or booked_start >= booked_end:
        raise ValueError("时间区间无效")
    return max(0, min(end, booked_end) - max(start, booked_start))


def results():
    cases = [(540, 600, 0, "结束时刻相接"), (570, 630, 30, "部分相交"), (660, 720, 0, "开始时刻相接"),
             (600, 660, 60, "完全重合"), (615, 645, 30, "申请被包含"),
             (570, 690, 60, "申请覆盖原时段"), (600, 600, None, "零时长")]
    yield ["申请时段", "与已有预约的关系", "重叠时长", "判定结果"]
    for start, end, expected, relation in cases:
        try:
            minutes = overlap_minutes(start, end, 600, 660)
        except ValueError:
            minutes = None
        if minutes != expected:
            raise AssertionError((start, end, minutes, expected))
        interval = f"{start // 60:02}:{start % 60:02} 至 {end // 60:02}:{end % 60:02}"
        duration = "不适用" if minutes is None else f"{minutes} 分钟"
        decision = "输入无效" if minutes is None else "冲突" if minutes else "可预约"
        yield [interval, relation, duration, decision]


if __name__ == "__main__":
    import csv
    import sys

    sys.stdout.reconfigure(encoding="utf-8", newline="")
    csv.writer(sys.stdout, lineterminator="\n").writerows(results())
