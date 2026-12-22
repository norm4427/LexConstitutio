"""Check the committed reader against the reviewed Wyoming evidence edition."""
import json
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class WyomingRules(unittest.TestCase):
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

    def test_appellate(self):
        rules = read("wy-appellate")
        self.assertEqual(len(rules), 110)
        self.assertEqual(read("index")["wy"]["appellate"], len(rules))
        self.assertFalse({"10.07", "11.07", "22", "23", "24", "25", "26"} & rules.keys())
        for key, rule in rules.items():
            self.assertEqual(rule["number"], "Rule " + key)
            self.assertNotRegex(rule["title"] + rule["text"], r"\[Effective|Repealed|History:|WYOMING COURT RULES")
            self.assertRegex(rule["url"], r"^https://www\.wyocourts\.gov/.+#page=\d+$")
        self.assertIn("8½″ x 11″", rules["1.01"]["text"])
        self.assertTrue(rules["3.02"]["url"].endswith("#page=28"))
        self.assertIn("original exhibits and transcripts", rules["3.09"]["text"])
        self.assertTrue(rules["11.01"]["text"].endswith("Rule 13."))
        self.assertTrue(rules["29"]["text"].endswith("order of the Supreme Court."))
