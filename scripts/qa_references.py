#!/usr/bin/env python3
"""Check numeric citations against bibliography entries and flag likely project evidence."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
from typing import Iterable

HEADING = re.compile(r"^(?:第[零一二三四五六七八九十\d]+章|\d+[.、．]?)?(?:参考文献|参考资料|References|Bibliography)$", re.I)
END = re.compile(r"^(?:附录|致谢|鸣谢|后记|Appendix\b|Acknowledg[e]?ments?\b)", re.I)
LOCAL = re.compile(
    r"file:/|[a-z]:\\|(?:^|[\s(（`，。:：\]])(?:[.~]{1,2}[/\\]|/(?:Users|home|Volumes|tmp)/)"
    r"|(?:本|当前)(?:项目|仓库|工程)(?:的|中|内)?(?:源?代码|源码|说明|文件|文档|配置|接口|实现|设计|测试|日志|数据|README)"
    r"|(?:项目内部|仓库内|本地)(?:资料|文档|文件|日志|记录|代码|测试|源码)"
    r"|(?:参考|参见|见).{0,36}(?:文件|源代码|运行日志)\s*[。.]?$"
    r"|(?:Codex\s+local\s+skill\s+package|Codex\s+session\s+audit)"
    r"|(?<![\w.])(?:src|tests?|scripts|docs?|logs?|config|app|backend|frontend)[/\\][\w./\\-]+"
    r"|(?:README|SKILL|AGENTS)\.md\b|[\w.-]+\.(?:py|tsx?|jsx|java|cpp|go|rs|vue|ya?ml|toml|ini|jsonl?|log|ipynb|sql|md)(?![a-z0-9_/])",
    re.I,
)


CITATION_PATTERN = re.compile(r"\[([1-9]\d*(?:\s*[-–—,，]\s*[1-9]\d*)*)\]")
ENTRY = re.compile(r"^\s*\[\s*(\d+)\s*\]")


def citation_matches(line):
    for match in CITATION_PATTERN.finditer(line):
        before = line[:match.start()]
        if re.search(r"(?:区间|范围|定义域|值域|坐标|∈)\s*(?:均为|分别为|为|是|取|在|内)?\s*$", before) and "," in match[1]:
            continue
        if re.search(r"[a-zA-Z_]\w*$", before, re.ASCII) and (
                "[0]" in line or re.search(r"(?<!\w)[a-zA-Z_]\w*\[\d+\]\s*[-+*/=]", line, re.ASCII)):
            continue
        yield match


def citation_problems(body, entries):
    """Compare numeric labels, not the truth or relevance of the sources."""
    problems = []
    cited, listed = set(), set()
    for line in entries:
        match = ENTRY.match(line)
        if match:
            number = int(match[1])
            if number in listed or not number:
                problems.append(f"文献编号重复或无效 [{number}]")
            listed.add(number)
    for line in body:
        for match in citation_matches(line):
            for item in re.split("[,，]", match[1]):
                bounds = [int(s) for s in re.split("[-–—]", item)]
                first, last = bounds[0], bounds[-1]
                if len(bounds) > 2 or last < first or last - first > 1000:
                    problems.append(f"请核对引文范围 {match[0]}")
                else:
                    cited.update(range(first, last + 1))
    if cited - listed:
        problems.append(f"正文引文缺少对应条目 {sorted(cited - listed)}")
    if listed - cited:
        problems.append(f"文末列出但正文未引用 {sorted(listed - cited)}")
    return problems


def report_problems(lines):
    lines = list(lines)
    body, entries = [], []
    active = False
    for line in lines:
        if HEADING.fullmatch(re.sub(r"\s+", "", line)):
            active = True
            continue
        if END.match(line.strip()):
            active = False
        (entries if active else body).append(line)
    return reference_problems(lines) + citation_problems(body, entries)


def reference_problems(lines: Iterable[str]) -> list[str]:
    """Scan bibliography lines only. Ignore public URLs, stop before appendices."""
    active = False
    problems = []
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if HEADING.fullmatch(re.sub(r"\s+", "", line)):
            active = True
            continue
        if END.match(line):
            active = False
        if not active or not line:
            continue
        visible = re.sub(r"https?://[^\s，。]+", "", line, flags=re.I)
        if LOCAL.search(visible):
            problems.append(f"报告第 {number} 行的参考文献疑似项目材料，请核对出处并将内部证据移至工作记录。")
    return problems


def pdf_lines(path: Path) -> Iterable[str]:
    import pypdfium2 as pdfium

    found_text = False
    with pdfium.PdfDocument(path) as doc:
        for page in doc:
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_range()
            finally:
                textpage.close()
                page.close()
            found_text |= bool(text.strip())
            yield from text.splitlines()
    if not found_text:
        raise ValueError("No extractable PDF text. Inspect the rendered bibliography directly.")


def docx_paragraphs(doc):
    from docx.table import Table
    for block in doc.iter_inner_content():
        if isinstance(block, Table):
            if not block._tbl.xpath('./w:tblPr/w:tblCaption[@w:val="ReportCodeBlock" or @w:val="ReportCoverMetadata"]'):
                for row in block.rows:
                    for cell in row.cells:
                        yield from cell.paragraphs
        elif not (block.style and block.style.name.lower().startswith("toc")):
            yield block


def docx_problems(doc) -> list[str]:
    return report_problems(line for p in docx_paragraphs(doc) for line in p.text.splitlines())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    path = parser.parse_args().report
    try:
        if path.suffix.lower() == ".docx":
            from docx import Document
            problems = docx_problems(Document(path))
        elif path.suffix.lower() == ".pdf":
            problems = report_problems(pdf_lines(path))
        else:
            parser.error("Expected a DOCX or PDF report")
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))
    if problems:
        raise SystemExit("\n".join(problems))
    print("可提取文本中未检出数字引文错配或常见项目文件痕迹。仍需核对来源、论断及非数字引文。")


if __name__ == "__main__":
    main()
