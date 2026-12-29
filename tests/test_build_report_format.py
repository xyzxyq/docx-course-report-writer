from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import zipfile
from base64 import b64decode
from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "scripts" / "build_report.py"
QA = ROOT / "scripts" / "qa_docx_report.py"
ONE_PIXEL_PNG = b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


class BuildReportFormatTest(unittest.TestCase):
    def test_default_template_generates_formal_cover_numbered_headings_and_reference_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            draft = work / "report-draft.md"
            refs = work / "references.md"
            out = work / "report.docx"

            draft.write_text(
                "\n".join(
                    [
                        "# 绪论",
                        "这是第一章正文[1]。",
                        "## 研究背景",
                        "这里是研究背景。",
                        "# 模型发展",
                        "这是第二章正文。",
                        "## 卷积网络",
                        "这里是卷积网络。",
                        "{{REFERENCES}}",
                    ]
                ),
                encoding="utf-8",
            )
            refs.write_text("[1] 测试参考文献。", encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(BUILD),
                    "--draft",
                    str(draft),
                    "--refs",
                    str(refs),
                    "--output",
                    str(out),
                    "--title",
                    "深度学习模型发展历程与最新架构调研",
                    "--course",
                    "深度学习",
                    "--date",
                    "2026 年 6 月 9 日",
                ],
                cwd=ROOT,
                check=True,
            )

            doc = Document(str(out))
            text = "\n".join(p.text for p in doc.paragraphs)

            self.assertEqual("深度学习模型发展历程与最新架构调研", doc.paragraphs[2].text)
            self.assertEqual(doc.core_properties.title, doc.paragraphs[2].text)
            self.assertFalse(doc.core_properties.author or doc.core_properties.last_modified_by)
            with zipfile.ZipFile(out) as package:
                self.assertNotIn("docProps/custom.xml", package.namelist())
                self.assertNotIn("docProps/thumbnail.wmf", package.namelist())
                self.assertFalse(any(k.startswith("word/fonts/") for k in package.namelist()))
            self.assertGreater(doc.paragraphs[0].runs[0].font.size.pt, doc.paragraphs[1].runs[0].font.size.pt)
            self.assertEqual([r.cells[0].text for r in doc.tables[0].rows],
                             ["学院系别", "专业名称", "学生姓名", "学生学号", "任课教师"])
            self.assertNotIn("放置", text)
            self.assertNotIn("校徽", text)
            self.assertNotIn("《XXXX》", text)
            self.assertNotIn("实验题目", text)

            self.assertIn("第一章 绪论", text)
            self.assertIn("1.1 研究背景", text)
            self.assertIn("第二章 模型发展", text)
            self.assertIn("2.1 卷积网络", text)

            with zipfile.ZipFile(out) as zf:
                xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")

            self.assertIn("TOC \\o", xml)
            self.assertIn("1-3", xml)
            self.assertIn("\\h \\z \\u", xml)
            self.assertRegex(xml, r'<w:pgNumType[^>]+w:start="1"')
            self.assertLess(xml.index('<w:pgNumType'), xml.index("第一章 绪论"))
            reference_pos = xml.index("参考文献")
            before_reference = xml[max(0, reference_pos - 1200) : reference_pos]
            self.assertRegex(before_reference, r'<w:br w:type="page"|<w:lastRenderedPageBreak')

            subprocess.run(
                [
                    sys.executable,
                    str(QA),
                    "--docx",
                    str(out),
                    "--require-toc",
                    "--require-cover",
                    "--require-body-page-start-1",
                    "--require-reference-pagebreak",
                ],
                cwd=ROOT,
                check=True,
            )

    def test_figures_are_numbered_and_source_lines_hidden_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            assets = work / "assets"
            assets.mkdir()
            (assets / "figure.png").write_bytes(ONE_PIXEL_PNG)
            draft = work / "report-draft.md"
            refs = work / "references.md"
            out = work / "report.docx"

            draft.write_text(
                "\n".join(
                    [
                        "# 摘要",
                        "摘要正文。",
                        "# 引言",
                        "引言正文[1]。",
                        "![概念图：结构演化](assets/figure.png)",
                        "图片来源：不应写入正文。",
                        "图片宽度：2cm",
                        "{{REFERENCES}}",
                    ]
                ),
                encoding="utf-8",
            )
            refs.write_text("[1] 测试参考文献。", encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(BUILD),
                    "--draft",
                    str(draft),
                    "--refs",
                    str(refs),
                    "--output",
                    str(out),
                    "--root",
                    str(work),
                    "--title",
                    "图注测试",
                    "--course",
                    "深度学习",
                ],
                cwd=ROOT,
                check=True,
            )

            doc = Document(str(out))
            text = "\n".join(p.text for p in doc.paragraphs)
            self.assertIn("图2.1 概念图：结构演化", text)
            self.assertNotIn("图片来源：不应写入正文。", text)

    def test_inline_numeric_citations_are_superscript_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            draft = work / "report-draft.md"
            refs = work / "references.md"
            out = work / "report.docx"

            draft.write_text(
                "\n".join(
                    [
                        "# 引言",
                        "深度学习模型研究需要严格引用已有文献[1]，并区分事实与推断[2-3]。",
                        "{{REFERENCES}}",
                    ]
                ),
                encoding="utf-8",
            )
            refs.write_text(
                "\n".join(
                    [
                        "[1] 作者. 题名[J]. 期刊, 2025, 1(1): 1-2. DOI: 10.0000/example.",
                        "[2] 作者. 题名[J]. 期刊, 2025, 1(1): 3-4.",
                        "[3] 作者. 题名[J]. 期刊, 2025, 1(1): 5-6.",
                    ]
                ),
                encoding="utf-8",
            )

            subprocess.run(
                [
                    sys.executable,
                    str(BUILD),
                    "--draft",
                    str(draft),
                    "--refs",
                    str(refs),
                    "--output",
                    str(out),
                    "--title",
                    "引用上标测试",
                    "--course",
                    "深度学习",
                ],
                cwd=ROOT,
                check=True,
            )

            doc = Document(str(out))
            citation_runs = [
                run
                for paragraph in doc.paragraphs
                for run in paragraph.runs
                if run.text in {"[1]", "[2-3]"}
            ]
            self.assertEqual(["[1]", "[2-3]"], [run.text for run in citation_runs])
            self.assertTrue(all(run.font.superscript for run in citation_runs))
            self.assertTrue(all(run.font.size.pt == 9 for run in citation_runs))

    def test_qa_blocks_plain_numeric_citations_when_superscript_required(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            bad = work / "bad.docx"
            good = work / "good.docx"

            bad_doc = Document()
            bad_doc.add_paragraph("正文普通引用[1]。")
            bad_doc.save(str(bad))

            good_doc = Document()
            paragraph = good_doc.add_paragraph("正文上标引用")
            run = paragraph.add_run("[1]")
            run.font.superscript = True
            good_doc.add_heading("参考文献", 1)
            good_doc.add_paragraph("[1] 测试条目。")
            good_doc.save(str(good))

            bad_result = subprocess.run(
                [
                    sys.executable,
                    str(QA),
                    "--docx",
                    str(bad),
                    "--require-superscript-citations",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(0, bad_result.returncode)
            self.assertIn("Plain body-sized citation markers", bad_result.stdout)

            subprocess.run(
                [
                    sys.executable,
                    str(QA),
                    "--docx",
                    str(good),
                    "--require-superscript-citations",
                ],
                cwd=ROOT,
                check=True,
            )


if __name__ == "__main__":
    unittest.main()
