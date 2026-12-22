"""Check the Illinois court snapshot without fetching PDFs."""
import json
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class IllinoisEvidence(unittest.TestCase):
    def test_edition(self):
        rules = read("il-evidence")
        self.assertEqual(len(rules), 61)
        self.assertEqual(read("index")["il"]["evidence"], len(rules))
        self.assertNotIn("407", rules)
        self.assertEqual(len({r["url"] for r in rules.values()}), len(rules))
        for key, row in rules.items():
            self.assertEqual(row["number"], "Rule " + key)
            self.assertRegex(row["url"], r"^https://www\.illinoiscourts\.gov/resources/[\da-f-]{36}/file$")
            self.assertNotRegex(row["text"], r"Digitally|Reporter of Decisions|Adopted |Comment|-[23]-")
        self.assertTrue(rules["101"]["text"].endswith("decision of the Illinois Supreme Court."))
        self.assertIn("\n(24) Receipt or Paid Bill.", rules["803"]["text"])
        self.assertIn("(5) Forfeiture by Wrongdoing", rules["804"]["text"])
        self.assertIn("(10) Presumptions", rules["902"]["text"])
