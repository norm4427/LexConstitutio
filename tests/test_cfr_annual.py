"""scripts/build_cfr_annual.py: reading the annual CFR editions' XML.
Run: python -m unittest discover -s tests -p "test_cfr_annual.py" """
import importlib.util, os, unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('build_cfr_annual', os.path.join(HERE, '..', 'scripts', 'build_cfr_annual.py'))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def vol(body, date='As of July 1, 2010'):
    return f'<CFRDOC><FMTR><TITLEPG><DATE>{date}</DATE></TITLEPG></FMTR><TITLE><CHAPTER>{body}</CHAPTER></TITLE></CFRDOC>'.encode()


class Text(unittest.TestCase):
    def t(self, xml):
        return B.text(ET.fromstring(xml))

    def test_pretty_printed(self):
        # the older editions' pretty-printing: a line break between words is a space ...
        self.assertEqual(self.t('<P>\n   (b) The term \n   <E T="03">Act</E>\n    means the Act.\n</P>'), '(b) The term Act means the Act.')
        # ... but not next to a subscript, a footnote mark, or before closing punctuation
        self.assertEqual(self.t('<P>SO\n  <E T="52">2</E>\n  is a gas</P>'), 'SO2 is a gas')
        self.assertEqual(self.t('<P>the Air\n  <SU>1</SU>\n  <FTREF/>\n</P>'), 'the Air1')
        self.assertEqual(self.t('<P>the term\n  <E T="03">case</E>\n  , as used</P>'), 'the term case, as used')

    def test_compact(self):
        self.assertEqual(self.t('<P>PM<E T="52">2.5</E> means <E T="03">fine</E> particles.</P>'), 'PM2.5 means fine particles.')


class Same(unittest.TestCase):
    def test_typesetting_is_not_a_change(self):
        self.assertEqual(B.same('(b) Marital union —(1) General.'), B.same('(b) Marital union—(1) General.'))
        self.assertEqual(B.same("the dependents’ ages"), B.same("the dependents' ages"))
        self.assertEqual(B.same('(c) Permits.' + 'Every alien'), B.same('(c) Permits. Every alien'))
        self.assertNotEqual(B.same('not less than $455 per week'), B.same('not less than $913 per week'))


class Parts(unittest.TestCase):
    def test_sections_notes_and_tables(self):
        rev, parts = B.parts_of(vol('''
          <PART><EAR>Pt. 50</EAR><HD SOURCE="HED">PART 50—STANDARDS</HD>
            <CONTENTS><SECTNO>50.1</SECTNO><SUBJECT>Definitions.</SUBJECT></CONTENTS>
            <AUTH><HD SOURCE="HED">Authority:</HD><P>42 U.S.C. 7401.</P><EXT-XREF>Link to an amendment published at 75 FR 1, Jan. 1, 2010.</EXT-XREF></AUTH>
            <SUBPART><HD>Subpart A</HD>
              <SOURCE><HD SOURCE="HED">Source:</HD><P>36 FR 22384, Nov. 25, 1971, unless otherwise noted.</P></SOURCE>
              <SECTION><SECTNO>§ 50.1</SECTNO><SUBJECT>Definitions.</SUBJECT><P>(a) Text.</P>
                <GPOTABLE><TTITLE>Table 1</TTITLE><BOXHD><CHED>Code</CHED></BOXHD><ROW><ENT>100</ENT><ENT>Killing.</ENT></ROW></GPOTABLE>
                <CITA>[36 FR 22384]</CITA>
                <EFFDNOTP><HD>Effective Date Note:</HD><P>At 75 FR 2 ...</P><REVTXT><SECTION><SECTNO>§ 50.1</SECTNO><SUBJECT>Definitions.</SUBJECT><P>(b) future</P></SECTION></REVTXT></EFFDNOTP>
              </SECTION>
              <SECTION><SECTNO>§ 50.1</SECTNO><SUBJECT>Definitions.</SUBJECT><P>(a) Text.</P></SECTION>
            </SUBPART>
            <APPENDIX><EAR>Pt. 50, App. A</EAR><HD SOURCE="HED">Appendix A to Part 50—Reference Method</HD><P>1.0 Applicability.</P></APPENDIX>
          </PART>
          <PART><RESERVED>PART 51 [RESERVED]</RESERVED></PART>'''))
        self.assertEqual(rev, '2010-07-01')
        self.assertEqual([p[0] for p in parts], ['50'])
        p, head, secs, pend = parts[0]
        self.assertEqual(head, 'PART 50—STANDARDS')
        self.assertEqual([s[0] for s in secs], ['Authority', 'Source', '50.1', '50.1', 'Appendix A to Part 50'])
        self.assertEqual(secs[0][2], ['42 U.S.C. 7401.'])
        self.assertEqual(secs[1][2], ['36 FR 22384, Nov. 25, 1971, unless otherwise noted.'])
        self.assertEqual(secs[2][1], '§ 50.1 Definitions.')
        self.assertEqual(secs[2][2], ['(a) Text.', 'Table 1', '100 | Killing.', '[36 FR 22384]'])
        self.assertEqual(secs[4][1], 'Appendix A to Part 50—Reference Method')
        self.assertEqual(pend, ['Link to an amendment published at 75 FR 1, Jan. 1, 2010.'])

    def test_unclosed_note(self):
        # title 8, 1999-2002: a superseded-text block is never closed, so the part's later sections and the next
        # part sit inside it; the note's own reprint (same number, stars) stays out
        rev, parts = B.parts_of(vol('''
          <PART><HD SOURCE="HED">PART 103—POWERS</HD>
            <SECTION><SECTNO>§ 103.7</SECTNO><SUBJECT>Fees.</SUBJECT><P>(a) Fees.</P>
              <EFFDNOT><HD>Effective Date Note:</HD><P>superseded text follows</P><SUPERSED>
                <SECTION><SECTNO>§ 103.7</SECTNO><SUBJECT>Fees.</SUBJECT><STARS/><P>(b) old fee</P></SECTION>
                <SECTION><SECTNO>§ 103.8</SECTNO><SUBJECT>Definitions.</SUBJECT><P>(a) Real.</P></SECTION>
                <PART><EAR>Pt. 204</EAR><HD SOURCE="HED">PART 204—IMMIGRANT PETITIONS</HD>
                  <SECTION><SECTNO>§ 204.1</SECTNO><SUBJECT>General.</SUBJECT><P>(a) Petitions.</P></SECTION></PART>
              </SUPERSED></EFFDNOT></SECTION>
          </PART>''', 'AS OF JANUARY 1, 1999'))
        self.assertEqual(rev, '1999-01-01')
        got = {p[0]: [s[0] for s in p[2]] for p in parts}
        self.assertEqual(got, {'103': ['103.7', '103.8'], '204': ['204.1']})
        self.assertEqual(parts[0][2][0][2], ['(a) Fees.'])

    def test_part_numbers(self):
        for hd, want in (('PART 60-1—OBLIGATIONS', '60-1'), ('PART 274a—CONTROL', '274a'), ('PART 1910—OSHA', '1910')):
            el = ET.fromstring(f'<PART><HD>{hd}</HD></PART>')
            self.assertEqual(B.part_no(el), want)
        self.assertEqual(B.part_no(ET.fromstring('<PART><EAR>Pt. 52</EAR><HD>PART 52—APPROVAL</HD></PART>')), '52')
        self.assertIsNone(B.part_no(ET.fromstring('<PART><RESERVED>PART 109[RESERVED]</RESERVED></PART>')))


if __name__ == '__main__':
    unittest.main()
