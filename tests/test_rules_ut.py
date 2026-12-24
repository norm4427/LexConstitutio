"""Check the committed Utah court rules reader without fetching anything."""
import json
import re
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


# kind -> (Utah citation prefix, expected currently-active rule count)
SETS = {"civil": ("URCP", 115), "criminal": ("URCrP", 55),
        "appellate": ("URAP", 68), "evidence": ("URE", 80)}

# A line that must never survive into the rule text: an advisory-committee note
# header or an amendment-history / effective-date trailer.
BANNED = re.compile(
    r"(?m)^\s*(?:"
    r"(?:\d{4}\s+)?(?:Original\s+)?(?:Advisory\s+)?Committee\s+Notes?\b"
    r"|ADVISORY COMMITTEE NOTE"
    r"|Legislative Note\b"
    r"|Effective\s+[A-Z][a-z.]+\.?\s+\d"
    r"|Amended\s+effective\b"
    r"|Rule printed on "
    r")", re.I)


class UtahRules(unittest.TestCase):
    def test_collections(self):
        for kind, (prefix, count) in SETS.items():
            rules = read("ut-" + kind)
            self.assertEqual(len(rules), count, kind)
            self.assertEqual(len({r["url"] for r in rules.values()}), len(rules))
            for key, row in rules.items():
                self.assertRegex(key, r"^[a-z0-9][a-z0-9.-]*$")
                self.assertEqual(row["number"], f"{prefix} {key.upper()}")
                self.assertTrue(row["title"].strip(), (kind, key))
                self.assertTrue(row["text"].strip(), (kind, key))
                self.assertRegex(row["date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertRegex(
                    row["url"],
                    r"^https://legacy\.utcourts\.gov/rules/view\.php\?type=[a-z]+&rule=[0-9A-Za-z.]+$")
                # No committee notes or amendment/effective-date trailers.
                self.assertNotRegex(row["text"], BANNED, (kind, key))

    def test_lettered_and_decimal_numbers(self):
        # Rules whose number has a letter or decimal must be present (a known trap).
        civil = read("ut-civil")
        for key in ("7a", "7b", "23a", "26.1", "26.4", "58a", "64e", "100a"):
            self.assertIn(key, civil)
        crim = read("ut-criminal")
        for key in ("4a", "7c", "9.5", "15.5", "21a", "27b", "29a"):
            self.assertIn(key, crim)
        app = read("ut-appellate")
        for key in ("23a", "23c", "24a", "38a", "40a", "55a"):
            self.assertIn(key, app)

    def test_single_rule_26(self):
        # The source's view-all lists Rule 26 twice; the import keeps one, with the
        # correct fee value ("$300,000", not the duplicate's "$300,00").
        civil = read("ut-civil")
        self.assertEqual(len([k for k in civil if k == "26"]), 1)
        self.assertIn("$300,000", civil["26"]["text"])
        self.assertNotIn("$300,00 |", civil["26"]["text"])

    def test_content(self):
        civil = read("ut-civil")
        self.assertEqual(civil["1"]["number"], "URCP 1")
        self.assertTrue(civil["1"]["text"].startswith("(a) Scope of rules."))
        self.assertEqual(
            civil["2"]["text"],
            "There shall be one form of action to be known as \u201ccivil action.\u201d")
        # A table inside the rule is kept, and text after it survives.
        self.assertIn("Action | Attorney Fees Allowed", civil["73"]["text"])
        self.assertIn("(5) Objections.", civil["73"]["text"])

        crim = read("ut-criminal")
        self.assertEqual(crim["1"]["title"], "General provisions")
        self.assertTrue(crim["21a"]["text"].startswith(
            "(a) Presentence investigation reports"))
        self.assertTrue(crim["21a"]["text"].rstrip().endswith(
            "a restitution hearing shall be scheduled."))

        ev = read("ut-evidence")
        self.assertEqual(ev["101"]["number"], "URE 101")
        self.assertTrue(ev["101"]["text"].startswith("(a) Scope."))
        # An inline bracketed note that is part of the rule text must be kept.
        self.assertTrue(ev["803"]["text"].rstrip().endswith("[Transferred to Rule 807.]"))
        # A real effective date is used where the source gives one.
        self.assertEqual(ev["101"]["date"], "2023-11-01")

        app = read("ut-appellate")
        self.assertEqual(app["1"]["number"], "URAP 1")
        self.assertTrue(app["1"]["text"].startswith("(a) Applicability of rules."))

    def test_each_subdivision_on_its_own_line(self):
        # The source sets two rules' items as HTML lists; they must not run together.
        evidence = read("ut-evidence")
        self.assertIn("\n• a statute; or\n• rules applicable in courts of this state.\n", evidence["402"]["text"])
        self.assertIn("pay money under Rule 7(j)(8)", read("ut-civil")["62"]["text"])
        # Lettered or numbered subdivisions start at the beginning of a line.
        civil = read("ut-civil")
        lines = civil["73"]["text"].split("\n")
        self.assertTrue(any(ln.startswith("(a) ") for ln in lines))
        self.assertTrue(any(ln.startswith("(b) ") for ln in lines))


if __name__ == "__main__":
    unittest.main()
