"""State courts (scripts/build_state_cases.py): the per-state settings, constitution patterns and citation choice, and the whole
pipeline on a few hand-written decisions in CourtListener's bulk-file format. Synthetic records only: no downloads, and the site
data is written to a temporary folder. Run from the repo root: python -m unittest tests.test_state_cases"""
import bz2, csv, io, json, os, re, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import build_state_cases as S  # noqa: E402
import circuit_bulk as cb  # noqa: E402

# one sentence per state, the provisions it should yield, and whether the decision is constitutional
SAMPLES = {
    'il': ("The search violated article I, section 6, of the Illinois Constitution (Ill. Const. 1970, art. I, § 6).", ['1970 1.6'], True),
    'ma': ("We hold that art. 14 of the Massachusetts Declaration of Rights requires a warrant. See Part II, c. 1, § 1, art. 4, and "
           "art. 89 of the Amendments to the Massachusetts Constitution.", ['pt. 1, art. 14', 'pt. 2, c. 1, § 1, art. 4', 'amend. art. 89'], True),
    'nh': ("The defendant relies on Part I, Article 19 of the New Hampshire Constitution and N.H. CONST. pt. I, art. 2-a.",
           ['pt. I, art. 19', 'pt. I, art. 2-a'], True),
    'vt': ("Chapter I, Article 11 of the Vermont Constitution protects the home; see also Vt. Const. ch. II, § 28.", ['ch. I, art. 11', 'ch. II, § 28'], True),
    'nj': ("Article I, Paragraph 7 of the New Jersey Constitution affords more protection. N.J. Const. art. VI, § 2, ¶ 3.",
           ['art. I, ¶ 7', 'art. VI, § 2, ¶ 3'], True),
    'ga': ("Under Ga. Const. 1983, Art. I, Sec. I, Par. XIII the search fails.", ['art. I, § I, ¶ XIII'], True),
    'va': ("The ordinance violates Article I, § 12 of the Constitution of Virginia.", ['1.12'], True),
    'sc': ("S.C. Const. art. I, § 10 guarantees the right of privacy, and the statute is unconstitutional.", ['1.10'], True),
    'de': ("Del. Const. art. I, § 6 forbids the search, as the Delaware Constitution has long been read.", ['1.6'], True),
}
CONTRACT = "The parties dispute whether the lease was renewed. The lessee gave notice late, so the renewal clause did not operate. Affirmed."


class Settings(unittest.TestCase):
    def test_states(self):
        for st, cfg in S.STATES.items():
            for k in ('name', 'court', 'short', 'bb', 'cl_court', 'rep', 'years'):
                self.assertTrue(cfg.get(k), f'{st}: {k}')
            self.assertIn(st, S.RX_STCONST)
            if cfg.get('current'):
                self.assertIn(cfg['current'], cfg['years'])
        self.assertEqual(len({c['cl_court'] for c in S.STATES.values()}), len(S.STATES))

    def test_named_references(self):
        for st, ref in [('ma', 'Mass. Const.'), ('ma', 'constitution of the Commonwealth'), ('nh', 'N.H. CONST.'), ('vt', 'Vermont Constitution'),
                        ('nj', 'Constitution of the State of New Jersey'), ('va', 'Constitution of 1902'), ('ga', "Georgia's constitution"),
                        ('sc', 'S.C. Const.'), ('de', 'Del. Const.')]:
            self.assertTrue(S.RX_STCONST[st].search(ref), f'{st}: {ref}')
        # another state's constitution is not this state's
        self.assertFalse(S.RX_STCONST['ma'].search('the Vermont Constitution'))
        self.assertFalse(S.RX_STCONST['va'].search('the West Virginia Code'))

    def test_provisions(self):
        for st, (text, want, _) in SAMPLES.items():
            n, prov, _, _ = S.st_analyze(st, text)
            self.assertGreaterEqual(n, 1, st)
            self.assertEqual(sorted(prov), sorted(want), st)

    def test_old_constitution_year(self):
        _, prov, _, _ = S.st_analyze('va', 'Under the Constitution of 1902, Art. IV, § 52, the act was void.')
        self.assertEqual(list(prov), ['1902 4.52'])
        _, prov, _, _ = S.st_analyze('ga', 'Constitution of 1945, Art. I, Sec. I, Par. II.')
        self.assertEqual(list(prov), ['1945 art. I, § I, ¶ II'])

    def test_federal_article_not_state(self):
        # "Art. I, § 8" with no state reference is the U.S. Constitution's: no state provision, no state reference
        for st in ('va', 'nj', 'ga'):
            n, prov, _, _ = S.st_analyze(st, 'Congress acted under Art. I, § 8, cl. 3 of the United States Constitution.')
            self.assertEqual((n, dict(prov)), (0, {}), st)

    def test_best_cite(self):
        self.assertEqual(S.best_cite([['189 Vt. 345', '2'], ['2011 VT 12', '8'], ['17 A.3d 1', '3']], ['Vt.']), '2011 VT 12')
        self.assertEqual(S.best_cite([['4 Pick. 1', '2'], ['21 Mass. 1', '2']], ['Mass.']), '21 Mass. 1')
        self.assertEqual(S.best_cite([['21 Mass. 1', '2'], ['4 Pick. 1', '2']], ['Mass.']), '21 Mass. 1')
        self.assertEqual(S.best_cite([['700 A.2d 1', '3']], ['Del.']), '700 A.2d 1')
        self.assertEqual(S.best_cite([['78 Ill. 2d 511', '2'], ['387 N.E.2d 1', '3']]), '78 Ill. 2d 511')


# ---------------------------------------------------------------- the pipeline on hand-written dumps

def opinion_html(paras, link=None):
    out = ''.join(f'<p>{p}</p>' for p in paras)
    if link:
        out += f'<p>As we held in <a href="/opinion/{link}/x/">our earlier decision</a>, the rule stands.</p>'
    return out


def write_dump(folder, table, rows):
    cols = sorted({k for r in rows for k in r})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, escapechar='\\', doublequote=False, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for r in rows:
        w.writerow(r)
    with bz2.open(os.path.join(folder, cb.fname(table)), 'wt', encoding='utf-8', newline='') as f:
        f.write(buf.getvalue())


def load_js(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    return json.loads(raw[raw.index('=', raw.index(']=') if ']=' in raw else 0) + 1:].rstrip().rstrip(';'))


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='state-cases-')
        cls.dumps = os.path.join(cls.tmp, 'dumps')
        os.makedirs(cls.dumps)
        cls.saved = (S.ROOT, S.DOCS)
        S.ROOT = os.path.join(cls.tmp, 'raw')
        S.DOCS = os.path.join(cls.tmp, 'docs')
        os.makedirs(S.DOCS)
        long = 'The court considered the record at length and the arguments of both parties with care. ' * 4
        write_dump(cls.dumps, 'dockets', [
            {'id': '1', 'court_id': 'mass', 'docket_number': 'SJC-11111'}, {'id': '2', 'court_id': 'mass', 'docket_number': 'SJC-22222'},
            {'id': '3', 'court_id': 'mass', 'docket_number': 'SJC-33333'}, {'id': '4', 'court_id': 'massappct', 'docket_number': '19-P-1'},
            {'id': '5', 'court_id': 'del', 'docket_number': 'No. 123, 1997'}, {'id': '6', 'court_id': 'mass', 'docket_number': 'SJC-44444'}])
        write_dump(cls.dumps, 'opinion-clusters', [
            {'id': '101', 'docket_id': '1', 'precedential_status': 'Published', 'date_filed': '1999-03-04', 'case_name': 'Commonwealth v. Early',
             'syllabus': 'HEADNOTE TEXT MUST NOT APPEAR'},
            {'id': '102', 'docket_id': '2', 'precedential_status': 'Published', 'date_filed': '2012-05-06', 'case_name': 'Commonwealth v. Later'},
            {'id': '103', 'docket_id': '3', 'precedential_status': 'Published', 'date_filed': '2013-01-02', 'case_name': 'Smith v. Jones Realty Co.'},
            {'id': '104', 'docket_id': '4', 'precedential_status': 'Published', 'date_filed': '2013-01-02', 'case_name': 'Appeals Court Case'},
            {'id': '105', 'docket_id': '5', 'precedential_status': 'Published', 'date_filed': '1997-07-08', 'case_name': 'Doe v. State'},
            {'id': '106', 'docket_id': '6', 'precedential_status': 'Unpublished', 'date_filed': '2014-01-02', 'case_name': 'Commonwealth v. Unpublished'}])
        write_dump(cls.dumps, 'citations', [
            {'cluster_id': '101', 'volume': '429', 'reporter': 'Mass.', 'page': '1', 'type': '2'},
            {'cluster_id': '101', 'volume': '706', 'reporter': 'N.E.2d', 'page': '1', 'type': '3'},
            {'cluster_id': '102', 'volume': '462', 'reporter': 'Mass.', 'page': '10', 'type': '2'},
            {'cluster_id': '103', 'volume': '464', 'reporter': 'Mass.', 'page': '20', 'type': '2'},
            {'cluster_id': '105', 'volume': '700', 'reporter': 'A.2d', 'page': '1', 'type': '3'}])
        ops = [
            ('201', '101', 'GANTS, C.J.', opinion_html([long, SAMPLES['ma'][0] + ' The search was unconstitutional.', long])),
            ('202', '102', 'Justice Lenk', opinion_html([long, 'Article 14 of the Declaration of Rights again controls; art. 14 of the Declaration of Rights '
                                                         'is read with the Fourth Amendment to the United States Constitution.', long], link='101')),
            ('203', '103', 'Justice Cordy', opinion_html([long, CONTRACT, long])),
            ('204', '104', 'Judge X', opinion_html([long, SAMPLES['ma'][0], long])),
            ('205', '105', 'Holland, J.', opinion_html([long, SAMPLES['de'][0], long])),
            ('206', '106', 'Justice Y', opinion_html([long, SAMPLES['ma'][0], long]))]
        write_dump(cls.dumps, 'opinions', [{'id': i, 'cluster_id': c, 'type': '020lead', 'author_str': a, 'per_curiam': 'f', 'joined_by_str': '',
                                            'download_url': '', 'html_with_citations': h, 'plain_text': ''} for i, c, a, h in ops])
        for st in ('ma', 'de'):
            S.do_extract(st, cls.dumps)
            S.do_flag(st, 1)
            S.do_shards(st)
            S.do_index(st)

    @classmethod
    def tearDownClass(cls):
        S.ROOT, S.DOCS = cls.saved
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_courts(self):
        D = load_js(os.path.join(S.DOCS, 'state-courts.js'))
        self.assertEqual(sorted(D['courts']), ['de', 'ma'])
        ma, de = D['courts']['ma'], D['courts']['de']
        self.assertEqual((ma['name'], ma['bb'], ma['cl'], ma['rep'], ma['pd']), ('Supreme Judicial Court of Massachusetts', 'Mass.', 'mass', ['Mass.'], ''))
        self.assertEqual((ma['n'], ma['nc']), (3, 2))         # the appeals court and the unpublished decision are left out
        self.assertEqual((de['n'], de['nc'], de['cl']), (1, 1, 'del'))

    def test_index(self):
        ix = load_js(os.path.join(S.DOCS, 'state-court-index', 'ma-1990.js'))
        self.assertEqual([e['i'] for e in ix], ['101'])
        e = ix[0]
        self.assertEqual((e['c'], e['no'], e['a']), ('429 Mass. 1', 'SJC-11111', 'Chief Justice Gants'))
        self.assertIn('pt. 1, art. 14', e['ik'])
        self.assertEqual(e.get('cb'), 1)
        later = load_js(os.path.join(S.DOCS, 'state-court-index', 'ma-2010.js'))
        self.assertEqual([x['i'] for x in later], ['102'])        # the contract case is not constitutional
        self.assertIn('am4', later[0].get('k', []))
        de = load_js(os.path.join(S.DOCS, 'state-court-index', 'de-1990.js'))[0]
        self.assertEqual((de['c'], de['ik']), ('700 A.2d 1', ['1.6']))

    def test_cited_by(self):
        ct = load_js(os.path.join(S.DOCS, 'state-court-cite', 'ma-1990.js'))
        self.assertEqual(ct['101']['l'], [['102', 1]])
        self.assertEqual(ct['_g']['102'][:2], ['2012', 'Commonwealth v. Later'])

    def test_shards(self):
        p = S.shard_path('ma', '1999', '101')
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertIn('window.OPINIONS["s/ma/101"]', s)
        self.assertNotIn('HEADNOTE TEXT', s)
        self.assertFalse(os.path.exists(S.shard_path('ma', '2013', '103')))


if __name__ == '__main__':
    unittest.main()
