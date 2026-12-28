"""Check the committed Montana court rules reader without fetching the PDFs."""
import json
from pathlib import Path
import re
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


SETS = {"civil": (89, "2022-06-28"), "appellate": (30, "2021-10-12"),
        "evidence": (64, "2007-06-20")}


class MontanaRules(unittest.TestCase):
    def test_collections(self):
        # The index.js counts for these sets are added later by the common
        # builder (Claude), so this test checks only the reader files produced
        # for Montana.
        for kind, (count, edition) in SETS.items():
            rules = read("mt-" + kind)
            self.assertEqual(len(rules), count, kind)
            self.assertEqual(len({r["url"] for r in rules.values()}), 1)  # one PDF per set
            for key, row in rules.items():
                self.assertRegex(key, r"^[a-z0-9][a-z0-9.-]*$")
                self.assertTrue(row["number"].startswith("Rule "), (kind, key))
                self.assertEqual(row["number"].split()[-1].lower(), key, (kind, key))
                self.assertEqual(row["date"], edition, (kind, key))
                self.assertRegex(
                    row["url"],
                    r"^https://courts\.mt\.gov/external/rules/[\w.]+\.pdf$")
                self.assertTrue(row["title"])
                self.assertNotRegex(row["title"], r"(?i)^rule\s+\d")
                self.assertTrue(row["text"].strip(), (kind, key))
                # No library cover sheet, forms, gap markers, group headings or
                # running heads / page furniture in the rule text.
                self.assertNotIn("STATE LAW LIBRARY", row["text"])
                self.assertNotIn("Date of Last Amendment", row["text"])
                self.assertNotRegex(row["text"], r"(?m)^\s*Form \d")
                self.assertNotRegex(row["text"], r"\*{2,}\s*No Montana Rules")
                self.assertNotRegex(row["text"], r"(?m)^(?:TITLE|Article) [IVXLC]+\b")
                self.assertNotIn("RULES OF CIVIL PROCEDURE", row["text"])

    def test_civil_content(self):
        civil = read("mt-civil")
        # Rule 1 begins the civil rules.
        self.assertEqual(civil["1"]["title"], "Scope of Rules")
        self.assertTrue(civil["1"]["text"].startswith("These rules govern the procedure"))
        self.assertTrue(civil["1"]["text"].rstrip().endswith("action and proceeding."))
        # Rule 2 is a short, complete rule.
        self.assertEqual(civil["2"]["title"], "One form of Action")
        self.assertEqual(civil["2"]["text"],
                         "There is one form of action -- the civil action.")
        # Decimal and lettered rule numbers are kept.
        for key in ("4.1", "4.2", "5.1", "5.2", "7.1", "23.1", "23.2", "44.1", "62.1"):
            self.assertIn(key, civil, key)
        # Rule 4.2 (printed mid-line after Rule 11's text in the raw PDF) is present.
        self.assertEqual(civil["4.2"]["title"],
                         "Notice of Limited Appearance and Withdrawal as Attorney")
        # Rule 23 is printed "RULE 23." (all caps) in the source; keep it with its title.
        self.assertEqual(civil["23"]["title"], "Class Actions")
        self.assertTrue(civil["23"]["text"].startswith("(a) Prerequisites."))
        self.assertRegex(civil["23"]["text"], r"(?m)^\(b\) Types of Class Actions\.")
        # The gap ranges are not entries.
        for key in ("73", "74", "75", "76", "78", "79"):
            self.assertNotIn(key, civil)
        # Last rule, no forms leaking in.
        self.assertIn("86", civil)
        self.assertNotIn("Summons", civil["86"]["text"])
        self.assertTrue(civil["86"]["text"].rstrip().endswith("October 1, 2011."))
        # A marker printed slightly below its line stays in front of it.
        self.assertIn("(2) Sanction for Improper Certification. If a certification violates this rule",
                      civil["26"]["text"])
        # Each subdivision on its own line.
        self.assertRegex(civil["4"]["text"], r"(?m)^\(a\) Definition of Person\.")
        self.assertRegex(civil["4"]["text"], r"(?m)^\(1\) an individual,")

    def test_appellate_content(self):
        rap = read("mt-appellate")
        self.assertEqual(rap["1"]["title"], "Title and scope")
        self.assertRegex(rap["1"]["text"], r"(?m)^\(1\) These rules shall be referred to")
        self.assertEqual(rap["30"]["number"], "Rule 30")
        # Forms (Appendix of Forms) are excluded.
        self.assertNotRegex(rap["30"]["text"], r"NOTICE OF APPEAL")
        self.assertRegex(rap["11"]["text"], r"(?m)^\(1\) Form of briefs")

    def test_evidence_content(self):
        ev = read("mt-evidence")
        self.assertEqual(ev["100"]["title"], "Short title")
        self.assertEqual(ev["100"]["text"],
                         "These rules may be known and cited as the Montana Rules of Evidence.")
        self.assertEqual(ev["1008"]["number"], "Rule 1008")
        self.assertRegex(ev["101"]["text"], r"(?m)^\(a\) Proceedings generally\.")
        # A cross-reference that opens a printed line is not a group heading.
        self.assertIn("as provided in Article VI.\n(b)", ev["404"]["text"])
        # The three-digit numbering is preserved.
        for key in ("202", "505", "803", "902", "1001"):
            self.assertIn(key, ev)


if __name__ == "__main__":
    unittest.main()
