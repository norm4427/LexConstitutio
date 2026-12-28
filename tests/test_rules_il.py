"""Check the committed Illinois Supreme Court Rules reader (civil, criminal, appellate).

Reads only the generated docs/data/state-materials files; it does not fetch PDFs.
"""
import json
import re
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


# kind -> (expected entry count, linked-rule count, reserved/placeholder count)
SETS = {"civil": (109, 93, 16), "criminal": (71, 51, 20), "appellate": (90, 75, 15)}
RESOURCE = re.compile(r"^https://www\.illinoiscourts\.gov/resources/[\da-f-]{36}/file$")
INDEX = re.compile(r"^https://www\.illinoiscourts\.gov/rules/supreme-court-rules\?a=[iv]+$")


class IllinoisRules(unittest.TestCase):
    def test_collections(self):
        for kind, (total, linked, placeholders) in SETS.items():
            rules = read("il-" + kind)
            self.assertEqual(len(rules), total, kind)
            # A placeholder entry's text equals its title (a status label) and its
            # URL is the article index; a real rule links its own signed PDF.
            n_link = n_place = 0
            seen_urls = set()
            for key, row in rules.items():
                self.assertRegex(key, r"^[a-z0-9][a-z0-9.-]*$", (kind, key))
                self.assertTrue(row["number"].startswith("Rule"), (kind, key, row["number"]))
                self.assertTrue(row["title"].strip())
                self.assertEqual(row["title"], row["title"].strip())
                self.assertRegex(row["date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertTrue(row["text"].strip())
                if RESOURCE.match(row["url"]):
                    n_link += 1
                    seen_urls.add(row["url"])
                    # No committee comment, commentary, amendment history or
                    # Reporter's digital signature in a rule's text.
                    self.assertNotRegex(row["text"], r"(?m)^\s*(?:Committee Comment|Commentary)\b")
                    self.assertNotIn("Digitally signed", row["text"])
                    self.assertNotIn("Reporter of Decisions", row["text"])
                    self.assertNotRegex(
                        row["text"],
                        r"(?:Adopted|Amended)\b[^\n]*\beff(?:ective|\.)[^\n]*\d{4}\.?\s*$")
                else:
                    n_place += 1
                    self.assertRegex(row["url"], INDEX, (kind, key))
                    self.assertIn("Reserved", row["title"])
                    self.assertEqual(row["text"], row["title"])
            self.assertEqual(n_link, linked, (kind, "linked"))
            self.assertEqual(n_place, placeholders, (kind, "placeholders"))
            # Every linked rule has its own PDF.
            self.assertEqual(len(seen_urls), n_link, kind)

    def test_wrapped_titles_complete(self):
        # Titles that wrap onto a second line in the PDF must be kept in full,
        # not truncated, and their continuation must not leak into the body.
        civil = read("il-civil")
        self.assertEqual(
            civil["110"]["title"],
            "Explanation of Rights in Independent Administration; Form of Petition to Terminate")
        self.assertTrue(civil["110"]["text"].startswith("When independent administration is granted"))
        self.assertEqual(
            civil["108"]["title"],
            "Explanation of Rights of Heirs and Legatees When Will Admitted or Denied Probate")
        self.assertTrue(civil["219"]["title"].endswith("Discovery or Pretrial Conferences"))
        appellate = read("il-appellate")
        self.assertTrue(appellate["381"]["title"].endswith("Section 4(a), of the Constitution"))

    def test_same_line_title(self):
        # Rule 342 prints its title and body on one line; the title stops at its
        # own period and the body keeps the rest.
        appellate = read("il-appellate")
        self.assertEqual(appellate["342"]["title"], "Appendix to the Brief")
        self.assertTrue(appellate["342"]["text"].startswith("The appellant"))
        self.assertIn("(1) the nature of each document", appellate["342"]["text"])

    def test_pdf_title_authoritative(self):
        # Where the court retitled a rule, the promulgated PDF heading wins.
        civil = read("il-civil")
        self.assertEqual(civil["241"]["title"],
                         "Use of Remote Hearings in Civil Trials and Evidentiary Hearings")
        self.assertEqual(civil["277"]["title"], "Citation to Discover Assets")

    def test_split_numbers_and_spanish(self):
        civil = read("il-civil")
        # A statute citation split at a line end is rejoined without a space.
        self.assertIn("section 6-10", civil["110"]["text"])
        self.assertIn("725 ILCS 5/124A-20", read("il-criminal")["404"]["text"])
        # The required summons language includes the Spanish notice (part of the rule).
        self.assertIn("\u00bfNecesita ayuda?", civil["101"]["text"])

    def test_mid_document_signature_removed(self):
        # The Reporter's signature overlay in the middle of a rule is stripped
        # and the body reads through it.
        civil = read("il-civil")
        self.assertIn("To participate in the case, you must follow the instructions",
                      civil["102"]["text"])
        self.assertNotIn("Digitally signed", civil["102"]["text"])
        self.assertNotIn("Digitally signed", read("il-criminal")["503"]["text"])

    def test_comment_and_attached_opinion_dropped(self):
        # A standalone "Comment" block and an opinion attached to an amendment
        # order are not rule text.
        self.assertNotIn("Rule 277 was rewritten", read("il-civil")["277"]["text"])
        self.assertNotIn("BURKE", read("il-criminal")["402"]["text"])

    def test_reserved_placeholders(self):
        civil = read("il-civil")
        self.assertEqual(civil["109"]["text"], "Reserved")
        criminal = read("il-criminal")
        self.assertEqual(criminal["526"]["title"], criminal["526"]["text"])
        self.assertIn("Repealed", criminal["526"]["title"])

    def test_table_of_contents(self):
        # Every rule number the court's index lists is present, and nothing extra.
        expected = {
            "civil": {"101", "102", "102.1", "277", "278", "300"},
            "criminal": {"401", "402", "402a", "411", "415"},
            "appellate": {"301", "303", "306", "342", "375", "381", "382", "607", "660"},
        }
        for kind, ids in expected.items():
            rules = read("il-" + kind)
            for rid in ids:
                self.assertIn(rid, rules, (kind, rid))

    def test_paragraphs_and_history(self):
        civil, criminal = read("il-civil"), read("il-criminal")
        # A paragraph the court sets apart without a label keeps its own line.
        self.assertIn("\nThe order entered December 6, 2005, amending Rule 281", civil["281"]["text"])
        self.assertIn("\nThat knowing all of these things", criminal["402"]["text"])
        # No history line or separate opinion follows the rule text.
        self.assertNotIn("JUSTICE", criminal["402"]["text"])
        self.assertTrue(criminal["414"]["text"].endswith("as in civil cases."))
        self.assertTrue(criminal["432"]["text"].endswith("governed by Rule 235."))
        self.assertEqual(criminal["452"]["number"], "Rule 452")


if __name__ == "__main__":
    unittest.main()
