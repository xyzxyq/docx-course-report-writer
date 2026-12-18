#!/usr/bin/env python3
"""Screen one editable diagram slide and its single-page PDF. Requires PyMuPDF."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import posixpath
from xml.etree import ElementTree as ET
import zipfile

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def inspect(pptx: Path, pdf: Path, slide: int = 1) -> dict:
    import pymupdf

    with zipfile.ZipFile(pptx) as deck:
        presentation = ET.fromstring(deck.read("ppt/presentation.xml"))
        ids = presentation.findall("./p:sldIdLst/p:sldId", NS)
        size = presentation.find("p:sldSz", NS)
        if not 1 <= slide <= len(ids) or size is None:
            raise ValueError("Invalid slide index or missing slide size")
        rid = ids[slide - 1].attrib[f"{{{NS['r']}}}id"]
        relationships = ET.fromstring(deck.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relationships
                   if r.get("Type", "").endswith("/slide") and r.get("TargetMode") != "External"}
        path = posixpath.normpath(posixpath.join("ppt", targets[rid])).lstrip("/")
        root = ET.fromstring(deck.read(path))
    labels = [t.text for t in root.findall(".//p:sp/p:txBody//a:t", NS) if (t.text or "").strip()]
    report = dict(slide=slide, shapes=len(root.findall(".//p:sp", NS)),
                  groups=len(root.findall(".//p:grpSp", NS)), connectors=len(root.findall(".//p:cxnSp", NS)),
                  text_runs=len(labels), pictures=len(root.findall(".//p:pic", NS)),
                  picture_fills=len(root.findall(".//a:blip", NS)))
    with pymupdf.open(pdf) as document:
        if not document.is_pdf or document.needs_pass or len(document) != 1:
            raise ValueError("Export the selected slide as a single unencrypted PDF")
        page = document[0]
        slide_ratio = int(size.attrib["cx"]) / int(size.attrib["cy"])
        report.update(paths=len(page.get_drawings()), images=len(page.get_image_info()),
                      aspect_error=abs(page.rect.width / page.rect.height / slide_ratio - 1))
    issues = []
    if not labels or report["shapes"] + report["connectors"] < 2:
        issues.append("Missing native diagram objects or editable labels")
    if report["pictures"] or report["picture_fills"]:
        issues.append("Picture objects or fills require inspection and native reconstruction")
    if report["images"] or not report["paths"]:
        issues.append("Raster content or missing vector paths in the exported PDF")
    if report["aspect_error"] > 0.01:
        issues.append("Slide and PDF aspect ratios differ by more than 1%")
    report["issues"] = issues
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--slide", type=int, default=1)
    args = parser.parse_args()
    try:
        result = inspect(args.pptx, args.pdf, args.slide)
    except (ImportError, OSError, KeyError, ValueError, RuntimeError, ET.ParseError,
            zipfile.BadZipFile, ZeroDivisionError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    print("Structural screen only. Compare the reference, actual slide render and final report visually.")
    raise SystemExit(1 if result["issues"] else 0)
