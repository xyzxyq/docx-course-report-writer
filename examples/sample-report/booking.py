"""Small, reproducible interval examples. All times count minutes from midnight."""


def overlap_minutes(start, end, booked_start, booked_end):
    if start >= end or booked_start >= booked_end:
        raise ValueError("时间区间无效")
    return max(0, min(end, booked_end) - max(start, booked_start))


if __name__ == "__main__":
    cases = [(540, 600, 0), (570, 630, 30), (660, 720, 0),
             (600, 660, 60), (615, 645, 30), (570, 690, 60), (600, 600, None)]
    for start, end, expected in cases:
        try:
            minutes = overlap_minutes(start, end, 600, 660)
        except ValueError:
            minutes = None
        if minutes != expected:
            raise AssertionError((start, end, minutes, expected))
        print(start, end, minutes if minutes is not None else "invalid")
