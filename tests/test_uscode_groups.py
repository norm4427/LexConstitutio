"""build_uscode.py keeps sections that sit in an unnumbered grouping (29 U.S.C. 701-718, "General Provisions",
before chapter 16's subchapters), which the outline used to drop. Run: python3 -m unittest tests.test_uscode_groups"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_uscode as b  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<uscDoc xmlns="http://xml.house.gov/schemas/uslm/1.0">
<meta><property role="is-positive-law">no</property></meta>
<main><title identifier="/us/usc/t29"><num value="29">Title 29—</num><heading>LABOR</heading>
<chapter identifier="/us/usc/t29/ch16"><num value="16">CHAPTER 16—</num><heading>VOCATIONAL REHABILITATION</heading>
<level><heading>GENERAL PROVISIONS</heading>
<section identifier="/us/usc/t29/s701"><num value="701">§ 701.</num><heading>Findings; purpose; policy</heading>
<content><p>Congress finds that—</p></content>
<sourceCredit>(Pub. L. 93–112, § 2, Sept. 26, 1973, 87 Stat. 355.)</sourceCredit></section>
<section identifier="/us/usc/t29/s702"><num value="702">§ 702.</num><heading>Rehabilitation Services Administration</heading>
<content><p>There is established …</p></content></section>
</level>
<subchapter identifier="/us/usc/t29/ch16/schI"><num value="I">SUBCHAPTER I—</num><heading>VOCATIONAL REHABILITATION SERVICES</heading>
<section identifier="/us/usc/t29/s720"><num value="720">§ 720.</num><heading>Declaration of policy</heading>
<content><p>Text.</p></content></section>
</subchapter>
<notes><note><quotedContent><section identifier="/us/usc/t29/s9999"><num value="9999">§ 9999.</num></section></quotedContent></note></notes>
</chapter></title></main></uscDoc>"""


class Groups(unittest.TestCase):
    def test_general_provisions_kept(self):
        with tempfile.TemporaryDirectory() as d:
            old = b.SHARDS
            b.SHARDS = d
            try:
                path = os.path.join(d, 'usc29.xml')
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(XML)
                titles, outline, finds, shards, refs = [], {}, [], [], {}
                b.parse_title(path, titles, outline, finds, shards, refs)
            finally:
                b.SHARDS = old
        ch = outline['29']['tree'][0]
        self.assertEqual(ch[:2], ['chapter', '16'])
        grp = ch[3][0]
        self.assertEqual(grp[0], 'group')
        self.assertEqual(grp[2], 'GENERAL PROVISIONS')
        self.assertEqual([x[0] for x in grp[3]], ['701', '702'])
        self.assertEqual(ch[3][1][0], 'subchapter')
        keys = [k for _, _, sh in shards for k in sh]
        self.assertEqual(keys, ['701', '702', '720'])   # a section quoted in a note is not a section of the title


if __name__ == '__main__':
    unittest.main()
