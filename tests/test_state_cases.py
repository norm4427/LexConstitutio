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
SAMPLES.update({
    'al': ("Section 111 of the Constitution of 1901 governs. Later, § 13 of the Alabama Constitution of 2022 was raised.", ['4.111', '1.13'], True),
    'ar': ("Ark. Const. art. 2, § 15, bars the sentence. The rule rests on Ark. Const. amend. 80, § 3.", ['2.15', 'amend. 80, § 3'], True),
    'ca': ("The search violated article I, section 13 of the California Constitution. See Cal. Const., art. I, § 28.5.", ['1.13', '1.28.5'], True),
    'co': ("Colo. Const. art. XXVIII, § 3, limits contributions.", ['28.3'], True),
    'ct': ("The claim arises under article first, § 8, of the constitution of Connecticut and article seventeen of the amendments to the constitution of Connecticut.",
           ['1.8', 'amend. art. XVII'], True),
    'hi': ("Article I, section 7 of the Hawai‘i Constitution protects privacy.", ['1.7'], True),
    'ks': ("Section 5 of the Kansas Constitution Bill of Rights guards the jury. Kan. Const. art. 2, § 16, sets one subject.", ['Bill of Rts. § 5', '2.16'], True),
    'ky': ("Section 171 of our Constitution requires uniform taxes; see Ky. Const. § 2. Section 1 of the Constitution of the United States is not at issue.",
           ['§ 171', '§ 2'], True),
    'la': ("La. Const. art. I, § 5, applies; compare Article 1, § 2 of the Constitution of 1921.", ['1.5', '1921 1.2'], True),
    'md': ("Article 24 of the Maryland Declaration of Rights guarantees due process. Md. Const. art. III, § 33.", ['Decl. of Rts. art. 24', '3.33'], True),
    'me': ("Me. Const. art. IV, pt. 3, § 18, reserves the referendum. Me. Const. art. I, § 6-A.", ['art. IV, pt. 3, § 18', '1.6-A'], True),
    'mi': ("Const 1963, art 1, § 17; Const 1908, art 2, § 10.", ['1.17', '1908 2.10'], True),
    'ms': ("Article 3, Section 14 of the Mississippi Constitution controls. Section 14 of the Constitution was violated.", ['3.14'], True),
    'oh': ("Section 14, Article I of the Ohio Constitution bars the search. OHIO CONST. art. II, § 26.", ['1.14', '2.26'], True),
    'or': ("Article I, section 9, of the Oregon Constitution applies. Or Const, Art I, § 20.", ['1.9', '1.20'], True),
    'tx': ("TEX. CONST. art. V, § 3-b allows a direct appeal; Tex. Const. art. I, § 19.", ['5.3-b', '1.19'], True),
    'wa': ("Const. art. I, § 7 is more protective. Compare U.S. Const. art. I, § 9.", ['1.7'], True),
    'wv': ("Section 10, Article III of the West Virginia Constitution was invoked. W.Va. Const. art. VI, § 51.", ['3.10', '6.51'], True),
})
CONTRACT = "The parties dispute whether the lease was renewed. The lessee gave notice late, so the renewal clause did not operate. Affirmed."


class Settings(unittest.TestCase):
    def test_states(self):
        for st, cfg in S.STATES.items():
            for k in ('name', 'court', 'short', 'bb', 'cl_court', 'rep', 'years'):
                if not (k == 'rep' and (st in ('ak', 'dc') or cfg.get('level')) or k == 'years' and cfg.get('nocon')):     # no official reporter; no constitution
                    self.assertTrue(cfg.get(k), f'{st}: {k}')
            self.assertIn(st, S.RX_STCONST)
            if cfg.get('current'):
                self.assertIn(cfg['current'], cfg['years'])
        courts = [c for st in S.STATES for c in S.cl_courts(st)]
        self.assertEqual(sorted(c for c in set(courts) if courts.count(c) > 1), ['kyctapp', 'vactapp'])      # split by date below
        for date, want in (('1950-01-01', ['ky']), ('1990-01-01', ['kyapp'])):
            self.assertEqual([st for st in S.STATES if S.takes(st, 'kyctapp', date)], want)
        self.assertFalse(S.takes('vaapp', 'vactapp', '1840-01-01'))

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

    def test_recital(self):
        n, prov, _, _ = S.st_analyze('az', 'We have jurisdiction pursuant to Ariz. Const. art. 6, § 5(3), and A.R.S. § 12-120.24.')
        self.assertEqual((n, dict(prov)), (0, {}))
        n, prov, _, _ = S.st_analyze('fl', 'We have jurisdiction. See art. V, § 3(b)(1), Fla. Const. The statute violates article I, section 23 of the Florida Constitution.')
        self.assertEqual((n, list(prov)), (1, ['1.23']))

        n, prov, _, _ = S.st_analyze('ky', 'He now appeals as a matter of right. Ky. Const. § 110(2)(b). The search violated Section 10 of the Kentucky Constitution.')
        self.assertEqual((n, list(prov)), (1, ['§ 10']))

    def test_jurisdiction_provision(self):
        n, prov, _, _ = S.st_analyze('fl', 'We review the sentence of death. Art. V, § 3(b)(1), Fla. Const. Appellant was indicted for the first degree murder.')
        self.assertEqual((n, dict(prov)), (0, {}))

    def test_federal_article_not_state(self):
        # "Art. I, § 8" with no state reference is the U.S. Constitution's: no state provision, no state reference
        for st in ('va', 'nj', 'ga'):
            n, prov, _, _ = S.st_analyze(st, 'Congress acted under Art. I, § 8, cl. 3 of the United States Constitution.')
            self.assertEqual((n, dict(prov)), (0, {}), st)

    def test_era(self):
        t = 'The act violates article 4, section 28, of the Constitution of Missouri.'
        self.assertEqual([list(S.st_analyze('mo', t, y)[1]) for y in ('1914', '1960', None)], [['1875 4.28'], ['4.28'], ['4.28']])
        self.assertEqual([S.era(s, y) for s, y in (('al', '1950'), ('al', '1890'), ('ak', '1900'), ('fl', '1934'), ('il', '1900'))], ['', '1875', '', '1885', ''])

    def test_docket_label(self):
        self.assertEqual(S.docket_label('Ind 74413/24|74413/24|Appeal 7068|Case 2024-1'), 'Ind 74413/24, Appeal 7068')
        self.assertEqual(S.docket_label('No. 399, 1999'), '399, 1999')
        self.assertEqual(S.docket_label('17530; 17531; 17532; 17533; 17534; 17535; 17536'), '17530; 17531; 17532; 17533; 17534 …')
        self.assertEqual(S.docket_label("4. The appellant's right to an appeal in this case"), '')

    def test_texas_miranda(self):
        B = S.bc()
        t = "Tex. Dep't of Parks & Wildlife v. Miranda, 133 S.W.3d 217, 226 (Tex. 2004). We review de novo. Miranda, 133 S.W.3d at 228."
        self.assertEqual(B.analyze(t)['w'], 0)
        self.assertGreater(B.analyze('He was read his Miranda rights.')['w'], 0)

    def test_state_provision_after_federal(self):
        for t in ('the Fourth Amendment to the United States Constitution and Article I, § 6 of the Delaware Constitution',
                  'the Constitution of the United States, as well as Art. 1 § 6 of the Delaware Constitution'):
            self.assertEqual(list(S.st_analyze('de', t)[1]), ['1.6'], t)

    def test_best_cite(self):
        self.assertEqual(S.best_cite([['189 Vt. 345', '2'], ['2011 VT 12', '8'], ['17 A.3d 1', '3']], ['Vt.'], 'VT'), '2011 VT 12')
        self.assertEqual(S.best_cite([['4 Pick. 1', '2'], ['21 Mass. 1', '2']], ['Mass.']), '21 Mass. 1')
        self.assertEqual(S.best_cite([['21 Mass. 1', '2'], ['4 Pick. 1', '2']], ['Mass.']), '21 Mass. 1')
        self.assertEqual(S.best_cite([['700 A.2d 1', '3']], ['Del.']), '700 A.2d 1')
        self.assertEqual(S.best_cite([['2001 Del. LEXIS 5', '2'], ['700 A.2d 1', '3'], ['2001 WL 12', '7']], ['Del.']), '700 A.2d 1')
        self.assertEqual(S.best_cite([['2001 Del. LEXIS 5', '2'], ['2001 WL 12', '7']], ['Del.']), '')
        self.assertEqual(S.best_cite([['2013 NMSC 009', '8'], ['300 P.3d 1', '3']], ['N.M.'], hyphen='NMSC'), '2013-NMSC-009')
        self.assertEqual(S.best_cite([['2011 SD 82', '8'], ['800 N.W.2d 1', '3']], ['S.D.'], 'S.D.'), '2011 S.D. 82')
        self.assertEqual(S.best_cite([['12 Cal. Rptr. 762', '2'], ['360 P.2d 1', '3'], ['55 Cal. 2d 1', '2']], ['Cal.', 'Cal. 2d']), '55 Cal. 2d 1')
        self.assertEqual(S.best_cite([['91 Ohio St. (N.S.) 376', '2']], ['Ohio St.'], alias={'Ohio St. (N.S.)': 'Ohio St.'}), '91 Ohio St. 376')
        self.assertEqual(S.best_cite([['78 Ill. 2d 511', '2'], ['387 N.E.2d 1', '3']]), '78 Ill. 2d 511')


    def test_appeals_courts(self):
        c = S.STATES['ilapp']
        self.assertEqual(S.best_cite([['2025 IL App (1st) 240088', '8'], ['300 N.E.3d 1', '3']], c['rep'], pdrx=c['pdrx']), '2025 IL App (1st) 240088')
        c = S.STATES['pasup']
        self.assertEqual(S.best_cite([['2006 Pa. Super. 263', '2'], ['900 A.2d 1', '3']], c['rep'], c['pd'], pdalias=c['pdalias']), '2006 PA Super 263')
        self.assertEqual(list(S.st_analyze('kyapp', 'Section 2 of the Kentucky Constitution bars it.')[1]), ['§ 2'])
        self.assertEqual(list(S.st_analyze('txapp', 'Tex. Const. art. I, § 19 applies.')[1]), ['1.19'])
        self.assertEqual(list(S.st_analyze('gaapp', 'Ga. Const. 1983, Art. I, Sec. I, Par. Ill.')[1]), ['art. I, § I, ¶ III'])
        self.assertEqual(S.author_label('SMITH, C.J.', S.bench_title(S.STATES['kyapp'], '1990-01-01')), 'Chief Judge Smith')

    def test_wrong_court(self):
        pa = {'rep': ['Pa.']}
        self.assertTrue(S.wrong_court(pa, ['200 Pa. Super. 1', '1960 Pa. Super. LEXIS 5', '180 A.2d 1']))
        self.assertFalse(S.wrong_court(pa, ['200 Pa. Super. 1', '400 Pa. 12']))
        self.assertFalse(S.wrong_court(pa, ['180 A.2d 1']))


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
        cls.saved = (S.ROOT, S.DOCS, S.INDEX)
        S.ROOT = os.path.join(cls.tmp, 'raw')
        S.DOCS = os.path.join(cls.tmp, 'docs')
        S.INDEX = os.path.join(cls.tmp, 'index')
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
        S.ROOT, S.DOCS, S.INDEX = cls.saved
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_courts(self):
        D = load_js(os.path.join(S.DOCS, 'state-courts.js'))
        self.assertEqual(sorted(D['courts']), ['de', 'ma'])
        ma, de = D['courts']['ma'], D['courts']['de']
        self.assertEqual((ma['name'], ma['bb'], ma['cl'], ma['rep'], ma['pd']), ('Supreme Judicial Court of Massachusetts', 'Mass.', 'mass', ['Mass.'], ''))
        self.assertEqual((ma['n'], ma['nc']), (3, 2))         # the appeals court and the unpublished decision are left out
        self.assertEqual((de['n'], de['nc'], de['cl']), (1, 1, 'del'))

    def test_index(self):
        ix = load_js(os.path.join(S.INDEX, 'ma-1990.js'))
        self.assertEqual([e['i'] for e in ix], ['101'])
        e = ix[0]
        self.assertEqual((e['c'], e['no'], e['a']), ('429 Mass. 1', 'SJC-11111', 'Chief Justice Gants'))
        self.assertIn('pt. 1, art. 14', e['ik'])
        self.assertEqual(e.get('cb'), 1)
        later = load_js(os.path.join(S.INDEX, 'ma-2010.js'))
        self.assertEqual([x['i'] for x in later], ['102'])        # the contract case is not constitutional
        self.assertIn('am4', later[0].get('k', []))
        de = load_js(os.path.join(S.INDEX, 'de-1990.js'))[0]
        self.assertEqual((de['c'], de['ik']), ('700 A.2d 1', ['1.6']))

    def test_cited_by(self):
        ct = load_js(os.path.join(S.DOCS, 'state-court-cite', 'ma-1990.js'))
        self.assertEqual(ct['101']['l'], [['102', 1]])
        self.assertEqual(ct['_g']['102'][:2], ['2012', 'Commonwealth v. Later'])

    def test_twins_keep_constitutional_text(self):
        a = {'id': '1', 'name': 'State v. Doe', 'date': '1999-07-13', 'cite': '1999 ND 1', 'cites': ['1999 ND 1'], 'ops': [{'type': 'majority'}, {'type': 'x'}]}
        b = {'id': '2', 'name': 'State v. Doe', 'date': '1999-07-13', 'cite': '1999 ND 1', 'cites': ['1999 ND 1'], 'ops': [{'type': 'dissent'}]}
        cases, flags, tw = S.merge_twins([a, b], {'1': [0, 0.5], '2': [1, 9]})
        self.assertEqual((len(tw), [r['id'] for r in cases], flags['1'][0], cases[0]['text_from'], cases[0]['ops'][0]['type']), (1, ['1'], 1, '2', 'dissent'))

    def test_second_copies_by_text(self):
        """A slip copy under another name joins the reporter's; a separate opinion of that day and docket does not."""
        import gzip
        import random
        W = random.Random(3).sample([a + b + c for a in 'bdfglmnprst' for b in 'aeiou' for c in ('ran', 'tel', 'mos', 'vik', 'dun')], 275)
        rnd = random.Random(4)
        lead, dissent = (' '.join(rnd.choice(W) for _ in range(500)) for _ in range(2))
        rec = lambda i, n, c, t: {'id': i, 'name': n, 'date': '2001-05-01', 'docket': 'No. SJC-22222', 'cites': [c] if c else [], 'cite': c, 'ops': [{'type': 'lead', 'text': t}]}  # noqa: E731
        R = [rec('1', 'Orian Lee Scott v. Commonwealth', '', lead), rec('2', 'Scott v. Commonwealth', '430 Mass. 7', 'syllabus ' + lead), rec('3', 'Scott, Orian Lee', '', dissent)]
        old, S.ROOT = S.ROOT, tempfile.mkdtemp()
        try:
            os.makedirs(S.cl_dir('ma'))
            with gzip.open(os.path.join(S.cl_dir('ma'), 'cases-2000.jsonl.gz'), 'wt', encoding='utf-8') as f:
                f.write('\n'.join(json.dumps(r) for r in R) + '\n')
            flags = {'1': [1, 5], '2': [1, 5], '3': [1, 5]}
            self.assertEqual(S.same_texts('ma', R, flags), {'1': '2'})
            cases, _, tw = S.merge_twins(R, flags, 'ma')
            self.assertEqual((sorted(r['id'] for r in cases), tw), (['2', '3'], {'1': '2'}))
        finally:
            shutil.rmtree(S.ROOT, ignore_errors=True)
            S.ROOT = old

    def test_names_from_captions(self):
        f = S.caption_name
        self.assertEqual(f('TEXAS COURT OF APPEALS, THIRD DISTRICT, AT AUSTIN NO. 03-02-00066-CV Carole Keeton Strayhorn, in her Official Capacity as Comptroller, '
                           'Appellant v. Ethical Society of Austin, f/k/a Ethical Culture Fellowship, Appellee FROM THE DISTRICT COURT'),
                         'Carole Keeton Strayhorn v. Ethical Society of Austin')
        self.assertEqual(f('AT AMARILLO PANEL D OCTOBER 28, 2008 ______ SOUTHWESTERN BELL TELEPHONE COMPANY, APPELLANT V. SUSAN COMBS, SUCCESSOR, APPELLEES'),
                         'Southwestern Bell Telephone Company v. Susan Combs')
        self.assertEqual(f('Mar 25 2015 ATTORNEYS FOR APPELLANTS JOHN V. SEBRING Bloomington, Indiana'), '')

    def test_every_listed_decision_has_its_file(self):
        for f in os.listdir(S.INDEX):
            for e in load_js(os.path.join(S.INDEX, f)):
                self.assertTrue(os.path.exists(S.shard_path(f.split('-')[0], e['d'][:4], e['i'])), e['i'])

    def test_shards(self):
        p = S.shard_path('ma', '1999', '101')
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertIn('window.OPINIONS["s/ma/101"]', s)
        self.assertNotIn('HEADNOTE TEXT', s)
        self.assertFalse(os.path.exists(S.shard_path('ma', '2013', '103')))


if __name__ == '__main__':
    unittest.main()
