"""Build docs/data/sx/, the index behind the site-wide search (docs/app-search.js, "search v2").

One ranked index over every kind of record the header search can find:
  Supreme Court cases (caseindex.js, with dockets and the counsel listed in parties/<year>.js; plus this Term's pending
  cases from docket.js, and petitions for certiorari from certwatch.js),
  federal court of appeals decisions (circuit-index/*.js, about 106,000, with their F. citations, dockets, courts and
  panel judges), circuit judges (circuit-judges.js), justices, statutes, books, Guide and Corner topics, clauses and
  library texts (search-index.js), agency guidance (guidance/index.js, guidance-lists/), and the law review articles and their authors (articles.js: title, authors,
  keywords and the published heading; the words of the abstract at a low weight), so a search needs no article list.

Files (all plain <script> data, the site's usual way of loading data):
  sx/meta.js          window.SX_META: counts, field averages, type ranges, one prior character per record, shard count
  sx/vocab.js         window.SX_VOCAB: indexed words with their document frequency, front-coded (for typo and prefix matching)
  sx/vocab-rare.js    window.SX_RARE: the words found in only one or two records, read when a query word is not in vocab.js
  sx/p-<n>.js         window.SX_P[n]: postings for the words that hash (FNV-1a) to shard n
  sx/d-<n>.js         window.SX_D[n]: what to show for records n*BLOCK .. n*BLOCK+BLOCK-1 (title, details, link)

A posting is (record, field, position in the field, field length), packed into a compact string; see enc_postings().
Key terms (citations, dockets, years, courts, statute sections) are indexed as words that start with '#'.
The tokenizer here and norm()/toks() in docs/app-search.js must stay identical; `node scripts/search_eval.js --check`
compares them on every record name.

    python scripts/build_search_v2.py            # writes docs/data/sx/ (about 30 seconds)
Run after rebuilding caseindex.js, docket.js, circuit-index/, circuit-judges.js, parties/, search-index.js or articles.js.
"""
import collections, glob, json, os, re, shutil, sys, unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(D, 'sx')
SHARDS = 4096
BLOCK = 64

# ---------------------------------------------------------------- text (mirror of app-search.js)
STOP = {'v', 'vs', 'versus', 'the', 'of', 'and', 'in', 'a', 'an', 'for', 'to', 'on', 'at', 'by', 'et', 'al', 'its', 'as', 'jr', 'sr',
        # company suffixes: "Chevron Corp." is named "Chevron"
        'inc', 'incorporated', 'corp', 'corporation', 'co', 'company', 'llc', 'ltd', 'llp', 'lp', 'plc', 'usa'}
ABBR = {
    'assn': 'association', 'assoc': 'association', 'dept': 'department', 'dep': 'department', 'govt': 'government',
    'natl': 'national', 'intl': 'international', 'commn': 'commission', 'commr': 'commissioner', 'commrs': 'commissioners',
    'univ': 'university', 'bd': 'board', 'educ': 'education', 'dist': 'district', 'hosp': 'hospital',
    'mfg': 'manufacturing', 'corp': 'corporation', 'secy': 'secretary', 'admr': 'administrator', 'admin': 'administration',
    'envtl': 'environmental', 'fedn': 'federation', 'fed': 'federal', 'sys': 'system', 'servs': 'services', 'serv': 'service',
    'twp': 'township', 'cnty': 'county', 'mun': 'municipal', 'emps': 'employees', 'empl': 'employee', 'ins': 'insurance',
    'mut': 'mutual', 'tel': 'telephone', 'transp': 'transportation', 'auth': 'authority', 'agcy': 'agency', 'ctr': 'center',
    'cmty': 'community', 'pub': 'public', 'prods': 'products', 'indus': 'industries', 'elec': 'electric',
}
_MARKS = re.compile('[\u0300-\u036f]')
_USA = re.compile(r'\bu\.\s?s\.\s?a\.')
_US = re.compile(r'\bu\.\s?s\.(?!\s?c\b)')
_NONW = re.compile(r'[^a-z0-9]+')


_MODEL = re.compile(r'\b(ar[ \u2010-\u2013\u2212-]15|ak[ \u2010-\u2013\u2212-]47|m[ \u2010-\u2013\u2212-]16|b[ \u2010-\u2013\u2212-]52|k[ \u2010-\u2013\u2212-]12)s?\b')


def norm(s):
    s = unicodedata.normalize('NFD', str(s or '').lower())
    s = _MARKS.sub('', s)
    s = _US.sub(' united states ', _USA.sub(' usa ', s))
    s = s.replace('\u2019', '').replace("'", '').replace('&', ' and ')
    s = _MODEL.sub(lambda m: m[1][:-3] + m[1][-2:], s)
    return _NONW.sub(' ', s).strip()


def toks(s):
    return [ABBR.get(t, t) for t in norm(s).split()]


def fnv(s):
    h = 0x811c9dc5
    for ch in s.encode('utf-8'):
        h ^= ch
        h = (h * 0x01000193) & 0xffffffff
    return h


def citekey(c):
    """'133 F.4th 114' -> '#c133f4th114'; '543 U.S. 631' -> '#c543us631'"""
    m = re.match(r'^\s*(\d{1,4})\s+(.+?)\s+(\d{1,5})\s*$', c or '')
    if not m:
        return None
    rep = re.sub(r'[^a-z0-9]', '', m.group(2).lower())
    rep = {'fedappx': 'fappx', 'fedapp': 'fappx', 'fapp': 'fappx'}.get(rep, rep)
    if not rep:
        return None
    return '#c%d%s%d' % (int(m.group(1)), rep, int(m.group(3)))


def docketkeys(d):
    out = set()
    for part in re.split(r'[;,]|\band\b|&', d or ''):
        p = re.sub(r'^\s*(nos?\.?|docket)\s*', '', part.strip(), flags=re.I).strip().lower()
        p = re.sub(r'\s+', '', p)
        if re.match(r'^[0-9][0-9a-z:\-]{2,}$', p) and '-' in p:
            out.add('#d' + p)
            m = re.match(r'^(\d{2})-0*(\d+)$', p)
            if m:
                out.add('#d%s-%s' % (m.group(1), m.group(2)))
    return out


# ---------------------------------------------------------------- load
def load(path, after='='):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index(after) + len(after):].rstrip().rstrip(';').rstrip())


def load_assign(path):
    s = open(path, encoding='utf-8').read()
    i = s.index('=', s.index('[')) if '"]=' in s[:300] else s.index('=')
    return json.loads(s[i + 1:].rstrip().rstrip(';'))


COURT = {'ca1': ('1st Cir.', 'First Circuit'), 'ca2': ('2d Cir.', 'Second Circuit'), 'ca3': ('3d Cir.', 'Third Circuit'),
         'ca4': ('4th Cir.', 'Fourth Circuit'), 'ca5': ('5th Cir.', 'Fifth Circuit'), 'ca6': ('6th Cir.', 'Sixth Circuit'),
         'ca7': ('7th Cir.', 'Seventh Circuit'), 'ca8': ('8th Cir.', 'Eighth Circuit'), 'ca9': ('9th Cir.', 'Ninth Circuit'),
         'ca10': ('10th Cir.', 'Tenth Circuit'), 'ca11': ('11th Cir.', 'Eleventh Circuit'), 'cadc': ('D.C. Cir.', 'D.C. Circuit'),
         'cafc': ('Fed. Cir.', 'Federal Circuit')}

# fields: 0 name / first party, 1 second party, 2 other names (alt titles, book authors, descriptions), 3 people (counsel,
# panel judges), 7 keys. Weights live in app-search.js (W_FIELD).
F_NAME, F_PARTY2, F_ALT, F_PEOPLE, F_KEY = 0, 1, 2, 3, 7
# links are stored without these prefixes (app-search.js puts them back)
HREF = {'case': '#/case/', 'circuit': '#/circuit/', 'justice': '#/justice/', 'judge': '#/circuits/judge/', 'statute': '#/statutes/',
        'clause': '#/corner/constitution?c=', 'guide': '#/guide/', 'corner': '#/corner/', 'book': '#/book/', 'work': '#/library/book/',
        'doctrine': '#/doctrines/', 'issue': '#/issue/i', 'split': '#/split/', 'stateconst': '#/state-constitution/',
        'cfr': '#/code/cfr/', 'fedreg': '#/code/fedreg', 'analogue': '#/analogues?s=', 'journal': '#/search?j=', 'ruling': '#/ruling/', 'guidance': '#/code/guidance', 'author': '#/author/', 'article': '#/article/'}
TYPES = ['case', 'circuit', 'justice', 'judge', 'statute', 'clause', 'guide', 'corner', 'book', 'work', 'author', 'article',
         'doctrine', 'issue', 'split', 'stateconst', 'cfr', 'fedreg', 'analogue', 'journal', 'ruling', 'guidance']
F_KW, F_AB, F_ABOUT = 4, 5, 6   # articles: keywords, abstract; Supreme Court cases: subject words (5) and low-weight about (tags, doctrines, question/summary)

# Hand-checked landmark case nicknames. A case is found by its citation when one is given (the index writes party names in
# full, so names alone miss), otherwise by name. The build stops if a row finds no case.
CASE_NICKNAMES = [
    (r'^Youngstown Sheet\s*&\s*Tube Co\. v\. Sawyer', '343 U.S. 579', ['Steel Seizure Case', 'Steel Seizure', 'Youngstown framework']),
    (r'^New York Times Co\. v\. United States', '403 U.S. 713', ['Pentagon Papers Case', 'Pentagon Papers']),
    (r'^Downes v\. Bidwell', '182 U.S. 244', ['Insular Cases']),
    (r'^De Lima v\. Bidwell', '182 U.S. 1', ['Insular Cases']),
    (r'^Balzac v\. Porto Rico', '258 U.S. 298', ['Insular Cases']),
    (r'^Civil Rights Cases', '109 U.S. 3', ['Civil Rights Cases']),
    (r'^Knox v\. Lee', '79 U.S. 457', ['Legal Tender Cases']),
    (r'^Juilliard v\. Greenman', '110 U.S. 421', ['Legal Tender Cases']),
    (r'^A\.?\s*L\.?\s*A\.?\s*Schechter Poultry', '295 U.S. 495', ['Sick Chicken Case', 'Sick Chicken']),
    (r'^West Virginia State Board of Education v\. Barnette', '319 U.S. 624', ['Flag Salute Case', 'compelled flag salute']),
    (r'^Minersville School District v\. Gobitis', '310 U.S. 586', ['Flag Salute Case']),
    (r'^Korematsu v\. United States', '323 U.S. 214', ['Japanese Internment Case', 'internment case']),
    (r'^Engel v\. Vitale', '370 U.S. 421', ['School Prayer Case', 'school prayer']),
    (r'^Abington School District v\. Schempp', '374 U.S. 203', ['School Prayer Case', 'school bible reading']),
    (r'^Griswold v\. Connecticut', '381 U.S. 479', ['contraception case', 'right to privacy', 'penumbras']),
    (r'^United States v\. Nixon', '418 U.S. 683', ['Watergate Tapes Case', 'Watergate tapes']),
    (r'^Graham v\. Connor', '490 U.S. 386', ['excessive force', 'objective reasonableness']),
    (r'^Tennessee v\. Garner', '471 U.S. 1', ['excessive force', 'deadly force', 'fleeing felon']),
    (r'^Terry v\. Ohio', '392 U.S. 1', ['Terry stop', 'stop and frisk']),
    (r'^Miranda v\. Arizona', '384 U.S. 436', ['Miranda warnings', 'Miranda rights', 'right to remain silent']),
    (r'^Mapp v\. Ohio', '367 U.S. 643', ['exclusionary rule']),
    (r'^Gideon v\. Wainwright', '372 U.S. 335', ['right to counsel', 'public defender']),
    (r'^Reynolds v\. Sims', '377 U.S. 533', ['one person one vote', 'malapportionment']),
    (r'^Baker v\. Carr', '369 U.S. 186', ['one person one vote', 'political question']),
    (r'^West Coast Hotel Co\. v\. Parrish', '300 U.S. 379', ['switch in time', 'minimum wage']),
    (r'^National Federation of Independent Business v\. Sebelius', '567 U.S. 519', ['Obamacare case', 'Affordable Care Act']),
    (r'^Lemon v\. Kurtzman', '403 U.S. 602', ['Lemon test']),
    (r'^Chevron U\.\s?S\.\s?A\. Inc\. v\. Natural Resources', '467 U.S. 837', ['Chevron deference']),
    (r'^Loper Bright Enterprises v\. Raimondo', '', ['Chevron overruled', 'end of Chevron deference']),
    (r'^Obergefell v\. Hodges', '576 U.S. 644', ['same-sex marriage', 'marriage equality']),
    (r'^Loving v\. Virginia', '388 U.S. 1', ['interracial marriage']),
    (r'^Brown v\. Board of Education of Topeka \(1\)', '347 U.S. 483', ['school desegregation', 'separate but equal']),
    (r'^Plessy v\. Ferguson', '163 U.S. 537', ['separate but equal']),
    (r'^New York Times Co\. v\. Sullivan', '376 U.S. 254', ['actual malice', 'libel']),
    (r'^Brandenburg v\. Ohio', '395 U.S. 444', ['Brandenburg test', 'imminent lawless action']),
    (r'^Schenck v\. United States', '249 U.S. 47', ['clear and present danger', 'fire in a crowded theater']),
    (r'^United States v\. Carolene Products', '304 U.S. 144', ['Footnote Four', 'Carolene Products']),
    (r'^Slaughter[- ]House Cases', '83 U.S. 36', ['Slaughterhouse Cases']),
    (r'^Fletcher v\. Peck', '10 U.S. 87', ['Yazoo Land']),
    (r'^Trustees of Dartmouth College v\. Woodward', '17 U.S. 518', ['Dartmouth College Case']),
    (r'^Trump v\. Hawaii', '138 S. Ct. 2392', ['Travel Ban Case', 'travel ban']),
    (r'^Batson v\. Kentucky', '476 U.S. 79', ['Batson challenge', 'peremptory strikes']),
    (r'^Brady v\. Maryland', '373 U.S. 83', ['Brady rule', 'Brady material']),
    (r'^Kelo v\.', '545 U.S. 469', ['eminent domain', 'economic development takings']),
    (r'^Penn Central Transportation Co\. v\. New York City', '438 U.S. 104', ['Penn Central test']),
    (r'^Mathews v\. Eldridge', '424 U.S. 319', ['Mathews balancing', 'Mathews test']),
    (r'^Dobbs v\. Jackson Women', '142 S. Ct. 2228', ['overruled Roe']),
    (r'^Katz v\. United States', '389 U.S. 347', ['reasonable expectation of privacy', 'Katz test']),
]
_COMPILED_NICKS = [(re.compile(pat, re.I), cite_sub, nicks) for pat, cite_sub, nicks in CASE_NICKNAMES]

# Test / framework alternate names on doctrine records (keyed by doctrine id)
DOCTRINE_ALTS = {
    'establishment': ['Lemon test', 'endorsement test', 'coercion test', 'wall of separation'],
    'equal-protection': ['strict scrutiny', 'intermediate scrutiny', 'rational basis', 'tiers of scrutiny', 'suspect class'],
    'chevron': ['Chevron deference', 'Skidmore deference', 'Auer deference'],
    'substantive-due-process': ['strict scrutiny', 'rational basis', 'fundamental rights', 'Glucksberg test'],
    'administrative-state': ['Skidmore deference', 'Auer deference', 'nondelegation doctrine'],
    'major-questions': ['major questions doctrine'],
    'self-incrimination': ['Miranda warnings', 'Miranda rights', 'right to remain silent', 'custodial interrogation'],
    'exclusionary-exceptions': ['exclusionary rule', 'fruit of the poisonous tree', 'good faith exception'],
    'terry-stops': ['Terry stop', 'stop and frisk', 'reasonable suspicion'],
    'fourth-amendment': ['reasonable expectation of privacy', 'Katz test', 'Terry stop', 'stop and frisk', 'excessive force'],
    'free-speech': ['strict scrutiny', 'actual malice', 'Brandenburg test', 'clear and present danger', 'prior restraint', 'overbreadth', 'void for vagueness'],
    'defamation': ['actual malice', 'New York Times v. Sullivan'],
    'incitement': ['Brandenburg test', 'imminent lawless action', 'clear and present danger'],
    'regulatory-takings': ['Penn Central test', 'Lucas rule', 'total taking'],
    'procedural-due-process': ['Mathews balancing', 'Mathews test', 'notice and hearing'],
    'incorporation': ['incorporation doctrine', 'selective incorporation', 'total incorporation'],
    'qualified-immunity': ['clearly established law', 'excessive force'],
    'batson': ['Batson challenge', 'peremptory strikes'],
    'ineffective-assistance': ['Strickland test', 'ineffective assistance of counsel'],
    'brady': ['Brady rule', 'Brady material'],
    'one-person-one-vote': ['one person one vote', 'malapportionment'],
    'separation-of-powers': ['Youngstown framework', 'Steel Seizure', 'Jackson concurrence', 'unitary executive'],
    'vagueness': ['void for vagueness'],
    'overbreadth': ['overbreadth doctrine'],
    'economic-liberty': ['Lochner era', 'rational basis', 'Carolene Products'],
}


def initials(text):
    """'Associated Press' -> ['ap']; 'United States Environmental Protection Agency' -> ['usepa', 'epa']"""
    tk = [t for t in toks(text) if t not in STOP and not t.isdigit()]
    out = []
    if 2 <= len(tk) <= 6:
        out.append(''.join(t[0] for t in tk))
    if len(tk) >= 4 and tk[0] == 'united' and tk[1] == 'states':
        rest = tk[2:]
        if 2 <= len(rest) <= 6:
            out.append(''.join(t[0] for t in rest))
    return out


def split_parties(name):
    """'Simon Ateba v. Karoline Leavitt' -> ['Simon Ateba', 'Karoline Leavitt']; 'In re Gault' -> ['In re Gault']"""
    n = re.sub(r'\s*\(\d\)\s*$', '', name or '')
    parts = re.split(r'\s+v(?:s|\.|s\.)?\s+', n, maxsplit=1, flags=re.I)
    return parts if len(parts) == 2 else [n]


# words that say nothing about a case's subject, in headnotes, questions and article titles
SUBJ_STOP = set('''court courts supreme case cases held holding holds hold whether under that this with from have which state states united federal
their there were been when what does not was are his her him they them than then such any all may must shall upon within without against between where
other others only also but has had did does who whom whose into over after before because while during would could should can will being more most
some same each either neither both these those one two three first second third petitioner petitioners respondent respondents appellant appellants appellee
appellees plaintiff plaintiffs defendant defendants judgment judgments affirmed reversed remanded certiorari question questions law laws act acts section
statute statutes congress constitutional constitution unconstitutional amendment amendments justice opinion decision decisions review note comment
article articles essay part per see supra infra id ante post pp made make makes use used using rule rules ruled right rights
violate violates violated violation allow allows require requires required permit prohibit prohibits person persons people new york district circuit
appeals appeal trial jury party parties action actions suit suits claim claims general public private power powers time times term
or if it is be by as an no so up out off own per cent such said thereof therein herein wherein whereof thereby hereby respect respecting pursuant
provided provides provide providing based basis effect issue issues sought seek seeks brought bring filed found given give gives'''.split())


def subject_words(data):
    """What each Supreme Court case is about, in words that need not be in its name: the 40 words that stand out in its questions, holdings,
    summaries, syllabus and headnotes, and in the titles of the articles that discuss it. {case id: [(word, strength 1-15)]}"""
    import math
    tf = collections.defaultdict(collections.Counter)

    def put(cid, text, weight, cap=6000):
        for t, n in collections.Counter(w for w in toks(text[:cap]) if len(w) > 2 and w not in STOP and w not in SUBJ_STOP and not w.isdigit()).items():
            tf[cid][t] += weight * math.sqrt(n)

    def assign(path):
        s = open(path, encoding='utf-8').read()
        s = s[s.index('Object.assign('):]
        return json.loads(s[s.index(',') + 1:].rstrip().rstrip(';').rstrip(')'))
    for f in glob.glob(os.path.join(D, 'casesum', '*.js')):
        for cid, rows in assign(f).items():
            for r in rows:
                if len(r) > 2 and isinstance(r[2], str) and not r[1].startswith('AI'):
                    put(cid, r[2], 1 if r[0] in ('Headnotes', 'Syllabus') else 2.5)
    for d in ('headnotes', 'summaries', 'syllabi'):
        for f in glob.glob(os.path.join(D, d, '*.js')):
            for cid, r in assign(f).items():
                if isinstance(r, dict) and isinstance(r.get('h'), str):
                    put(cid, r['h'], 0.7, 12000)
    arts = {a['id']: a for a in data}
    for f in glob.glob(os.path.join(D, 'xl', 'case', '*.js')):
        for cid, r in assign(f).items():
            hits, linked = collections.Counter(), 0
            for aid, n in r.get('a') or []:
                a = arts.get(aid)
                if a and n >= 2:
                    linked += 1
                    hits.update({w for w in toks(a.get('t') or '') if len(w) > 2 and w not in STOP and w not in SUBJ_STOP and not w.isdigit()})
            for w, n in hits.items():
                if n >= 2 or linked <= 3:
                    tf[cid][w] += 2 * math.sqrt(n)
    df = collections.Counter(w for c in tf.values() for w in c)
    N, out = len(tf), {}
    for cid, c in tf.items():
        top = sorted(((v * math.log(1 + N / df[w]), w) for w, v in c.items() if df[w] > 1 or v >= 2), reverse=True)[:40]   # a word of one case only: not from headnotes, where it is often a scanning slip
        if not top:
            continue
        out[cid] = [(w, max(1, min(15, round(15 * v / top[0][0])))) for v, w in top]
    return out


def main():
    t0 = __import__('time').time()
    recs = []   # dicts: type, prior (0..1), fields {f: [text, ...]}, keys [..], show [title, meta, href, extra]

    # ---- Supreme Court cases
    CI = load(os.path.join(D, 'caseindex.js'))
    parties = {}
    for f in glob.glob(os.path.join(D, 'parties', '*.js')):
        s = open(f, encoding='utf-8').read()
        i = s.index('(window.PARTIES,') + len('(window.PARTIES,') if '(window.PARTIES,' in s else s.index('=') + 1
        parties.update(json.loads(s[i:].rstrip().rstrip(';').rstrip(')')))
    nick_used = set()
    # Case topic tags (docs/data/case-tags.js)
    case_tags = {}
    ct_path = os.path.join(D, 'case-tags.js')
    if os.path.exists(ct_path):
        try:
            case_tags = load(ct_path)
        except Exception:
            case_tags = {}
    # Doctrine names (docs/data/doctrines-index.js + case-doctrines/*.js)
    doc_names = {}
    di_pre = os.path.join(D, 'doctrines-index.js')
    if os.path.exists(di_pre):
        try:
            doc_names = {r[0]: r[1] for r in (load(di_pre).get('d') or [])}
        except Exception:
            doc_names = {}
    case_docs = {}
    for f in glob.glob(os.path.join(D, 'case-doctrines', '*.js')):
        try:
            cd_obj = load(f)
            for k, v in cd_obj.items():
                case_docs[k] = [doc_names[x[0]] for x in v if x and x[0] in doc_names][:8]
        except Exception:
            pass
    # Pending/recent docket questions presented
    dk_qp = {}
    try:
        for c in load(os.path.join(D, 'docket.js')).get('cases') or []:
            if c.get('id') and c.get('q'):
                dk_qp[c['id']] = c['q']
    except Exception:
        pass
    subjects = subject_words(load(os.path.join(D, '..', '..', 'site-data', 'articles', 'articles.js'))['articles'])
    for r in CI['n']:
        cid, name, cite, yr, vote, impact, flag = (list(r) + [0] * 7)[:7]
        imp = max(impact or 0, 3000) if (yr or 0) >= 2012 else (impact or 0)
        prior = min(1.0, __import__('math').log10(imp + 1) / 5.4)
        ps = split_parties(name)
        f = {F_NAME: [ps[0]]}
        if len(ps) > 1:
            f[F_PARTY2] = [ps[1]]
        # Hand-checked landmark case nicknames -> F_ALT
        nicks = []
        for rx, cite_sub, ns in _COMPILED_NICKS:
            if (cite == cite_sub) if cite_sub else rx.search(name):
                nicks.extend(ns); nick_used.add(rx.pattern)
        if nicks:
            f[F_ALT] = list(dict.fromkeys(nicks))
            known = [n for n in f[F_ALT] if re.search(r' Cases?$', n)]   # what people call the case itself counts like a party name
            if known:
                f[F_PARTY2] = [' '.join(f.get(F_PARTY2, []) + known)]
        # Low-weight F_ABOUT: tags, doctrine names, question presented
        about = []
        for tag in (case_tags.get(cid) or [])[:6]:
            if isinstance(tag, list):
                about.extend(str(x) for x in tag if x)
            elif tag:
                about.append(str(tag))
        for dn in (case_docs.get(cid) or []):
            if dn:
                about.append(dn)
        if cid in dk_qp:
            about.append(str(dk_qp[cid])[:220])
        if about:
            f[F_ABOUT] = [' '.join(about)[:300]]
        keys = set()
        if yr:
            keys.add('#y%d' % yr)
        for one in (cite, r[7] if len(r) > 7 else ''):
            ck = citekey(one) if one else ''
            if ck:
                keys.add(ck)
        keys |= docketkeys(cid.split('/')[-1])
        p = parties.get(cid)
        if p:
            keys |= docketkeys(p.get('d', ''))
            people = []
            for c in (p.get('counsel') or []) + (p.get('argued') or []):
                if c.get('name') and c['name'] not in people:
                    people.append(c['name'])
            if people:
                f[F_PEOPLE] = people
        meta = ' · '.join(x for x in [', '.join(x for x in (r[7] if len(r) > 7 else '', cite) if x), str(yr or ''), ('vote ' + vote) if vote else ''] if x)
        recs.append({'t': 'case', 'prior': prior, 'f': f, 'k': keys, 'show': [name, meta, '#/case/' + cid, 1 if flag else 0],
                     'subj': subjects.get(cid) or [], 'sort': -imp})

    missing = [rx.pattern for rx, _, _ in _COMPILED_NICKS if rx.pattern not in nick_used]
    if missing:
        raise SystemExit('CASE_NICKNAMES rows that find no case: ' + '; '.join(missing))
    # ---- this Term's docket (docket.js): granted and argued cases not decided yet, so search matches the current docket
    listed = {r[0] for r in CI['n']}
    try:
        DK = load(os.path.join(D, 'docket.js'))['cases']
    except Exception:
        DK = []
    ndk = 0
    for c in DK:
        cid, name = c.get('id') or '', c.get('n') or ''
        if not cid or not name or cid in listed:
            continue
        ndk += 1
        ps = split_parties(name)
        f = {F_NAME: [ps[0]]}
        if len(ps) > 1:
            f[F_PARTY2] = [ps[1]]
        keys = docketkeys(c.get('d') or cid.split('/')[-1])
        yr = int(str(c.get('t') or cid.split('/')[0])[:4] or 0)
        if yr:
            keys.add('#y%d' % yr)
        p = parties.get(cid)
        if p:
            people = []
            for x in (p.get('counsel') or []) + (p.get('argued') or []):
                if x.get('name') and x['name'] not in people:
                    people.append(x['name'])
            if people:
                f[F_PEOPLE] = people
        day = lambda d: __import__('datetime').date.fromisoformat(d[:10]).strftime('%b %d, %Y').replace(' 0', ' ')
        state = ('argued ' + day(c['argued'])) if c.get('argued') else ('granted ' + day(c['granted'])) if c.get('granted') else ''
        meta = ' · '.join(x for x in ['Pending', 'No. ' + (c.get('d') or ''), state] if x)
        # pending cases are what readers look for now: rank them like a recent decision
        recs.append({'t': 'case', 'prior': min(1.0, __import__('math').log10(3001) / 5.4), 'f': f, 'k': keys,
                     'show': [name, meta, '#/case/' + cid, 0], 'sort': -3000})

    # ---- petitions for certiorari (certwatch.js, scripts/cert_watch.py): pending petitions with a cert-stage signal, grants and
    # GVRs of this Term and last that are not already a case above; they open on the Petitions page filtered to the docket number
    listed_dk = {(c.get('d') or '').strip() for c in DK}
    try:
        CW = load(os.path.join(D, 'certwatch.js'))['p']
    except Exception:
        CW = []
    npt = 0
    STW = {'P': 'Petition pending', 'G': 'Petition granted', 'R': 'Decided without argument', 'V': 'Granted, vacated and remanded', 'D': 'Petition denied', 'X': 'Petition dismissed'}
    for x in CW:
        if x['d'] in listed_dk or not x.get('n') or (x['st'] == 'D' and not x.get('cx')):
            continue
        npt += 1
        ps = split_parties(x['n'])
        f = {F_NAME: [ps[0]]}
        if len(ps) > 1:
            f[F_PARTY2] = [ps[1]]
        keys = docketkeys(x['d'])
        term = '20' + x['d'][:2]
        keys.add('#y' + term)
        meta = ' · '.join(v for v in [STW.get(x['st'], ''), 'No. ' + x['d'], x.get('lc') or ''] if v)
        recs.append({'t': 'case', 'prior': 0.35 if x['st'] in 'GRP' else 0.25, 'f': f, 'k': keys,
                     'show': [x['n'], meta, '#/petitions?v=all&t=' + term + '&q=' + x['d'], 0], 'sort': -100})

    # ---- the Court's shorter rulings (build_short_rulings.py), opened on their own pages
    KR = {'s': 'Summary ruling', 'd': 'Opinion on an order', 'c': 'Opinion in chambers'}
    for i, kind, name, cite, date, dkt, js, res in load(os.path.join(ROOT, 'site-data', 'rulings', 'index.js'))['rows']:
        ps = split_parties(name)
        f = {F_NAME: [ps[0]]}
        if len(ps) > 1:
            f[F_PARTY2] = [ps[1]]
        if js:
            f[F_PEOPLE] = js
        keys = docketkeys(dkt) | {'#y' + date[:4]}
        ck = citekey(cite) if cite else ''
        if ck:
            keys.add(ck)
        meta = ' \u00b7 '.join(x for x in [cite or 'No. ' + dkt, date[:4], KR[kind] + (' by ' + ', '.join(js) if js else '')] if x)
        recs.append({'t': 'ruling', 'prior': 0.12 if kind == 's' else 0.2, 'f': f, 'k': keys, 'show': [name, meta, '#/ruling/' + i, 0], 'sort': -int(date[:4])})

    # ---- circuit judges (needed for panel names)
    CJ = load(os.path.join(D, 'circuit-judges.js'))
    try:
        CJI = load(os.path.join(D, 'circuit-judges-info.js'))['j']
    except Exception:
        CJI = {}

    # ---- federal courts of appeals
    ncirc = 0
    for fpath in sorted(glob.glob(os.path.join(D, 'circuit-index', '*.js'))):
        s = open(fpath, encoding='utf-8').read()
        m = re.search(r'CIRCUIT_IX\["([a-z0-9]+)-(\d{4})"\]=', s)
        if not m:
            continue
        court, year = m.group(1), int(m.group(2))
        L = json.loads(s[m.end():].rstrip().rstrip(';'))
        for e in L:
            ncirc += 1
            name = e.get('n') or ''
            ps = split_parties(name)
            f = {F_NAME: [ps[0]]}
            if len(ps) > 1:
                f[F_PARTY2] = [ps[1]]
            if e.get('an'):
                f[F_ALT] = [e['an']]
            people = []
            for jid in e.get('pi') or []:
                j = CJ.get(str(jid))
                if j and j[0] not in people:
                    people.append(j[0])
            if not people and e.get('j') and not re.match(r'^[A-Z, ]+$', e['j']):
                people.append(e['j'])
            if e.get('a') and not re.match(r'(?i)per curiam', e['a']) and not any(e['a'].split()[-1] in x for x in people):
                people.append(e['a'])
            if people:
                f[F_PEOPLE] = people
            keys = {'#ct:' + court, '#y%d' % year}
            for c in re.split(r';\s*', e.get('c') or ''):
                ck = citekey(c)
                if ck:
                    keys.add(ck)
            keys |= docketkeys(e.get('no', ''))
            prior = 0.12 + (0.18 if e.get('c') else 0) + (0.25 if e.get('rv') else 0) + (0.05 if e.get('cn') else 0) \
                + min(0.1, 0.004 * len(e.get('sc') or [])) + (0.03 if e.get('au') else 0)
            bb = COURT.get(court, (court, court))[0]
            meta = ' · '.join(x for x in [bb, e.get('c') or ('No. ' + e['no'] if e.get('no') else ''), (e.get('d') or str(year))] if x)
            recs.append({'t': 'circuit', 'prior': prior, 'f': f, 'k': keys,
                         'show': [name, meta, '#/circuit/%s/%d/%s' % (court, year, e['i']), 1 if e.get('rv') else 0],
                         'sort': -prior * 1e4 - year})

    # ---- small types from search-index.js
    X = load(os.path.join(D, 'search-index.js'))
    for r in X['J']:
        yrs = ('%s–%s' % (r[3], r[4] or 'present')) if r[3] else ''
        # the office ("Chief Justice") among the other names, so "Chief Justice Roberts" is John Roberts
        recs.append({'t': 'justice', 'prior': 0.9, 'f': {F_NAME: [r[1]], **({F_ALT: [r[5]]} if r[5] else {})}, 'k': set(),
                     'show': [r[1], ' · '.join(x for x in [r[5], yrs] if x), '#/justice/' + r[0], 0], 'sort': -r[3]})
    for jid, j in CJ.items():
        info = CJI.get(jid) or {}
        pos = [p for p in info.get('pos') or [] if p and p[0] in COURT]
        meta = '; '.join('%s, %s–%s' % (COURT[p[0]][1], (p[2] or '')[:4], (p[3] or '')[:4] or 'present') for p in pos[:2]) or (j[1] or 'Federal appellate judge')
        recs.append({'t': 'judge', 'prior': 0.45, 'f': {F_NAME: [j[0]]}, 'k': {'#ct:' + p[0] for p in pos},
                     'show': [j[0], meta, '#/circuits/judge/' + jid, 0], 'sort': 0})
    for r in X['S']:
        keys = set()
        m = re.match(r'^(\d+)\s+U\.S\.C\.\s+§+\s*(\d+[a-z]?)', r[1])
        if m:
            keys |= {'#usc%s:%s' % (m.group(1), m.group(2).lower()), '#sec' + m.group(2).lower()}
        f = {F_NAME: [r[2] or r[1]]}
        if r[2] and r[2] != r[1]:
            f[F_ALT] = [r[1]]
        meta = ' · '.join(x for x in [r[2] if r[2] and r[2] != r[1] else '', '%d Supreme Court case%s' % (r[3], '' if r[3] == 1 else 's') if r[3] else ''] if x)
        recs.append({'t': 'statute', 'prior': 0.55 + min(0.3, r[3] / 300), 'f': f, 'k': keys,
                     'show': [r[1], meta, '#/statutes/' + r[0], 0], 'sort': -r[3]})
    for r in X['C']:
        nm = re.sub(r'^The\s+', '', r[1])
        # "Equal Protection" is the Equal Protection Clause: the word "Clause" is kept among its other names
        short = re.sub(r'\s*\([^)]*\)\s*$', '', nm)          # "Due Process Clause (Fifth Amendment)"
        short = re.sub(r'\s+Clause$', '', short)
        f = {F_NAME: [short], F_ALT: ([nm] if short != nm else []) + ([r[2]] if r[2] and r[2] != r[1] else [])}
        if not f[F_ALT]:
            del f[F_ALT]
        recs.append({'t': 'clause', 'prior': 0.75, 'f': f, 'k': {'#cl:' + r[0]},
                     'show': [r[1], r[2], '#/corner/constitution?c=' + r[0], 0], 'sort': 0})
    for r in X['G']:
        recs.append({'t': 'guide', 'prior': 0.7, 'f': {F_NAME: [r[1]], F_ALT: [r[2]]}, 'k': set(),
                     'show': [r[1], r[2], '#/guide/' + r[0], 0], 'sort': 0})
    for r in X['T']:
        recs.append({'t': 'corner', 'prior': 0.6, 'f': {F_NAME: [r[1]], F_ALT: [r[2]]}, 'k': set(),
                     'show': [r[1], r[2], '#/corner/' + r[0], 0], 'sort': -r[3]})
    for r in X['B']:
        meta = ' · '.join(x for x in [', '.join(r[2][:2]) + (' et al.' if len(r[2]) > 2 else ''), r[3]] if x)
        recs.append({'t': 'book', 'prior': 0.5 + min(0.3, (r[4] or 0) / 400), 'f': {F_NAME: [r[1]], F_PEOPLE: list(r[2])}, 'k': set(),
                     'show': [r[1], meta, '#/book/' + r[0], 0], 'sort': -(r[4] or 0)})
    for r in X['W']:
        recs.append({'t': 'work', 'prior': 0.5, 'f': {F_NAME: [r[1]], F_PEOPLE: [r[2]] if r[2] else []}, 'k': set(),
                     'show': [r[1], ' · '.join(x for x in [r[2], r[3]] if x), '#/library/book/' + r[0], 0], 'sort': 0})

    # ---- law review articles and their authors (articles.js); authors grouped by name as app.js authorIndex does
    A = load(os.path.join(ROOT, 'site-data', 'articles', 'articles.js'))
    jname = {j['id']: j['name'] for j in A['journals']}
    nname = lambda n: re.sub(r'\s+', ' ', re.sub(r'[.,]', '', n.lower())).strip()
    authors = {}
    for a in A['articles']:
        au = a.get('a') or []
        for n in au:
            k = nname(n)
            if k not in authors:
                authors[k] = [n, 0]
            authors[k][1] += 1
        who = ', '.join(au[:2]) + (' et al.' if len(au) > 2 else '')
        meta = ' · '.join(x for x in [who, jname.get(a.get('j'), ''), str(a.get('y') or '')] if x)
        f = {F_NAME: [a['t']]}
        if au:
            f[F_PEOPLE] = list(au)
        kw = list(a.get('kw') or []) + ([a['tf']] if a.get('tf') else [])
        if kw:
            f[F_KW] = kw
        if a.get('ab') and not a.get('abx'):
            f[F_AB] = [a['ab']]
        c = a.get('c') or 0
        recs.append({'t': 'article', 'prior': min(1.0, 0.2 + __import__('math').log10(c + 1) / 4), 'f': f, 'k': set(),
                     'show': [a['t'], meta, '#/article/' + a['id'], 0], 'sort': -c})
    for k, (n, cnt) in authors.items():
        recs.append({'t': 'author', 'prior': min(1.0, 0.25 + __import__('math').log10(cnt + 1) * 0.3), 'f': {F_NAME: [n]}, 'k': set(),
                     'show': [n, '%d article%s in the index' % (cnt, '' if cnt == 1 else 's'), '#/author/' + __import__('urllib.parse').parse.quote(k, safe="-_.!~*'()"), 0],
                     'sort': -cnt})
    # ---- doctrines (docs/data/doctrines-index.js)
    added = collections.Counter()
    di_path = os.path.join(D, 'doctrines-index.js')
    if os.path.exists(di_path):
        DI = load(di_path)
        gmap = dict(DI.get('groups') or [])
        unknown = set(DOCTRINE_ALTS) - {r[0] for r in DI.get('d') or []}
        if unknown:
            raise SystemExit('DOCTRINE_ALTS names doctrines that do not exist: ' + ', '.join(sorted(unknown)))
        for r in DI.get('d') or []:
            did, name, gid, desc, nc, na = (list(r) + [0] * 6)[:6]
            meta = ' · '.join(x for x in [gmap.get(gid, ''), '%d cases' % nc if nc else '', '%d articles' % na if na else ''] if x)
            alts = ([desc] if desc else []) + DOCTRINE_ALTS.get(did, [])
            recs.append({'t': 'doctrine', 'prior': min(0.9, 0.62 + (nc or 0) / 1000),
                         'f': {F_NAME: [name], **({F_ALT: alts} if alts else {})}, 'k': set(),
                         'show': [name, meta, '#/doctrines/' + did, 0], 'sort': -(nc or 0)})
            added['doctrine'] += 1

    # ---- legal issues (docs/data/issues.js)
    iss_path = os.path.join(D, 'issues.js')
    if os.path.exists(iss_path):
        ISS = load(iss_path)
        areas = ISS.get('a') or {}
        icounts = collections.Counter(v[1] for v in (ISS.get('c') or {}).values() if len(v) > 1)
        for code, label in (ISS.get('i') or {}).items():
            ac = str(code)[:1] if len(str(code)) == 5 else str(code)[:2]
            aname = areas.get(ac, '')
            n_c = icounts.get(int(code), 0) if str(code).isdigit() else 0
            meta = ' · '.join(x for x in [aname, '%d case%s' % (n_c, '' if n_c == 1 else 's') if n_c else ''] if x)
            recs.append({'t': 'issue', 'prior': min(0.8, 0.48 + n_c / 800),
                         'f': {F_NAME: [label], F_ALT: [aname] if aname else []}, 'k': set(),
                         'show': [label, meta, '#/issue/i' + str(code), 0], 'sort': -n_c})
            added['issue'] += 1

    # ---- circuit splits (docs/data/splits.js)
    sp_path = os.path.join(D, 'splits.js')
    if os.path.exists(sp_path):
        SP = load(sp_path)
        for s in SP.get('s') or []:
            sid, q = s.get('id') or '', s.get('q') or ''
            if not sid or not q:
                continue
            sides = [x.get('p') or '' for x in (s.get('sides') or []) if x.get('p')]
            meta = ' · '.join(x for x in [(s.get('kind') or '').capitalize(), s.get('status') or '', '%d side%s' % (len(sides), '' if len(sides) == 1 else 's') if sides else ''] if x)
            recs.append({'t': 'split', 'prior': 0.56,
                         'f': {F_NAME: [q], F_ALT: sides}, 'k': set(),
                         'show': [q, meta, '#/split/' + sid, 0], 'sort': -len(sides)})
            added['split'] += 1

    # ---- state constitution sections (docs/data/state-const/*.js)
    for fpath in sorted(glob.glob(os.path.join(D, 'state-const', '*.js'))):
        if fpath.endswith('-cites.js'):
            continue
        try:
            SC = load_assign(fpath)
        except Exception:
            continue
        st, yr, stname = SC.get('st') or '', str(SC.get('year') or ''), SC.get('state') or ''
        for u in SC.get('units') or []:
            uid = u.get('id') or ''
            if not uid:
                continue
            art, sec, title = u.get('art') or '', u.get('sec') or '', u.get('title') or ''
            loc = title if art == 'pre' else ('Transition Schedule, § %s' % sec if art == 'ts' and sec else 'Art. %s%s' % (art, ', § %s' % sec if sec else ''))
            disp = '%s Const. %s%s' % (SC.get('bb') or stname, loc, (' — ' + title) if title and art not in ('pre', 'ts') else '')
            snip = ' '.join((u.get('p') or [])[:1])[:220]
            recs.append({'t': 'stateconst', 'prior': 0.48,
                         'f': {F_NAME: [disp], F_ALT: [snip] if snip else []}, 'k': {'#st:' + st},
                         'show': [disp, '%s Constitution (%s)' % (stname, yr), '#/state-constitution/%s/%s/%s' % (st, yr, uid), 0],
                         'sort': 0})
            added['stateconst'] += 1

    # ---- historical analogue subjects (docs/data/analogues.js)
    an_path = os.path.join(D, 'analogues.js')
    if os.path.exists(an_path):
        AN = load(an_path)
        for s in AN.get('subjects') or []:
            sid, name, n_acts = s.get('id') or '', s.get('name') or '', s.get('n') or 0
            if not sid or not name:
                continue
            alt = [s.get('note') or ''] + list(s.get('duke') or [])
            meta = 'Historical analogues · %d early enactment%s' % (n_acts, '' if n_acts == 1 else 's')
            recs.append({'t': 'analogue', 'prior': 0.62,
                         'f': {F_NAME: [name], F_ALT: [a for a in alt if a]}, 'k': set(),
                         'show': [name, meta, '#/analogues?s=' + sid, 0], 'sort': -n_acts})
            added['analogue'] += 1

    # ---- journals (docs/data/article-preview.js)
    ap_path = os.path.join(D, 'article-preview.js')
    if os.path.exists(ap_path):
        AP = load(ap_path)
        for j in AP.get('journals') or []:
            jid, name, cnt = j.get('id') or '', j.get('name') or '', j.get('count') or 0
            if not jid or not name or not cnt:
                continue
            meta = '%d indexed article%s' % (cnt, '' if cnt == 1 else 's') + (' · Specialist' if j.get('specialist') else '')
            recs.append({'t': 'journal', 'prior': min(0.75, 0.45 + cnt / 5000),
                         'f': {F_NAME: [name], F_ALT: [j.get('host') or ''] if j.get('host') else []}, 'k': set(),
                         'show': [name, meta, '#/search?j=' + jid, 0], 'sort': -cnt})
            added['journal'] += 1

    # ---- CFR parts & Federal Register documents from R2 (skipped gracefully if offline or --no-r2)
    if '--no-r2' not in sys.argv:
        import urllib.request
        def fetch_r2_json(url):
            req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio-indexer/1.0'})
            raw = urllib.request.urlopen(req, timeout=15).read().decode('utf-8')
            i = raw.index('=', raw.index('[')) if '"]=' in raw[:300] or '"] =' in raw[:300] else raw.index('=')
            return json.loads(raw[i + 1:].rstrip().rstrip(';'))
        try:
            CT = fetch_r2_json('https://statutes.lexconstitutio.com/cfr/data/titles.js')
            for tinfo in CT.get('titles') or []:
                tv, th = str(tinfo['t']), tinfo.get('h') or ''
                try:
                    outline = fetch_r2_json('https://statutes.lexconstitutio.com/cfr/data/t%s.js' % tv)
                except Exception:
                    continue
                for g in outline or []:
                    gh = g[1] if len(g) > 1 else ''
                    for row in (g[2] if len(g) > 2 else []):
                        if len(row) < 4 or row[3] != 0:
                            continue
                        pv, ph, nsec = str(row[0]), row[1] or '', row[2] or 0
                        disp = '%s CFR Part %s: %s' % (tv, pv, ph)
                        meta = ' · '.join(x for x in ['Title %s: %s' % (tv, th), '%d §' % nsec if nsec else ''] if x)
                        recs.append({'t': 'cfr', 'prior': min(0.65, 0.40 + nsec / 600),
                                     'f': {F_NAME: [disp], F_ALT: [gh] if gh else []},
                                     'k': {'#cfr%s:%s' % (tv, pv.lower())},
                                     'show': [disp, meta, '#/code/cfr/%s/%s' % (tv, pv), 0], 'sort': -nsec})
                        added['cfr'] += 1
        except Exception as e:
            print('WARN: skipped CFR R2 fetch:', e)
        try:
            FI = fetch_r2_json('https://statutes.lexconstitutio.com/fedreg/index.js')
            # Index recent 3 years of presidential documents & significant rules to keep sx compact
            years = sorted((FI.get('pres') or {}).keys())[-3:]
            tmap = {'eo': 'EO', 'proc': 'Proclamation', 'memo': 'Memorandum', 'notice': 'Notice', 'det': 'Determination', 'order': 'Order'}
            for y in years:
                try:
                    rows = fetch_r2_json('https://statutes.lexconstitutio.com/fedreg/pres/%s.js' % y)
                except Exception:
                    continue
                for r in rows or []:
                    doc, kind, num, title, sig, pub = (list(r) + [''] * 6)[:6]
                    if not title:
                        continue
                    label = ('EO %s' % num) if kind == 'eo' and num else tmap.get(kind, 'Presidential doc')
                    meta = ' · '.join(x for x in [label, pub or sig or y] if x)
                    href = '#/code/fedreg?y=%s&eo=%s' % (y, num) if kind == 'eo' and num else '#/code/fedreg?y=%s&q=%s' % (y, doc)
                    recs.append({'t': 'fedreg', 'prior': 0.50 if kind == 'eo' else 0.44,
                                 'f': {F_NAME: [title], F_ALT: [label]}, 'k': ({'#eo' + str(num)} if kind == 'eo' and num else set()) | {'#y' + y},
                                 'show': [title, meta, href, 0], 'sort': -int(y)})
                    added['fedreg'] += 1
            for y in years:
                try:
                    rows = fetch_r2_json('https://statutes.lexconstitutio.com/fedreg/rules/%s.js' % y)
                except Exception:
                    continue
                for r in rows or []:
                    doc, kind, title, ag, pub = (list(r) + [''] * 5)[:5]
                    if not title:
                        continue
                    kname = 'Final rule' if kind == 'R' else 'Proposed rule'
                    meta = ' · '.join(x for x in [kname, pub or y] if x)
                    recs.append({'t': 'fedreg', 'prior': 0.46 if kind == 'R' else 0.40,
                                 'f': {F_NAME: [title], F_ALT: [kname]}, 'k': {'#y' + y},
                                 'show': [title, meta, '#/code/fedreg/rules?y=%s&q=%s' % (y, doc), 0], 'sort': -int(y)})
                    added['fedreg'] += 1
        except Exception as e:
            print('WARN: skipped FedReg R2 fetch:', e)
    # agency guidance: what agencies announced in the Federal Register (data/guidance) and what five list on their own sites
    # (data/guidance-lists); a document in both is entered once
    GF = os.path.join(D, 'guidance', 'index.js')
    if os.path.exists(GF):
        GD, seen_g = load(GF), set()
        gname = lambda t, st: ' '.join(toks(re.split(r'(?i)[;|]|: (?:draft )?guidance for', t)[0])) + (' draft' if st == 'd' or re.search(r'(?i)\bdraft\b', t) else '')
        SERIES = {'General Counsel memo': 'gc', 'Public and Indian Housing notice': 'pih', 'Mortgagee letter': 'ml'}   # "GC 26-04" (app-search.js parse)
        def serial(kind, num):
            m = re.search(r'(\d{2,4})-0*(\d+)', num or '')
            return {'#g%s%s-%s' % (SERIES[kind], m[1][-2:], m[2])} if m and kind in SERIES else set()
        def guidance(title, alt, meta, href, date, st, num=[], key=frozenset()):
            seen_g.add(gname(title, st))
            recs.append({'t': 'guidance', 'prior': {'d': 0.28, 'w': 0.2}.get(st, 0.36), 'f': {F_NAME: [title] + num, F_ALT: alt},
                         'k': set(key) | ({'#y' + date[:4]} if date else set()), 'show': [title, ' · '.join(x for x in meta if x), href, 0], 'sort': -int(date[:4] or 0)})
            added['guidance'] += 1
        for x in GD['rows']:
            doc, title, ag, date, kind, st = x[:6]
            guidance(title, [GD['agencies'][ag][0]], [GD['agencies'][ag][0], GD['kinds'].get(kind, ''), '' if st == 'f' else GD['stages'].get(st, ''), date], '?d=' + doc, date, st)
        GI = load(os.path.join(D, 'guidance-lists', 'index.js'))
        for k, info in GI.items():
            for x in load(os.path.join(D, 'guidance-lists', k + '.js'), ']='):
                title, _, _, date, kind, num, _, st = x
                if gname(title, st) in seen_g:
                    continue
                guidance(title, [info['name']], [info['name'], kind or 'Guidance document', num if num not in title else '',
                         {'d': 'Draft', 'w': 'Listed as withdrawn or replaced'}.get(st, ''), date], '/lists?l=%s&q=%s' % (k, __import__('urllib.parse').parse.quote(' '.join(title.split()[:14]))), date, st, [num] if num else [], serial(kind, num))
    print('new types added:', dict(added))

    # ---- order: by type, then most prominent first (so the records shown most often share display blocks)
    recs.sort(key=lambda r: (TYPES.index(r['t']), r['sort']))
    ranges, cur = {}, None
    for i, r in enumerate(recs):
        if r['t'] != cur:
            cur = r['t']
            ranges[cur] = [i, i]
        ranges[cur][1] = i + 1

    # ---- postings
    post = collections.defaultdict(list)    # term -> [(doc, code)]
    flen = collections.defaultdict(lambda: [0, 0])   # field -> [sum of lengths, count]
    df = collections.Counter()
    for d, r in enumerate(recs):
        seen = set()
        for fld, texts in r['f'].items():
            # a field with several names (people, two titles): one run of positions with a gap of one between names, so
            # words of different names are never adjacent; the length stored with each word is that name's length
            base, tot = 0, 0
            for text in texts:
                tk = toks(text)
                if not tk:
                    continue
                nlen = sum(1 for t in tk if t not in STOP)
                tot += nlen
                for pos, t in enumerate(tk):
                    if t in STOP:
                        continue
                    code = (fld << 9) | (min(base + pos, 31) << 4) | min(nlen, 15)
                    post[t].append((d, code))
                    seen.add(t)
                base += len(tk) + 1
            if tot:
                flen[fld][0] += tot
                flen[fld][1] += 1
        # subject words of a Supreme Court case: no position (31), and the word's strength where other fields have the length
        for t, v in r.get('subj') or []:
            post[t].append((d, (F_AB << 9) | (31 << 4) | v))
            seen.add(t)
        # initials of each party, so "AP v. Budowich" finds Associated Press v. Budowich and "NLRB" the Labor Board:
        # a word of that party's field with no position (31) and length 0, which marks it as standing for the whole party
        if r['t'] in ('case', 'circuit'):
            for fld in (F_NAME, F_PARTY2):
                for text in r['f'].get(fld, []):
                    for ini in initials(text):
                        if ini not in seen:
                            post[ini].append((d, (fld << 9) | (31 << 4)))
                            seen.add(ini)
        for k in r['k']:
            post[k].append((d, F_KEY << 9))
            seen.add(k)
        for t in seen:
            df[t] += 1

    # ---- write
    # empty the folder of this script's own files only; stop if it holds anything else
    os.makedirs(OUT, exist_ok=True)
    mine = re.compile(r'^([pd]-\d+|meta|vocab|vocab-rare)\.js$')
    other = [f for f in os.listdir(OUT) if not mine.match(f)]
    if other:
        sys.exit('%s holds other files (%s ...); not touching it' % (OUT, other[0]))
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    shards = collections.defaultdict(dict)
    for t, P in post.items():
        P.sort()
        shards[fnv(t) % SHARDS][t] = enc_postings(P)
    sizes = []
    for n in range(SHARDS):
        s = '(window.SX_P=window.SX_P||{})[%d]=%s;' % (n, json.dumps(shards.get(n, {}), ensure_ascii=False, separators=(',', ':')))
        open(os.path.join(OUT, 'p-%d.js' % n), 'w', encoding='utf-8').write(s)
        sizes.append(len(s.encode()))
    # vocabulary: words only (keys are matched exactly), sorted, front-coded
    # words in three records or more go in vocab.js; the rest in vocab-rare.js, which the page reads only when a query word
    # is not among the common ones
    words = sorted(t for t in df if not t.startswith('#'))
    open(os.path.join(OUT, 'vocab.js'), 'w', encoding='utf-8').write('window.SX_VOCAB=' + json.dumps(front_code([(w, df[w]) for w in words if df[w] >= COMMON])) + ';')
    open(os.path.join(OUT, 'vocab-rare.js'), 'w', encoding='utf-8').write('window.SX_RARE=' + json.dumps(front_code([(w, df[w]) for w in words if df[w] < COMMON])) + ';')
    # key document frequencies travel in the shards; the vocabulary only needs words
    blocks = []
    for b in range(0, len(recs), BLOCK):
        blk = [[r['show'][0], r['show'][1], r['show'][2][len(HREF[r['t']]):] if r['show'][2].startswith(HREF[r['t']]) else r['show'][2]] + ([1] if r['show'][3] else []) for r in recs[b:b + BLOCK]]
        s = '(window.SX_D=window.SX_D||{})[%d]=%s;' % (b // BLOCK, json.dumps(blk, ensure_ascii=False, separators=(',', ':')))
        open(os.path.join(OUT, 'd-%d.js' % (b // BLOCK)), 'w', encoding='utf-8').write(s)
        blocks.append(len(s.encode()))
    # one character per record: five bits of prior, and one bit for "the name has two parties"
    prior = ''.join(B64[(max(0, min(31, round(r['prior'] * 31))) << 1) | (1 if F_PARTY2 in r['f'] else 0)] for r in recs)
    meta = {'v': 1, 'N': len(recs), 'shards': SHARDS, 'block': BLOCK, 'types': ranges,
            'avg': {str(f): round(a / max(1, n), 3) for f, (a, n) in sorted(flen.items())},
            'prior': prior, 'built': __import__('time').strftime('%Y-%m-%d')}
    ms = 'window.SX_META=' + json.dumps(meta, separators=(',', ':')) + ';'
    open(os.path.join(OUT, 'meta.js'), 'w', encoding='utf-8').write(ms)
    tot = sum(sizes)
    print('records', len(recs), {t: v[1] - v[0] for t, v in ranges.items()}, 'circuit read', ncirc, 'pending docket', ndk, 'petitions', npt)
    print('terms', len(post), 'postings', sum(len(v) for v in post.values()))
    print('postings %.1f MB in %d shards (max %d KB, mean %d KB); vocab %d + %d KB (%d words); meta %d KB; display %.1f MB in %d blocks (max %d KB); %.1fs'
          % (tot / 1e6, SHARDS, max(sizes) // 1024, tot // SHARDS // 1024, *(os.path.getsize(os.path.join(OUT, f)) // 1024 for f in ('vocab.js', 'vocab-rare.js')), len(words), len(ms) // 1024,
             sum(blocks) / 1e6, len(blocks), max(blocks) // 1024, __import__('time').time() - t0))
    big = sorted(post.items(), key=lambda kv: -len(kv[1]))[:12]
    print('longest lists:', [(t, len(v)) for t, v in big])


B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def b36(n):
    s = ''
    while True:
        s = B36[n % 36] + s
        n //= 36
        if not n:
            return s


COMMON = 3   # a word in this many records or more goes in vocab.js


def front_code(pairs):
    """Sorted (word, records) pairs as "<shared prefix length as one char><rest>,<records base36>;..."."""
    parts, prev = [], ''
    for w, n in pairs:
        k = 0
        while k < min(len(prev), len(w), 35) and prev[k] == w[k]:
            k += 1
        parts.append(B36[k] + w[k:] + ',' + b36(n))
        prev = w
    return ';'.join(parts)


def enc_postings(P):
    """Each posting: the gap from the previous record (a varint of 5-bit groups, high bit 32 = more follows) and then the
    12-bit code (field << 9 | position << 4 | field length) as two base-64 characters."""
    out, last = [], 0
    for d, code in P:
        g = d - last
        last = d
        while True:
            v = g & 31
            g >>= 5
            out.append(B64[v | (32 if g else 0)])
            if not g:
                break
        out.append(B64[code >> 6])
        out.append(B64[code & 63])
    return ''.join(out)


if __name__ == '__main__':
    main()
