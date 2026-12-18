"""Parse a made-up transcript laid out like pdftotext output of an official Supreme Court transcript (form feeds
between pages, line numbers, reporter footer) and check what build_argument_analysis.py publishes: the counts, the
turn texts (in their own file) and the cases named. The words are invented; no real transcript text is used."""
import json
import re
import tempfile
import unittest
from pathlib import Path

import scripts.build_argument_analysis as baa
from scripts.build_argument_analysis import build, parse

FOOT = "Heritage Reporting Corporation\n"
HEAD = "Official - Subject to Final Review\n"


def page(n, lines):
    body = "".join(f"{i + 1} {l}\n" for i, l in enumerate(lines))
    return f"{HEAD}{n}\n{body}{FOOT}"


PAGES = [
    page(1, ["SUPREME COURT OF THE UNITED STATES", "IN THE SUPREME COURT OF THE UNITED STATES",
             "ALPHA CORP., Petitioner, v. BETA LLC, Respondent. No. 99-123",
             "Pages: 1 through 5", "Place: Washington, D.C.", "Date: March 3, 2025",
             "HERITAGE REPORTING CORPORATION", "Official Reporters", "www.hrcreporters.com"]),
    page(2, ["APPEARANCES:", "JANE Q. DOE, ESQ., Washington, D.C.; on behalf of the Petitioner.",
             "JOHN MCRAE, Assistant to the Solicitor General, Department of Justice,",
             "Washington, D.C.; for the United States, as amicus curiae, supporting the Respondent.",
             "C O N T E N T S", "ORAL ARGUMENT OF: PAGE", "JANE Q. DOE, ESQ.", "On behalf of the Petitioner 3"]),
    page(3, ["P R O C E E D I N G S", "(10:04 a.m.)",
             "CHIEF JUSTICE ROBERTS: We'll hear argument this morning in Case 99-123, Alpha versus Beta.",
             "Ms. Doe.", "ORAL ARGUMENT OF JANE Q. DOE", "ON BEHALF OF THE PETITIONER",
             "MS. DOE: Mr. Chief Justice, and may it please the Court: the statute plainly allows this, and the",
             "court below was wrong --",
             "JUSTICE KAGAN: Is that right? What about the second clause of the provision?",
             "MS. DOE: It does not apply here because the second clause concerns only fees and costs.",
             "JUSTICE THOMAS: Why not? Suppose the history says otherwise?",
             "(Laughter.)"]),
    page(4, ["MS. DOE: The history is consistent with our reading of the text and the purpose.",
             "CHIEF JUSTICE ROBERTS: Thank you, counsel.",
             "ORAL ARGUMENT OF JOHN MCRAE",
             "FOR THE UNITED STATES, AS AMICUS CURIAE,", "SUPPORTING THE RESPONDENT",
             "MR. MCRAE: Mr. Chief Justice, and may it please the Court: the government agrees with respondent",
             "that the judgment below should be affirmed for three separate reasons.",
             "JUSTICE KAGAN: Which reason is strongest, in your view? And why?"]),
    page(5, ["MR. MCRAE: The first reason, because it follows from the ordinary meaning of the words. In Smith v. Jones",
             "the Court read the same words that way.",
             "REBUTTAL ARGUMENT OF JANE Q. DOE", "ON BEHALF OF THE PETITIONER",
             "MS. DOE: Three brief points in rebuttal, starting with the history that was discussed today.",
             "CHIEF JUSTICE ROBERTS: Thank you, counsel. The case is submitted.",
             "(Whereupon, at 11:02 a.m., the case was submitted.)", "Index", "absolutely 3:7"]),
]
RAW = "\f".join(PAGES)


class TestArgumentAnalysis(unittest.TestCase):
    def setUp(self):
        self._min = baa.MIN_WORDS
        baa.MIN_WORDS = 0          # the made-up transcript is far shorter than a real one

    def tearDown(self):
        baa.MIN_WORDS = self._min

    def test_parse(self):
        s = parse(RAW)
        self.assertIsNotNone(s)
        self.assertEqual(s["dt"], "2025-03-03")
        self.assertEqual((s["st"], s["en"]), ("10:04", "11:02"))
        self.assertEqual(s["pg"], 5)
        names = [s["sp"][a[0]] for a in s["a"]]
        self.assertEqual(names, ["A:Jane Q. Doe", "A:John McRae", "A:Jane Q. Doe"])
        self.assertEqual([(a[1], a[2], a[3], a[4]) for a in s["a"]], [(0, "o", 3, 4), (1, "o", 4, 5), (0, "r", 5, 5)])
        # Kagan: one question-turn to each side; Thomas one to the petitioner; Thomas's turn followed no dash, Kagan's did
        k, t = s["j"]["KAGAN"], s["j"]["THOMAS"]
        self.assertEqual((k[2], k[3]), (1, 1))
        self.assertEqual((k[4], k[5]), (2, 2))
        self.assertEqual((k[6], k[7]), (1, 0))
        self.assertEqual((t[2], t[3], t[4], t[6]), (1, 0, 2, 0))
        self.assertNotIn("ROBERTS", s["j"])           # the Chief Justice only called the case and thanked counsel
        self.assertEqual(s["lg"], 1)
        # every turn carries its PDF page; the opening call is procedural
        self.assertEqual(s["t"][0][2], 3)
        self.assertEqual(s["t"][0][4] & 1, 1)
        self.assertEqual(s["sp"][s["t"][0][0]], "CJ:ROBERTS")
        mc = [x for x in s["t"] if s["sp"][x[0]] == "A:John McRae"]
        self.assertEqual([x[2] for x in mc], [4, 5])
        self.assertEqual(t[8], 1)                      # "Suppose ..." counts as a hypothetical
        self.assertEqual(s["cs"], [["Smith v. Jones", 1, 5]])
        # turn texts: one per turn, line numbers and page furniture gone, kept out of the counts
        tx = s.pop("_tx")
        self.assertEqual(len(tx), len(s["t"]))
        self.assertTrue(tx[1].startswith("Mr. Chief Justice, and may it please the Court: the statute plainly allows"))
        self.assertTrue(tx[1].endswith("the court below was wrong --"))
        self.assertEqual(tx[4], "Why not? Suppose the history says otherwise? (Laughter.)")
        self.assertEqual(tx[9], "The first reason, because it follows from the ordinary meaning of the words. In Smith v. Jones the Court read the same words that way.")
        self.assertFalse(any(re.search(r"Heritage|Official - Subject|^\d", x) for x in tx))
        self.assertNotIn("statute", json.dumps(s))

    def test_build(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            root = Path(d)
            (root / "raw/2024").mkdir(parents=True)
            (root / "raw/2024/99-123_abcd.txt").write_text(RAW, encoding="utf8")
            build(str(root / "raw"), str(root / "out"), str(root / "ix.js"), str(root / "terms.js"), str(root / "text"))
            js = (root / "out/2024.js").read_text()
            data = json.loads(js.split(",", 1)[1].rsplit(");", 1)[0])
            self.assertIn("2024/99-123", data)
            sess = data["2024/99-123"][0]
            self.assertTrue(sess["f"].endswith("/2024/99-123_abcd.pdf"))
            self.assertEqual(sess["x"], "2024/99-123_abcd")
            self.assertNotIn("_tx", sess)
            self.assertNotIn("statute", js)              # the counts file stays text-free, so it loads fast
            tjs = (root / "text/2024/99-123_abcd.js").read_text()
            text = json.loads(tjs.split(",", 1)[1].rsplit(");", 1)[0])
            self.assertEqual(len(text["2024/99-123_abcd"]), len(sess["t"]))
            self.assertIn("statute plainly allows", text["2024/99-123_abcd"][1])
            terms = json.loads((root / "terms.js").read_text().split("=", 1)[1].rstrip().rstrip(";"))
            self.assertEqual(terms["2024"]["n"], 1)
            self.assertEqual(terms["2024"]["j"]["KAGAN"][0], 1)
            self.assertEqual(terms["2024"]["j"]["THOMAS"][6], 1)
            self.assertIn("kw", terms["2024"])
            self.assertEqual(terms["_adv"][0][:2], ["Jane Q. Doe", 1])

    def test_page_furniture(self):
        # what pdftotext -layout can run into a line of speech: the review header (soft hyphen), the lone watermark
        # word, the reporter's footer and a three-digit page number
        raw = RAW.replace("JUSTICE KAGAN: Which reason is strongest, in your view? And why?",
                          "JUSTICE KAGAN: Which reason is Official \u00ad Subject to Final Review strongest,\n"
                          "                    Official\n   in your view? Alderson Court Reporting And why?\n        104")
        s = parse(raw)
        tx = s.pop("_tx")
        self.assertEqual(tx[8], "Which reason is strongest, in your view? And why?")

    def test_side_from_order(self):
        # headers that name the party instead of the petitioner: the side comes from the order of argument
        s = parse(RAW.replace("ON BEHALF OF THE PETITIONER", "ON BEHALF OF ALPHA CORP."))
        self.assertEqual([(a[1], a[2]) for a in s["a"]], [(0, "o"), (1, "o"), (0, "r")])
        self.assertEqual(s["j"]["THOMAS"][2], 1)

    def test_distinctive(self):
        bag = {"KAGAN": {"textualism": 150, "statute": 200, "remedy": 25}, "ALITO": {"history": 150, "statute": 200, "remedy": 25},
               "GORSUCH": {"statute": 2000, "history": 10}}
        kw = baa.distinctive(bag)
        self.assertEqual(kw["KAGAN"][0], "textualism")
        self.assertNotIn("statute", kw["KAGAN"])
        self.assertEqual(kw["ALITO"][0], "history")


if __name__ == "__main__":
    unittest.main()
