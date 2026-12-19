"""Opinion reader coverage (PLANS/duet-opinion-coverage.md): the coverage report's reasons, the CAP volume cache check that
skipped about 14,600 opinions before Dec 18 2026, and the PDF builder's new bound-volume targets. No network.

  python -m unittest tests.test_opinion_coverage      (from the repo root)
"""
import gzip
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from scripts import opinion_coverage as oc
from scripts import build_opinions_r2 as br
from scripts import build_opinions_slip as bs


def case(i, cit, y, pdf=None):
    return {'id': i, 'n': f'Case {i}', 'cit': cit, 'y': str(y), 'pdf': pdf}


class TestCoverage(unittest.TestCase):
    def test_reasons(self):
        cases = [
            case('a', '200 U.S. 1', 1905), case('b', '200 U.S. 9', 1905),          # vol 200 built on R2: b has no text
            case('c', '300 U.S. 1', 1937), case('d', '300 U.S. 5', 1937),          # vol 300 only batch 1: d skipped
            case('e', '599 U.S. 1', 2023, 'https://www.supremecourt.gov/opinions/22pdf/21-476_c185.pdf'),
            case('f', '577 U.S. 1', 2015, 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep577/usrep577001/usrep577001.pdf'),
            case('g', '579 U.S. 40', 2016, 'https://www.govinfo.gov/content/pkg/USREPORTS-579/pdf/USREPORTS-579-40.pdf'),
            case('h', None, 2017, 'https://www.govinfo.gov/content/pkg/USREPORTS-580/pdf/USREPORTS-580-BackMatter.pdf#page=3'),
            case('i', '607 U.S. 1', 2025),
        ]
        index = {'ids': ['c'], 'r2': ['a']}
        got = oc.classify(cases, index)
        self.assertEqual(got, {'b': 'cap-no-text', 'd': 'cap-volume-skipped', 'e': 'court-pdf', 'f': 'bound-pdf',
                               'g': 'bound-pdf', 'h': 'other-pdf', 'i': 'no-pdf'})
        md = oc.report(cases, index, got)
        self.assertIn('**2 of 9 site cases**', md)
        self.assertIn('## U.S. Reports volumes with no R2 shard (1)\n\n300', md)

    def test_repo_report_runs(self):
        os.chdir(Path(__file__).resolve().parent.parent)
        cases = oc.load_js('docs/data/scotus.js', 'cases')
        index = oc.load_js('docs/data/op-index.js')
        miss = oc.classify(cases, index)
        have = set(index['ids']) | set(index['r2'])
        self.assertEqual(len(cases) - len(miss), sum(c['id'] in have for c in cases))
        self.assertTrue(set(miss.values()) <= set(oc.REASONS))


def cap_zip(cases):
    """A CAP volume zip: json/<n>.json metadata and html/<n>.html, as static.case.law serves it."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for n, (cite, name) in enumerate(cases):
            z.writestr(f'json/{n:04d}.json', json.dumps({'court': {'id': 9009}, 'name_abbreviation': name,
                                                          'citations': [{'type': 'official', 'cite': cite}]}))
            z.writestr(f'html/{n:04d}.html', f'<section class="casebody"><p>{name}</p></section>')
    return buf.getvalue()


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class TestFetchCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.p = mock.patch.object(br.b, 'HTML_DIR', self.dir)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()

    def write_cache(self, vol, recs):
        with gzip.open(f'{self.dir}/us-{vol}.json.gz', 'wt', encoding='utf-8') as f:
            json.dump(recs, f)

    def test_batch1_cache_is_not_enough(self):
        # batch 1 cached the volume with only its own case, as {cite: html}
        self.write_cache(384, {'384 U.S. 1': '<p>old</p>'})
        wanted = {'384 U.S. 1': 'Old', '384 U.S. 11': 'Elfbrandt v. Russell', '384 U.S. 99': 'Not in CAP'}
        self.assertEqual(br.cache_gap(f'{self.dir}/us-384.json.gz', wanted), {'384 U.S. 11', '384 U.S. 99'})
        data = cap_zip([('384 U.S. 1', 'Old'), ('384 U.S. 11', 'Elfbrandt v. Russell')])
        with mock.patch.object(br.urllib.request, 'urlopen', return_value=FakeResponse(data)) as up:
            self.assertEqual(br.fetch_volume('us', 384, wanted), 2)
            self.assertEqual(up.call_count, 1)
        recs = br.read_cache(f'{self.dir}/us-384.json.gz')
        self.assertEqual(set(recs), {'384 U.S. 1', '384 U.S. 11'})
        self.assertIn('Elfbrandt', recs['384 U.S. 11']['html'])
        self.assertEqual(json.load(open(f'{self.dir}/us-384.absent.json')), ['384 U.S. 99'])
        # second run: nothing left to download (the absent case is known to be missing from CAP)
        with mock.patch.object(br.urllib.request, 'urlopen') as up:
            self.assertEqual(br.fetch_volume('us', 384, wanted), 'cached')
            up.assert_not_called()

    def test_complete_cache_kept(self):
        self.write_cache(200, {'200 U.S. 1': {'name': 'A', 'html': '<p>a</p>'}})
        with mock.patch.object(br.urllib.request, 'urlopen') as up:
            self.assertEqual(br.fetch_volume('us', 200, {'200 U.S. 1': 'A'}), 'cached')
            up.assert_not_called()

    def test_vols_option(self):
        self.assertEqual(br.parse_vols('150-152,384'), {150, 151, 152, 384})
        self.assertEqual(br.parse_vols(''), set())


class TestSlipTargets(unittest.TestCase):
    def test_pdf_kinds(self):
        good = ['https://www.supremecourt.gov/opinions/23pdf/601us1r10_k5fm.pdf',
                'https://www.supremecourt.gov/opinions/20pdf/18-1447_igkn.pdf',
                'https://tile.loc.gov/storage-services/service/ll/usrep/usrep573/usrep573373/usrep573373.pdf',
                'https://www.govinfo.gov/content/pkg/USREPORTS-579/pdf/USREPORTS-579-686.pdf']
        bad = ['https://www.govinfo.gov/content/pkg/USREPORTS-580/pdf/USREPORTS-580-BackMatter.pdf#page=368',
               'https://www.supremecourt.gov/opinions/preliminaryprint/598US2PP_Ord.pdf#page=18',
               'https://www.supremecourt.gov/orders/courtorders/062419zor_bp7c.pdf']
        for u in good:
            self.assertTrue(bs.PDF_RX.match(u), u)
        for u in bad:
            self.assertFalse(bs.PDF_RX.match(u), u)
        self.assertEqual(bs.src_of(good[2]), bs.SRC_LOC)
        self.assertEqual(bs.src_of(good[3]), bs.SRC_GOV)
        self.assertEqual(bs.src_of(good[0]), bs.SRC)

    def test_robots(self):
        robots = b'User-agent: *\nCrawl-delay: 10\nDisallow: /private/\n'
        bs._robots.clear()
        with mock.patch.object(bs.urllib.request, 'urlopen', return_value=FakeResponse(robots)):
            self.assertEqual(bs.polite('https://example.gov/opinions/a.pdf'), (True, 10.0))
            self.assertEqual(bs.polite('https://example.gov/private/a.pdf')[0], False)
        bs._robots.clear()
        with mock.patch.object(bs.urllib.request, 'urlopen', side_effect=OSError('offline')):
            self.assertEqual(bs.polite('https://other.gov/a.pdf'), (True, 1.5))
        bs._robots.clear()

    def test_bound_targets_skip_cap_volumes(self):
        os.chdir(Path(__file__).resolve().parent.parent)
        for c, u in bs.targets():
            v = bs.b.us_cite_of(c)
            if bs.src_of(u) != bs.SRC:
                self.assertTrue(v is None or v[0] > 572, c['id'])


if __name__ == '__main__':
    unittest.main()


BODY = 'The quick brown fox jumps over the lazy dog again and again, line'
PROOF = """PRELIMINARY PRINT
Volume 601 U. S. Part 1
Pages 209–233
Page Proof Pending Publication
209
601US1 Unit: $U10 [04-23-24 11:29:10]PAGESPGT: OPINBX
OCTOBER TERM, 2023
Syllabus
DOE v. ROE
Justice Sotomayor delivered the opinion of the Court.
{b}
ends here with a long enough sentence of plain words in it.
* * *
{b}
the rule holds as the Court said before in that case.1
Because this question is primarily factual, review is narrow.
1
Similarly, the second step is not reviewable as a question of law.
210
Page Proof Pending Publication
601US1 Unit: $U10 [04-23-24 11:29:10]PAGESPGT: OPINBX
DOE v. ROE
Opinion of the Court
It is so ordered.
""".format(b=BODY)


class TestPdfLayouts(unittest.TestCase):
    """Dec 18 2026 parser fixes, found on Wilkinson v. Garland (601 U.S. 209), a preliminary print with proof slugs."""

    def parse(self):
        with mock.patch.object(bs, 'vocab', return_value=set()):
            return bs.parse_raw(PROOF)

    def test_section_break_keeps_page(self):
        vol, first, ops = self.parse()
        text = [' '.join(ls) for ls, _ in ops[0]['paras']]
        self.assertIn('* * *', text)                                   # its own paragraph, not a counsel footnote
        self.assertTrue(any('primarily factual' in t for t in text))   # the rest of the page is kept
        self.assertEqual((vol, first), ('601', 209))

    def test_bare_footnote_number_and_split_page_head(self):
        vol, first, ops = self.parse()
        fns = ops[0]['fn']
        self.assertEqual([f[0] for f in fns], [1])
        self.assertTrue(fns[0][1].startswith('Similarly'))
        text = ' '.join(' '.join(ls) for ls, _ in ops[0]['paras'])
        for junk in ('Unit:', 'DOE v. ROE', 'Opinion of the Court', 'Page Proof'):
            self.assertNotIn(junk, text)
        self.assertIn('It is so ordered.', text)

    def test_one_line_ruling(self):
        para = lambda t: [t, [], [], [], [], 0]
        self.assertTrue(bs.one_line_ruling([{'p': [para('The judgment is affirmed by an equally divided Court.'), para('x' * 2000)]}]))
        self.assertFalse(bs.one_line_ruling([{'p': [para('We granted certiorari to decide.')]}]))
