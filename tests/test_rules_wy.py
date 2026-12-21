"""Check the committed reader against the reviewed Wyoming evidence edition."""
import json
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class WyomingEvidence(unittest.TestCase):
    def test_edition(self):
        rules = read("wy-evidence")
        self.assertEqual(len(rules), 64)
        self.assertEqual(read("index")["wy"]["evidence"], len(rules))
        for key, doc in rules.items():
            self.assertEqual(doc["number"], "Rule " + key)
            self.assertNotRegex(doc["title"] + doc["text"],
                                r"Effective until|Editor’s notes|WYOMING COURT RULES|\(Amended ")
            self.assertRegex(doc["url"], r"^https://www\.wyocourts\.gov/.+#page=\d+$")
        self.assertIn("within the scope of Rule 702", rules["701"]["text"])
        self.assertIn("reliably applied", rules["702"]["text"])
        self.assertIn("opponent does not show", rules["803"]["text"])
        self.assertTrue(rules["902"]["url"].endswith("#page=21"))
        self.assertTrue(rules["1102"]["text"].endswith("and is not superseded."))
