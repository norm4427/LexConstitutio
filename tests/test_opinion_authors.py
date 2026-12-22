"""The authors and first pages in docs/data/op-who (scripts/build_opinion_authors.py)."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_opinion_authors as B


def shard(dec):
    t = open(f'docs/data/op-who/{dec}.js', encoding='utf-8').read()
    return json.loads(t[t.index('},') + 2:t.rindex(')')])


class Authors(unittest.TestCase):
    def test_garbled_names(self):
        bench = B.seats()
        for line, day, want in (('Mr. Justice Blatcheord', '1885-03-02', 'Justice Blatchford'), ('Mr. Justice S WAYNE', '1866-04-01', 'Justice Swayne'),
                                ('The Chief Justice', '1937-04-12', 'Chief Justice Hughes'), ('PER CURIAM', '1969-06-09', 'Per curiam'),
                                ('Justice ALITOdelivered the opinion of the Court', '2022-06-24', 'Justice Alito'), ('Mr. Justice', '1950-01-09', ''),
                                ('Justice Breyer, Justice Sotomayor, and Justice Kagan, dissenting', '2022-06-24', 'Justices Breyer, Sotomayor and Kagan')):
            self.assertEqual(B.who(line, day, bench)[0], want, line)

    def test_known_pages(self):
        d = shard(2020)['2021/19-1392']                   # Dobbs: 597 U.S. 215, 330 (Thomas), 336 (Kavanaugh), 347 (Roberts), 359 (dissent)
        self.assertEqual([x[2] for x in d], [215, 330, 336, 347, 359])
        r = {x[1]: x[2] for x in shard(2000)['2004/03-633']}      # Roper: O'Connor at 587, Scalia at 607; Stevens's page isn't known
        self.assertEqual((r["Justice O'Connor"], r['Justice Scalia'], r['Justice Stevens']), (587, 607, 0))


if __name__ == '__main__':
    unittest.main()
