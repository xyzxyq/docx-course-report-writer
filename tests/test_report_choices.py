from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from report_intake import check, questions
from update_star_history import update


class ReportChoices(unittest.TestCase):
    def setUp(self):
        self.answers = dict(format="latex", style="正式学术", template="builtin", logo="none", ai=False)

    def test_scoped_tasks_never_request_unrelated_choices(self):
        self.assertEqual(questions({"task": "review"}), {})
        for task in ("polish", "revise", "layout", "comments"):
            record = dict(task=task, format="docx", scope="仅处理第 2 章")
            self.assertEqual(questions(record), {})
            self.assertEqual(set(questions(dict(record, scope=""))), {"scope"})
            with self.assertRaises(ValueError):
                questions(dict(record, count=2))
        self.assertEqual(set(questions(dict(record, task="revise", ai=True))), {"count", "vector"})
        with self.assertRaises(ValueError):
            questions(dict(record, task="layout", ai=True, count=2, vector=True))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            path.write_text('{"task":"review"}')
            with self.assertRaisesRegex(ValueError, "read-only"):
                check(path, "docx")

    def test_conversion_requires_only_the_relevant_destination_choices(self):
        record = dict(task="convert", format="docx", scope="保留正文并转换格式")
        for template in [None, "existing", "invalid"]:
            self.assertEqual(list(questions(dict(record, template=template))), ["template"])
        self.assertEqual(questions(dict(record, template="none")), {})
        self.assertEqual(questions(dict(record, format="typst")), {})
        self.assertEqual(list(questions(dict(record, template="builtin", logo="official"))), ["school"])
        self.assertEqual(questions(dict(record, task="revise", logo="preserve")), {})

    def test_only_pdf_does_not_choose_a_source(self):
        self.assertEqual(set(questions({"format": "pdf"})), {"format", "style", "template", "logo", "ai"})

    def test_only_missing_choices_block(self):
        self.assertEqual(questions(self.answers), {})
        for key in self.answers:
            with self.subTest(key=key):
                self.assertEqual(list(questions({**self.answers, key: None})), [key])
        self.assertIn("style", questions(dict(self.answers, style="  ")))

    def test_explicit_opt_in_and_exact_count(self):
        yes = dict(self.answers, ai=True)
        self.assertEqual(set(questions(yes)), {"count", "vector"})
        self.assertEqual(questions(dict(yes, count=3, vector=False)), {})
        for invalid in (0, -2, True, 1.5, "3"):
            self.assertIn("count", questions(dict(yes, count=invalid, vector=True)))
        for invalid in (None, 0, 1, "false", "PPTX"):
            self.assertEqual(list(questions(dict(yes, count=2, vector=invalid))), ["vector"])
        with self.assertRaises(ValueError):
            questions(dict(self.answers, count=3, vector=False))

    def test_delegated_quantity_still_requires_opt_in_and_vector_answer(self):
        self.assertEqual({"vector"}, set(questions(dict(self.answers, ai=True, count="auto"))))
        self.assertEqual({}, questions(dict(self.answers, ai=True, count="auto", vector=True)))
        with self.assertRaises(ValueError):
            questions(dict(self.answers, count="auto"))
        for invalid in (None, "", "any", False, []):
            self.assertIn("count", questions(dict(self.answers, ai=True, count=invalid, vector=True)))

    def test_vector_choice_is_independent_of_count_and_format(self):
        yes = dict(self.answers, ai=True, count=2)
        self.assertIn("需要矢量图吗", questions(yes)["vector"])
        self.assertIn("PPTX", questions(yes)["vector"])
        self.assertEqual({}, questions(dict(yes, vector=True)))
        self.assertEqual({}, questions(dict(yes, vector=True, vector_format="svg")))
        for invalid in [dict(yes, ppt=False), dict(yes, vector=True, ppt=False),
                        dict(yes, vector=False, vector_format="svg"),
                        dict(yes, vector=True, vector_format="  "), dict(yes, vector=True, vector_format=".PNG"),
                        dict(self.answers, vector=False), dict(self.answers, vector_format="svg")]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                questions(invalid)

    def test_official_logo_requires_school_even_when_ai_disabled(self):
        answers = dict(self.answers, logo="official")
        self.assertEqual(list(questions(answers)), ["school"])
        self.assertEqual(questions(dict(answers, school="测试学校")), {})
        self.assertIn("logo", questions(dict(self.answers, logo="preserve")))
        self.assertEqual(questions(dict(self.answers, template="existing", logo="preserve")), {})

    def test_logo_needs_a_docx_cover(self):
        answers = dict(self.answers, format="docx", template="none", logo="provided")
        self.assertIn("template", questions(answers))
        self.assertEqual({}, questions(dict(answers, logo="none")))

    def test_format_mismatch_and_invalid_json_types(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "choices.json"
            file.write_text(json.dumps(self.answers))
            self.assertEqual(self.answers, check(file, "latex"))
            with self.assertRaises(ValueError):
                check(file, "typst")
            file.write_text("[]")
            with self.assertRaises(ValueError):
                check(file)


class ChartUpdate(unittest.TestCase):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><text>a/b</text><text>GitHub Stars</text><path d="M0 1L1 0"/></svg>'

    def test_lowercase_chart_label_keeps_repository_spelling(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            update(path, "a/B", self.svg, [], 0)
            self.assertEqual(json.loads((path / "star-history.json").read_text())["repository"], "a/B")
            with self.assertRaises(ValueError):
                update(path, "a/B", self.svg.replace(b"a/b", b"a/b-extra"), [], 0)

    def test_timezone_cumulative_counts_and_stable_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            stars = ["2026-01-02T16:00:00Z", "2026-01-01T16:01:00Z", "2026-01-02T15:59:59Z"]
            update(path, "a/b", self.svg, stars, 3)
            target = path / "star-history.json"
            first = json.loads(target.read_text())
            self.assertEqual(first["daily"], [{"date": "2026-01-02", "cumulative_current_stars": 2},
                                              {"date": "2026-01-03", "cumulative_current_stars": 3}])
            first["retrieved_at"] = "previous snapshot"
            target.write_text(json.dumps(first))
            update(path, "a/b", self.svg, reversed(stars), 3)
            self.assertEqual(first, json.loads(target.read_text()))

    def test_bad_chart_or_partial_data_preserves_both(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            update(path, "a/b", self.svg, [], 0)
            before = {p.name: p.read_bytes() for p in path.iterdir()}
            for args in [("x/y", self.svg, [], 0), ("a/b", b"<html/>", [], 0),
                         ("a/b", self.svg, [], 1), ("a/b", self.svg, ["null"], 1)]:
                with self.assertRaises(ValueError):
                    update(path, *args)
                self.assertEqual(before, {p.name: p.read_bytes() for p in path.iterdir()})
