"""Apply unique, section-scoped plain-text edits to a new copy of a DOCX."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import tempfile
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.oxml.ns import qn
from docx.opc.exceptions import PackageNotFoundError

from build_report import replace_paragraph_text
from report_intake import check
from route_report_output import _publish


def comments(doc):
    result = {}
    for comment in doc.comments:
        cid = comment.comment_id
        result[cid] = {"id": cid, "comment": comment.text, "paragraphs": []}
    active = set()
    for i, paragraph in enumerate(doc.paragraphs):
        for node in paragraph._p:
            if node.tag == qn("w:commentRangeStart"):
                active.add(int(node.get(qn("w:id"))))
            for cid in active.intersection(result):
                if i not in result[cid]["paragraphs"]:
                    result[cid]["paragraphs"].append(i)
            if node.tag == qn("w:commentRangeEnd"):
                active.discard(int(node.get(qn("w:id"))))
    return result


def apply_edits(doc, edits):
    if not isinstance(edits, list) or not edits:
        raise ValueError("edits 需要非空列表")
    pars = doc.paragraphs
    headings = [i for i, p in enumerate(pars) if p.style and p.style.name.startswith("Heading ")]
    notes = comments(doc)
    planned = {}
    linked = set()
    for edit in edits:
        if not isinstance(edit, dict) or set(edit) - {"section", "before", "after", "comment_id"}:
            raise ValueError("未知的改稿字段")
        title, before, after = (edit.get(k) for k in ("section", "before", "after"))
        if not all(isinstance(s, str) and s.strip() and not set("\n\r\t").intersection(s)
                   for s in (title, before, after)) or before == after:
            raise ValueError("需要单行、非空的标题、原文和不同的替换文字")
        hits = [i for i in headings if pars[i].text.strip() == title]
        if len(hits) != 1:
            raise ValueError(f"章节标题未唯一命中：{title}")
        start = hits[0]
        end = next((i for i in headings if i > start), len(pars))
        matches = [i for i in range(start + 1, end) if before in pars[i].text]
        if len(matches) != 1 or pars[matches[0]].text.count(before) != 1:
            raise ValueError(f"「{title}」范围内原文未唯一命中")
        index = matches[0]
        if index in planned:
            raise ValueError("同一段的多处修改请合并为一条，避免相互覆盖")
        if "comment_id" in edit:
            cid = edit["comment_id"]
            if type(cid) is not int or cid not in notes or index not in notes[cid]["paragraphs"]:
                raise ValueError(f"批注 {cid} 未关联到目标段落")
            linked.add(cid)
        planned[index] = (before, after)
    for i, (before, after) in planned.items():
        p = pars[i]
        if p._p.xpath(".//w:ins|.//w:del|.//w:sdt|.//w:moveFrom|.//w:moveTo"):
            raise ValueError("目标段落含修订或内容控件，需用原生编辑器")
        expected = p.text.replace(before, after)
        replace_paragraph_text(p, after, before)
        if p.text != expected:
            raise ValueError("替换结果与计划不符")
    return {"paragraphs": sorted(planned), "linked_comments": sorted(linked),
            "unlinked_comments": sorted(set(notes) - linked)}


def revise(source, target, record):
    if target.suffix.lower() != ".docx" or target.is_symlink() or target.exists():
        raise ValueError("请使用新的 .docx 路径，不能覆盖现稿")
    if record.get("task") not in ("revise", "polish", "comments"):
        raise ValueError("文本修订只适用于 revise、polish、comments")
    doc = Document(source)
    result = apply_edits(doc, record.get("edits"))
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "copy.docx"
        with ZipFile(source) as old, ZipFile(path, "w") as new:
            if any(name.startswith("_xmlsignatures/") for name in old.namelist()):
                raise ValueError("不能修改带数字签名的报告")
            if len(set(old.namelist())) != len(old.namelist()) or "word/document.xml" not in old.namelist():
                raise ValueError("DOCX 部件重复或缺失")
            for entry in old.infolist():
                data = doc.part.blob if entry.filename == "word/document.xml" else old.read(entry)
                new.writestr(entry, data)
        with ZipFile(source) as old, ZipFile(path) as new:
            if new.testzip() or any(old.read(n) != new.read(n) for n in old.namelist() if n != "word/document.xml"):
                raise ValueError("非正文部件发生变化")
        if Document(path).part.blob != doc.part.blob:
            raise ValueError("保存后正文不匹配")
        _publish(path, target, False)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--list-comments", action="store_true")
    parser.add_argument("--intake", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.list_comments and not args.output and not args.intake:
            result = list(comments(Document(args.source)).values())
        elif not args.list_comments and args.intake and args.output:
            result = revise(args.source, args.output, check(args.intake, "docx"))
        else:
            parser.error("Use --list-comments or both --intake and --output")
    except (ValueError, OSError, BadZipFile, KeyError, PackageNotFoundError, RuntimeError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
