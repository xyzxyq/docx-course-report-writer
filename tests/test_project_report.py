from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_report import parse_tokens, prepare_references
from qa_references import docx_problems, pdf_lines, reference_problems
from qa_vector_figure import inspect

try:
    import pymupdf
except ImportError:
    pymupdf = None

try:
    import pypdfium2
except ImportError:
    pypdfium2 = None


class ReportSourcesTest(unittest.TestCase):
    def test_caption_after_lead_in_and_empty_edge_cells(self):
        intro, listing, table = parse_tokens(
            "说明段落。\n代码题：比较\n```python\nx = a < b\n```\n"
            "表题：检查\n|甲|乙|\n|---|---|\n|1||\n||2|\n")
        self.assertEqual(intro, ("p", "说明段落。"))
        self.assertEqual(listing[1]["caption"], "比较")
        self.assertEqual(table[1]["rows"], [["1", ""], ["", "2"]])
        with self.assertRaisesRegex(ValueError, "Inconsistent table"):
            parse_tokens("|甲|乙|\n|---|---|\n|1|\n")

    def test_detect_internal_entries_only_inside_bibliography(self):
        bad = ["参考本项目 README.md 文件", "当前工程的配置文件", "src/auth.py:18",
               "参考项目中的需求说明文件。", "C:\\project\\results.log", "/Users/student/app",
               "OpenAI Codex local skill package", "Recent Codex session audit", "file:///project/log"]
        for entry in bad:
            with self.subTest(entry=entry):
                self.assertEqual(1, len(reference_problems([
                    "src/auth.py", "参 考 文 献", "[1] 标准名称[S].", "[2] " + entry,
                    "附录 A", "src/auth.py"])))
        self.assertEqual([], reference_problems([
            "README.md", "References", "[1] Node.js Documentation[EB/OL].",
            "[2] Software v1.0[CP/OL]. https://github.com/o/p/releases/tag/v1",
            "[3] Report[J]. https://example.org/docs/paper.pdf", "Appendix A", "config.yml"]))

    def test_empty_references_do_not_create_a_page_or_hide_citations(self):
        for marker in ["# 参考文献", "{{REFERENCES}}", "# 参考文献\n{{REFERENCES}}",
                       "{{PAGEBREAK}}\n# References\n{{REFERENCES}}"]:
            self.assertEqual([("p", "正文")], prepare_references(parse_tokens("正文\n" + marker), None))
        with self.assertRaisesRegex(ValueError, "文献列表为空"):
            prepare_references(parse_tokens("正文[1]\n{{REFERENCES}}"), None)

    def test_docx_without_refs_argument_and_mixed_bibliography(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            draft, output, refs = (folder / f for f in ("body.md", "test.docx", "refs.md"))
            draft.write_text("# 实现\n规则说明。\n# 参考文献\n{{REFERENCES}}", encoding="utf-8")
            cmd = [sys.executable, ROOT / "scripts/route_report_output.py", "--format", "docx",
                   "--draft", draft, "--output", output, "--no-toc", "--no-default-template"]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertNotIn("参考文献", Document(output)._element.xml)
            draft.write_text("# 实现\n规则说明[1-2]。\n{{REFERENCES}}", encoding="utf-8")
            refs.write_text("[1] 文献标题[J].\n[2] 参考本项目的测试日志。", encoding="utf-8")
            subprocess.run(cmd + ["--force", "--refs", refs], check=True, capture_output=True)
            doc = Document(output)
            self.assertEqual(1, sum(p.text == "参考文献" for p in doc.paragraphs))
            self.assertEqual(1, len(docx_problems(doc)))
            qa = subprocess.run([sys.executable, ROOT / "scripts/qa_docx_report.py", "--docx", output],
                                capture_output=True, text=True)
            self.assertNotEqual(0, qa.returncode)
            self.assertIn("项目材料", qa.stdout + qa.stderr)

    @unittest.skipUnless(pymupdf and pypdfium2, "PyMuPDF and PDFium required")
    def test_compiled_bibliography_mixed_with_local_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.pdf"
            with pymupdf.open() as pdf:
                page = pdf.new_page()
                page.insert_text((50, 50), "Documentation: src/auth.py\nReferences\n"
                                 "[1] Standard[S].\n[2] README.md\nAppendix\nsrc/auth.py")
                pdf.save(path)
            self.assertEqual(1, len(reference_problems(pdf_lines(path))))


@unittest.skipUnless(pymupdf, "PyMuPDF required")
class VectorDeliveryTest(unittest.TestCase):
    assets = ROOT / "examples/sample-report/assets"

    def test_report_figure_is_integrated(self):
        doc = Document(ROOT / "docs/sample-report.docx")
        paragraphs = doc.paragraphs
        caption = next(i for i, p in enumerate(paragraphs) if p.text.startswith("图1.1 "))
        self.assertIn("图1.1", paragraphs[caption - 2].text)
        self.assertTrue(paragraphs[caption - 1].paragraph_format.keep_with_next)
        self.assertTrue(paragraphs[caption].paragraph_format.keep_together)
        self.assertIn("斜线", paragraphs[caption + 1].text)
        self.assertNotIn("参考文献", doc._element.xml)
        with pymupdf.open(ROOT / "docs/sample-report.pdf") as report:
            self.assertEqual(4, len(report))
            self.assertFalse(report[2].get_image_info())
            self.assertTrue(report[2].get_drawings())
            self.assertIn("图1.1", report[2].get_text())
            self.assertNotIn("参考文献", "".join(p.get_text() for p in report))

    def test_robot_assembly_survives_latex_and_code_matches_the_experiment(self):
        root = ROOT / "examples/robot-path-report"
        source = root / "latex"
        drawing = source / "figures/robot.pdf"
        result = inspect(root / "robot.pptx", drawing)
        self.assertFalse(result["issues"])
        self.assertGreaterEqual(result["groups"], 4)
        self.assertGreaterEqual(result["text_runs"], 4)
        self.assertEqual((source / "report-code.tex").read_bytes(),
                         (ROOT / "skill-assets/latex/report-code.tex").read_bytes())
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            for f in ("experiment.py", "projection.py"):
                (work / f).write_bytes((source / f).read_bytes())
            subprocess.run([sys.executable, work / "experiment.py"], cwd=work, check=True)
            for f in ("results.csv", "results.tex"):
                self.assertEqual((work / f).read_text(encoding="utf-8"), (source / f).read_text(encoding="utf-8"))
        with pymupdf.open(root / "report.pdf") as report:
            self.assertEqual(5, len(report))
            self.assertEqual(len(report[2].get_drawings()), result["paths"])
            for label in ["激光雷达", "电池组", "控制板", "驱动轮"]:
                self.assertIn(label, report[2].get_text().splitlines())
            self.assertFalse(any(page.get_image_info() for page in report))
            code = "".join(report[3].get_text().split())
            for snippet in ["代码2.1", "point_to_segment", "length_sq", "Python", "最近的端点"]:
                self.assertIn(snippet, code)
            self.assertIn("0.533", report[4].get_text())
            self.assertNotIn("参考文献", "".join(page.get_text() for page in report))

    def test_native_slide_and_export(self):
        pptx = self.assets / "intervals.pptx"
        pdf = self.assets / "intervals.pdf"
        result = inspect(pptx, pdf)
        self.assertEqual([], result["issues"])
        self.assertGreater(result["groups"], 1)
        with self.assertRaisesRegex(ValueError, "slide index"):
            inspect(pptx, pdf, 2)

    def test_pictures_or_raster_exports_are_flagged(self):
        original = self.assets / "intervals.pptx"
        with tempfile.TemporaryDirectory() as tmp:
            pptx, pdf = Path(tmp) / "image.pptx", Path(tmp) / "image.pdf"
            with ZipFile(original) as inp, ZipFile(pptx, "w") as out:
                for name in inp.namelist():
                    data = inp.read(name)
                    if name == "ppt/slides/slide1.xml":
                        data = data.replace(b"</p:spTree>", b"<p:pic/></p:spTree>")
                    out.writestr(name, data)
            with pymupdf.open() as doc:
                page = doc.new_page(width=426, height=164)
                page.insert_image(page.rect, filename=str(ROOT / "docs/previews/intervals.png"))
                doc.save(pdf)
            result = inspect(pptx, pdf)
            self.assertEqual(1, result["pictures"])
            self.assertEqual(1, result["images"])
            self.assertEqual(2, len(result["issues"]))
