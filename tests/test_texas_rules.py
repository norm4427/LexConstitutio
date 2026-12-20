"""Check the Texas reader data without requiring local PDF caches."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "docs/data/state-materials"


def read(name):
    script = (ROOT / (name + ".js")).read_text(encoding="utf8")
    return json.loads(script.split("=", 1)[1].strip().rstrip(";"))


class TestTexasRules(unittest.TestCase):
    def test_index_and_sources(self):
        for kind in ("civil", "appellate"):
            rules = read("tx-" + kind)
            self.assertEqual(len(rules), read("index")["tx"][kind])
            for entry in rules.values():
                self.assertRegex(entry["url"], r"^https://www\.txcourts\.gov/media/.*\.pdf#page=\d+$")
                self.assertNotRegex(entry["text"], r"(?im)^(Notes and Comments|Comment to \d{4}|Page \d+$)")
                self.assertTrue(entry["text"].strip())

    def test_civil_headings(self):
        rules = read("tx-civil")
        self.assertIn("195a.1", rules["195a"]["text"])
        self.assertIn("215.4", rules["215"]["text"])
        self.assertNotIn("195a.1", rules["195"]["text"])
        self.assertIn("EVICTION", rules["510.6"]["title"])
        self.assertNotIn("500", rules)
        self.assertIn("500.1", rules)

    def test_appellate_subdivisions_after_notes(self):
        rules = read("tx-appellate")
        self.assertEqual(set(rules), {str(i) for i in range(1, 81)} | {"27a"})
        for number in ("9.10", "20.2", "25.2", "68.10", "73.8", "79.3"):
            self.assertIn(number, rules[number.split(".")[0]]["text"])
