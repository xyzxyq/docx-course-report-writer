#!/usr/bin/env python3
"""Flag likely project evidence in a report bibliography. Never rewrite references."""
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


def docx_problems(doc) -> list[str]:
    return reference_problems(line for p in doc.paragraphs
                              if not (p.style and p.style.name.lower().startswith("toc"))
                              for line in p.text.splitlines())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    path = parser.parse_args().report
    try:
        if path.suffix.lower() == ".docx":
            from docx import Document
            problems = docx_problems(Document(path))
        elif path.suffix.lower() == ".pdf":
            problems = reference_problems(pdf_lines(path))
        else:
            parser.error("Expected a DOCX or PDF report")
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))
    if problems:
        raise SystemExit("\n".join(problems))
    print("未检出常见项目文件痕迹。仅扫描可提取的文献章节文本，仍需核对实际条目与正文引用。")


if __name__ == "__main__":
    main()
