"""Check the committed Nevada court-rules reader against the reviewed source."""
import json
import re
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class NevadaRules(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(read("nv-civil")), 102)
        self.assertEqual(len(read("nv-criminal")), 18)
        self.assertEqual(len(read("nv-appellate")), 62)

    def test_shape(self):
        for kind, prefix in (("civil", "NRCP"), ("criminal", "NRCrP"), ("appellate", "NRAP")):
            rules = read("nv-" + kind)
            for key, rule in rules.items():
                self.assertEqual(rule["number"], "Rule " + rule["number"].split(" ", 1)[1])
                self.assertTrue(rule["number"].startswith("Rule "))
                self.assertTrue(rule["title"])
                self.assertTrue(rule["text"].strip())
                self.assertRegex(rule["date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertRegex(
                    rule["url"],
                    r"^https://www\.leg\.state\.nv\.us/CourtRules/" + prefix +
                    r"\.html#" + prefix + r"Rule[0-9A-Za-z_]+$")
                # No front matter, history notes, part dividers or forms leaked in.
                self.assertNotRegex(
                    rule["title"] + "\n" + rule["text"],
                    r"\[Added;|\[Amended;|\[Repealed;|ADVISORY COMMITTEE|ENABLING ACT|"
                    r"APPENDIX OF FORMS|TABLE OF CHANGES|Chief Justice\b")

    def test_keys(self):
        # Decimal and lettered rule numbers are kept.
        civil = read("nv-civil")
        self.assertIn("4.1", civil)
        self.assertIn("16.205", civil)
        self.assertEqual(civil["4.1"]["number"], "Rule 4.1")
        appellate = read("nv-appellate")
        for k in ("3a", "3b", "3c", "45a", "46a"):
            self.assertIn(k, appellate)
        self.assertEqual(appellate["3a"]["number"], "Rule 3A")
        criminal = read("nv-criminal")
        self.assertIn("20a", criminal)
        self.assertIn("20b", criminal)
        self.assertEqual(criminal["20a"]["number"], "Rule 20(a)")

    def test_reserved_and_repealed(self):
        civil = read("nv-civil")
        for k in ("5.1", "5.2", "79"):
            self.assertIn(k, civil)
            self.assertIn("Reserved", civil[k]["title"])
            self.assertEqual(civil[k]["text"], "Reserved.")
        # A reserved rule's inline bracketed note (part of the rule) is kept.
        self.assertIn("Reserved", civil["71.1"]["title"])
        self.assertEqual(
            civil["71.1"]["text"],
            "[Rules 72 to 76A, inclusive, were abrogated and replaced by "
            "Nevada Rules of Appellate Procedure, effective July 1, 1973.]")
        appellate = read("nv-appellate")
        self.assertIn("RESERVED", appellate["6"]["title"].upper())
        self.assertIn("REPEALED", appellate["15"]["title"].upper())
        self.assertEqual(appellate["15"]["text"], "REPEALED [EFFECTIVE DECEMBER 30, 1997].")

    def test_content(self):
        civil = read("nv-civil")
        # Short rules kept whole, with the real em dash.
        self.assertEqual(civil["2"]["text"], "There is one form of action\u2014the civil action.")
        self.assertEqual(civil["85"]["text"], "These rules may be cited as NRCP.")
        # Subdivisions each on their own line; text continues past embedded lists.
        self.assertRegex(civil["4"]["text"], r"(?m)^\(a\) Summons\.")
        self.assertRegex(civil["4"]["text"], r"(?m)^\(1\) Contents\. A summons must:")
        # Rule 86's full amendment list, including the final 2019 item, is kept.
        self.assertIn("effective March 1, 2019.", civil["86"]["text"])
        self.assertIn("adoption of Forms 1 through 6", civil["86"]["text"])
        # Appellate heading parses despite all-caps source.
        self.assertEqual(read("nv-appellate")["1"]["number"], "Rule 1")

    def test_dates(self):
        appellate = read("nv-appellate")
        # Rule 35 carries its own effective date from its source note.
        self.assertEqual(appellate["35"]["date"], "2024-08-15")
        # A reserved rule has no dated note, so it falls back to the edition date.
        self.assertEqual(read("nv-civil")["79"]["date"], "2025-10-31")


if __name__ == "__main__":
    unittest.main()
