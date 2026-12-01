"""Tests that the plant trait evidence linkage document stays link-only."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DOC_PATH = ROOT / "docs/plant-trait-evidence-linkage.md"
README_PATH = ROOT / "README.md"
SIBLING_ROOT = ROOT.parent / "base-editing-evidence"
PLANT_ADDENDUM = SIBLING_ROOT / "data/plant_addendum.json"
COVERAGE_AUDIT = SIBLING_ROOT / "examples/coverage-audit/report.json"

CARD_IDS = ("plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021")
SEQUENCE_LIKE_RE = re.compile(r"[ACGTUacgtu]{10,}")
PAM_LIKE_RE = re.compile(r"\bNGG\b")
MIN_IMPORTED_LENGTH = 60


def _long_json_strings(path):
    """Collect every string value at least MIN_IMPORTED_LENGTH characters long."""
    values = []

    def walk(node):
        if isinstance(node, str):
            if len(node) >= MIN_IMPORTED_LENGTH:
                values.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads(Path(path).read_text(encoding="utf-8")))
    return values


class PlantLinkageDocTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC_PATH.read_text(encoding="utf-8")
        cls.lowered = cls.text.lower()

    def test_document_references_the_link_only_identifiers(self):
        self.assertIn("data/plant_addendum.json", self.text)
        self.assertIn("baseevidence-plant-addendum/1", self.text)
        self.assertIn("examples/coverage-audit/report.json", self.text)
        self.assertIn("baseevidence-coverage-audit/1", self.text)
        self.assertIn("base-editing-evidence", self.text)
        for card_id in CARD_IDS:
            self.assertIn(card_id, self.text)

    def test_document_states_no_sequence_guide_dose_agronomy_or_substitution(self):
        self.assertIn("no sequence", self.lowered)
        self.assertIn("guide", self.lowered)
        self.assertIn("dose", self.lowered)
        self.assertIn("no agronomic", self.lowered)
        self.assertIn("substitutes_for_environmental_control: false", self.lowered)

    def test_document_contains_no_sequence_like_or_pam_tokens(self):
        self.assertIsNone(SEQUENCE_LIKE_RE.search(self.text))
        self.assertIsNone(PAM_LIKE_RE.search(self.text))

    def test_readme_links_the_linkage_document(self):
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn("docs/plant-trait-evidence-linkage.md", readme)

    @unittest.skipUnless(
        PLANT_ADDENDUM.exists() and COVERAGE_AUDIT.exists(),
        "sibling base-editing-evidence checkout is not present",
    )
    def test_document_imports_no_sibling_bytes(self):
        for sibling in (PLANT_ADDENDUM, COVERAGE_AUDIT):
            for value in _long_json_strings(sibling):
                self.assertNotIn(
                    value, self.text,
                    f"linkage document embeds sibling text from {sibling.name}",
                )


if __name__ == "__main__":
    unittest.main()
