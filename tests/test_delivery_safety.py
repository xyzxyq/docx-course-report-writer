"""Regressions from complete report builds, including negative controls."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from docx import Document

ROOT = Path(__file__).resolve().parents[1]


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "school.docx"
        self.out = self.root / "report.docx"
        self.draft = self.root / "body.md"
        self.draft.write_text("# 实验一 调度\n两组实验一致采用固定步长。", encoding="utf-8")

    def call(self, script, *args, ok=True):
        cmd = [sys.executable, ROOT / "scripts" / (script + ".py"), *args]
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=120)
        self.assertEqual(ok, result.returncode == 0, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def build(self, *args, ok=True):
        return self.call("route_report_output", "--format", "docx", "--draft", self.draft,
                         "--output", self.out, *args, ok=ok)

    def test_cover_table_and_footer_survive_without_toc(self):
        doc = Document()
        doc.add_paragraph("课程报告")
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "学生姓名"
        table.cell(0, 1).text = "{{STUDENT_NAME}}"
        doc.sections[0].footer.paragraphs[0].text = "教学办公室"
        doc.save(self.src)
        saved = self.src.read_bytes()
        self.build("--template", self.src, "--student-name", "同学甲")
        final = Document(self.out)
        self.assertEqual(final.tables[0].cell(0, 1).text, "同学甲")
        self.assertEqual(final.sections[0].footer.paragraphs[0].text, "教学办公室")
        self.assertEqual(saved, self.src.read_bytes())
        check = ["qa_docx_report", "--docx", self.out, "--template-fidelity-template", self.src]
        self.call(*check, "--template-marker", "教学办公室")
        # A restart attribute alone cannot turn an institutional footer into a visible page number.
        self.call(*check, "--require-body-page-start-1", ok=False)
        self.build("--template", self.src, "--student-name", "同学甲", "--no-toc", "--force")
        self.assertEqual(2, len(Document(self.out).sections))
        final._element.body.remove(final.tables[0]._tbl)
        final.save(self.out)
        self.assertIn("table", self.call(*check, ok=False))

    def test_ambiguous_template_and_existing_draft(self):
        doc = Document()
        doc.add_paragraph("目录")
        doc.add_heading("第一章 概述", 1)
        doc.add_paragraph("应保留")
        doc.add_heading("第二章 结果", 1)
        doc.add_paragraph("附录")
        doc.save(self.src)
        record = self.root / "record.json"
        record.write_text(json.dumps(dict(template="existing", format="docx", logo="preserve", style="原稿", ai=False)))
        self.assertIn("revise_docx", self.build("--template", self.src, "--intake", record, ok=False))
        self.assertIn("sample-start", self.build("--template", self.src, ok=False))
        self.build("--template", self.src, "--sample-start", "找不到", ok=False)
        self.assertFalse(self.out.exists())
        self.build("--template", self.src, "--sample-start", "第一章 概述")
        self.assertNotIn("应保留", Document(self.out)._element.xml)
        self.call("qa_docx_report", "--docx", self.out, "--template-fidelity-template", self.src, ok=False)

    def test_stale_words_are_specific_to_assignment(self):
        self.build()
        self.call("qa_docx_report", "--docx", self.out)
        self.call("qa_docx_report", "--docx", self.out, "--stale-term", "固定步长", ok=False)

    def test_missing_references_and_bad_ranges(self):
        for citation in ("[9]", "[4-2]", "[1-999999999]"):
            self.draft.write_text("# 方法\n按公式计算"+citation+"。", encoding="utf-8")
            self.build(ok=False)
        self.assertFalse(self.out.exists())

    def test_bibliography_checked_in_both_directions(self):
        doc = Document()
        doc.add_paragraph("比较[1,3–4]。")
        doc.add_heading("参考文献", 1)
        for n in (1, 3, 4):
            doc.add_paragraph(f"[{n}] 资料。")
        doc.save(self.out)
        self.call("qa_references", self.out)
        doc.paragraphs[0].text = "错引[9]。"
        doc.save(self.out)
        for args in [("qa_references", self.out), ("qa_docx_report", "--docx", self.out)]:
            error = self.call(*args, ok=False)
            self.assertIn("9", error)
            self.assertIn("未引用", error)

    def test_intervals_and_python_indices_are_not_citations(self):
        self.call("qa_references", ROOT / "examples/robot-path-report/report.pdf")
        self.draft.write_text("# 方法\n范围为 [2, 6]。\n\n```python\nx = a[1]\n```", encoding="utf-8")
        self.build()
        self.call("qa_docx_report", "--docx", self.out, "--require-superscript-citations")

    def test_table_citations_and_split_runs_are_checked(self):
        refs = self.root / "refs.txt"
        refs.write_text("[1] 标准[S].", encoding="utf-8")
        self.draft.write_text("# 证据\n表题：公开数据[1]\n|项目|值|\n|---|---|\n|数据[1]|7|\n\n{{REFERENCES}}", encoding="utf-8")
        self.build("--refs", refs)
        args = ["qa_docx_report", "--docx", self.out, "--require-superscript-citations"]
        self.call(*args)
        doc = Document(self.out)
        p = doc.tables[-1].cell(1, 0).paragraphs[0]
        p.text = "数据["
        p.add_run("1]")
        doc.save(self.out)
        self.assertIn("Plain body-sized", self.call(*args, ok=False))

    @unittest.skipUnless(shutil.which("latexmk") and shutil.which("xelatex"), "XeLaTeX required")
    def test_absolute_input_cannot_hide_a_missing_dependency(self):
        folder = self.root / "tex"
        folder.mkdir()
        part = folder / "data.tex"
        part.write_text("Included.")
        main = folder / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}\input{" + part.resolve().as_posix()
                        + r"}\end{document}")
        pdf = self.root / "result.pdf"
        pdf.write_bytes(b"keep")
        self.call("route_report_output", "--format", "latex", "--source", main, "--output", pdf,
                  "--force", ok=False)
        self.assertEqual(pdf.read_bytes(), b"keep")
        self.assertFalse(list(self.root.glob("result-sources-*")))

    def test_snapshot_contains_only_build_inputs(self):
        for fmt, tool, source, body in [
            ("typst", "typst", "main.typ", '#include "part.typ"'),
            ("latex", "latexmk", "main.tex", r"\documentclass{article}\begin{document}\input{part.tex}\end{document}"),
        ]:
            with self.subTest(fmt=fmt):
                if not shutil.which(tool) or (fmt == "latex" and not shutil.which("xelatex")):
                    self.skipTest(tool + " required")
                root = self.root / fmt
                root.mkdir()
                (root / source).write_text(body)
                part = source.replace("main.", "part.")
                (root / part).write_text("Included.")
                for private in [".env", "another.docx", "notes.md", "old.pdf", "unrelated.tex", "notes.txt",
                                "private.png", ".DS_Store", "id.json", "old.bib", "old.aux"]:
                    (root / private).write_text("marker")
                self.call("route_report_output", "--format", fmt, "--source", root / source,
                          "--output", self.root / (fmt + ".pdf"))
                bundle = next(p for p in self.root.glob(fmt + "-sources-*") if p.is_dir())
                self.assertEqual(sorted([source, part]), sorted(p.name for p in bundle.iterdir()))
