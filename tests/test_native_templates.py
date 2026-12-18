"""Real native-template builds; skipped when the selected compilers/PDF reader are absent."""
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import unittest

try:
    import pypdfium2 as pdfium
except ImportError:
    pdfium = None

ROOT = Path(__file__).resolve().parents[1]


class NativeTemplatesTest(unittest.TestCase):
    def check_template(self, fmt, extension, stress=False):
        if pdfium is None:
            self.skipTest('pypdfium2 is required to inspect generated PDFs')
        tools = ['typst'] if fmt == 'typst' else ['latexmk', 'xelatex']
        if not all(shutil.which(tool) for tool in tools):
            self.skipTest('missing ' + '/'.join(tools))
        with tempfile.TemporaryDirectory(prefix='course-template-') as tmp:
            root = Path(tmp)
            project = root / '中文 project'
            shutil.copytree(ROOT / 'skill-assets' / fmt, project)
            src = project / ('main.' + extension)
            source = src.read_text(encoding='utf-8').replace('提交日期', '2026-10-23')
            title = "面向复杂工程场景的多模态数据融合与智能决策方法研究——基于多源时序观测的建模、实验设计与可靠性分析"
            if stress:
                shutil.copy(ROOT / 'assets/logo.png', project / 'test-logo.png')
                source = (source.replace("报告题目", title)
                          .replace("学生姓名", "张明、李晓、陈思远", 1)
                          .replace("学生学号", "20260101、20260102、20260103", 1)
                          .replace(r"\SchoolLogo}{}", r"\SchoolLogo}{test-logo.png}")
                          .replace('school-logo = none', 'school-logo = "test-logo.png"'))
            if fmt == 'typst':
                source = source.replace('= 研究目的\n', '= 研究目的\n排版回归' + '中' * 130 + '测量结束\n\n')
            if stress:
                source = source.replace("return max(values)", 'key = "' + "Q" * 130 + 'END"\n'
                                        + ('      ' if fmt == 'typst' else '    ') + 'return max(values)')
            src.write_text(source, encoding='utf-8')
            output = root / 'output' / '课程 report.pdf'
            def build(source, target):
                result = subprocess.run([
                    sys.executable, str(ROOT / 'scripts/route_report_output.py'),
                    '--format', fmt, '--source', str(source), '--output', str(target),
                ], capture_output=True, text=True, timeout=120)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            build(src, output)
            with pdfium.PdfDocument(output) as doc:
                self.assertEqual(6, len(doc), 'cover / TOC / three chapters / bibliography')
                texts = []
                for page in doc:
                    tp = page.get_textpage()
                    texts.append(re.sub(r'\s+', '', tp.get_text_range()))
                    tp.close()
                    self.assertAlmostEqual(595.28, page.get_width(), delta=1)
                    self.assertAlmostEqual(841.89, page.get_height(), delta=1)
                self.assertIn('课程报告', texts[0])
                self.assertTrue(texts[0].endswith('2026-10-23'), 'no body page number on cover')
                cover = doc[0].get_textpage()
                raw = cover.get_text_range()
                def height(index):
                    box = cover.get_charbox(index)
                    return box[3] - box[1]
                self.assertGreater(height(raw.index("课程名称")), height(raw.index("课程报告")) * 1.15)
                if stress:
                    self.assertIn(title, texts[0])
                    self.assertIn("陈思远", texts[0])
                    self.assertIn("20260103", texts[0])
                    # Every character, including a long title, stays inside the paper margins.
                    for idx in range(cover.count_chars()):
                        left, bottom, right, top = cover.get_charbox(idx)
                        if right - left > 0.5 and top - bottom > 0.5:
                            self.assertGreaterEqual(left, 68)
                            self.assertLessEqual(right, 528)
                    self.assertTrue(list(doc[0].get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE])))
                cover.close()
                self.assertIn('目录', texts[1])
                self.assertIn('第一章研究目的', texts[2])
                self.assertTrue(texts[2].endswith('1'), 'body must restart at page 1')
                self.assertIn('[1]', texts[2])
                self.assertNotIn('?', ''.join(texts))
                self.assertIn('图2.1', texts[3])
                self.assertIn('表2.1', texts[3])
                self.assertLess(texts[3].index("表2.1证据记录要求"), texts[3].index("项目"))
                self.assertLess(texts[3].index("甲组"), texts[3].index("图2.1相同均值下两组示例数据的分布"))
                self.assertLess(texts[3].index("图2.1用两组示例数据"), texts[3].index("乙组"))
                self.assertIn("乙组的极差为8", texts[3])
                self.assertIn('表2.1仅展示记录结构', texts[4], 'cross-chapter references must retain the target chapter')
                self.assertIn('代码3.1计算样本极差', texts[4])
                self.assertIn('Python', texts[4])
                self.assertIn('样本不能为空', texts[4])
                if fmt == 'latex':
                    self.assertIn('代码3.1计算每组观测', texts[4])
                if stress:
                    self.assertIn('Q' * 130 + 'END', texts[4])
                    tp = doc[4].get_textpage()
                    for idx, char in enumerate(tp.get_text_range()):
                        if char == 'Q':
                            self.assertLess(tp.get_charbox(idx)[2], 524)
                    tp.close()
                self.assertIn('参考文献', texts[5])
                self.assertIn('typst.app', texts[5])
                if fmt == 'typst':
                    tp = doc[2].get_textpage()
                    text = tp.get_text_range()
                    start, end = text.index('排版回归'), text.index('测量结束')
                    rows = sorted({round(tp.get_charbox(i)[1], 2)
                                   for i in range(start, end) if text[i] == '中'})
                    self.assertGreaterEqual(len(rows), 3)
                    gap = statistics.median(b - a for a, b in zip(rows, rows[1:]))
                    self.assertAlmostEqual(17, gap, delta=0.4,
                                           msg='CJK baseline gap must not collapse to the former 12 pt')
                    tp.close()
                # The citation must be raised relative to its preceding Chinese character.
                page = doc[2]
                tp = page.get_textpage()
                text = tp.get_text_range()
                index = text.index('[1]')
                left, bottom, right, top = tp.get_charbox(index)
                _, body_bottom, _, body_top = tp.get_charbox(index - 1)
                self.assertGreater(bottom, body_bottom + 1)
                self.assertLess(top - bottom, body_top - body_bottom)
                tp.close()
            log = next(output.parent.glob('*-sources-*.log')).read_text(encoding='utf-8')
            self.assertNotIn('unknown font family', log.lower())
            self.assertNotIn('Missing character:', log)
            self.assertNotIn('Overfull', log)
            self.assertNotIn('already defined.', log)
            # A handed-off source snapshot must rebuild, without the original project.
            bundle = next(p for p in output.parent.glob('*-sources-*') if p.is_dir())
            shutil.rmtree(project)
            build(bundle / src.name, root / 'rebuilt' / 'report.pdf')

    def test_latex_long_title_logo_and_group(self):
        self.check_template('latex', 'tex', stress=True)

    def test_typst_long_title_logo_and_group(self):
        self.check_template('typst', 'typ', stress=True)

    def test_latex_template(self):
        self.check_template('latex', 'tex')

    def test_typst_template(self):
        self.check_template('typst', 'typ')


if __name__ == '__main__':
    unittest.main()
