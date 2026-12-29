"""Read plotted coordinates independently of the generator, including the PDF."""
import csv
from pathlib import Path
import re
import runpy
import subprocess
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "examples/robot-path-report"


class ClearanceFigure(unittest.TestCase):
    def setUp(self):
        with (ROOT / "latex/results.csv").open(encoding="utf-8-sig") as stream:
            self.rows = list(csv.DictReader(stream))
        self.svg = ET.parse(ROOT / "clearance.svg")

    def verify(self, svg):
        self.assertFalse(svg.findall(".//*[@transform]"))
        lines = svg.findall(".//{*}line")
        ticks = sorted(float(l.get("x1")) for l in lines if l.get("x1") == l.get("x2"))
        labels = [float(t.text.replace("−", "-")) for t in svg.findall(".//{*}text") if t.get("y") == "169"]
        self.assertEqual(labels, [-.2, 0, .2, .4, .6, .8, 1])
        scale = (ticks[-1] - ticks[1]) / (labels[-1] - labels[1])
        for x, label in zip(ticks, labels, strict=True):
            self.assertAlmostEqual((x-ticks[1])/scale, label)
        self.assertEqual(len(svg.findall(".//{*}g[@id]")), 4)
        for row in self.rows:
            r = row["半径/m"]
            group = svg.find(f'.//*[@id="radius-{r}"]')
            mark = group.find("{*}circle" if row["路径"] == "直行" else "{*}rect")
            x = float(mark.get("cx")) if "cx" in mark.attrib else float(mark.get("x"))+float(mark.get("width"))/2
            y = float(mark.get("cy")) if "cy" in mark.attrib else float(mark.get("y"))+float(mark.get("height"))/2
            texts = [t for t in svg.findall(".//{*}text") if abs(float(t.get("y")) - y) < 5]
            self.assertEqual(texts[0].text, r)
            label = texts[1 if row["路径"] == "直行" else 2].text
            self.assertEqual(label.replace("−", "-"), row["净间隙/m"])
            self.assertAlmostEqual((x-ticks[1])/scale, float(row["净间隙/m"]), places=5)

    def test_plot_matches_data_and_rejects_displaced_point(self):
        generated = subprocess.check_output([sys.executable, ROOT / "clearance.py"])
        self.assertEqual(generated.decode(), (ROOT / "clearance.svg").read_text(encoding="utf-8"))
        self.verify(self.svg)
        point = self.svg.find('.//*[@id="direct-0.30"]')
        point.set("cx", str(float(point.get("cx")) + 2))
        with self.assertRaises(AssertionError):
            self.verify(self.svg)

    def test_route_length_must_agree_across_radii(self):
        draw = runpy.run_path(str(ROOT / "clearance.py"))["draw"]
        for value in ("7.99", "nan", "<text>"):
            self.rows[0]["长度/m"] = value
            with self.assertRaises(ValueError):
                draw(self.rows)

    def test_pdf_has_all_points_and_embedded_text(self):
        import pymupdf
        with pymupdf.open(ROOT / "clearance.pdf") as doc:
            self.assertEqual(len(doc), 1)
            page = doc[0]
            self.assertFalse(page.get_image_info())
            for ref, _, kind, *_ in page.get_fonts():
                if kind == "Type3":
                    # Chrome embeds these glyphs as drawing streams, not font files.
                    glyphs = re.findall(r"(\d+) 0 R", doc.xref_get_key(ref, "CharProcs")[1])
                    self.assertTrue(glyphs and all(doc.xref_stream(int(g)) for g in glyphs))
                    self.assertEqual(doc.xref_get_key(ref, "ToUnicode")[0], "xref")
                else:
                    self.assertTrue(doc.extract_font(ref)[3])
            self.assertIn("接触或重叠", page.get_text())
            points = [p["rect"] for p in page.get_drawings() if p["type"] == "f"
                      and 7 < p["rect"].width < 9 and p["rect"].y0 > 30]
            self.assertEqual(len(points), 8)
            for row in self.rows:
                label = row["净间隙/m"].replace("-", "−")
                matches = page.search_for(label)
                self.assertTrue(matches)
                self.assertTrue(any(abs((p.x0+p.x1)/2 - (130 + float(row["净间隙/m"]) * 200)) < .01
                                    and any(m.y0 < p.y0+4 < m.y1 for m in matches) for p in points))
