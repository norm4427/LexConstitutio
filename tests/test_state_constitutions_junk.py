"""State constitutions keep their "(c)" paragraphs, and lose only website notices and page furniture; sections printed inside others come out."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import cons_repair  # noqa: E402
from kansas_constitution import parse  # noqa: E402
from state_constitutions import dejunk, fix_heading, ky_text, wy_split  # noqa: E402
from tocqueville_adapter import CONS_JUNK, KS_OFFICIAL, head_tail, la_sections, run_on  # noqa: E402


class Junk(unittest.TestCase):
    def test_text_stays(self):
        for line in ('(c) The accused shall be furnished with a copy of the accusation', '(C) A retired justice may be recalled',
                     '(c) 1 percent of the assessed value', 'maintained by the state for the use of the public', '(c)'):
            self.assertIsNone(CONS_JUNK.search(line), line)

    def test_notices_go(self):
        for line in ('© 2026 Idaho State Legislature. | Maintained By: lsoweb@lso.idaho.gov', 'All rights reserved.', '(c) 2024 State of Example',
                     '(c) Copyright State of Example', 'Copyright June 18, 2024 Maryland State Archives'):
            self.assertIsNotNone(CONS_JUNK.search(line), line)

    def test_page_furniture(self):
        self.assertEqual(dejunk('ga', 'by general\n17\nlaw in 1983'), 'by general\nlaw in 1983')
        self.assertEqual(dejunk('ar', 'shall be\n612\nArt. 5, § 1\nCONSTITUTION OF ARKANSAS\nheld'), 'shall be\nheld')

    def test_sections_inside_others(self):
        leaf = lambda n, h, t: {'id': f'a/section-{n}', 'number': n, 'heading': h, 'text': t, 'status': 'in force'}  # noqa: E731
        la = la_sections([leaf('3', 'Sessions', 'The legislature\nshall meet.\n§4. Quorum; Journal;\nAdjournment'), leaf('4', '(A) Quorum', 'Not less than\na majority.\nPART II.\nFUNDS\n'
                          '§5. Coastal\nFund\n(A) There shall be a fund.\n§6. Repealed by Acts 2023, No. 199.'), leaf('7', 'Counter-', 'x')])
        self.assertEqual([(x['number'], x['heading'], x['text'], x['status']) for x in la[:4]],
                         [('3', 'Sessions', 'The legislature\nshall meet.', 'in force'), ('4', 'Quorum; Journal; Adjournment', '(A) Quorum. Not less than\na majority.', 'in force'),
                          ('5', 'Coastal Fund', '(A) There shall be a fund.', 'in force'), ('6', 'Repealed', 'Repealed by Acts 2023, No. 199.', 'repealed')])
        ok = run_on('ok', [leaf('2', 'A', 'x'), leaf('7', 'B', 'y\nSECTION XVIII-3(a). Framing of\ncharter.\nAny city may.\nSECTION XVIII-3(b). Repealed by State Question No. 1.')])
        self.assertEqual([(x['number'], x['heading']) for x in ok], [('2', 'A'), ('3(a)', 'Framing of charter'), ('3(b)', 'Repealed'), ('7', 'B')])
        self.assertEqual(ok[1]['text'].strip(), 'Any city may.')
        self.assertEqual(wy_split('Water.\nSec 32. Eminent domain. Private property\nshall not.'), ('Water.', [('32', 'Eminent domain', 'Private property\nshall not.')]))

    def test_repair(self):
        fixes = {'1': ['a', 'b'], '2': ['a', 'b'], '3': ['a', 'b']}
        live = {'1': 'a', '2': 'b', '3': 'c', '4': 'a'}
        self.assertEqual(cons_repair.apply(live, fixes), (['1'], ['2'], ['3']))
        self.assertEqual(live, {'1': 'b', '2': 'b', '3': 'c', '4': 'a'})

        tree = [['article', 'I', 'Bill', [['I-2', 'Two', '', 0], ['I-4', 'Old', '', 1]]]]
        fix = {'heads': {'I-4': ['Old', 'New']}, 'add': {'I-1': ['before:I-2', 'One', '', {}], 'I-3': ['I-2', 'Three', 'repealed', {}]}}
        self.assertEqual((cons_repair.outline(tree, fix), cons_repair.outline(tree, fix)), (3, 0))
        self.assertEqual(tree[0][3], [['I-1', 'One', '', 0], ['I-2', 'Two', '', 0], ['I-3', 'Three', 'repealed', 0], ['I-4', 'New', '', 1]])

        moves = [['article', 'XV', 'Misc', [['XV-1', 'One', '', 0], ['XV-17', 'Rights', '', 0], ['XV-1a', 'One a', '', 0], ['XV-2', 'Two', '', 0]]]]
        fix = {'drop': {'XV-17': {}}, 'after': {'XV-2': 'XV-1'}, 'states': {'XV-1': ['', 'repealed']}}
        self.assertEqual((cons_repair.outline(moves, fix), cons_repair.outline(moves, fix)), (3, 0))
        self.assertEqual([(r[0], r[2]) for r in moves[0][3]], [('XV-1', 'repealed'), ('XV-2', ''), ('XV-1a', '')])

    def test_headings_that_wrap(self):
        for st, head, text, want in (
                ('ok', 'Political power - Purpose of government -', 'Alteration or reformation.\nAll political power', 'Political power - Purpose of government - Alteration or reformation.'),
                ('ok', 'Perpetuities - Monopolies - Entailments', 'Entailments.\nAll political power', 'Perpetuities - Monopolies - Entailments'),
                ('ok', 'Qualifications - Impeachment, etc., during vacancy', 'etc., during vacancy in office.\nAll political power', 'Qualifications - Impeachment, etc., during vacancy in office.'),
                ('ok', 'Definitions - Avoidance of conflicts with U', 'S. Constitution.\nAll political power', 'Definitions - Avoidance of conflicts with U.S. Constitution.'),
                ('sd', 'Extra compensation prohibited --', 'Change\nin\ncompensation.\nAll political power', 'Extra compensation prohibited -- Change in compensation.'),
                ('nm', '[Laws to be passed by bill;', 'enacting clause;\nprinting.]\nAll political power', '[Laws to be passed by bill; enacting clause; printing.]')):
            self.assertEqual(head_tail(st, head, text), (want, 'All political power'))
        for st, head, text in (('ok', 'Seal', 'The seal shall be kept.\nIt is blue.'), ('nm', '[Seal.]', 'of the state.\nIt is blue.'), ('ok', 'Oath of', 'of office.')):
            self.assertEqual(head_tail(st, head, text), (head, text))
        self.assertEqual(ky_text('Contempt -- Bribery.', '- Bribery.\nEach House'), 'Each House')
        self.assertEqual(ky_text('Contempt.', 'Each House\nmay'), 'Each House\nmay')
        self.assertEqual(fix_heading('ms', 'Photo identification', 'required to vote\n(1) Except'), ('Photo identification required to vote', '(1) Except'))

    def test_kansas(self):
        raw = ('ARTICLE 1\n\f     Article 1: Executive\n\n§ 1. Officers;\nterms.\nThe officers shall be cho-\nsen by\n\n      13\n\f   Constitution of the State of Kansas\n\n'
               'law.\n\n(b) A tax..........33%\n\n   14\n\f   Article 1: Executive\n\n§ 2.\nRepealed.\n')
        self.assertEqual(parse(raw), {'1': [{'n': '1', 'h': 'Officers; terms', 'text': 'The officers shall be chosen by law.\n(b) A tax ..... 33%'},
                                            {'n': '2', 'h': 'Repealed', 'text': ''}]})
        art = {x['n']: x for x in KS_OFFICIAL()['15']}
        self.assertEqual((art['8']['h'], art['4']['h'], len(art)), ('Location of state capital', 'Repealed', 20))
        self.assertTrue(art['8']['text'].startswith('The temporary seat of government is hereby located at the city of Topeka'))


if __name__ == '__main__':
    unittest.main()
