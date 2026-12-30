"""Convert verified figure/table references in plain Chinese prose to Typst."""
from __future__ import annotations

import re
from typing import Mapping

# Exclude compound words, measurements and prefixes of longer numbers.
REFERENCE = re.compile(
    r"((?<![原样插截绘制视构意地底线饼柱条曲点布状像草简程])图|(?<![填报代发])表)"
    r"[ \t\u00a0\u3000]*([1-9]\d*(?:[.-]\d+)*)(?!\d|[.-]\d|[ \t]*(?:[°℃%％]|度))"
)


def typst_refs(text: str, labels: Mapping[str, str]) -> str:
    """Pass only prose, never captions/code. Map '图1', '表2.1' to existing labels."""
    def replace(match):
        label = labels.get("".join(match.groups()))
        if not label or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]*", label):
            return match.group()
        return f"#ref(<{label}>)"

    return REFERENCE.sub(replace, text)
