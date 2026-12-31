"""Create a new DOCX/PDF pair with a checked TOC cache for our built-in cover.

LibreOffice's command-line converter can preserve the old result of a TOC
field. Derive page numbers from the exported outline, then verify the export
again. Never edit the input or substitute a hand-written contents page.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pypdfium2 as pdfium


def cached_numbers(doc, first, headings):
    """Reuse our own TOC if its links still match. Never discard arbitrary Word fields."""
    from build_report import make_toc_field_paragraph

    rows, numbers = [], []
    matches = True
    p = first._p
    while p is not None and p.tag == qn("w:p"):
        i = len(rows)
        anchor = f"ReportHeading{i}"
        labels = p.xpath("./w:hyperlink/w:r/w:t")
        values = p.xpath("./w:fldSimple/w:r/w:t")
        if (p.xpath("./w:hyperlink/@w:anchor") != [anchor] or len(labels) != 1
                or p.xpath("./w:fldSimple/@w:instr") != [f" PAGEREF {anchor} \\h "]
                or len(values) != 1 or len(p.xpath(".//w:t")) != 2
                or p.xpath(".//w:drawing|.//w:commentRangeStart|.//w:sectPr|.//w:ins|.//w:del")):
            raise ValueError("目录结构已被编辑，请先在 Word/WPS 中更新目录并核对。")
        rows.append(p)
        numbers.append(values[0])
        if (i >= len(headings) or labels[0].text != headings[i].text
                or anchor not in headings[i]._p.xpath("./w:bookmarkStart/@w:name")
                or p.style != doc.styles["toc " + headings[i].style.name[-1]].style_id):
            matches = False
        if p.xpath('./w:r/w:fldChar[@w:fldCharType="end"]'):
            break
        p = p.getnext()
    else:
        raise ValueError("未找到完整目录域，请在 Word/WPS 中核对。")
    if matches and len(rows) == len(headings):
        return numbers

    # New, removed or renamed headings need a fresh index, including its bookmarks.
    first._p.addprevious(make_toc_field_paragraph(doc))
    for row in rows:
        row.getparent().remove(row)
    for mark in doc._element.xpath('.//w:bookmarkStart[starts-with(@w:name,"ReportHeading")]'):
        if re.fullmatch(r"ReportHeading\d+", mark.get(qn("w:name"))):
            marker_id = mark.get(qn("w:id"))
            for end in mark.getparent().xpath("./w:bookmarkEnd"):
                if end.get(qn("w:id")) == marker_id:
                    end.getparent().remove(end)
            mark.getparent().remove(mark)
    return None


def populate(doc):
    if not doc._element.xpath('.//w:tblCaption[@w:val="ReportCoverMetadata"]'):
        raise ValueError("Expected the built-in cover with ReportCoverMetadata")
    headings = [p for p in doc.paragraphs if p.style.name in ("Heading 1", "Heading 2", "Heading 3")]
    fields = [p for p in doc.paragraphs if p._p.xpath('./w:r/w:instrText[contains(., "TOC ")]')]
    if not headings or len(fields) != 1:
        raise ValueError("Expected generated headings and one automatic TOC field")
    entry = fields[0]
    if entry.text != "目录将在 Word 中更新。":
        numbers = cached_numbers(doc, entry, headings)
        if numbers is not None:
            return [h.text for h in headings], numbers, True
        return populate(doc)
    end = entry.runs[-1]._r
    entry._p.remove(end)
    entry.runs[-1].clear()
    styles = {s.name.lower(): s for s in doc.styles}
    numbers = []
    start_id = 1 + max((int(x) for x in doc._element.xpath('.//w:bookmarkStart/@w:id')), default=0)
    for i, heading in enumerate(headings):
        if i:
            following = doc.add_paragraph()
            entry._p.addnext(following._p)
            entry = following
        entry.style = styles["toc " + heading.style.name[-1]]
        anchor = f"ReportHeading{i}"
        start = OxmlElement("w:bookmarkStart")
        start.set(qn("w:name"), anchor)
        stop = OxmlElement("w:bookmarkEnd")
        for mark in (start, stop):
            mark.set(qn("w:id"), str(start_id + i))
        heading._p.insert(1, start)
        heading._p.append(stop)
        link = OxmlElement("w:hyperlink")
        link.set(qn("w:anchor"), anchor)
        link.append(entry.add_run(heading.text)._r)
        entry._p.append(link)
        entry.add_run("\t")
        page = OxmlElement("w:fldSimple")
        page.set(qn("w:instr"), f" PAGEREF {anchor} \\h ")
        run = entry.add_run("1")
        numbers.append(run)
        page.append(run._r)
        entry._p.append(page)
    entry._p.append(end)
    return [h.text for h in headings], numbers, False


def check_cover_fonts(page):
    """Built-in headings use one CJK face per baseline, even if the PDF splits a word."""
    fonts = {}
    text = page.get_textpage()
    try:
        for obj in page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_TEXT], textpage=text):
            if obj.get_font_size() < 15:
                continue
            value = obj.extract()
            if "\ufffd" in value:
                raise ValueError("封面标题有缺字，请安装完整的中文字体后重新导出。")
            if re.search(r"[\u3400-\u9fff\U00020000-\U000323af]", value):
                row = round(obj.get_matrix().f, 1)
                faces = fonts.setdefault(row, set())
                faces.add(obj.get_font().get_base_name().split("+")[-1])
                if len(faces) > 1:
                    raise ValueError("封面同一行中文标题混用了字体，请检查缺字或嵌入的子集后重导：" +
                                     "、".join(sorted(faces)))
    finally:
        text.close()


def page_numbers(pdf, titles):
    def compact(text):
        return re.sub(r"\s+", "", text)

    with pdfium.PdfDocument(pdf) as document:
        cover = document[0]
        try:
            check_cover_fonts(cover)
        finally:
            cover.close()
        outline = list(document.get_toc())
        if [compact(b.get_title()) for b in outline] != [compact(t) for t in titles]:
            raise ValueError("PDF outline does not match headings. Check fonts and heading styles.")
        indices = [b.get_dest().get_index() for b in outline]
        if indices[0] < 2 or indices != sorted(indices):
            raise ValueError("Expected a cover, TOC and ordered body headings")
        for index in sorted(set(indices)):
            page = document[index]
            try:
                text = page.get_textpage()
                rendered = text.get_text_bounded(left=190, bottom=0, right=405, top=65).strip()
                text.close()
            finally:
                page.close()
            footer = re.search(r"(?:^|\s)(\d+)$", rendered)
            if not footer or int(footer[1]) != index - indices[0] + 1:
                raise ValueError(f"Unexpected body footer at PDF page {index + 1}")
        return [str(n - indices[0] + 1) for n in indices]


def export_pdf(source: Path, folder: Path, profile: str, soffice: str, *, runner=None) -> Path:
    """Export a working copy without rewriting custom templates or existing Word fields."""
    # Some bundled macOS headless builds cannot find the system's CJK fonts.
    env = os.environ.copy()
    if sys.platform == "win32":
        # A headless PDF export can block on an offline network printer.
        # Limit these settings to the converter, leaving desktop Office alone.
        env.setdefault("SAL_DISABLE_PRINTERLIST", "1")
        env.setdefault("SAL_DISABLE_DEFAULTPRINTER", "1")
    if sys.platform == "darwin" and not env.get("FONTCONFIG_FILE"):
        for config in (Path("/opt/homebrew/etc/fonts/fonts.conf"), Path("/usr/local/etc/fonts/fonts.conf")):
            if config.is_file():
                env["FONTCONFIG_FILE"] = str(Path(__file__).resolve().parents[1] / "skill-assets/macos-fonts.conf")
                break
    target = folder / source.with_suffix(".pdf").name
    if target.exists():
        raise ValueError("Office export needs a clean directory")
    command = [soffice, profile, "--headless", "--convert-to", "pdf", "--outdir", str(folder), str(source)]
    proc = (runner or subprocess.run)(command, timeout=120, env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, errors="replace")
    if proc.returncode or not target.is_file():
        raise RuntimeError(f"Office PDF export failed: {proc.stdout[-800:]}")
    return target


def preview(source: Path, output: Path, soffice: str, *, runner=None) -> None:
    if output.exists():
        raise ValueError("Choose a new output directory")
    if source.suffix.lower() != ".docx":
        raise ValueError("Expected .docx input")
    doc = Document(source)
    from build_report import remove_template_subsets

    titles, numbers, reuse = populate(doc)
    if remove_template_subsets(doc):
        reuse = False
    # A standalone break can spill to a new page when the previous table ends at the margin.
    for heading in doc.paragraphs:
        if heading.style.name not in ("Heading 1", "Heading 2", "Heading 3"):
            continue
        # Older built-in drafts can leave a subheading alone below a newly inserted figure.
        fmt = heading.style.paragraph_format
        if fmt.keep_with_next is None:
            fmt.keep_with_next = True
            reuse = False
        before = heading._p.getprevious()
        if before is not None and before.tag == qn("w:p") and before.xpath(
                './w:r[count(../*)=1 and count(*)=1]/w:br[@w:type="page"]'):
            heading.paragraph_format.page_break_before = True
            before.getparent().remove(before)
            reuse = False
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp).resolve()
        profile = "-env:UserInstallation=" + (work / "profile").as_uri()
        for attempt in range(3):
            folder = work / str(attempt)
            folder.mkdir()
            path = folder / source.name
            if reuse and attempt == 0:
                shutil.copyfile(source, path)
            else:
                doc.save(path)
            pdf = export_pdf(path, folder, profile, soffice, runner=runner)
            pages = page_numbers(pdf, titles)
            if pages == [run.text for run in numbers]:
                folder.rename(output)
                return
            for run, number in zip(numbers, pages):
                run.text = number
        raise ValueError("TOC pages did not stabilize. Update the fields in the target office application.")


if __name__ == "__main__":
    from portable_tools import activate
    activate()
    from office_export import OFFICES, word_pair

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New directory for the DOCX copy and matching PDF")
    engine = parser.add_mutually_exclusive_group()
    engine.add_argument("--soffice", help="Use this specific LibreOffice executable")
    engine.add_argument("--office", choices=OFFICES, default="auto")
    args = parser.parse_args()
    try:
        if args.soffice:
            preview(args.source, args.output, args.soffice)
        else:
            if args.output.exists() or args.output.is_symlink():
                raise ValueError("Choose a new output directory")
            if args.source.suffix.lower() != ".docx":
                raise ValueError("Expected .docx input")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
                editable, _, details = word_pair(args.source, Path(tmp), office=args.office)
                editable.parent.rename(args.output)
                print("Office:", details["office"])
                for warning in details["office_warnings"]:
                    print(warning, file=sys.stderr)
    except (ValueError, OSError, RuntimeError, ImportError, subprocess.SubprocessError) as error:
        parser.error(str(error))
