"""Illinois Constitution in the state code reader (scripts/tocqueville_adapter.py build_cons): the Transition Schedule that the
dataset nests inside Article XIV comes out as its own group, keyed "SCH-<n>", not as "Art. XIV, §§ 5-10".
Run: python -m unittest discover -s tests -p test_il_transition_schedule.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import tocqueville_adapter as T  # noqa: E402

ROOT = 'us-il/constitution'


def node(i, par, level, number, heading, text='', o=0):
    return (i, par, level, number, '', heading, text, 'in force', o, o)


class FakeDB:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, sql, params=()):
        rows = self.rows

        class R:
            def fetchone(self):
                return (ROOT,)

            def __iter__(self):
                return iter(rows)
        return R()


def article_xiv(nested):
    a = f'{ROOT}/article-xiv'
    rows = [node(f'{ROOT}/article-i', ROOT, 'article', 'I', 'BILL OF RIGHTS', o=1),
            node(f'{ROOT}/article-i/section-1', f'{ROOT}/article-i', 'section', '1', 'INHERENT AND INALIENABLE RIGHTS', 'All men are by nature free.', 2),
            node(a, ROOT, 'article', 'XIV', 'CONSTITUTIONAL REVISION', o=3)]
    rows += [node(f'{a}/section-{n}', a, 'section', str(n), h, h + ' text.', 3 + n)
             for n, h in [(1, 'CONSTITUTIONAL CONVENTION'), (2, 'AMENDMENTS BY GENERAL ASSEMBLY'), (3, 'CONSTITUTIONAL INITIATIVE'), (4, 'AMENDMENTS TO THE CONSTITUTION OF THE UNITED STATES')]]
    sched = [(2, 'PROSPECTIVE OPERATION OF BILL OF RIGHTS'), (4, 'JUDICIAL OFFICES'), (5, 'LOCAL GOVERNMENT'), (6, 'AUTHORIZED BONDS'), (9, 'GENERAL TRANSITION')]
    par = a
    if nested:     # a "Transition Schedule" node holding the sections
        par = f'{a}/transition-schedule'
        rows.append(node(par, a, 'schedule', '', 'TRANSITION SCHEDULE', o=20))
    rows += [node(f'{par}/ts-{n}', par, 'section', str(n), h, h + ' text.', 20 + n) for n, h in sched]
    return rows


class Schedule(unittest.TestCase):
    def build(self, rows):
        written = {}
        cfg = dict(T.CFG['il'])
        out = T.build_cons('il', cfg, FakeDB(rows), lambda s: s, None, lambda tk, tree, secs: written.setdefault(tk, secs))
        return out

    def check(self, rows):
        tk, tree, secs = self.build(rows)
        keys = [k for k, _ in secs]
        self.assertEqual(tk, 'ilcons')
        self.assertEqual([k for k in keys if k.startswith('XIV-')], ['XIV-1', 'XIV-2', 'XIV-3', 'XIV-4'])
        self.assertEqual([k for k in keys if k.startswith('SCH-')], ['SCH-2', 'SCH-4', 'SCH-5', 'SCH-6', 'SCH-9'])
        self.assertEqual(tree[-1][:3], ['schedule', '', 'Transition Schedule'])
        self.assertEqual(dict(secs)['SCH-6']['n'], 'Transition Schedule, § 6.')
        self.assertEqual(dict(secs)['XIV-4']['n'], 'Art. XIV, § 4.')

    def test_nested_schedule_node(self):
        self.check(article_xiv(True))

    def test_flat_numbering_restarts(self):
        self.check(article_xiv(False))


class SouthCarolina(unittest.TestCase):
    def test_official_articles(self):
        """Articles VI and XVII come from the official copy, whatever the dataset files under them."""
        r = 'us-sc/constitution'
        rows = [node(f'{r}/vi', ROOT, 'article', 'VI', 'OFFICERS | PDF | Word', o=1), node(f'{r}/vi/1', f'{r}/vi', 'section', '1', 'Eligibility', 'x', 2),
                node(f'{r}/xvii', ROOT, 'article', 'XVII', 'MISCELLANEOUS MATTERS', o=3), node(f'{r}/xvii/3', f'{r}/xvii', 'section', '3', 'Dual office holding', 'Wrong.', 4)]
        _, tree, secs = T.build_cons('sc', dict(T.CFG['sc']), FakeDB(rows), lambda s: s, None, lambda *a: None)
        S = dict(secs)
        self.assertEqual(len([k for k in S if k.startswith('VI-')]), 9)
        self.assertEqual((S['XVII-3']['h'], S['VI-3']['h']), ('Divorces', 'Dual office holding'))
        self.assertIn('Divorces from the bonds of matrimony', str(S['XVII-3']['b']))
        self.assertIn('XVII-1a', S)
        self.assertNotIn('1868', str(S['XVII-3']['b']))
        self.assertIn('1868', str(S['XVII-3']['notes']))
        self.assertNotIn('PDF', tree[0][2])


if __name__ == '__main__':
    unittest.main()
