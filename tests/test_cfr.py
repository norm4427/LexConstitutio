"""Exercise the eCFR bulk data builder entirely inside the checkout."""
import json
import tempfile
import unittest
from pathlib import Path
from scripts.build_cfr import build

XML = """<TEXT><AMDDATE>Dec. 1, 2026</AMDDATE><DIV1 TYPE="TITLE" N="1">
<DIV5 TYPE="PART" N="2"><HEAD>Part 2</HEAD><AUTH><P>Authority: Example</P></AUTH>
<DIV8 TYPE="SECTION" N="2.1"><HEAD>§ 2.1 Sample</HEAD><P>A <E>sample</E> &amp; more.</P>
<TABLE><ROW><ENT>A</ENT><ENT>B</ENT></ROW></TABLE><GPH/></DIV8></DIV5>
<DIV5 TYPE="PART" N="3a"><HEAD>Part 3a [Reserved]</HEAD></DIV5></DIV1></TEXT>"""


def data(file):
    return json.loads(file.read_text().split("]=", 1)[1].rstrip(";"))


class TestCFR(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            xml = root / "sample.xml"
            xml.write_text(XML, encoding="utf8")
            self.assertEqual(build(xml, "1", root), 2)
            idx = data(root / "t1.js")
            self.assertEqual(idx["date"], "Dec. 1, 2026")
            self.assertEqual(idx["parts"][1], ["3a", "Part 3a [Reserved]"])
            rows = data(root / "1/p2.js")
            self.assertEqual(rows[:4], [["p", "Authority: Example"], ["h", "§ 2.1 Sample"],
                                        ["p", "A sample & more."], ["row", ["A", "B"]]])
            self.assertEqual(rows[4][0], "note")
            for bad in ("2", "../x"):
                xml.write_text(XML.replace('N="3a"', f'N="{bad}"').replace("sample", "changed"), encoding="utf8")
                with self.assertRaises(ValueError):
                    build(xml, "1", root)
                self.assertEqual(data(root / "1/p2.js"), rows)
            with self.assertRaises(ValueError):
                build(xml, "2", root)
