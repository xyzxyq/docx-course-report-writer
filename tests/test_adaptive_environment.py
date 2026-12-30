"""Exercise failover without requiring Office licensing or changing the host."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pymupdf
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_environment as env
import office_export as office
import route_report_output as router
import review_live


class AdaptiveExport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.source = self.work / "课程 [审阅].docx"
        doc = Document()
        doc.add_paragraph("保留学校模板")
        doc.save(self.source)
        self.original = self.source.read_bytes()
        self.calls = []
        self.providers = [("word", "pwsh", "Word.Application"), ("wps", "pwsh", "KWPS.Application")]
        providers = patch.object(office, "exporters", return_value=self.providers)
        providers.start()
        self.addCleanup(providers.stop)

    def run_com(self, cmd, **kwargs):
        provider = cmd[cmd.index("-ProgId") + 1]
        self.calls.append(provider)
        path = Path(cmd[cmd.index("-DocxPath") + 1])
        self.assertNotEqual(path, self.source)
        self.assertEqual(path.read_bytes(), self.original)
        self.assertIn("-ReadOnlyExport", cmd)
        self.assertGreater(kwargs["timeout"], 0)
        self.assertNotIn("-KillExistingWord", cmd)
        if provider == "Word.Application":
            path.write_bytes(b"broken")
            path.with_suffix(".pdf").write_bytes(b"partial")
            raise subprocess.TimeoutExpired(cmd, 1)
        with pymupdf.open() as doc:
            doc.new_page().insert_text((20, 50), "PDF test")
            doc.save(path.with_suffix(".pdf"))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def test_timeout_then_other_provider_uses_fresh_copy(self):
        editable, pdf, details = office.word_pair(self.source, self.work, self.run_com)
        self.assertEqual(self.calls, ["Word.Application", "KWPS.Application"])
        self.assertEqual(details["office"], "wps")
        self.assertIn("超时", details["office_warnings"][0])
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(editable.read_bytes(), self.original)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_explicit_provider_never_switches(self):
        with self.assertRaisesRegex(RuntimeError, "超时"):
            office.word_pair(self.source, self.work, self.run_com, office="word")
        self.assertEqual(self.calls, ["Word.Application"])
        self.assertFalse((self.work / "word").exists())
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_previous_provider_tried_first(self):
        office.word_pair(self.source, self.work, self.run_com, preferred="wps")
        self.assertEqual(self.calls, ["KWPS.Application"])

    def test_zero_exit_and_invalid_pdf_is_not_success(self):
        def fake(cmd, **options):
            path = Path(cmd[cmd.index("-DocxPath") + 1])
            path.with_suffix(".pdf").write_bytes(b"broken")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with self.assertRaisesRegex(RuntimeError, "导出未完成"):
            office.word_pair(self.source, self.work, fake)
        self.assertFalse((self.work / "word").exists())

    def test_missing_provider_and_corrupt_docx_are_distinct(self):
        self.providers.clear()
        with self.assertRaisesRegex(ValueError, "没有可用"):
            office.word_pair(self.source, self.work)
        self.source.write_bytes(b"partial")
        with self.assertRaisesRegex(ValueError, "无法打开"):
            office.word_pair(self.source, self.work)

    def test_verify_reports_invalid_backend_without_publication(self):
        with patch.object(env.subprocess, "run", return_value=subprocess.CompletedProcess(
                ["export"], 1, "", '{"error":"missing font"}')):
            result = env.verify("typst", "auto")
        self.assertFalse(result["ok"])
        self.assertIn("missing font", result["error"])
        self.assertIn("typst fonts", result["next"])

    def test_typst_fallback_and_missing_faces(self):
        with patch.object(router, "_run", return_value="Microsoft YaHei\nLibertinus Serif\n"):
            self.assertEqual(router._typst_fonts("typst"), dict(
                body="Microsoft YaHei", heading="Microsoft YaHei", latin="Libertinus Serif"))
        with patch.object(router, "_run", return_value="Times New Roman\n"):
            with self.assertRaisesRegex(RuntimeError, "typst fonts"):
                router._typst_fonts("typst")

    @unittest.skipUnless(os.name == "nt", "Windows directory junction")
    def test_junction_is_not_followed_by_watcher_or_staging(self):
        import _winapi
        project = self.work / "project"
        project.mkdir()
        main = project / "main.typ"
        main.write_text("example", encoding="utf-8")
        _winapi.CreateJunction(str(self.work), str(project / "loop"))
        self.assertTrue(router.project_link(project / "loop"))
        _, stamps = review_live.signature(dict(key="a", source=str(main), project=str(project)))
        self.assertEqual([s[0] for s in stamps], [str(main)])
        with patch.object(router.shutil, "which", return_value="typst"), \
                patch.object(sys, "argv", ["route", "--format", "typst", "--source", str(main),
                                          "--output", str(self.work / "out.pdf")]):
            with self.assertRaisesRegex(SystemExit, "junction"):
                router.main()
