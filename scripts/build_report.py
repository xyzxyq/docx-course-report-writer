#!/usr/bin/env python3
"""Build a Chinese course-report DOCX from a lightweight markdown draft."""

from __future__ import annotations

import argparse
from datetime import date
import re
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from docx import Document

from qa_references import citation_matches, citation_problems
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.oxml import serialize_part_xml
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


SOURCE_PREFIX = "图片来源："
WIDTH_PREFIX = "图片宽度："
DEFAULT_TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "skill-assets" / "default-course-report-template.docx"
TOC_RIGHT_TAB_CM = 15.35
CHAPTER_NUMERALS = {
    1: "一",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十",
    11: "十一",
    12: "十二",
    13: "十三",
    14: "十四",
    15: "十五",
}


def remove_template_subsets(doc):
    """Discard only the exact font fragments inherited from our template, including in old drafts."""
    table = next((r.target_part for r in doc.part.rels.values() if r.reltype == RT.FONT_TABLE), None)
    if table is None or not table.rels or not DEFAULT_TEMPLATE_PATH.is_file():
        return False
    xml = parse_xml(table.blob)
    removed = False
    with ZipFile(DEFAULT_TEMPLATE_PATH) as template:
        for node in list(xml.iter()):
            key = node.get(qn("r:id"))
            rel = table.rels.get(key)
            if not rel or rel.is_external or rel.reltype != RT.FONT:
                continue
            name = str(rel.target_part.partname).lstrip("/")
            if name in template.namelist() and rel.target_part.blob == template.read(name):
                node.getparent().remove(node)
                del table.rels[key]
                removed = True
    if removed:
        table._blob = serialize_part_xml(xml)
        if not table.rels:
            for flag in doc.settings.element.xpath("./w:embedTrueTypeFonts|./w:saveSubsetFonts"):
                flag.getparent().remove(flag)
    return removed


def set_run_font(
    run,
    east_asia: str = "宋体",
    latin: str = "Times New Roman",
    size: float = 10.5,
    bold: bool | None = None,
    color: tuple[int, int, int] | None = None,
) -> None:
    run.font.name = latin
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), east_asia)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)


def set_style_font(
    style,
    east_asia: str = "宋体",
    latin: str = "Times New Roman",
    size: float = 10.5,
    bold: bool | None = None,
) -> None:
    style.font.name = latin
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    rpr = style._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), east_asia)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)


def ensure_heading_styles(doc: Document) -> None:
    for level, size in ((1, 16), (2, 14), (3, 12)):
        name = f"Heading {level}"
        try:
            style = doc.styles[name]
        except KeyError:
            style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            style.base_style = doc.styles["Normal"]
        set_style_font(style, east_asia="黑体", size=size, bold=True)
        style.paragraph_format.line_spacing = 1.2
        style.paragraph_format.keep_with_next = True
        ppr = style._element.get_or_add_pPr()
        outline = ppr.find(qn("w:outlineLvl"))
        if outline is None:
            outline = OxmlElement("w:outlineLvl")
            ppr.append(outline)
        outline.set(qn("w:val"), str(level - 1))


def get_or_create_paragraph_style(doc: Document, name: str):
    for style in doc.styles:
        if style.type == WD_STYLE_TYPE.PARAGRAPH and style.name.lower() == name.lower():
            return style
    style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Normal"]
    return style


def ensure_toc_styles(doc: Document) -> None:
    specs = {
        "TOC 1": {"size": 11.0, "bold": True, "left": 0.0, "first": 0.0, "after": 4},
        "TOC 2": {"size": 10.5, "bold": False, "left": 0.55, "first": 0.0, "after": 3},
        "TOC 3": {"size": 10.0, "bold": False, "left": 1.1, "first": 0.0, "after": 2},
    }
    for name, spec in specs.items():
        style = get_or_create_paragraph_style(doc, name)
        set_style_font(style, east_asia="宋体", size=float(spec["size"]), bold=bool(spec["bold"]))
        fmt = style.paragraph_format
        fmt.left_indent = Cm(float(spec["left"]))
        fmt.first_line_indent = Cm(float(spec["first"]))
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(int(spec["after"]))
        fmt.line_spacing = 1.15
        fmt.tab_stops.clear_all()
        fmt.tab_stops.add_tab_stop(Cm(TOC_RIGHT_TAB_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def configure_document(doc: Document, preserve_template_formatting: bool = False) -> None:
    """Configure generated report defaults.

    User-provided templates are authoritative layout artifacts. When preserving
    one, do not rewrite its page geometry or existing style definitions.
    """

    if preserve_template_formatting:
        for level in (1, 2, 3):
            name = f"Heading {level}"
            try:
                doc.styles[name]
            except KeyError:
                style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
                style.base_style = doc.styles["Normal"]
                set_style_font(style, east_asia="黑体", size={1: 16, 2: 14, 3: 12}[level], bold=True)
                ppr = style._element.get_or_add_pPr()
                outline = OxmlElement("w:outlineLvl")
                outline.set(qn("w:val"), str(level - 1))
                ppr.append(outline)
        return

    for section in doc.sections:
        # Old template grids round line heights up, sometimes to twice the target.
        for grid in section._sectPr.findall(qn("w:docGrid")):
            section._sectPr.remove(grid)
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(2.54)
        section.right_margin = Cm(2.54)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    ensure_heading_styles(doc)
    ensure_toc_styles(doc)


def parse_markdown_table(lines: list[str], start: int) -> tuple[list[str], list[list[str]], int]:
    rows: list[str] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append(lines[i].strip())
        i += 1
    # Remove just the outer delimiters. Adjacent pipes can denote empty cells.
    cells = [[c.strip() for c in row.removeprefix("|").removesuffix("|").split("|")] for row in rows]
    header, body = cells[0], cells[2:]
    if len(cells) < 2 or not all(re.fullmatch(r":?-+:?", c) for c in cells[1]):
        raise ValueError(f"Missing Markdown table separator after line {start + 1}")
    if any(len(row) != len(header) for row in cells[1:]):
        raise ValueError(f"Inconsistent table columns at line {start + 1}")
    return header, body, i


def parse_width_cm(text: str) -> float:
    return float(text.replace("cm", "").strip())


def parse_tokens(text: str) -> list[tuple[str, Any]]:
    lines = text.splitlines()
    tokens: list[tuple[str, Any]] = []
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "{{REFERENCES}}":
            tokens.append(("references", None))
            i += 1
            continue

        if stripped == "{{PAGEBREAK}}":
            tokens.append(("pagebreak", None))
            i += 1
            continue

        if stripped.startswith("```"):
            language = stripped.strip("`").strip()
            i += 1
            code_lines: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i].rstrip("\n"))
                i += 1
            if i == len(lines):
                raise ValueError("Missing closing code fence")
            i += 1
            caption = ""
            if tokens and tokens[-1][0] == "p" and tokens[-1][1].startswith("代码题："):
                caption = tokens.pop()[1].removeprefix("代码题：").strip()
            tokens.append(("code", {"language": language, "caption": caption, "text": "\n".join(code_lines)}))
            continue

        if stripped.startswith("# "):
            tokens.append(("h1", stripped[2:].strip()))
            i += 1
            continue

        if stripped.startswith("## "):
            tokens.append(("h2", stripped[3:].strip()))
            i += 1
            continue

        if stripped.startswith("### "):
            tokens.append(("h3", stripped[4:].strip()))
            i += 1
            continue

        if stripped.startswith("!["):
            match = re.match(r"!\[(.+?)\]\((.+?)\)", stripped)
            if not match:
                raise ValueError(f"Invalid figure markdown: {stripped}")

            caption, path = match.group(1), match.group(2)
            source = ""
            width_cm = 13.8

            if i + 1 < len(lines) and lines[i + 1].strip().startswith(SOURCE_PREFIX):
                source = lines[i + 1].strip()
                i += 1

            if i + 1 < len(lines) and lines[i + 1].strip().startswith(WIDTH_PREFIX):
                width_line = lines[i + 1].strip().split("：", 1)[1]
                width_cm = parse_width_cm(width_line)
                i += 1

            tokens.append(("figure", {"caption": caption, "path": path, "source": source, "width_cm": width_cm}))
            i += 1
            continue

        if stripped.startswith("|"):
            header, body, i = parse_markdown_table(lines, i)
            caption = ""
            if tokens and tokens[-1][0] == "p" and tokens[-1][1].startswith("表题："):
                caption = tokens.pop()[1][3:].strip()
            tokens.append(("table", {"header": header, "rows": body, "caption": caption}))
            continue

        block = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt:
                i += 1
                break
            if nxt.startswith(("表题：", "代码题：", "# ", "## ", "### ", "![", "|", "```")) or nxt in {"{{REFERENCES}}", "{{PAGEBREAK}}"}:
                break
            block.append(nxt)
            i += 1
        tokens.append(("p", " ".join(block)))

    return tokens


def preserve_template_opening(doc: Document, keep_paragraphs: int) -> None:
    # An explicit cutoff counts paragraphs, not sibling cover tables and drawings.
    paragraphs = doc.paragraphs
    if not 0 < keep_paragraphs <= len(paragraphs):
        raise ValueError("Invalid number of opening paragraphs")
    for child in list(paragraphs[keep_paragraphs - 1]._p.itersiblings()):
        if child.tag == qn("w:sectPr"):
            continue
        if element_has_section_properties(child):
            clear_element_text(child)
        else:
            doc._element.body.remove(child)


def element_text(element) -> str:
    return "".join(node.text or "" for node in element.iter() if node.tag.endswith("}t"))


def element_has_section_properties(element) -> bool:
    return any(node.tag.endswith("}sectPr") for node in element.iter())


def clear_element_text(element) -> None:
    for node in element.iter():
        if node.tag.endswith("}t"):
            node.text = ""


def normalized_text(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def looks_like_toc_title(text: str) -> bool:
    return normalized_text(text) in {"目录", "目錄"}


def template_prefix(doc, sample_start):
    children = [c for c in doc._element.body if c.tag != qn("w:sectPr")]
    if not sample_start:
        return children
    hits = [i for i, c in enumerate(children) if c.tag == qn("w:p") and
            element_text(c).strip() == sample_start.strip()]
    if len(hits) != 1 or not sample_start.strip():
        raise ValueError("--sample-start must match exactly one approved sample paragraph")
    return children[:hits[0]]


def make_toc_field_paragraph(doc: Document):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(8)
    # A TOC spans paragraphs. Use a complex field and request refresh on open.
    for kind in ("begin", "separate", "end"):
        field = OxmlElement("w:fldChar")
        field.set(qn("w:fldCharType"), kind)
        paragraph.add_run()._r.append(field)
        if kind == "begin":
            field.set(qn("w:dirty"), "true")
            instruction = OxmlElement("w:instrText")
            instruction.set(qn("xml:space"), "preserve")
            instruction.text = ' TOC \\o "1-3" \\h \\z \\u '
            paragraph.add_run()._r.append(instruction)
        elif kind == "separate":
            paragraph.add_run("目录将在 Word 中更新。")
    return paragraph._p


def set_section_page_number_start(section, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num_type)
    pg_num_type.set(qn("w:start"), str(start))


def reset_footer_paragraphs(footer):
    for child in list(footer._element):
        footer._element.remove(child)
    return footer.add_paragraph()


def clear_section_footer(section) -> None:
    section.footer.is_linked_to_previous = False
    reset_footer_paragraphs(section.footer)


def add_page_number_footer(section) -> None:
    section.footer.is_linked_to_previous = False
    paragraph = reset_footer_paragraphs(section.footer)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_el = OxmlElement("w:r")
    text_el = OxmlElement("w:t")
    text_el.text = "1"
    run_el.append(text_el)
    fld.append(run_el)
    paragraph._p.append(fld)


def start_body_section_at_page_one(doc: Document, preserve_footer=False) -> None:
    if not preserve_footer:
        for section in doc.sections:
            clear_section_footer(section)
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_number_start(body_section, 1)
    if not preserve_footer or not body_section.footer._element.xpath(
            ".//w:t|.//w:instrText|.//w:fldSimple|.//w:drawing|.//w:pict|.//w:tbl"):
        add_page_number_footer(body_section)


def prepare_user_template_copy(doc, sample_start, rebuild_toc):
    """Append to a cover, or replace only a positively identified sample suffix."""
    body = doc._element.body
    prefix = template_prefix(doc, sample_start)
    toc = next((c for c in prefix if c.tag == qn("w:p") and looks_like_toc_title(element_text(c))), None)
    if not sample_start:
        if toc is not None or any(p.style and p.style.name.startswith("Heading") for p in doc.paragraphs):
            raise ValueError("Document contains headings. Specify --sample-start for a replaceable sample "
                             "or use revise_docx.py to edit an existing report.")
        return False
    for child in list(body)[len(prefix):]:
        if child.tag == qn("w:sectPr"):
            continue
        if element_has_section_properties(child):
            raise ValueError("Sample crosses section boundaries. Edit a copy in Word/WPS.")
        body.remove(child)
    if toc is None or not rebuild_toc:
        return False
    entries = prefix[prefix.index(toc) + 1:]
    if any(c.xpath('.//w:instrText[contains(., "TOC ")]|.//w:fldSimple[contains(@w:instr, "TOC ")]')
           for c in entries):
        return True
    for child in entries:
        text = element_text(child).strip()
        if child.tag != qn("w:p") or child.xpath(".//w:drawing|.//w:object|.//w:pict") or (
                text and not re.search(r"\d+$", text)):
            raise ValueError("Unrecognized content after TOC. Preserve and edit the template in Word/WPS.")
        if text and not element_has_section_properties(child):
            body.remove(child)
    toc.addnext(make_toc_field_paragraph(doc))
    return True


def clear_document_body(doc: Document) -> None:
    body = doc._element.body
    for child in list(body):
        if not child.tag.endswith("}sectPr"):
            body.remove(child)


def document_ends_with_section_break(doc: Document) -> bool:
    body = doc._element.body
    for child in reversed(list(body)):
        if child.tag.endswith("}sectPr"):
            continue
        return element_has_section_properties(child)
    return False


def resolve_template(args: argparse.Namespace) -> tuple[Path | None, bool]:
    if args.template:
        return args.template, False
    if not args.no_default_template and DEFAULT_TEMPLATE_PATH.exists():
        return DEFAULT_TEMPLATE_PATH, True
    return None, False


def parse_template_fields(raw_fields: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for raw in raw_fields:
        if "=" not in raw:
            raise ValueError(f"--template-field must be KEY=VALUE, got: {raw}")
        key, value = raw.split("=", 1)
        fields[key.strip()] = value.strip()
    return fields


def template_value_map(args: argparse.Namespace, report_title: str) -> dict[str, str]:
    mapping = {
        "TITLE": report_title,
        "REPORT_TITLE": report_title,
        "实验题目": report_title,
        "COURSE": args.course.strip(),
        "课程名称": args.course.strip(),
        "COLLEGE": args.college.strip(),
        "学院系别": args.college.strip(),
        "MAJOR": args.major.strip(),
        "专业名称": args.major.strip(),
        "STUDENT_NAME": args.student_name.strip(),
        "学生姓名": args.student_name.strip(),
        "STUDENT_ID": args.student_id.strip(),
        "学生学号": args.student_id.strip(),
        "TEACHER": args.teacher.strip(),
        "任课教师": args.teacher.strip(),
        "DATE": args.date.strip() or current_date_text(),
        "完成日期": args.date.strip() or current_date_text(),
    }
    mapping.update(parse_template_fields(args.template_field))
    return {key: value for key, value in mapping.items() if value}


def replace_paragraph_text(paragraph, text: str, old_text: str | None = None) -> None:
    """Replace plain text spans without rewriting their runs or non-text children."""
    old_text = paragraph.text if old_text is None else old_text
    if text == old_text:
        return
    if not old_text:
        paragraph.add_run(text)
        return

    groups = [[]]
    field_depth = 0
    for field in paragraph._p.xpath("preceding::w:fldChar"):
        kind = field.get(qn("w:fldCharType"))
        if kind == "begin":
            field_depth += 1
        elif kind == "end":
            field_depth = max(0, field_depth - 1)
    for element in paragraph._p:
        if element.tag in {qn("w:pPr"), qn("w:proofErr")}:
            continue
        if element.tag != qn("w:r"):
            groups.append([])
            continue
        for child in element:
            if child.tag == qn("w:rPr"):
                continue
            if child.tag == qn("w:fldChar"):
                kind = child.get(qn("w:fldCharType"))
                if kind == "begin":
                    field_depth += 1
                elif kind == "end":
                    field_depth = max(0, field_depth - 1)
            if child.tag == qn("w:t") and not field_depth:
                groups[-1].append(child)
            else:
                # A match must not bridge drawings, fields, links or revision boundaries.
                groups.append([])

    matches = []
    for group in groups:
        source = "".join(node.text or "" for node in group)
        spans = list(re.finditer(re.escape(old_text), source))
        if spans:
            matches.append((group, spans))
    if sum(len(spans) for _, spans in matches) != paragraph.text.count(old_text):
        raise ValueError(
            f"Cannot replace {old_text!r} in a complex template region: "
            "field, hyperlink, revision or non-text boundary. "
            "Use a plain-text placeholder or edit this region in Word/WPS."
        )

    for group, spans in matches:
        offset = 0
        positions = []
        for node in group:
            end = offset + len(node.text or "")
            positions.append((node, offset, end))
            offset = end
        changed = set()
        for match in reversed(spans):
            first = True
            for node, start, end in positions:
                if start >= match.end() or end <= match.start():
                    continue
                value = node.text or ""
                left = max(0, match.start() - start)
                right = min(end, match.end()) - start
                node.text = value[:left] + (text if first else "") + value[right:]
                changed.add(node)
                first = False
        for node in changed:
            # Only a disposable run is rewritten, to encode tabs/newlines and xml:space.
            replacement = OxmlElement("w:r")
            replacement.text = node.text or ""
            parent = node.getparent()
            index = parent.index(node)
            for child in list(replacement):
                parent.insert(index, child)
                index += 1
            parent.remove(node)


def replace_text_placeholders(doc: Document, mapping: dict[str, str]) -> None:
    placeholder_variants = []
    for key, value in mapping.items():
        placeholder_variants.extend(
            [
                (f"{{{{{key}}}}}", value),
                (f"[[{key}]]", value),
                (f"【{key}】", value),
            ]
        )

    for paragraph in doc.paragraphs:
        original_text = paragraph.text
        for marker, value in placeholder_variants:
            if marker in paragraph.text:
                replace_paragraph_text(paragraph, value, marker)
        compact = normalized_text(paragraph.text)
        if compact in mapping and mapping[compact] and paragraph.text == original_text:
            paragraph.add_run(f"    {mapping[compact]}")

    for table in doc.tables:
        for row in table.rows:
            for cell_index, cell in enumerate(row.cells):
                cell_text = normalized_text(cell.text)
                if cell_index + 1 < len(row.cells) and cell_text in mapping:
                    target = row.cells[cell_index + 1]
                    if target._tc is not cell._tc and not any(
                        marker in target.text for marker, _ in placeholder_variants
                    ):
                        replace_paragraph_text(target.paragraphs[0], mapping[cell_text])
                for paragraph in cell.paragraphs:
                    for marker, value in placeholder_variants:
                        if marker in paragraph.text:
                            replace_paragraph_text(paragraph, value, marker)


def add_body_paragraph(doc: Document, text: str, indent: bool = True, *, layout=None) -> None:
    layout = layout or {}
    body = layout.get("body", {})
    size = body.get("size", 10.5)
    paragraph = doc.add_paragraph(style="Normal")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    line = layout.get("line", 1.25)
    paragraph.paragraph_format.line_spacing = Pt(line) if line > 3 else line
    paragraph.paragraph_format.space_after = Pt(6)
    if indent:
        paragraph.paragraph_format.first_line_indent = Pt(size * layout.get("indent", 2))
    add_runs_with_citation_formatting(paragraph, text, font=body.get("font", "宋体"), size=size)


def add_runs_with_citation_formatting(paragraph, text: str, *, bold=None, font="宋体", size=10.5) -> None:
    cursor = 0
    for match in citation_matches(text):
        if match.start() > cursor:
            run = paragraph.add_run(text[cursor : match.start()])
            set_run_font(run, east_asia=font, size=size, bold=bold)
        citation_run = paragraph.add_run(match.group(0))
        set_run_font(citation_run, size=9.0)
        citation_run.font.superscript = True
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text[cursor:])
        set_run_font(run, east_asia=font, size=size, bold=bold)


def add_reference_paragraph(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph(style="Normal")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.line_spacing = 1.05
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.left_indent = Cm(0.72)
    paragraph.paragraph_format.first_line_indent = Cm(-0.72)
    run = paragraph.add_run(text)
    set_run_font(run, size=10.0)


def add_heading(doc: Document, text: str, level: int, layout=None) -> None:
    style = {1: "Heading 1", 2: "Heading 2", 3: "Heading 3"}[level]
    paragraph = doc.add_paragraph(style=style)
    if level == 1:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt({1: 12, 2: 10, 3: 8}[level])
    paragraph.paragraph_format.space_after = Pt({1: 6, 2: 4, 3: 4}[level])
    run = paragraph.add_run(text)
    heading = (layout or {}).get(f"h{level}", {})
    set_run_font(run, east_asia=heading.get("font", "黑体"),
                 size=heading.get("size", {1: 16, 2: 14, 3: 12}[level]), bold=True)


def is_reference_heading(text: str) -> bool:
    normalized = re.sub(r"\s+", "", text)
    normalized = re.sub(r"^(第[一二三四五六七八九十]+章|\d+(?:\.\d+)*)", "", normalized)
    return normalized in {"参考文献", "参考资料", "References"}


class HeadingNumbering:
    def __init__(self) -> None:
        self.chapter = 0
        self.section = 0
        self.subsection = 0

    def format(self, text: str, level: int) -> str:
        if is_reference_heading(text):
            return "参考文献"

        stripped = re.sub(
            r"^(第[一二三四五六七八九十]+章\s*|\d+(?:\.\d+){0,2}(?:[.、．]\s*|\s+))",
            "",
            text.strip(),
        )

        if level == 1:
            self.chapter += 1
            self.section = 0
            self.subsection = 0
            chinese = CHAPTER_NUMERALS.get(self.chapter, str(self.chapter))
            return f"第{chinese}章 {stripped}"
        if level == 2:
            if self.chapter == 0:
                self.chapter = 1
            self.section += 1
            self.subsection = 0
            return f"{self.chapter}.{self.section} {stripped}"
        if level == 3:
            if self.chapter == 0:
                self.chapter = 1
            if self.section == 0:
                self.section = 1
            self.subsection += 1
            return f"{self.chapter}.{self.section}.{self.subsection} {stripped}"
        return stripped


def add_toc_field(doc: Document) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(12)
    title.paragraph_format.space_after = Pt(12)
    run = title.add_run("目 录")
    set_run_font(run, east_asia="黑体", size=18, bold=True)

    make_toc_field_paragraph(doc)


def infer_report_title(draft_text: str, output: Path, explicit_title: str = "") -> str:
    if explicit_title.strip():
        return explicit_title.strip()
    for line in draft_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# ") and not is_reference_heading(stripped[2:].strip()):
            title = stripped[2:].strip()
            if not re.match(r"^(绪论|引言|实验名称|第一章|第[一二三四五六七八九十]+章)\b", title):
                return title
    return output.stem


def current_date_text() -> str:
    today = date.today()
    return f"{today.year} 年 {today.month} 月 {today.day} 日"


def populate_default_cover(doc: Document, args: argparse.Namespace, report_title: str) -> None:
    """Compose a fresh cover using the built-in styles, without legacy spacer paragraphs."""
    def line(text, size, before, after=0, *, heading=False):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fmt = paragraph.paragraph_format
        fmt.first_line_indent = Pt(0)
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing = Pt(size * 1.55)
        set_run_font(paragraph.add_run(text), east_asia="黑体" if heading else "宋体",
                     size=size, bold=heading and size > 18)

    if args.school_logo:
        logo = doc.add_paragraph()
        logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        logo.paragraph_format.space_after = Pt(0)
        picture = logo.add_run().add_picture(str(args.school_logo))
        scale = min(Cm(6) / picture.width, Cm(2) / picture.height)
        picture.width, picture.height = round(picture.width * scale), round(picture.height * scale)
        picture._inline.docPr.set("descr", "校徽")
    line(f"《{args.course.strip() or '课程名称'}》", 26, 16 if args.school_logo else 66, heading=True)
    line("课程报告", 18, 18, heading=True)
    if "\n" not in report_title:
        report_title = report_title.replace("——", "\n——", 1)
    line(report_title, 16, 36, 78, heading=True)

    fields = [
        ("学院系别", args.college), ("专业名称", args.major),
        ("学生姓名", args.student_name), ("学生学号", args.student_id),
        ("任课教师", args.teacher),
    ]
    table = doc.add_table(rows=len(fields), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    caption = OxmlElement("w:tblCaption")
    caption.set(qn("w:val"), "ReportCoverMetadata")
    table._tbl.tblPr.append(caption)
    for col, width in zip(table.columns, (Cm(2.4), Cm(9.4))):
        col.width = width
        for cell in col.cells:
            cell.width = width
    for row, (label, value) in zip(table.rows, fields):
        row.height = Cm(1.35)  # Minimum only. Long values may wrap.
        for cell, text in zip(row.cells, (label, value.strip())):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.BOTTOM
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            fmt = paragraph.paragraph_format
            fmt.first_line_indent = Pt(0)
            fmt.space_before, fmt.space_after = Pt(2), Pt(4)
            fmt.line_spacing = Pt(20)
            set_run_font(paragraph.add_run(text), size=13)
        borders = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        borders.append(bottom)
        row.cells[1]._tc.get_or_add_tcPr().append(borders)
    line(args.date.strip() or current_date_text(), 12, 99)


def formal_figure_caption(raw_caption: str, chapter: int, figure_index: int) -> str:
    caption = raw_caption.strip()
    caption = re.sub(r"^图\s*\d+(?:[.\-]\d+)?\s*", "", caption).strip()
    return f"图{chapter}.{figure_index} {caption}"


def add_figure(
    doc: Document,
    payload: dict[str, Any],
    root: Path,
    caption_text: str,
    include_source_lines: bool = False,
) -> None:
    fig_path = (root / str(payload["path"])).resolve()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run()
    width = Cm(float(payload.get("width_cm", 13.8)))
    if fig_path.suffix.lower() in {".pdf", ".svg"}:
        from vector_figure import add_vector_picture

        picture = add_vector_picture(run, fig_path, width)
    else:
        picture = run.add_picture(str(fig_path), width=width)
    picture._inline.docPr.set("descr", caption_text)

    caption_para = doc.add_paragraph()
    caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_para.paragraph_format.keep_together = True
    caption_para.paragraph_format.space_after = Pt(6)
    add_runs_with_citation_formatting(caption_para, caption_text)

    source = str(payload.get("source", "")).strip()
    if source and include_source_lines:
        source_para = doc.add_paragraph()
        source_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        source_para.paragraph_format.space_after = Pt(6)
        run = source_para.add_run(source)
        set_run_font(run, size=9.5, color=(90, 90, 90))


def table_rule(parent, edge: str, eighths: int) -> None:
    rule = OxmlElement("w:" + edge)
    rule.set(qn("w:val"), "single" if eighths else "nil")
    if eighths:
        rule.set(qn("w:sz"), str(eighths))
        rule.set(qn("w:color"), "000000")
    parent.append(rule)


def add_table(doc: Document, payload: dict[str, Any], *, grid: bool = False) -> None:
    if payload.get("caption"):
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.paragraph_format.keep_with_next = True
        title.paragraph_format.space_before = Pt(12)
        title.paragraph_format.space_after = Pt(6)
        add_runs_with_citation_formatting(title, payload["caption"])
        for run in title.runs:
            run.font.color.rgb = RGBColor(0, 0, 0)

    data = [payload["header"], *payload["rows"]]
    table = doc.add_table(rows=len(data), cols=len(data[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        weight = 12 if edge in ("top", "bottom") else (4 if grid else 0)
        table_rule(borders, edge, weight)
    table._tbl.tblPr.insert_element_before(borders, "w:shd", "w:tblLayout", "w:tblLook")
    for index, (row, values) in enumerate(zip(table.rows, data)):
        if index == 0:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell, text in zip(row.cells, values):
            if index == 0 and len(data) > 1:
                header_border = OxmlElement("w:tcBorders")
                table_rule(header_border, "bottom", 6)
                cell._tc.get_or_add_tcPr().append(header_border)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT if index and len(text) > 18 else WD_ALIGN_PARAGRAPH.CENTER
            fmt = para.paragraph_format
            fmt.first_line_indent = Pt(0)
            fmt.space_before, fmt.space_after = Pt(4), Pt(4)
            fmt.line_spacing = 1.15
            fmt.keep_with_next = index == 0
            add_runs_with_citation_formatting(para, text, bold=index == 0)
            for run in para.runs:
                run.font.color.rgb = RGBColor(0, 0, 0)
    doc.add_paragraph().paragraph_format.line_spacing = Pt(5)


def add_code_block(doc: Document, payload: dict[str, str], number: str) -> None:
    """Editable code. Each source line owns one gutter cell, including blank lines."""
    section = doc.sections[-1]
    width = section.page_width - section.left_margin - section.right_margin
    title = doc.add_paragraph()
    fmt = title.paragraph_format
    fmt.keep_with_next = fmt.keep_together = True
    fmt.first_line_indent = Pt(0)
    fmt.space_before, fmt.space_after = Pt(7), Pt(4)
    fmt.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_run_font(title.add_run(f"代码 {number}"), east_asia="黑体", bold=True)
    if payload["caption"]:
        set_run_font(title.add_run("　" + payload["caption"]), east_asia="黑体")
    lang = payload["language"].split(maxsplit=1)
    if lang:
        name = {"python": "Python", "py": "Python", "cpp": "C++", "js": "JavaScript",
                "sql": "SQL", "java": "Java", "bash": "Bash"}.get(lang[0].lower(), lang[0])
        set_run_font(title.add_run("\t" + name), latin="Times New Roman", size=9, color=(75, 75, 75))

    lines = payload["text"].split("\n")
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    gutter = Cm(0.9 if len(lines) < 100 else 1.2)
    table.columns[0].width, table.columns[1].width = gutter, width - gutter
    props = table._tbl.tblPr
    caption = OxmlElement("w:tblCaption")
    caption.set(qn("w:val"), "ReportCodeBlock")
    props.append(caption)
    borders = OxmlElement("w:tblBorders")
    for edge, weight in (("top", 6), ("bottom", 4), ("insideV", 4),
                         ("left", 0), ("right", 0), ("insideH", 0)):
        table_rule(borders, edge, weight)
        borders[-1].set(qn("w:color"), {"top": "333333", "insideV": "C6C6C6"}.get(edge, "666666"))
    props.insert_element_before(borders, "w:tblLayout")
    for i, line in enumerate(lines, 1):
        row = table.add_row()
        if len(line) < 160:
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for col, cell in enumerate(row.cells):
            set_cell_shading(cell, "FAFAFA")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if col else WD_ALIGN_PARAGRAPH.RIGHT
            fmt = p.paragraph_format
            fmt.first_line_indent = fmt.left_indent = fmt.right_indent = Pt(0)
            fmt.space_before, fmt.space_after = Pt(5 if i == 1 else 0), Pt(5 if i == len(lines) else 0)
            fmt.line_spacing = Pt(14)
            fmt.keep_with_next = i < len(lines) and (len(lines) <= 12 or i == 1 or i == len(lines) - 1)
            if col:
                run = p.add_run(line.expandtabs(4))
                set_run_font(run, east_asia="宋体", latin="Courier New", size=9.5, color=(22, 22, 22))
                run._element.get_or_add_rPr().append(OxmlElement("w:noProof"))
            else:
                set_run_font(p.add_run(str(i)), latin="Times New Roman", size=8, color=(102, 102, 102))
    doc.add_paragraph().paragraph_format.line_spacing = Pt(6)


def prepare_references(tokens: list[tuple[str, Any]], refs_path: Path | None) -> list[tuple[str, Any]]:
    """Resolve the optional bibliography before emitting a page break or heading."""
    if tokens and tokens[-1][0] == "h1" and is_reference_heading(tokens[-1][1]):
        tokens = [*tokens, ("references", None)]
    body = [text for kind, text in tokens if kind == "p"]
    for kind, data in tokens:
        if kind == "table":
            body.extend(cell for row in [data["header"], *data["rows"]] for cell in row)
        if kind in ("figure", "table"):
            body.append(data["caption"])
    cited = any(next(citation_matches(text), None) for text in body)
    if ("references", None) not in tokens:
        if cited or (refs_path and refs_path.read_text(encoding="utf-8-sig").strip()):
            raise ValueError("请在正文后加入 {{REFERENCES}} 并核对 --refs。")
        return tokens
    if tokens.count(("references", None)) != 1:
        raise ValueError("Duplicate {{REFERENCES}}")
    entries = []
    if refs_path is not None:
        entries = [line.strip() for line in refs_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if not entries and cited:
        raise ValueError("正文含引用标记但文献列表为空，请核对外部引文或移除项目文件引用。")
    problems = citation_problems(body, entries)
    if problems:
        raise ValueError("\n".join(problems))
    result = []
    for kind, payload in tokens:
        if kind != "references":
            result.append((kind, payload))
            continue
        if result and result[-1][0] == "h1" and is_reference_heading(result[-1][1]):
            result.pop()
        if result and result[-1][0] == "pagebreak":
            result.pop()
        if entries:
            result.extend([("h1", "参考文献"), ("references", entries)])
    return result


def build(args: argparse.Namespace) -> None:
    draft_text = args.draft.read_text(encoding="utf-8-sig")
    report_title = infer_report_title(draft_text, args.output, args.title)
    template_path, used_default_template = resolve_template(args)
    user_template = bool(template_path and not used_default_template)
    if template_path and template_path.resolve() == args.output.resolve():
        raise ValueError("Output must not overwrite the template")
    if args.sample_start is not None and (not user_template or not args.sample_start.strip() or
            args.keep_template_body or args.drop_template_body or args.preserve_cover_paragraphs
            or args.user_template_opening_paragraphs):
        raise ValueError("--sample-start requires a supplied template and no other body selection")
    toc_rebuilt = False
    if args.school_logo and (not used_default_template or args.keep_template_body
                             or args.preserve_cover_paragraphs or args.drop_template_cover):
        raise ValueError("--school-logo requires the built-in DOCX cover")
    if template_path:
        doc = Document(str(template_path))
        if used_default_template:
            remove_template_subsets(doc)
            # Avoid copying the bundled template's author, plug-in IDs and obsolete thumbnail.
            rels = doc.part.package.rels
            for key, rel in list(rels.items()):
                if rel.reltype in (RT.CORE_PROPERTIES, RT.CUSTOM_PROPERTIES, RT.EXTENDED_PROPERTIES, RT.THUMBNAIL):
                    del rels[key]
            doc.core_properties.title = report_title[:255]
            doc.core_properties.last_modified_by = ""
        if args.keep_template_body:
            pass
        elif user_template and args.drop_template_body:
            clear_document_body(doc)
        elif user_template:
            cutoff = args.preserve_cover_paragraphs or args.user_template_opening_paragraphs
            if cutoff:
                preserve_template_opening(doc, cutoff)
            else:
                toc_rebuilt = prepare_user_template_copy(doc, args.sample_start, not args.no_toc)
        elif args.preserve_cover_paragraphs > 0:
            preserve_template_opening(doc, args.preserve_cover_paragraphs)
        elif used_default_template and not args.drop_template_cover:
            clear_document_body(doc)
            populate_default_cover(doc, args, report_title)
        else:
            clear_document_body(doc)
    else:
        doc = Document()

    if user_template:
        replace_text_placeholders(doc, template_value_map(args, report_title))
    configure_document(doc, preserve_template_formatting=user_template and not args.drop_template_body)
    layout = {}
    if args.intake and not user_template:
        from report_intake import check
        from report_layout import layout_rules
        form = check(args.intake, "docx")
        if form["template"] in ("builtin", "none"):
            layout = layout_rules(form.get("requirements", ""), form.get("layout", ""))
        for role, name in (("body", "Normal"), ("h1", "Heading 1"), ("h2", "Heading 2"), ("h3", "Heading 3")):
            style = doc.styles[name]
            fmt = layout.get(role, {})
            if "font" in fmt:
                style._element.rPr.rFonts.set(qn("w:eastAsia"), fmt["font"])
            if "size" in fmt:
                style.font.size = Pt(fmt["size"])

    if not args.no_toc:
        preserved_opening = template_path and (
            args.keep_template_body
            or (user_template and not args.drop_template_body)
            or args.preserve_cover_paragraphs > 0
            or (used_default_template and not args.drop_template_cover)
        )
        should_add_toc = not toc_rebuilt
        if preserved_opening and should_add_toc and not document_ends_with_section_break(doc):
            doc.add_page_break()
        if should_add_toc:
            add_toc_field(doc)
        start_body_section_at_page_one(doc, preserve_footer=user_template)
    elif (user_template and not args.keep_template_body and not args.drop_template_body
          and not document_ends_with_section_break(doc)
          and any(element_text(p._p).strip().endswith(("课程报告", "实验报告", "课程论文", "项目报告"))
                  for p in doc.paragraphs)
          and not doc._element.body.xpath('.//w:br[@w:type="page"]')):
        start_body_section_at_page_one(doc, preserve_footer=True)
    elif used_default_template and not (args.drop_template_cover or args.keep_template_body
                                        or args.preserve_cover_paragraphs):
        start_body_section_at_page_one(doc)

    if "margin" in layout:
        section = doc.sections[-1]
        section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Cm(layout["margin"])
    tokens = prepare_references(parse_tokens(draft_text), args.refs)
    numbering = HeadingNumbering()
    current_chapter = 1
    figure_counts: dict[int, int] = {}
    table_counts: dict[int, int] = {}
    code_counts: dict[int, int] = {}
    for kind, payload in tokens:
        if kind == "h1":
            text = str(payload)
            if is_reference_heading(text):
                doc.add_page_break()
                add_heading(doc, "参考文献", 1, layout)
            else:
                heading_text = numbering.format(text, 1) if args.number_headings else text
                current_chapter = numbering.chapter if args.number_headings else max(current_chapter, 1)
                add_heading(doc, heading_text, 1, layout)
        elif kind == "h2":
            heading_text = numbering.format(str(payload), 2) if args.number_headings else str(payload)
            current_chapter = numbering.chapter if args.number_headings else max(current_chapter, 1)
            add_heading(doc, heading_text, 2, layout)
        elif kind == "h3":
            heading_text = numbering.format(str(payload), 3) if args.number_headings else str(payload)
            current_chapter = numbering.chapter if args.number_headings else max(current_chapter, 1)
            add_heading(doc, heading_text, 3, layout)
        elif kind == "p":
            add_body_paragraph(doc, str(payload), layout=layout)
        elif kind == "figure":
            chapter = max(current_chapter, 1)
            figure_counts[chapter] = figure_counts.get(chapter, 0) + 1
            caption = (
                formal_figure_caption(str(payload["caption"]), chapter, figure_counts[chapter])
                if args.number_figures
                else str(payload["caption"])
            )
            add_figure(doc, payload, args.root, caption, include_source_lines=args.include_image_source_lines)
        elif kind == "table":
            if payload["caption"]:
                table_counts[current_chapter] = table_counts.get(current_chapter, 0) + 1
                payload["caption"] = f"表{current_chapter}.{table_counts[current_chapter]} {payload['caption']}"
            add_table(doc, payload, grid=args.table_style == "grid")
        elif kind == "code":
            code_counts[current_chapter] = code_counts.get(current_chapter, 0) + 1
            add_code_block(doc, payload, f"{current_chapter}.{code_counts[current_chapter]}")
        elif kind == "references":
            for entry in payload:
                add_reference_paragraph(doc, entry)
        elif kind == "pagebreak":
            doc.add_page_break()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(args.output))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a Chinese course-report DOCX.")
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--intake", type=Path, help="Confirmed report settings for text-based layout")
    parser.add_argument("--refs", type=Path, help="External bibliography for {{REFERENCES}} when cited")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--no-default-template", action="store_true")
    parser.add_argument("--keep-template-body", action="store_true")
    parser.add_argument("--sample-start", help="Exact first paragraph of the replaceable sample suffix")
    parser.add_argument(
        "--template-field",
        action="append",
        default=[],
        help="Extra user-template placeholder value as KEY=VALUE. Supports {{KEY}}, [[KEY]], 【KEY】 and table labels.",
    )
    parser.add_argument(
        "--drop-template-body",
        action="store_true",
        help="Explicitly discard a user-provided template body. Without this, --template uses copy-first preservation.",
    )
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--preserve-cover-paragraphs", type=int, default=0)
    parser.add_argument(
        "--user-template-opening-paragraphs",
        type=int,
        default=0,
        help="Leading paragraphs to preserve for user-provided templates when --drop-template-body is not set.",
    )
    parser.add_argument(
        "--drop-template-cover",
        action="store_true",
        help="When using the integrated default template, discard its visible cover and build only from styles/page setup.",
    )
    parser.add_argument("--no-toc", action="store_true")
    parser.add_argument("--title", default="", help="Report title used for the default template cover.")
    parser.add_argument("--table-style", choices=("three-line", "grid"), default="three-line")
    parser.add_argument("--school-logo", type=Path, help="Verified local PNG or JPEG for built-in cover")
    parser.add_argument("--course", default="", help="Course name used for the default template cover.")
    parser.add_argument("--college", default="", help="College/department used for the default template cover.")
    parser.add_argument("--major", default="", help="Major name used for the default template cover.")
    parser.add_argument("--student-name", default="", help="Student name used for the default template cover.")
    parser.add_argument("--student-id", default="", help="Student ID used for the default template cover.")
    parser.add_argument("--teacher", default="", help="Teacher name used for the default template cover.")
    parser.add_argument("--date", default="", help="Date text used for the default template cover.")
    parser.add_argument(
        "--no-heading-numbering",
        dest="number_headings",
        action="store_false",
        help="Disable automatic Chinese chapter and decimal section numbering.",
    )
    parser.add_argument(
        "--no-figure-numbering",
        dest="number_figures",
        action="store_false",
        help="Disable automatic formal figure captions such as 图2.1.",
    )
    parser.add_argument(
        "--include-image-source-lines",
        action="store_true",
        help="Render 图片来源 lines below captions. Default keeps provenance in sidecar attribution files only.",
    )
    parser.set_defaults(number_headings=True)
    parser.set_defaults(number_figures=True)
    build(parser.parse_args())


if __name__ == "__main__":
    main()
