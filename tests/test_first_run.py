"""Regressions from clean Windows installs and report conversions."""
import hashlib
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.enum.text import WD_BREAK
from docx.enum.section import WD_SECTION

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bootstrap
import office_export
import portable_tools
from qa_docx_report import has_page_break_before_reference
from report_crossrefs import typst_refs
from route_report_output import build_hint


class FirstInstall(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()

    def test_do_not_reuse_nonempty_directory(self):
        original = self.root / "notes.txt"
        original.write_text("keep")
        with self.assertRaisesRegex(ValueError, "nonempty"):
            bootstrap.prepare_python(self.root)
        self.assertEqual(original.read_text(), "keep")

    def test_verified_offline_archive_and_corrupt_cache(self):
        package = self.root / "tool.zip"
        with ZipFile(package, "w") as z:
            z.writestr("tool/test.txt", "ok")
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        with patch.dict(os.environ, DUEDONE_CACHE=str(self.root)), patch.object(portable_tools, "urlopen") as net:
            with portable_tools.archive("https://example.invalid/tool.zip", digest, self.root) as archive:
                self.assertEqual(archive.read("tool/test.txt"), b"ok")
            package.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                portable_tools.archive("https://example.invalid/tool.zip", digest, self.root)
            net.assert_not_called()

    def test_ascii_location_for_tex_only(self):
        venv = self.root / "含中文 路径"
        with patch.dict(os.environ, LOCALAPPDATA=str(self.root)):
            home = portable_tools.tex_home(venv)
            self.assertTrue(home.relative_to(self.root).as_posix().isascii())
            self.assertNotEqual(home, portable_tools.tex_home(venv / "other"))
            self.assertIn(venv / "typst", portable_tools.tool_dirs(venv))

    def test_no_implicit_system_install_or_office_substitution(self):
        with patch.object(portable_tools, "libreoffice") as install:
            for office, allow in [("word", True), ("wps", True), ("auto", False)]:
                with self.assertRaises(ValueError):
                    bootstrap.install_missing(self.root, "docx", {"office_candidates": []}, office, allow)
            install.assert_not_called()
            bootstrap.install_missing(self.root, "docx", {"office_candidates": []}, "auto", True)
            install.assert_called_once()

    def test_failure_does_not_hide_other_formats(self):
        with patch.object(bootstrap, "prepare_python", return_value=Path(sys.executable)), \
                patch.object(bootstrap, "verify", side_effect=[ValueError("failed"), {"verification": {"ok": True}}]) as check, \
                patch.object(sys, "argv", ["bootstrap", "--format", "docx", "--format", "typst"]):
            self.assertEqual(bootstrap.main(), 3)
            self.assertEqual(check.call_count, 2)

    def test_wps_shadowing_word(self):
        for command, expected in [(r'"C:\Program Files\Microsoft Office\WINWORD.EXE" /Automation', "word"),
                                  (r"C:\Kingsoft\WPSOFF~1\office6\wps.exe /Automation", "wps"),
                                  ("other-provider", None)]:
            self.assertEqual(office_export.server_provider(command), expected)


class ReportRegression(unittest.TestCase):
    def test_reference_heading_break_inherited_and_disabled(self):
        doc = Document()
        doc.add_paragraph("正文")
        title = doc.add_heading("参考", level=1)
        title.add_run("文献")
        title.style.paragraph_format.page_break_before = True
        doc.add_paragraph("正文也可以提到参考文献")
        self.assertTrue(has_page_break_before_reference(doc))
        title.paragraph_format.page_break_before = False
        self.assertFalse(has_page_break_before_reference(doc))
        title.paragraph_format.page_break_before = True
        self.assertTrue(has_page_break_before_reference(doc))

    def test_reference_break_in_previous_paragraph_or_same_run(self):
        doc = Document()
        doc.add_page_break()
        p = doc.add_paragraph("正文")
        heading = doc.add_paragraph("参考文献")
        self.assertFalse(has_page_break_before_reference(doc))
        p.add_run().add_break(WD_BREAK.PAGE)
        self.assertTrue(has_page_break_before_reference(doc))
        p.add_run("其他内容")
        self.assertFalse(has_page_break_before_reference(doc))
        heading.clear()
        run = heading.add_run()
        run.add_break(WD_BREAK.PAGE)
        run.add_text("参考文献")
        self.assertTrue(has_page_break_before_reference(doc))

    def test_reference_new_page_vs_continuous_section(self):
        for start, expected in [(WD_SECTION.NEW_PAGE, True), (WD_SECTION.CONTINUOUS, False)]:
            doc = Document()
            doc.add_paragraph("正文")
            doc.add_section(start)
            doc.add_heading("参考文献", level=1)
            self.assertEqual(has_page_break_before_reference(doc), expected)

    def test_typst_only_converts_confirmed_numbers_in_prose(self):
        labels = {"图1": "fig-first", "表2.1": "tab-data", "图270": "fig-270"}
        self.assertEqual(typst_refs("如图 1所示，见表 2.1。", labels),
                         "如#ref(<fig-first>)所示，见#ref(<tab-data>)。")
        text = "样图 270° 版本、图270 度、原图 1、图12、图1.1、图1-2、表2。"
        self.assertEqual(typst_refs(text, labels), text)
        self.assertEqual(typst_refs("图1", {"图1": "bad>"}), "图1")

    def test_compile_hints(self):
        for error, hint in [(r"Misplaced \noalign. l.209 \bottomrule", "内联"),
                            (r"Undefined control sequence. B=\varnothing", "amssymb"),
                            (r"Erroneous variable \g__xeCJK_boundary_par", "TikZ"),
                            ("error: label <fig-270> does not exist in the document", "样图")]:
            self.assertIn(hint, build_hint(error))
        self.assertEqual(build_hint("unknown error"), "")
