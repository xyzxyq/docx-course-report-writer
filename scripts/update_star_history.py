"""Validate the official SVG and aggregate GitHub star timestamps without user data."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

SHANGHAI = timezone(timedelta(hours=8))
SVG = "{http://www.w3.org/2000/svg}"


def update(directory: Path, repo: str, chart: bytes, dates, total: int) -> None:
    root = ET.fromstring(chart)
    labels = {"".join(node.itertext()).strip().casefold() for node in root.iter(SVG + "text")}
    if root.tag != SVG + "svg" or repo.casefold() not in labels or "github stars" not in labels:
        raise ValueError("Unexpected Star History response")
    if not any(element.get("d") for element in root.iter(SVG + "path")):
        raise ValueError("Chart contains no path")
    counts = Counter()
    for line in dates:
        stamp = datetime.strptime(line.strip(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        counts[stamp.astimezone(SHANGHAI).date().isoformat()] += 1
    if sum(counts.values()) != total:
        raise ValueError("Incomplete or changing stargazer list. Retry with a fresh snapshot.")
    daily = []
    cumulative = 0
    for day, count in sorted(counts.items()):
        cumulative += count
        daily.append({"date": day, "cumulative_current_stars": cumulative})
    snapshot = {
        "repository": repo,
        "timezone": "Asia/Shanghai",
        "source": "GitHub REST stargazers with application/vnd.github.star+json",
        "scope": "Current stargazers grouped by starred_at, excluding removed stars. Timestamp changes only when snapshot data changes.",
        "current_stars": total,
        "daily": daily,
    }
    path = directory / "star-history.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    previous.pop("retrieved_at", None)
    if previous != snapshot:
        snapshot["retrieved_at"] = datetime.now(SHANGHAI).isoformat(timespec="seconds")
        path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    (directory / "star-history.svg").write_bytes(chart)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("svg", type=Path)
    parser.add_argument("total", type=int)
    args = parser.parse_args()
    update(Path("docs"), args.repository, args.svg.read_bytes(), sys.stdin, args.total)
