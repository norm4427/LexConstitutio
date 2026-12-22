"""Page-by-page citator: how cites with a page are read, and that the page and the app name the same file for a case."""
import os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_page_citator as B


class Pages(unittest.TestCase):
    def test_pins(self):
        self.assertEqual(B.pins(', 483'), [483])
        self.assertEqual(B.pins(', 483-485, 490'), [483, 484, 485, 490])
        self.assertEqual(B.pins(', 483–85'), [483, 484, 485])
        self.assertEqual(B.pins(', 483, n. 12'), [483])

    def test_forms(self):
        self.assertEqual(B.FULL.search('475 U. S. 469, 483 (1986)').groups()[:2], ('475', '469'))
        self.assertEqual(B.pins(B.FULL.search('384 U.S. 436, 86 S. Ct. 1602').group(3) or ''), [])
        self.assertEqual(B.SHORT.search('475 U. S., at 483-484').groups()[:2], ('475', '483'))
        self.assertEqual(B.SUPRA.search('Pembaur, supra, at 483').groups()[:2], ('Pembaur', '483'))

    def test_shard_matches_the_page(self):
        js = open('docs/app-opinion.js', encoding='utf-8').read()
        f = re.search(r'function pageShard\(id\) \{.*\}', js).group(0)
        ids = ['1985/84-1160', 'scdb/1880-033', '1850-1900/60us393']
        out = subprocess.run(['node', '-e', f + f';console.log({ids!r}.map(pageShard).join())'], capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, ','.join(str(B.shard(i)) for i in ids))


if __name__ == '__main__':
    unittest.main()
