"""History-note reading of scripts/build_survival_circuits.py.  Run: python -m unittest discover -s tests -p test_survival_circuits.py"""
import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import build_survival_circuits as B  # noqa: E402

ENTS = {'1': ('ca9', {'d': '2016-08-15', 'j': 'Thomas, Fisher, Gould, Paez, Berzon, Rawlinson, Bybee'}),
        '2': ('ca9', {'d': '2018-01-23', 'j': 'Wardlaw, Bea, Owens'}),
        '3': ('ca5', {'d': '2018-11-30', 'j': 'Stewart, Jones, Smith'})}
CV = {(833, 'F.3d'): [(1060, '1')], (880, 'F.3d'): [(1000, '2')], (910, 'F.3d'): [(169, '3')]}
SC = {'2018/17-467': ['Kisela v. Hughes', '584 U.S. 100', '2018-04-02']}
R = B.Reader(ENTS, CV, SC, {(584, 100): '2018/17-467'}, {584: 2018, 597: 2022})
D0, REP = date(2010, 6, 23), date(2024, 1, 1)


class ReadNote(unittest.TestCase):
    def test_segment_follows_the_case(self):
        sent = ('See Simmons v. Navajo County, 609 F.3d 1011, 1017 (9th Cir. 2010), overruled in part by Castro v. County of '
                'Los Angeles, 833 F.3d 1060 (9th Cir. 2016) (en banc); Clouthier v. County, 591 F.3d 1232, overruled by Castro.')
        seg = R.segment(sent, '609 F.3d 1011')
        self.assertTrue(seg.startswith('overruled in part by Castro v. County of Los Angeles'))
        self.assertNotIn('Clouthier', seg)

    def test_en_banc_circuit(self):
        d, who, by, exact = R.read('overruled in part by Castro v. County of Los Angeles, 833 F.3d 1060 (9th Cir. 2016) (en banc)', 'ca9', D0, REP)
        self.assertEqual((d, who, by, exact), (date(2016, 8, 15), 'enbanc', ['c', '1'], True))

    def test_panel_and_other_circuit(self):
        self.assertEqual(R.read('abrogated by Demaree v. Pederson, 880 F.3d 1000 (9th Cir. 2018)', 'ca9', D0, REP)[1], 'same')
        self.assertEqual(R.read('overruled in part by United States v. Reyes-Contreras, 910 F.3d 169 (5th Cir. 2018)', 'ca9', D0, REP)[1], 'other')

    def test_supreme_court(self):
        self.assertEqual(R.read('abrogated by Kisela v. Hughes, 584 U.S. 100 (2018)', 'ca9', D0, REP)[:3], (date(2018, 4, 2), 'sc', ['s', '2018/17-467']))
        d, who, by, exact = R.read('abrogated by Carpenter, 138 S. Ct. 2206 (2018)', 'ca9', D0, REP)
        self.assertEqual((d, who, exact), (date(2018, 7, 1), 'sc', False))          # an S. Ct. volume: the year only
        self.assertEqual(R.read('abrogated in other part by Bruen, 597 U.S. 1', 'ca9', D0, REP)[:2], (date(2022, 7, 1), 'sc'))

    def test_short_cites_and_wrong_courts(self):
        self.assertEqual(R.read('overruled by Castro, 833 F.3d at 1070', 'ca9', D0, REP)[:3], (date(2016, 8, 15), 'enbanc', ['c', '1']))
        # no court named and it lands in another circuit; or the note's own court contradicts the match: not that decision
        self.assertIsNone(R.read('abrogated as stated in Reyes, 910 F.3d at 171', 'ca9', D0, REP)[2])
        self.assertIsNone(R.read('abrogated by United States v. Honduras, 910 F.3d 180, 181 (11th Cir. 2018)', 'ca11', D0, REP)[2])

    def test_parallel_supreme_court_cite(self):
        r = B.Reader(ENTS, CV, SC, {('S. Ct.', 138, 1148): '2018/17-467'}, {584: 2018})
        self.assertEqual(r.read('abrogated by Kisela v. Hughes, 584 U.S. ----, 138 S. Ct. 1148 (2018)', 'ca9', D0, REP), (date(2018, 4, 2), 'sc', ['s', '2018/17-467'], True))

    def test_year_of_the_decision_itself(self):
        d, who, _, exact = R.read('abrogated by Hughes, 138 S. Ct. 2206 (2018)', 'ca9', date(2018, 10, 1), REP)
        self.assertTrue(date(2018, 10, 1) < d <= date(2018, 12, 31) and who == 'sc' and not exact)

    def test_impossible_dates_are_dropped(self):
        # a cite inside the note that predates the decision is not the decision that overruled it
        self.assertEqual(R.read('abrogated by statute, see Atkins v. Virginia, 536 U.S. 304 (2002)', 'ca9', D0, REP)[:3], (None, 'none', None))
        self.assertEqual(R.read('abrogated on other grounds by Montanile v. Bd. of Trs.', 'ca9', D0, REP)[:2], (None, 'none'))


class Helpers(unittest.TestCase):
    def test_cite_key_and_clause(self):
        self.assertEqual(B.ckey('ca9', '833 F.3d 1060'), 'ca9|833|F.3d|1060')
        self.assertEqual(B.ckey('ca9', '31 F. 4th 651'), 'ca9|31|F.4th|651')
        self.assertIsNone(B.ckey('ca9', "694 F. App'x 692"))
        self.assertEqual(B.clause_name('am4'), 'Fourth Amendment')
        self.assertEqual(B.clause_name('am14s1'), 'Fourteenth Amendment, § 1')
        self.assertEqual(B.dockets({'no': 'No. 08-3034, 08-3030'}), {'08-3034', '08-3030'})


if __name__ == '__main__':
    unittest.main()
