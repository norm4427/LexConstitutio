"""Check the committed Wisconsin Rules of Appellate Procedure reader without fetching the PDF."""
import json
from pathlib import Path
import unittest


def read(name):
    path = Path(__file__).resolve().parents[1] / "docs/data/state-materials" / (name + ".js")
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


class WisconsinAppellate(unittest.TestCase):
    def test_edition(self):
        rules = read("wi-appellate")
        # Chapter 809 tags 43 sections "Rule (...)"; the 5 legislative sections are excluded.
        self.assertEqual(len(rules), 43)
        self.assertEqual(read("index")["wi"]["appellate"], len(rules))
        for key in ("103", "104", "105", "107", "108"):
            self.assertNotIn(key, rules)
        for key, row in rules.items():
            self.assertEqual(row["number"], "809." + key)
            self.assertTrue(row["title"] and not row["title"].startswith("Rule"))
            self.assertRegex(
                row["url"],
                r"^https://docs\.legis\.wisconsin\.gov/document/statutes/809\.pdf#page=\d+$")
            # No Legislative Reference Bureau apparatus or subchapter headings in the rule text.
            self.assertNotRegex(
                row["title"] + " " + row["text"],
                r"History:|Judicial Council|NOTE:|Comment,|SUBCHAPTER|Sup\. Ct\. Order|Annotation|"
                r"Wis\. 2d|Published and certified")

    def test_text(self):
        rules = read("wi-appellate")
        self.assertTrue(rules["19"]["text"].startswith("(1) BRIEF OF APPELLANT."))
        self.assertRegex(rules["19"]["text"], r"(?m)^\(b\) A statement of the issues")
        self.assertIn("3-judge panel", rules["41"]["text"])
        for row in rules.values():
            self.assertNotRegex(row["text"], r"(?i)\b(?:nomerit|crossapp|crossresp|crossreview|wellsettled)")
        self.assertEqual(rules["01"]["title"], "Definitions")
        self.assertTrue(rules["01"]["text"].startswith("In this chapter:"))
        self.assertIn("“Appellant” means a person who files a notice of appeal.", rules["01"]["text"])
        self.assertEqual(rules["84"]["title"], "Applicability of rules of civil procedure")
        self.assertTrue(rules["84"]["text"].endswith("requires a contrary result."))
        # Subsection headings that wrap keep their first line and their label.
        for key, heading in (("109", "(5) SUBSEQUENT PROCEEDINGS IN COURT OF APPEALS; PETITION FOR REVIEW IN SUPREME COURT."),
                             ("11", "(4) REQUESTING TRANSCRIPTS AND FILING STATEMENT ON TRANSCRIPT."),
                             ("19", "(5) CONSOLIDATED, JOINT, AND MULTIPLE PARTY APPEALS."),
                             ("19", "(8) NUMBER, FORM, PAGINATION, AND LENGTH OF BRIEFS AND APPENDICES."),
                             ("30", "(3) APPEALS BY STATE OR OTHER PARTY; APPOINTMENT OF COUNSEL."),
                             ("32", "CERTIFICATION BY ATTORNEY"),
                             ("86", "(4) BRIEFS, PETITIONS FOR REVIEW, AND RESPONSES TO PETITIONS FOR REVIEW.")):
            self.assertIn(heading, rules[key]["text"])
        self.assertIn("COMPOSITION OF RECORD", rules["15"]["text"])
        self.assertEqual(rules["42"]["title"], "Waiver of oral argument")
        self.assertNotIn("SUBCHAPTER", rules["42"]["text"])


if __name__ == "__main__":
    unittest.main()
