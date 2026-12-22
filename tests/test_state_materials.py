"""Offline checks for state materials and reviewed reader records."""
import json
from pathlib import Path
import unittest
from scripts.build_state_materials import case_map, collect


class StateMaterials(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="example", number="1", title="Example", date="2025-01-02",
                        text="123 U.S. 456, 42 U.S.C. § 1983 and Test § 2",
                        constitutional=True, url="https://example.invalid/1",
                        links={"Test § 2": "#/code/ca1/2"})
        self.source = dict(state="ca", kind="ag", official=True, reuse="approved",
                           terms="https://example.invalid/terms", site="https://example.invalid",
                           credit="Fixture", reviewed="2026-01-01", documents=[self.row])

    def test_links(self):
        cases = case_map([["2000/1", "Test", "123 U.S. 456"]])
        doc = collect([self.source], cases)["ca-ag"]["example"]
        self.assertEqual(doc["cites"], {"123 U.S. 456": "#/case/2000/1", **self.row["links"]})
        self.assertEqual(doc["statutes"], ["42 U.S.C. § 1983"])
        self.assertFalse(case_map([["a", "", "123 U.S. 456"], ["b", "", "123 U.S. 456"]]))

    def test_scope(self):
        self.row.pop("constitutional")
        self.assertFalse(collect([self.source], {}))
        for kind in ["civil", "criminal", "appellate", "evidence"]:
            self.assertIn("ca-" + kind, collect([dict(self.source, kind=kind)], {}))

    def test_rejected(self):
        for change in [dict(reuse="unverified"), dict(official=False),
                       dict(documents=[self.row, self.row]), dict(site="https://other.invalid"),
                       dict(documents=[dict(self.row, links={"Test": "javascript:bad"})]),
                       dict(documents=[dict(self.row, links={"Absent": "#/code/1/1"})])]:
            with self.assertRaises(ValueError):
                collect([dict(self.source, **change)], {})


class HistoricalMontana(unittest.TestCase):
    def test_volume_12(self):
        base = Path(__file__).resolve().parents[1] / "docs/data/state-materials"

        def read(name):
            raw = (base / (name + ".js")).read_text(encoding="utf8")
            return json.loads(raw.split("=", 1)[1].strip().rstrip(";"))

        opinions = read("mt-ag")
        self.assertEqual(read("index")["mt"]["ag"], len(opinions))
        for number in ("27", "30"):
            row = opinions["12-" + number]
            self.assertEqual(row["url"], "https://courts.mt.gov/external/ag-opinions/12/" + number + ".pdf")
            self.assertTrue(row["date"].startswith("1927-"))
            self.assertIn("constitution", row["text"].lower())
        self.assertEqual(opinions["12-27"]["cites"]["253 U. S. 221"], "#/case/1900-1940/253us221")
