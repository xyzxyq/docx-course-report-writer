"""Keep the two showcases usable from an offline checkout."""
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]


class ReadmeExamples(unittest.TestCase):
    def test_local_links_navigation_and_images(self):
        galleries = []
        for name in ("README.md", "README.en.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for link in re.findall(r'(?:\]\(|(?:href|src)=")([^\s)"]+)', text):
                url = urlsplit(link)
                if url.scheme:
                    continue
                if url.path:
                    target = ROOT / unquote(url.path)
                    self.assertTrue(target.is_file() and target.stat().st_size, (name, link))
                else:
                    self.assertIn(f'id="{url.fragment}"', text, name)
            for tag in re.findall(r"<img [^>]+>", text):
                self.assertRegex(tag, r'alt="[^"]+"')
            self.assertNotIn("![](", text)
            images = re.findall(r'(?:!\[[^]]*\]\(|<img [^>]*src=")([^\s)"]+)', text)
            self.assertTrue(images)
            galleries.append([s for s in images if not urlsplit(s).scheme])
        self.assertEqual(*galleries)
        self.assertEqual([src for src in galleries[0] if src.startswith("assets/coursework-")],
                         ["assets/coursework-overload.jpg", "assets/coursework-done.jpg"])
