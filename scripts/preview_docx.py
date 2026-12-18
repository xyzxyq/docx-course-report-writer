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


def populate(doc):
    if not doc._element.xpath('.//w:tblCaption[@w:val="ReportCoverMetadata"]'):
        raise ValueError("Expected a freshly generated built-in cover, not a custom template")
    headings = [p for p in doc.paragraphs if p.style.name in ("Heading 1", "Heading 2", "Heading 3")]
    fields = [p for p in doc.paragraphs if p._p.xpath('./w:r/w:instrText[contains(., "TOC ")]')]
    if not headings or len(fields) != 1 or fields[0].text != "目录将在 Word 中更新。":
        raise ValueError("Expected generated headings and one fresh automatic TOC field")
    entry = fields[0]
    end = entry.runs[-1]._r
    entry._p.remove(end)
    entry.runs[-1].clear()
    styles = {s.name.lower(): s for s in doc.styles}
    numbers = []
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
            mark.set(qn("w:id"), str(i + 1))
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
    return [h.text for h in headings], numbers


def page_numbers(pdf, titles):
    def compact(text):
        return re.sub(r"\s+", "", text)

    with pdfium.PdfDocument(pdf) as document:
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


def preview(source: Path, output: Path, soffice: str) -> None:
    if output.exists():
        raise ValueError("Choose a new output directory")
    if source.suffix.lower() != ".docx":
        raise ValueError("Expected .docx input")
    # Some bundled macOS headless builds cannot find the system's CJK fonts.
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("FONTCONFIG_FILE"):
        for config in (Path("/opt/homebrew/etc/fonts/fonts.conf"), Path("/usr/local/etc/fonts/fonts.conf")):
            if config.is_file():
                env["FONTCONFIG_FILE"] = str(config)
                break
    doc = Document(source)
    titles, numbers = populate(doc)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp).resolve()
        profile = "-env:UserInstallation=" + (work / "profile").as_uri()
        for attempt in range(3):
            folder = work / str(attempt)
            folder.mkdir()
            path = folder / source.name
            doc.save(path)
            subprocess.run([soffice, profile, "--headless", "--convert-to", "pdf",
                            "--outdir", str(folder), str(path)], check=True, timeout=120, env=env)
            pages = page_numbers(path.with_suffix(".pdf"), titles)
            if pages == [run.text for run in numbers]:
                folder.rename(output)
                return
            for run, number in zip(numbers, pages):
                run.text = number
        raise ValueError("TOC pages did not stabilize. Update the fields in the target office application.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New directory for the DOCX copy and matching PDF")
    parser.add_argument("--soffice", default=shutil.which("soffice") or "soffice")
    args = parser.parse_args()
    try:
        preview(args.source, args.output, args.soffice)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))
