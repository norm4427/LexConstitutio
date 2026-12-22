"""Statute history and legislative history builders, offline: edition parsing, version folding, source credits."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import scripts.build_usc_history as H
import scripts.build_leg_history as L

def ed(ct, text, credit, extra=''):
    return f"""<html><body>
<!-- documentid:2_-ch1  usckey:x currentthrough:{ct} documentPDFPage:1 -->
<!-- field-start:structuralhead --><h3 class="chapter-head">CHAPTER 1</h3><!-- field-end:structuralhead -->
<!-- documentid:2_2a  usckey:x currentthrough:{ct} documentPDFPage:2 -->
<!-- field-start:head --><h3 class="section-head">&sect;2a. Reapportionment</h3><!-- field-end:head -->
<!-- field-start:statute --><p class="statutory-body">{text}</p><p class="statutory-body-1em">(1) a clause;</p><!-- field-end:statute -->
<!-- field-start:sourcecredit --><p class="source-credit">{credit}</p><!-- field-end:sourcecredit -->
<!-- field-start:notes --><!-- field-start:amendment-note --><h4 class="note-head">Amendments</h4>
<p class="note-body"><b>1996</b>&mdash;Subsec. (b). Pub. L. 104&ndash;186 struck out &quot;Doorkeeper&quot;.</p>
<!-- field-end:amendment-note --><!-- field-end:notes -->
<!-- documentid:2_3,_4  usckey:x currentthrough:{ct} documentPDFPage:3 -->
<!-- field-start:repealedhead --><h3 class="section-head">&sect;&sect;3, 4. Repealed. Pub. L. 104&ndash;186, title II, &sect;201, Aug. 20, 1996, 110 Stat. 1724</h3><!-- field-end:repealedhead -->
<!-- field-start:repealsummary --><p class="note-body">Section 3 related to X.</p><!-- field-end:repealsummary -->
{extra}</body></html>"""

OLD = '(June 18, 1929, ch. 28, &sect;22, 46 Stat. 26.)'
NEW = '(June 18, 1929, ch. 28, &sect;22, 46 Stat. 26; Pub. L. 104&ndash;186, title II, &sect;201, Aug. 20, 1996, 110 Stat. 1724.)'


class TestHistory(unittest.TestCase):
    def test_credit(self):
        self.assertEqual(H.laws_from_credit('(R.S. §1979; Pub. L. 96–170, §1, Dec. 29, 1979, 93 Stat. 1284.)'),
                         [['R.S. §1979', '1874-06-22', '', ''], ['96-170', '1979-12-29', '93 Stat. 1284', '§1']])
        self.assertEqual(H.laws_from_credit('(June 18, 1929, ch. 28, §22, 46 Stat. 26; Sept. 1, 1950, ch. 830, 64 Stat. 577.)'),
                         [['1929-06-18 ch. 28', '1929-06-18', '46 Stat. 26', '§22'], ['1950-09-01 ch. 830', '1950-09-01', '64 Stat. 577', '']])

        self.assertEqual(H.laws_from_credit('(June 19, 1934, ch. 652, title II, §230, as added Pub. L. 104–104, title V, §509, Feb. 8, 1996, 110 Stat. 137.)'),
                         [['104-104', '1996-02-08', '110 Stat. 137', 'title V, §509']])

        self.assertEqual(H.laws_from_credit('(June 19, 1934, ch. 652, title II, §230, as added Feb. 8, 1996, Pub. L. 104–104, title V, §509, 110 Stat. 137.)')[0][:3],
                         ['104-104', '1996-02-08', '110 Stat. 137'])

    def test_keys(self):
        self.assertEqual(H.keys_of('2_3,_4', '2'), ['3', '4'])
        self.assertEqual(H.keys_of('2_44_to_46', '2'), ['44 to 46', '44', '46'])
        self.assertEqual(H.keys_of('2_-ch1', '2'), [])
        self.assertEqual(H.keys_of('42_2000e-2', '42'), ['2000e-2'])
        self.assertEqual(H.keys_of('28_[1392', '28'), ['1392'])
        self.assertEqual(H.keys_of('18_[5010_to_5026', '18'), ['5010 to 5026', '5010', '5026'])
        self.assertEqual(H.keys_of('42_729_to_729a,_731', '42'), ['729 to 729a', '729', '729a', '731'])
        self.assertEqual(sorted(['2000e-2', '79', '78aa', '78', '2000e', '78z'], key=H.sort_key), ['78', '78z', '78aa', '79', '2000e', '2000e-2'])

    def test_parse(self):
        s = ed('20210113', 'Tax<sup><a href="#1" name="1_1">1</a></sup> rates.', OLD, """
<!-- documentid:2_[10_to_12  usckey:x currentthrough:20210113 documentPDFPage:9 -->
<!-- field-start:repealedhead --><h3 class="section-head">[&sect;&sect;10 to 12. Repealed. Pub. L. 112&ndash;63, &sect;203, Dec. 7, 2011, 125 Stat. 764]</h3><!-- field-end:repealedhead -->
<!-- field-start:repealsummary --><p class="note-body">Section 10 was A.</p><p class="note-body">Section 12 was C.</p><!-- field-end:repealsummary -->
<!-- documentid:2_20  usckey:x currentthrough:20210113 documentPDFPage:9 -->
<!-- field-start:head --><h3 class="section-head">&sect;20. Rates</h3><!-- field-end:head -->
<!-- field-start:statute --><p class="statutory-body">As follows:</p><table><tr><td>Not over $5</td><td>15%</td></tr></table><!-- field-end:statute -->
<!-- documentid:2_21  usckey:x currentthrough:20210113 documentPDFPage:9 -->
<!-- field-start:head --><h3 class="section-head">&sect;21. Transferred</h3><!-- field-end:head --><!-- field-start:statute --><!-- field-end:statute -->""")
        r = dict(H.parse_text(s, '2'))
        self.assertEqual(r['2a']['p'][0][1], 'Tax rates.')                   # the footnote number is not part of the text
        self.assertEqual((r['10']['st'], r['10']['h'][:9], r['10']['p']), ('repealed', 'Repealed.', [['0', 'Section 10 was A.']]))
        self.assertIn('10 to 12', r)
        self.assertEqual(r['20']['p'][1], ['t', 'Not over $5 | 15%'])
        self.assertEqual(r['21']['st'], 'transferred')

    def test_untypeset(self):
        self.assertEqual(H.untypeset('air attache\ufffdAE1s and Solidarnos\ufffdAE1c\ufffdAE1'), 'air attachés and Solidarność')
        self.assertEqual(H.untypeset('necessary\ufffd7E to \x07G6\ufffd35 W'), 'necessary to 35 W')

    def test_old_tables(self):
        old = ('<div class="analysis-style-table"><div><div class="three-column-analysis-style-content-left">&#160;</div><div class="wide_left_side-two-column-analysis-style-content-right"><strong>The nonforfeitable</strong></div></div>'
               '<div><div class="three-column-analysis-style-content-left"><strong>Years of service</strong></div><div class="wide_left_side-two-column-analysis-style-content-right"><strong>percentage is:</strong></div></div></div>'
               '<div class="leader-work-left"><span>2</span></div><div class="leader-work-right"><span>&#160;20</span></div><p class="statutory-body">After.</p>')
        new = '<table><tr><th>Years of service</th><th>The nonforfeitable percentage is:</th></tr><tr><td>2</td><td>20</td></tr></table><p class="statutory-body">After.</p>'
        self.assertEqual(H.blocks(old), [['t', 'The nonforfeitable'], ['t', 'Years of service | percentage is:'], ['t', '2 | 20'], ['0', 'After.']])
        self.assertEqual(len(H.versions({2013: self.rec('', p=H.blocks(old)), 2016: self.rec('', p=H.blocks(new))})), 1)

    def rec(self, text, **o):
        return dict({'ct': '', 'h': 'H', 'p': [['0', text]], 'src': '', 'st': '', 'am': [], 'cod': ''}, **o)

    def test_moved(self):
        self.assertEqual(H.former({'cod': 'Section was formerly classified to section 1973aa–6 of this title. Also formerly classified to section 5 of Title 2, The Congress'}, '42'),
                         [('42', '1973aa-6'), ('2', '5')])
        self.assertEqual(H.former({'cod': 'formerly classified to section 2061 of the former Appendix to this title'}, '50'), [])
        old = {2012: self.rec('No voting qualification shall be imposed'), 2013: self.rec('No voting qualification shall be imposed'), 2014: self.rec('', st='transferred')}
        new = {2014: self.rec('No voting qualification shall be imposed'), 2015: self.rec('No voting qualification shall be imposed')}
        got, frm = H.with_earlier(new, [('42', '1973', old)])
        self.assertEqual((sorted(got), frm, got[2012]['k']), ([2012, 2013, 2014, 2015], '42/1973', '42 U.S.C. 1973'))
        other = {2014: self.rec('Grants for rural water projects are authorized')}      # another section under a reused number
        self.assertIsNone(H.with_earlier(other, [('42', '1973', old)])[1])

    def test_folding(self):
        a, b = self.rec('under title XVIII of this chapter, an agency', src=OLD), self.rec('under title XVIII, an agency', src=OLD)
        self.assertEqual(len(H.versions({2012: a, 2013: b})), 1)              # editorial: no new law
        c = dict(b, src='(Pub. L. 112–1, Jan. 5, 2013, 126 Stat. 1.)')
        self.assertEqual(len(H.versions({2012: a, 2013: c})), 2)

    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for y, ct, text, cr in [(1994, '19950104', 'The Clerk or the Doorkeeper shall act.', OLD),
                                    (1996, '19970106', 'The Clerk or the Doorkeeper shall act.', OLD),   # same text: folded
                                    (1997, '19980126', 'The Clerk shall act.', NEW),
                                    (1998, '19990105', 'The  Clerk shall act .', NEW)]:          # spacing only: folded
                (d / 'html' / str(y)).mkdir(parents=True)
                (d / 'html' / str(y) / 't2.htm').write_text(ed(ct, text, cr), encoding='utf8')
            with mock.patch.multiple(H, RAW=str(d), HTMLDIR=str(d / 'html'), OUT=str(d / 'out'), INDEX=str(d / 'idx.js')):
                H.build()
            obj = json.loads((d / 'out' / '2' / '2a.js').read_text().split(']=', 1)[1].rstrip(';'))
            self.assertEqual([v['y'] for v in obj['v']], [[1994, 1996], [1997, 1998]])
            self.assertEqual(obj['v'][0]['ct'], ['19950104', '19970106'])
            self.assertEqual(obj['pool'][obj['v'][1]['p'][1]], ['1', '(1) a clause;'])
            self.assertEqual(len(obj['pool']), 3)          # the clause both versions share is stored once
            self.assertEqual([x[0] for x in obj['laws']], ['1929-06-18 ch. 28', '104-186'])
            self.assertIn('104-186', obj['am'])
            rep = json.loads((d / 'out' / '2' / '3.js').read_text().split(']=', 1)[1].rstrip(';'))
            self.assertEqual(rep['v'][0]['st'], 'repealed')
            mp = json.loads((d / 'pl-map.json').read_text())
            self.assertEqual(mp['laws']['104-186']['secs'], ['2/2a', '2/3', '2/4'])   # the repeal law counts for §§ 3 and 4
            self.assertEqual(rep['laws'][0][3], 'title II, §201 (repealed)')
            self.assertEqual(mp['secs']['2/2a'], ['1929-06-18 ch. 28', '104-186'])
            self.assertTrue((d / 'idx.js').read_text().startswith('window.USC_HIST_INDEX={"eds":[[1994,"19950104"]'))


class TestLeg(unittest.TestCase):
    def test_cr_and_files(self):
        lh = ('LEGISLATIVE HISTORY--H.R. 2739:\nHOUSE REPORTS: No. 104-482 (Comm. on House Oversight).\n'
              'CONGRESSIONAL RECORD, Vol. 142 (1996):\n Mar. 19, considered and passed House.\n'
              ' June 28, considered and passed Senate, amended.\n Aug. 2, House concurred in Senate amendment.\n')
        self.assertEqual(L.cr_dates(lh), [['1996-03-19', 'considered and passed House'],
                                          ['1996-06-28', 'considered and passed Senate, amended'],
                                          ['1996-08-02', 'House concurred in Senate amendment']])
        self.assertEqual(L.law_file('104-186'), '104-186')
        self.assertEqual(L.law_file('1929-06-18 ch. 28'), '1929-06-18_ch_28')
        self.assertEqual(L.law_file('R.S. §1979'), 'RS__1979')


if __name__ == '__main__':
    unittest.main()
