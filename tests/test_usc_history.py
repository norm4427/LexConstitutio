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
            self.assertEqual(obj['v'][1]['p'][1], ['1', '(1) a clause;'])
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
