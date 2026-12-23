"""Check the committed Washington court rules reader without fetching PDFs."""
import json
from pathlib import Path
import re
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


SETS = {"civil": ("CR", 96), "criminal": ("CrR", 65),
        "evidence": ("ER", 67), "appellate": ("RAP", 150)}


class WashingtonRules(unittest.TestCase):
    def test_collections(self):
        index = read("index")["wa"]
        self.assertEqual(index["rules"], "https://www.courts.wa.gov/court_rules/")
        for kind, (code, count) in SETS.items():
            rules = read("wa-" + kind)
            self.assertEqual(len(rules), count)
            self.assertEqual(index[kind], count)
            self.assertEqual(len({r["url"] for r in rules.values()}), len(rules))
            for key, row in rules.items():
                self.assertRegex(key, r"^[a-z0-9][a-z0-9.-]*$")
                self.assertTrue(row["number"].startswith(code + " "), (kind, key, row["number"]))
                self.assertRegex(row["url"],
                                 r"^https://www\.courts\.wa\.gov/court_rules/pdf/\w+/[\w.-]+\.pdf$")
                self.assertNotIn("_FORM", row["url"])
                # No adoption/amendment history or editorial Comment/References block.
                self.assertNotRegex(
                    row["text"], r"\[?(?:Adopted|Amended)\b[^\n]*\beffective\b")
                self.assertNotRegex(
                    row["text"], r"(?m)^\s*(?:Comment|References|Drafter)\b")
                self.assertTrue(row["text"].strip(), (kind, key))

    def test_content(self):
        civil = read("wa-civil")
        self.assertEqual(civil["1"]["number"], "CR 1")
        self.assertTrue(civil["1"]["text"].endswith(
            "proceedings held by remote means are permitted."))
        self.assertTrue(civil["26"]["text"].startswith("(a) Discovery Methods."))
        self.assertEqual(civil["53"]["text"], "[RESERVED]")

        # Inline "[Reserved. See RCW ...]" notes must not end a rule early.
        self.assertIn("(e) Revision by Court. [Reserved. See RCW 2.24.050.]", civil["53.2"]["text"])
        self.assertIn("(j) Trials and Hearings; Orders in Chambers.", civil["77"]["text"])

        crim = read("wa-criminal")
        self.assertNotIn("consolidated", crim["7.4"]["text"])
        # Each standard has its own history block; all of them must be present.
        for number in (1, 2, 3, 4, 5, 6, 8, 13, 14, 17, 18):
            self.assertRegex(crim["3.1-stds"]["text"], rf"(?m)^Standard {number}\. ")
        self.assertTrue(crim["1.1"]["text"].endswith(
            "constitutional rights of any defendant."))
        self.assertEqual(crim["3.1-stds"]["number"], "CrR 3.1 Stds")
        self.assertEqual(crim["3.1-stds"]["title"], "Standards for Indigent Defense")

        ev = read("wa-evidence")
        self.assertIn("exceptions stated in rule 1101", ev["101"]["text"])
        self.assertIn("(b) Other Crimes, Wrongs, or Acts.", ev["404"]["text"])

        rap = read("wa-appellate")
        self.assertEqual(rap["1.1"]["number"], "RAP 1.1")
        self.assertTrue(rap["1.1"]["text"].startswith("(a) Review of Trial Court Decision"))
        self.assertEqual(rap["6.4"]["text"], "[EXPIRED]")
        self.assertEqual(rap["18.18-18.20"]["number"], "RAP 18.18 - 18.20")


if __name__ == "__main__":
    unittest.main()
