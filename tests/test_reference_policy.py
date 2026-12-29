from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ReferencePolicyTest(unittest.TestCase):
    def test_main_skill_routes_to_source_and_reference_review(self) -> None:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("(references/source-quality.md)", text)
        self.assertIn("(references/report-qa-checklist.md)", text)
        self.assertIn("GB/T 7714-2015", text)
        self.assertIn("DOI", text)
        self.assertIn("禁止编造元数据", text)
        self.assertIn("方括号数字上标", text)

    def test_review_example_has_traceable_unique_references(self):
        ledger = json.loads((ROOT / "examples/multiagent-report/references-ledger.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ledger), 14)
        self.assertEqual(sorted(r["first_citation_number"] for r in ledger), list(range(1, 15)))
        self.assertEqual(len({r["key"] for r in ledger}), len(ledger))
        for r in ledger:
            for field in ("authors", "title", "year", "type", "verified_on", "verification_source"):
                self.assertTrue(r.get(field), (r["key"], field))
            self.assertTrue(r.get("doi") or r.get("url"))

    def test_source_quality_locks_reference_metadata_and_forbids_hallucinations(self) -> None:
        text = (ROOT / "references" / "source-quality.md").read_text(encoding="utf-8")

        required_phrases = [
            "Reference Metadata Lock",
            "before drafting claims that cite it",
            "Do not invent",
            "DOI resolver",
            "Crossref",
            "publisher page",
            "GB/T 7714-2015",
            "reference type marker",
        ]

        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_review_and_record_route_to_shared_reference_checks(self) -> None:
        for name in ["actor-critic-loop.md", "intake-and-run-record.md"]:
            text = (ROOT / "references" / name).read_text(encoding="utf-8")
            self.assertIn("report-qa-checklist.md", text)
        qa = (ROOT / "references" / "report-qa-checklist.md").read_text(encoding="utf-8")
        for phrase in ["reference hallucination", "GB/T 7714-2015",
                       "superscript bracketed numeric citations", "reference list typography"]:
            self.assertIn(phrase, qa)

    def test_reference_template_requires_verified_metadata_fields(self) -> None:
        text = (ROOT / "skill-assets" / "references-template.md").read_text(encoding="utf-8")

        required_phrases = [
            "GB/T 7714-2015",
            "Verified metadata source",
            "DOI",
            "Do not cite",
        ]

        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
