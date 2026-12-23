"""Check the committed reader against the reviewed Court of Appeals of Georgia rules."""
import json
import re
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class GeorgiaRules(unittest.TestCase):
    def test_appellate(self):
        rules = read("ga-appellate")
        self.assertEqual(len(rules), 49)
        self.assertEqual(read("index")["ga"]["appellate"], len(rules))
        # Every base rule 1 through 46 is present (Rule 22 reserved).
        base = sorted(int(k) for k in rules if "." not in k)
        self.assertEqual(base, list(range(1, 47)))
        # The court's own numbered sub-rules under Rule 33.
        self.assertEqual(sorted(k for k in rules if "." in k), ["33.1", "33.2", "33.3"])
        for key, rule in rules.items():
            self.assertEqual(rule["number"], "Rule " + key)
            self.assertEqual(rule["date"], "2026-03-26")
            self.assertRegex(rule["url"], r"^https://www\.gaappeals\.gov/[a-z0-9-]+/$")
            # No navigation, Spanish summary, effective-date note or section headers.
            self.assertNotRegex(
                rule["title"] + "\n" + rule["text"],
                r"Download Rules|Full Rules Menu|Court Rules Updates|REGLAS|"
                r"effective on March 26|These rules are not intended|^[IVXLC]+\.\s+[A-Z]")

    def test_content(self):
        rules = read("ga-appellate")
        self.assertEqual(rules["22"]["text"], "Reserved.")
        self.assertIn("Reserved", rules["22"]["title"])
        self.assertIn("$300 in all civil cases", rules["5"]["text"])
        self.assertIn("$80 in all criminal cases", rules["5"]["text"])
        # Rule 37 lives under an h3 heading on its page; it must still be captured.
        self.assertIn("Motions for reconsideration", rules["37"]["text"])
        self.assertTrue(rules["37"]["url"].endswith("/rule-37/"))
        # Multi-rule pages keep each rule's own anchor-less page URL.
        self.assertTrue(rules["23"]["url"].endswith("/rules-23-27/"))
        self.assertTrue(rules["46"]["url"].endswith("/rule-46/"))


if __name__ == "__main__":
    unittest.main()
