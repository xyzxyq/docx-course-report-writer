"""Freeze a rendered PDF and its selectable text as a private review version."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

HEADING = re.compile(r"^(?:第[〇一二三四五六七八九十百\d]+[章节]|\d+(?:\.\d+){1,3}\s+\D|摘要$|参考文献$)")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def internal_links(page):
    """Export only in-document destinations, never PDF actions or URLs."""
    doc = page.parent
    w, h = page.rect.width, page.rect.height
    links = []
    link = page.first_link
    while link:
        current, link = link, link.next
        try:
            uri = current.uri
            if not uri or not uri.startswith("#") or current.is_external:
                continue
            # Both rect and resolve_link use displayed coordinates, including rotation.
            box = current.rect & page.rect
            target, x, y = doc.resolve_link(uri)
            if box.is_empty or not 0 <= target < doc.page_count:
                continue
            dest = doc[target].rect
            if min(dest.width, dest.height) < 1:
                continue
            x = min(1, max(0, x / dest.width)) if math.isfinite(x) else .5
            y = min(1, max(0, y / dest.height)) if math.isfinite(y) else 0
            area = [round(v, 7) for v in (box.x0/w, box.y0/h, box.width/w, box.height/h)]
            links.append([area, target + 1, round(x, 7), round(y, 7)])
        except (RuntimeError, ValueError, TypeError, IndexError):
            continue  # A broken destination must not prevent reading the rest of the PDF.
    return sorted(links, key=lambda item: (item[0][1], item[0][0]))


def page_data(page, directory, number, section, toc):
    import pymupdf as fitz

    w, h = page.rect.width, page.rect.height
    if min(w, h) < 1:
        raise ValueError(f"第 {number} 页没有有效页面尺寸")
    for tag, scale in (("page", min(2.6, 2400 / max(w, h))), ("thumb", 320 / max(w, h))):
        page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(
            str(directory / f"{tag}-{number}.png")
        )

    def bounds(coords):
        box = fitz.Rect(coords) * page.rotation_matrix & page.rect
        return [round(x, 7) for x in (box.x0/w, box.y0/h, box.width/w, box.height/h)]

    lines = []
    anchors = []
    # Text boxes are relative to the *displayed* page, including its rotation.
    data = page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES, sort=True)
    for block in data["blocks"]:
        if block["type"] != 0:
            continue
        runs = []
        # A fallback CJK font can put parts of one title on separate PDF baselines.
        rows = block["lines"]
        same_row = (len(rows) > 1 and all(line["dir"] == (1, 0) for line in rows)
                    and max(line["bbox"][1] for line in rows) < min(line["bbox"][3] for line in rows))
        if same_row:
            rows = sorted(rows, key=lambda line: line["bbox"][0])
        last_right = None
        for line in rows:
            text = "".join(span["text"] for span in line["spans"])
            box = bounds(line["bbox"])
            if not text.strip() or min(box[2:]) <= 0:
                continue
            a, b = line["dir"]
            lines.append([box, text, round(page.rotation + math.degrees(
                math.atan2(b, a))) % 360])
            if same_row and runs and abs(line["bbox"][0] - last_right) < 1:
                runs[-1] += text.strip()
            else:
                runs.append(text.strip())
            last_right = line["bbox"][2]
        text = " ".join(runs)
        if not text:
            continue
        box = bounds(block["bbox"])
        heading = len(text) < 90 and HEADING.match(text)
        if heading:
            section = text
            if not toc["native"]:
                toc["items"].append([number, box[1], text, int(text[0].isdigit())])
        anchor = {"text": text[:4000], "box": box, "section": section}
        # Some exporters split Chinese paragraphs into one PDF block per line.
        if anchors and not heading and len(runs) == 1 and not page.rotation:
            prev = anchors[-1]
            x, y, width, height = prev["box"]
            left, top, bw, bh = box
            if (not HEADING.match(prev["text"]) and not prev["text"].endswith(("。", "！", "？"))
                    and width > .52 and left <= x + .01 and abs(left-x) < .09
                    and -.002 <= top-y-height < min(.017, bh * .81)
                    and len(prev["text"]) + len(text) < 4000):
                prev["text"] += (" " if prev["text"][-1].isascii() and text[0].isascii() else "") + text
                prev["box"] = [min(left, x), y, max(x+width, left+bw)-min(left, x), top+bh-y]
                continue
        anchors.append(anchor)
    for n, item in enumerate(anchors):
        item["id"] = f"{number}.{n+1}"
    for item in toc["items"]:
        if item[0] == number and item[1] is None:
            target = "".join(item[2].split())
            item[1] = next((r["box"][1] for r in anchors if "".join(r["text"].split()) == target), 0)
    return {"w": w, "h": h, "lines": lines, "blocks": anchors, "links": internal_links(page),
            "image": digest(directory / f"page-{number}.png")}, section


def snapshot(session: Path, pdf: Path, source: Path | None, *, render=True):
    """Keep incomplete renders unreachable until the SQLite transaction commits."""
    try:
        import pymupdf as fitz
    except ImportError as exc:
        raise ValueError("导出或审阅需要 PyMuPDF，请在当前 Python 环境安装 PyMuPDF") from exc

    if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
        raise ValueError("需要真实导出的 PDF 文件")
    if source is not None and not source.is_file():
        raise ValueError("可编辑源文件不存在")
    directory = Path(tempfile.mkdtemp(prefix="version-", dir=session))
    try:
        original = directory / "report.pdf"
        shutil.copyfile(pdf, original)
        pages = []
        with fitz.open(original) as doc:
            if doc.needs_pass or not doc.is_pdf or not doc.page_count:
                raise ValueError("预览需要可打开、未加密、至少有一页的 PDF")
            count = doc.page_count
            if render:
                bookmarks = [[page, None, title, level-1] for level, title, page in doc.get_toc()
                             if 1 <= page <= count]
                toc = {"native": bool(bookmarks), "items": bookmarks}
                section = ""
                for number, page in enumerate(doc, 1):
                    item, section = page_data(page, directory, number, section, toc)
                    pages.append(item)
                data = {"pages": pages, "outline": toc["items"]}
                (directory / "pages.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return {"dir": directory.name, "count": count, "sha": digest(original),
                "pdf": str(pdf.resolve()), "source": str(source.resolve()) if source else None,
                "source_sha": digest(source) if source else None}
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise


def manifest(session, version):
    return json.loads((session / version["dir"] / "pages.json").read_text(encoding="utf-8"))


def changes(session, before, after):
    """Show changed PDF text only. Pagination and image checks remain separate."""
    from difflib import SequenceMatcher

    def blocks(version):
        for n, page in enumerate(manifest(session, version)["pages"], 1):
            for item in page["blocks"]:
                text = item["text"].strip()
                if not text.isdigit() or .1 < item["box"][1] < .9:
                    yield (n, item)
    old, new = list(blocks(before)), list(blocks(after))
    matcher = SequenceMatcher(None, *[["".join(r["text"].split()) for _, r in group]
                                      for group in (old, new)])
    diff = []
    for op, i, j, a, b in matcher.get_opcodes():
        if op == "equal":
            continue
        for group, start, end, side in ((old, i, j, "before"), (new, a, b, "after")):
            for n, item in group[start:end]:
                diff.append({"page": n, "side": side, **item})
    return diff
