from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from docx import Document

try:
    import pypdfium2 as pdf
except ImportError:
    pdf = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


class WordLayoutTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.draft = self.work / "draft.md"
        self.refs = self.work / "refs.md"
        self.record = self.work / "answers.json"
        self.out = self.work / "报告.docx"
        self.draft.write_text("# 引言\n## 1. 任务\n说明文字。\n表题：条件对比\n"
                              "|项目|数据|\n|---|---|\n|甲|1|\n|乙|2|\n"
                              "{{PAGEBREAK}}\n# 总结\n报告结尾。", encoding="utf-8")
        self.refs.write_text("", encoding="utf-8")
        self.choices = dict(format="docx", template="builtin", logo="provided", ai=False, style="正式学术")

    def build(self, *extra, ok=True):
        self.record.write_text(json.dumps(self.choices), encoding="utf-8")
        result = subprocess.run([
            sys.executable, SCRIPTS / "route_report_output.py", "--format", "docx",
            "--intake", self.record, "--draft", self.draft, "--refs", self.refs, "--output", self.out,
            "--title", "面向复杂工程场景的多模态数据融合与智能决策方法研究——基于多源时序观测的建模、实验设计与可靠性分析",
            "--course", "智能系统分析与设计", "--student-name", "张明、李晓、陈思远",
            "--student-id", "20260101、20260102、20260103", "--date", "2026-12-18",
            "--school-logo", ROOT / "assets/logo.png", *extra
        ], capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return Document(self.out)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.out.exists())
        return result.stderr

    def test_fields_from_visual_intake_and_placeholder_identity(self):
        record = dict(self.choices, logo="none", title="测试报告", course="软件开发实践", identity="fill",
                      student_name="陈同学", student_id="000123", teacher="王老师")
        cmd = [sys.executable, SCRIPTS / "route_report_output.py", "--format", "docx", "--draft", self.draft,
               "--intake", self.record, "--output", self.out]
        self.record.write_text(json.dumps(record), encoding="utf-8")
        subprocess.run(cmd, capture_output=True, check=True)
        doc = Document(self.out)
        self.assertEqual(doc.paragraphs[0].text, "《软件开发实践》")
        self.assertEqual(doc.paragraphs[2].text, "测试报告")
        self.assertEqual([r.cells[1].text for r in doc.tables[0].rows][2:], ["陈同学", "000123", "王老师"])
        record.update(identity="placeholder", student_name="", student_id="")
        self.record.write_text(json.dumps(record), encoding="utf-8")
        subprocess.run(cmd + ["--force"], capture_output=True, check=True)
        blank = self.out.read_bytes()
        self.assertEqual([r.cells[1].text for r in Document(self.out).tables[0].rows][2:4], ["", ""])
        result = subprocess.run(cmd + ["--force", "--student-name", "不应填入"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.out.read_bytes(), blank)

    @unittest.skipUnless(pdf, "pypdfium2 required")
    def test_mixed_cover_font_is_rejected_even_when_text_is_correct(self):
        import pymupdf
        sys.path.insert(0, str(SCRIPTS))
        from preview_docx import check_cover_fonts
        with pymupdf.open() as source:
            page = source.new_page()
            for x, text, face in [(20, "《软件开发", "china-s"), (150, "实", "china-t"), (176, "践》", "china-s")]:
                page.insert_text((x, 200), text, fontname=face, fontsize=26)
            with pdf.PdfDocument(source.tobytes()) as mixed:
                with self.assertRaisesRegex(ValueError, "混用"):
                    check_cover_fonts(mixed[0])
        with pdf.PdfDocument(ROOT / "docs/sample-report.pdf") as sample:
            check_cover_fonts(sample[0])
            self.assertIn("《软件开发实践》", sample[0].get_textpage().get_text_range())

    def test_missing_choices_fail_before_build(self):
        del self.choices["style"]
        self.assertIn("style", self.build(ok=False))
        self.choices.update(style="实验纪实", ai=True, count=2)
        self.assertIn("vector", self.build(ok=False))

    def test_text_template_reaches_editable_body(self):
        self.choices.update(requirements="一级标题黑体小二，正文五号宋体。首行缩进一字符，行距固定值20磅。",
                            layout="正文小四楷体，二级标题15pt，页边距25mm")
        doc = self.build()
        para = next(p for p in doc.paragraphs if p.text == "说明文字。")
        self.assertEqual(para.runs[0].font.size.pt, 12)
        self.assertEqual(para._p.xpath(".//w:rFonts/@w:eastAsia"), ["楷体"])
        self.assertEqual(para.paragraph_format.first_line_indent.pt, 12)
        self.assertEqual(para.paragraph_format.line_spacing.pt, 20)
        self.assertAlmostEqual(doc.sections[-1].top_margin.cm, 2.5, places=2)
        self.assertEqual(doc.styles["Heading 1"].font.size.pt, 18)
        heading = next(p for p in doc.paragraphs if p.style.name == "Heading 2")
        self.assertEqual(heading.runs[0].font.size.pt, 15)

    def test_editable_code_blocks_have_separate_numbering(self):
        self.draft.write_text("# 方法\n代码题：边界判定\n```python\ndef f(x):\n\t# 中文 [1]\n\n"
                              "    return x < 1\n```\n```sql\nSELECT 1;\n```\n# 复核\n```\nA\n```\n", encoding="utf-8")
        doc = self.build()
        titles = [p for p in doc.paragraphs if p.text.startswith("代码")]
        self.assertEqual([p.text for p in titles], ["代码 1.1　边界判定\tPython", "代码 1.2\tSQL", "代码 2.1"])
        self.assertTrue(all(p.paragraph_format.keep_with_next for p in titles))
        blocks = [t for t in doc.tables if t._tbl.xpath('./w:tblPr/w:tblCaption[@w:val="ReportCodeBlock"]')]
        self.assertEqual(len(blocks), 3)
        block = blocks[0]
        self.assertEqual([r.cells[0].text for r in block.rows], ["1", "2", "3", "4"])
        self.assertEqual([r.cells[1].text for r in block.rows],
                         ["def f(x):", "    # 中文 [1]", "", "    return x < 1"])
        self.assertEqual(block.cell(0, 1).paragraphs[0].runs[0].font.size.pt, 9.5)
        self.assertEqual(set(block._tbl.xpath('.//w:shd/@w:fill')), {"FAFAFA"})
        self.assertEqual(block._tbl.xpath('./w:tblPr/w:tblBorders/w:insideH/@w:val'), ['nil'])

    def test_unclosed_code_cannot_swallow_the_rest_of_the_report(self):
        self.draft.write_text("# 方法\n```python\nx = 1\n# 结果\n", encoding="utf-8")
        self.assertIn("Missing closing code fence", self.build(ok=False))

    def test_black_rules_logo_and_caption(self):
        doc = self.build()
        self.assertEqual(1, len(doc.inline_shapes))
        data = doc.tables[1]._tbl
        self.assertFalse(data.xpath(".//w:shd"))
        self.assertEqual(data.xpath('./w:tblPr/w:tblBorders/w:top/@w:sz'), ['12'])
        self.assertEqual(data.xpath('./w:tblPr/w:tblBorders/w:insideV/@w:val'), ['nil'])
        self.assertEqual(data.xpath('./w:tr[1]//w:tcBorders/w:bottom/@w:sz'), ['6', '6'])
        self.assertTrue(data.xpath('./w:tr[1]/w:trPr/w:tblHeader'))
        self.assertIn("表1.1 条件对比", data.getprevious().xml)
        self.assertIn("1.1 任务", [p.text for p in doc.paragraphs])
        subprocess.run([sys.executable, SCRIPTS / "qa_docx_report.py", "--docx", self.out,
                        "--require-formal-figure-captions", "--require-toc", "--min-tables", "1"],
                       check=True, capture_output=True)

    def test_grid_is_monochrome_and_no_toc_still_separates_cover(self):
        doc = self.build("--table-style", "grid", "--no-toc")
        self.assertEqual(len(doc.sections), 2)
        data = doc.tables[1]._tbl
        self.assertEqual(data.xpath('./w:tblPr/w:tblBorders/w:insideV/@w:color'), ['000000'])
        self.assertNotIn("D9EAF7", data.xml)
        self.assertNotIn("TOC \\o", doc._element.xml)

    def test_reject_inconsistent_table_instead_of_dropping_data(self):
        self.draft.write_text("|a|b|\n|1|2|\n|3|4|", encoding="utf-8")
        self.assertIn("separator", self.build(ok=False))

    @unittest.skipUnless(pdf and shutil.which("soffice"), "LibreOffice + pypdfium2 required")
    def test_render_long_cover_and_cached_toc(self):
        built = self.build()
        self.assertTrue(built.styles["Heading 2"].paragraph_format.keep_with_next)
        original = self.out.read_bytes()
        folder = self.work / "review"
        result = subprocess.run([sys.executable, SCRIPTS / "preview_docx.py", self.out, folder],
                                capture_output=True, text=True, timeout=150)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(self.out.read_bytes(), original)
        cached = Document(folder / self.out.name)
        self.assertIn('TOC \\o', cached._element.xml)
        self.assertEqual(len(cached._element.xpath('.//w:fldSimple[contains(@w:instr,"PAGEREF")]')), 3)
        with pdf.PdfDocument(folder / "报告.pdf") as doc:
            self.assertEqual(len(doc), 4)
            cover = doc[0].get_textpage()
            self.assertIn("2026-12-18", cover.get_text_range())
            toc = doc[1].get_textpage()
            text = re.sub(r"\s+", "", toc.get_text_range())
            self.assertRegex(text, r"引言[.·…]+1")
            self.assertRegex(text, r"总结[.·…]+2")
            self.assertNotIn("Word", text)
