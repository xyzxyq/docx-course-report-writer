from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from revise_docx import apply_edits, comments, revise
from qa_report import check


class ScopedRevision(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.fixture = ROOT / "examples/feedback"
        self.source = self.fixture / "draft.docx"
        self.out = self.work / "result.docx"
        self.record = json.loads((self.fixture / "edits.json").read_text(encoding="utf-8"))

    def test_review_then_revision_on_real_sample(self):
        command = [sys.executable, ROOT / "scripts/revise_docx.py", self.source]
        before = self.source.read_bytes()
        notes = json.loads(subprocess.check_output(command + ["--list-comments"]))
        self.assertEqual(len(notes), 1)
        result = json.loads(subprocess.check_output(command + ["--intake", self.fixture / "edits.json",
                                                              "--output", self.out]))
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(result["linked_comments"], [notes[0]["id"]])
        self.assertEqual(result["unlinked_comments"], [])
        old, new = Document(self.source), Document(self.out)
        self.assertEqual(len(old.paragraphs), len(new.paragraphs))
        changes = [i for i, (a, b) in enumerate(zip(old.paragraphs, new.paragraphs)) if a._p.xml != b._p.xml]
        self.assertEqual(changes, notes[0]["paragraphs"])
        self.assertEqual(new.paragraphs[changes[0]].text, self.record["edits"][0]["after"])
        self.assertEqual([t._tbl.xml for t in old.tables], [t._tbl.xml for t in new.tables])
        with ZipFile(self.source) as a, ZipFile(self.out) as b:
            self.assertEqual(a.namelist(), b.namelist())
            self.assertEqual([n for n in a.namelist() if a.read(n) != b.read(n)], ["word/document.xml"])
        root = ROOT / "examples/sample-report"
        checks = json.loads((root / "checks.json").read_text(encoding="utf-8"))
        self.assertTrue(check(checks, self.source, root)["failures"])
        for report in [self.out, self.fixture / "revised.docx"]:
            self.assertEqual(check(checks, report, root)["failures"], [])

    def test_conflicts_out_of_scope_and_late_failure_do_not_publish(self):
        edit = self.record["edits"][0]
        for invalid in (
            dict(edit, section="2.3 适用范围"), dict(edit, comment_id=9),
            dict(edit, before="不存在"), dict(edit, after=""), dict(edit, after="含\n换行"),
            dict(edit, before="。", section="2.3 适用范围"),
        ):
            with self.subTest(edit=invalid), self.assertRaises(ValueError):
                revise(self.source, self.out, dict(self.record, edits=[edit, invalid]))
            self.assertFalse(self.out.exists())
        for target in [self.source, self.fixture / "revised.docx"]:
            with self.assertRaises(ValueError):
                revise(self.source, target, self.record)
        with self.assertRaises(ValueError):
            revise(self.source, self.out, dict(self.record, task="review"))

    def test_same_text_elsewhere_kept_and_unlinked_notes_reported(self):
        doc = Document()
        doc.add_heading("背景", 1)
        run = doc.add_paragraph().add_run("已有结果")
        cid = doc.add_comment(run, "保留此处").comment_id
        doc.add_heading("讨论", 1)
        p = doc.add_paragraph()
        p.add_run("已有").bold = True
        p.add_run("结果")
        doc.add_heading("附录", 1)
        doc.add_paragraph("已有结果")
        edit = dict(section="讨论", before="已有结果", after="已核对的结果")
        with self.assertRaises(ValueError):
            apply_edits(doc, [dict(edit, comment_id=cid)])
        result = apply_edits(doc, [edit])
        self.assertEqual(result["unlinked_comments"], [cid])
        self.assertEqual(comments(doc)[cid]["paragraphs"], [1])
        self.assertEqual(doc.paragraphs[1].text, doc.paragraphs[5].text)
        self.assertEqual(p.text, edit["after"])
        self.assertTrue(p.runs[0].bold)

    def test_wrong_embedded_asset_does_not_pass(self):
        root = ROOT / "examples/sample-report"
        checks = json.loads((root / "checks.json").read_text(encoding="utf-8"))
        with ZipFile(self.fixture / "revised.docx") as old, ZipFile(self.out, "w") as dest:
            for item in old.infolist():
                data = old.read(item)
                if item.filename.endswith(".svg"):
                    data = (ROOT / "examples/robot-path-report/clearance.svg").read_bytes()
                dest.writestr(item, data)
        self.assertIn("嵌入图", check(checks, self.out, root)["failures"][0])
