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


class SameNumber(unittest.TestCase):
    def build(self, xml):
        with tempfile.TemporaryDirectory() as d:
            old, b.SHARDS = b.SHARDS, d
            try:
                path = os.path.join(d, 'usc.xml')
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(xml)
                titles, outline, finds, shards, refs = [], {}, [], [], {}
                b.parse_title(path, titles, outline, finds, shards, refs)
            finally:
                b.SHARDS = old
        return outline, finds, {k: v for _, _, sh in shards for k, v in sh.items()}

    def test_two_sections_with_one_number_are_both_kept(self):
        sec = '<section identifier="/us/usc/t28/s1932"><num value="1932">§ 1932.<ref class="footnoteRef" idref="f">1</ref>' \
              '<note type="footnote" id="f"><num>1</num> Another section 1932 is set out.</note></num><heading>%s</heading>' \
              '<subsection identifier="/us/usc/t28/s1932/a"><num value="a">(a)</num><content>%s</content></subsection></section>'
        o, finds, S = self.build('<uscDoc xmlns="http://xml.house.gov/schemas/uslm/1.0"><meta/><main><title identifier="/us/usc/t28">'
                                 '<num value="28">Title 28</num><heading>JUDICIARY</heading>' + sec % ('Judicial Panel', 'Fees.') + sec % ('Earned release credit', 'Revocation.')
                                 + '</title></main></uscDoc>')
        self.assertEqual(o['28']['tree'], [['1932', 'Judicial Panel; Earned release credit', '', 0]])
        s = S['1932']
        self.assertEqual(s['n'], '§ 1932.')
        self.assertEqual([x[1] for x in s['b']], ['a', '', ''])         # "(a)" links to the first section only
        self.assertIn('Fees.', s['b'][0][2])
        self.assertIn('The second is: Earned release credit.', s['b'][1][2])
        self.assertIn('Revocation.', s['b'][2][2])

    def rules(self, head):
        r = '<courtRule identifier="/us/usc/t28a/courtRules/Civil/rule8"><num value="8">Rule 8.</num><heading>%s</heading><content>%s</content></courtRule>'
        return self.build('<uscDoc xmlns="http://xml.house.gov/schemas/uslm/1.0"><meta/><appendix identifier="/us/usc/t28a"><courtRules identifier="/us/usc/t28a/courtRules/Civil">'
                          '<heading>FEDERAL RULES OF CIVIL PROCEDURE</heading>' + r % ('General Rules of Pleading', 'A short and plain statement.')
                          + '<courtRules identifier="/us/usc/t28a/courtRules/Civil"><heading>%s</heading>' % head + r % ('Reply Brief', 'A reply.') + '</courtRules></courtRules></appendix></uscDoc>')

    def test_social_security_rules_have_their_own_keys(self):
        _, finds, S = self.rules('SUPPLEMENTAL RULES FOR SOCIAL SECURITY ACTIONS')
        self.assertEqual(S['Civil-8']['h'], 'General Rules of Pleading')
        self.assertEqual(S['Civil-SS8']['h'], 'Reply Brief')
        self.assertIn(['Reply Brief', '28a', 'Civil-SS8', 0], finds)

    def test_any_other_clash_of_rules_stops_the_build(self):
        with self.assertRaises(SystemExit):
            self.rules('SOME NEW RULES')


if __name__ == '__main__':
    unittest.main()
