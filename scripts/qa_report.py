"""Plan a rubric or check its evidence anchors in a built DOCX or PDF."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re


def compact(text):
    return re.sub(r"\s+", "", text).replace("−", "-")


def report_blocks(path):
    """Yield (heading, text). Headings and TOC entries cannot satisfy body checks."""
    if path.suffix.lower() == ".docx":
        from docx import Document
        from docx.table import Table

        for block in Document(path).iter_inner_content():
            if isinstance(block, Table):
                if not block._tbl.xpath('./w:tblPr/w:tblCaption[@w:val="ReportCoverMetadata" or @w:val="ReportCodeBlock"]'):
                    for row in block.rows:
                        yield False, "\t".join(cell.text for cell in row.cells)
            else:
                style = block.style.name.lower() if block.style else ""
                if not style.startswith("toc"):
                    yield style.startswith("heading "), block.text
    elif path.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        with pdfium.PdfDocument(path) as pdf:
            titles = {}
            for bookmark in pdf.get_toc():
                dest = bookmark.get_dest()
                if dest is not None:
                    titles.setdefault(dest.get_index(), set()).add(compact(bookmark.get_title()))
            for i, page in enumerate(pdf):
                text = page.get_textpage()
                try:
                    for line in text.get_text_range().splitlines():
                        title = compact(line)
                        bare = re.sub(r"^(第[一二三四五六七八九十百\d]+章|\d+(?:\.\d+)*)", "", title)
                        yield bool({title, bare} & titles.get(i, set())), line
                finally:
                    text.close()
                    page.close()
    else:
        raise ValueError("Expected .docx or .pdf")


def sections(path):
    result = {}
    current = []
    for heading, text in report_blocks(path):
        if heading:
            current = []
            result.setdefault(compact(text), []).append(current)
        else:
            current.append(text)
    return result


def required(item, name):
    if not isinstance(item, dict):
        raise ValueError(f"需要含 {name} 的对象")
    value = item.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"需要非空字段 {name}")
    return value.strip()


def plan(record):
    rows = record["rubric"]
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("rubric 必须包含至少一项")
    budget = record.get("body_budget")
    if budget is not None and (type(budget) is not int or budget <= 0):
        raise ValueError("正文目标字数须为正整数")
    weighted = any("weight" in r for r in rows)
    weights = [r.get("weight") for r in rows]
    if weighted and not all(type(w) is int and w > 0 for w in weights):
        raise ValueError("权重应全部填写正整数，未给出权重时全部省略")
    result = []
    cumulative = allocated = 0
    for row in rows:
        entry = {name: required(row, name) for name in ("item", "section", "review")}
        if weighted and budget:
            cumulative += row["weight"]
            limit = round(budget * cumulative / sum(weights))
            entry["suggested_chars"] = limit - allocated
            allocated = limit
        result.append(entry)
    if len({r["item"] for r in result}) != len(result):
        raise ValueError("评分项名称重复")
    return result


def section(blocks, title):
    hits = blocks.get(compact(title), [])
    if len(hits) != 1:
        raise ValueError(f"需唯一定位标题「{title}」，实际命中 {len(hits)} 处。检查标题样式或 PDF 大纲。")
    return hits[0]


def check_table(spec, root, blocks, docx):
    """Match displayed rows by key, independently of their position in the CSV."""
    source = root / required(spec, "source")
    if source.suffix.lower() != ".csv":
        raise ValueError("结果表仅接受 CSV")
    keys = spec["key"]
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        if not fields or len(set(fields)) != len(fields) or not all(f.strip() for f in fields):
            raise ValueError("CSV 表头缺失或重复")
        if not isinstance(keys, list) or not keys or not all(k in fields for k in keys):
            raise ValueError(f"CSV 键无效 {keys}")
        rows = {}
        for row in reader:
            if None in row or not all(v and v.strip() for v in row.values()):
                raise ValueError(f"CSV 行 {reader.line_num} 缺值或列数异常")
            key = tuple(row[k] for k in keys)
            if key in rows:
                raise ValueError(f"CSV 键重复 {key}")
            rows[key] = row
    if not rows:
        raise ValueError("结果表为空")
    title = required(spec, "section")
    lines = section(blocks, title)
    header = spec.get("header", fields)
    if (not isinstance(header, list) or len(header) != len(fields) or
            not all(isinstance(h, str) and h.strip() for h in header)):
        raise ValueError("表头映射与 CSV 列数不符")

    def line_key(line):
        if docx:
            return tuple(map(compact, line.split("\t")))
        # Keep PDF separators so that "1 23" cannot pass for "12 3".
        return " ".join(line.replace("−", "-").split())

    visible = [line_key(line) for line in lines]
    headings = line_key("\t".join(header))
    if visible.count(headings) != 1:
        raise ValueError(f"{title} · 无法唯一定位表头，请核对单位与列顺序")
    start = visible.index(headings) + 1
    actual = visible[start:start + len(rows)]
    failures = []
    if docx and len(visible) > start + len(rows) and len(visible[start + len(rows)]) == len(fields) > 1:
        failures.append(f"{title} · 表中存在 CSV 未列出的附加行")
    for key, row in rows.items():
        expected = line_key("\t".join(row.values()))
        if actual.count(expected) != 1 or visible.count(expected) != 1:
            failures.append(f"{title} · {' / '.join(key)} · 应有唯一一行 {' | '.join(row.values())}")
    for claim in spec.get("claims", []):
        key = tuple(claim["row"])
        text = required(claim, "text")
        if key not in rows or claim["column"] not in fields or text.count("{value}") != 1:
            raise ValueError(f"无效的正文核对项 {key}")
        phrase = text.replace("{value}", rows[key][claim["column"]])
        body = "".join(section(blocks, claim["section"]))
        if compact(phrase) not in compact(body):
            failures.append(f'{claim["section"]} · 正文应包含「{phrase}」')
    return {"source": spec["source"], "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "rows": len(rows), "claims": len(spec.get("claims", [])), "failures": failures}


def check_figure(spec, root, blocks, report):
    title, caption = required(spec, "section"), required(spec, "caption")
    text = compact("".join(section(blocks, title)))
    terms = spec.get("terms")
    if not isinstance(terms, list) or not terms or not all(isinstance(t, str) and t.strip() for t in terms):
        raise ValueError("请列出图文核对项 terms")
    if text.count(compact(caption)) != 1 or any(compact(t) not in text.replace(compact(caption), "") for t in terms):
        raise ValueError(f"{caption} · 图题、正文引出或解释已变，请复核图文")
    files = spec.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("请注明核准图稿和相关数据的摘要 files")
    for path, digest in files.items():
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{caption} · 来源已变 {path}，重新核对后再登记")
    if report.suffix.lower() == ".docx":
        from docx import Document
        doc = Document(report)
        pars = doc.paragraphs
        hits = [i for i, p in enumerate(pars) if compact(p.text) == compact(caption)]
        if len(hits) != 1 or not hits[0]:
            raise ValueError(f"{caption} · 图题位置不唯一")
        ids = pars[hits[0] - 1]._p.xpath(".//@r:embed")
        hashes = sorted(hashlib.sha256(doc.part.related_parts[r].blob).hexdigest() for r in ids)
        if not hashes or hashes != sorted(spec.get("embedded", [])):
            raise ValueError(f"{caption} · 相邻嵌入图有变或缺失，当前摘要 {hashes}")


def check(record, report, root=Path(".")):
    blocks = sections(report)
    failures = []
    if not all(isinstance(record.get(name, []), list) for name in ("tables", "figures")):
        raise ValueError("tables 和 figures 需要数组")
    targets = plan(record) if "rubric" in record or not (record.get("tables") or record.get("figures")) else []
    for row, target in zip(record.get("rubric", []), targets):
        try:
            text = compact("".join(section(blocks, target["section"])))
            anchors = row.get("anchors")
            if not isinstance(anchors, list) or not anchors or not all(
                    isinstance(a, str) and a.strip() for a in anchors):
                raise ValueError("缺少待核对的正文片段 anchors")
            missing = [a for a in anchors if compact(a) not in text]
            if missing:
                raise ValueError(f"未找到 {missing}")
        except ValueError as error:
            failures.append(f'{target["item"]} · {target["section"]} · {error}')
    located = len(targets) - len(failures)
    tables = []
    for spec in record.get("tables", []):
        try:
            summary = check_table(spec, root, blocks, report.suffix.lower() == ".docx")
            tables.append(summary)
            failures.extend(summary.pop("failures"))
        except (OSError, ValueError, KeyError, csv.Error) as exc:
            failures.append(f"结果核验失败 · {exc}")
    for spec in record.get("figures", []):
        try:
            check_figure(spec, root, blocks, report)
        except (OSError, ValueError, KeyError) as exc:
            failures.append(f"插图核验失败 · {exc}")
    return {"figure_checks": len(record.get("figures", [])), "artifact_sha256": hashlib.sha256(report.read_bytes()).hexdigest(),
            "located": located, "tables": tables, "total": len(targets),
            "review": targets, "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("report", nargs="?", type=Path, help="Omit to plan before drafting")
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(encoding="utf-8-sig"))
        if not isinstance(record, dict):
            raise ValueError("需要 JSON 对象")
        result = check(record, args.report, args.record.parent) if args.report else {"plan": plan(record)}
    except (OSError, ValueError, KeyError, TypeError, ImportError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("failures") else 0


if __name__ == "__main__":
    raise SystemExit(main())
