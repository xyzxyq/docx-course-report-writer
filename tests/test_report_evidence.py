import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from qa_report import check, check_table, plan


class ReportEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.sample = ROOT / "docs/sample-report.docx"
        self.example = ROOT / "examples/sample-report"
        self.record = json.loads((self.example / "checks.json").read_text(encoding="utf-8"))
        self.record["tables"][0]["source"] = str(self.example / "results.csv")
        figure = self.record["figures"][0]
        figure["files"] = {str(self.example / f): digest for f, digest in figure["files"].items()}

    def test_budget_rounding_and_no_invented_weights(self):
        self.record["body_budget"] = 4011
        self.assertEqual(4011, sum(r["suggested_chars"] for r in plan(self.record)))
        self.record["rubric"][0].pop("weight")
        with self.assertRaises(ValueError):
            plan(self.record)
        for r in self.record["rubric"]:
            r.pop("weight", None)
        self.assertNotIn("suggested_chars", plan(self.record)[0])
        self.record["rubric"].append(self.record["rubric"][0])
        with self.assertRaises(ValueError):
            plan(self.record)

    def test_final_artifact_and_wrong_section(self):
        summary = check(self.record, self.sample)
        self.assertEqual((summary["located"], summary["failures"]), (5, []))
        report = Document(self.sample)
        explanation = next(p for p in report.paragraphs if "漏掉第六组" in p.text)
        # The words remain in the file, but the criterion is no longer addressed in 2.2.
        report.add_paragraph(explanation.text)
        explanation.text = "结果符合预期。"
        changed = self.folder / "weak.docx"
        report.save(changed)
        result = check(self.record, changed)
        self.assertEqual(result["located"], 4)
        self.assertIn("反例分析", result["failures"][0])
        self.assertNotEqual(result["artifact_sha256"], summary["artifact_sha256"])

    def test_ambiguous_or_missing_headings_cannot_pass(self):
        doc = Document(self.sample)
        doc.add_heading("1.1 时间边界", 2)
        dup = self.folder / "duplicate.docx"
        doc.save(dup)
        self.assertIn("2 处", check(self.record, dup)["failures"][0])
        self.record["rubric"][0]["section"] = "不存在"
        self.assertIn("0 处", check(self.record, self.sample)["failures"][0])

    def test_results_match_program_and_wrong_cell_is_detected(self):
        output = subprocess.check_output([sys.executable, self.example / "booking.py"])
        self.assertEqual(output.decode("utf-8").splitlines(),
                         (self.example / "results.csv").read_text(encoding="utf-8").splitlines())
        doc = Document(self.sample)
        table = doc.tables[-1]
        self.assertEqual(table.cell(6, 2).text, "60 分钟")
        table.cell(6, 2).text = "0 分钟"
        bad = self.folder / "wrong.docx"
        doc.save(bad)
        result = check(self.record, bad)
        self.assertEqual(5, result["located"])
        self.assertEqual(len(result["failures"]), 1)
        self.assertIn("09:30 至 11:30", result["failures"][0])
        table.cell(6, 2).text = "60 分钟"
        p = next(p for p in doc.paragraphs if "却覆盖了全部" in p.text)
        p.text = p.text.replace("60 分钟", "60 秒")
        doc.save(bad)
        self.assertIn("正文应包含", check(self.record, bad)["failures"][0])

    def test_table_only_and_duplicate_or_missing_data(self):
        record = {"tables": self.record["tables"]}
        self.assertEqual(check(record, self.sample)["failures"], [])
        source = self.folder / "data.csv"
        lines = (self.example / "results.csv").read_text(encoding="utf-8").splitlines()
        record["tables"][0]["source"] = str(source)
        for rows in (lines + [lines[1]], lines[:-1], [lines[0], "空,缺,,无效"]):
            source.write_text("\n".join(rows), encoding="utf-8")
            self.assertTrue(check(record, self.sample)["failures"])

    def test_pdf_must_preserve_numeric_cell_boundaries(self):
        (self.folder / "pairs.csv").write_text("x,y\n1,23\n")
        spec = {"source": "pairs.csv", "section": "T", "key": ["x"]}
        for line, failed in [("1   23", False), ("12 3", True), ("123", True)]:
            result = check_table(spec, self.folder, {"T": [["x y", line]]}, docx=False)
            self.assertEqual(bool(result["failures"]), failed)

    def test_robot_pdf_with_compound_keys(self):
        root = ROOT / "examples/robot-path-report"
        record = json.loads((root / "checks.json").read_text(encoding="utf-8"))
        result = check(record, root / "report.pdf", root)
        self.assertEqual(result["failures"], [])
        self.assertEqual(result["tables"][0]["rows"], 8)

    def test_figure_connections_break_on_changed_prose_or_media(self):
        doc = Document(self.sample)
        p = next(p for p in doc.paragraphs if "乙的申请" in p.text)
        p.text = p.text.replace("半小时", "一小时")
        wrong = self.folder / "figure.docx"
        doc.save(wrong)
        self.assertIn("图文", check(self.record, wrong)["failures"][0])
        self.record["figures"][0]["embedded"] = []
        self.assertIn("嵌入图", check(self.record, self.sample)["failures"][0])
        self.record["figures"][0]["files"][str(self.example / "results.csv")] = "changed"
        self.assertIn("来源已变", check(self.record, self.sample)["failures"][0])

    def test_pdf_uses_body_not_contents(self):
        self.assertEqual(check(self.record, self.sample.with_suffix(".pdf"))["failures"], [])
        self.record["rubric"][0]["anchors"] = ["1.1 时间边界"]
        self.assertEqual(check(self.record, self.sample.with_suffix(".pdf"))["located"], 4)
