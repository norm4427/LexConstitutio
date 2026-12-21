"""Build docs/data/sx/, the index behind the site-wide search (docs/app-search.js, "search v2").

One ranked index over every kind of record the header search can find:
  Supreme Court cases (caseindex.js, with dockets and the counsel listed in parties/<year>.js; plus this Term's pending
  cases from docket.js, and petitions for certiorari from certwatch.js),
  federal court of appeals decisions (circuit-index/*.js, about 106,000, with their F. citations, dockets, courts and
  panel judges), circuit judges (circuit-judges.js), justices, statutes, books, Guide and Corner topics, clauses and
  library texts (search-index.js), and the law review articles and their authors (articles.js: title, authors,
  keywords and the published heading; the words of the abstract at a low weight), so a search needs no article list.

Files (all plain <script> data, the site's usual way of loading data):
  sx/meta.js          window.SX_META: counts, field averages, type ranges, one prior character per record, shard count
  sx/vocab.js         window.SX_VOCAB: every indexed word with its document frequency, front-coded (for typo and prefix matching)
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
SHARDS = 512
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


def norm(s):
    s = unicodedata.normalize('NFD', str(s or '').lower())
    s = _MARKS.sub('', s)
    s = _US.sub(' united states ', _USA.sub(' usa ', s))
    s = s.replace('\u2019', '').replace("'", '').replace('&', ' and ')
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
        'author': '#/author/', 'article': '#/article/'}
TYPES = ['case', 'circuit', 'justice', 'judge', 'statute', 'clause', 'guide', 'corner', 'book', 'work', 'author', 'article']
F_KW, F_AB = 4, 5   # articles: keywords and published heading; abstract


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
    for r in CI['n']:
        cid, name, cite, yr, vote, impact, flag = (list(r) + [0] * 7)[:7]
        imp = max(impact or 0, 3000) if (yr or 0) >= 2012 else (impact or 0)
        prior = min(1.0, __import__('math').log10(imp + 1) / 5.4)
        ps = split_parties(name)
        f = {F_NAME: [ps[0]]}
        if len(ps) > 1:
            f[F_PARTY2] = [ps[1]]
        keys = set()
        if yr:
            keys.add('#y%d' % yr)
        ck = citekey(cite)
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
        meta = ' · '.join(x for x in [cite, str(yr or ''), ('vote ' + vote) if vote else ''] if x)
        recs.append({'t': 'case', 'prior': prior, 'f': f, 'k': keys, 'show': [name, meta, '#/case/' + cid, 1 if flag else 0],
                     'sort': -imp})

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
    A = load(os.path.join(D, 'articles.js'))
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
    mine = re.compile(r'^([pd]-\d+|meta|vocab)\.js$')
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
    # vocabulary: words only (keys are matched exactly), sorted, front-coded: "<shared prefix length as one char><rest> <df base36>"
    words = sorted(t for t in df if not t.startswith('#'))
    vparts, prev = [], ''
    for w in words:
        k = 0
        while k < min(len(prev), len(w), 35) and prev[k] == w[k]:
            k += 1
        vparts.append(B36[k] + w[k:] + ',' + b36(df[w]))
        prev = w
    vs = 'window.SX_VOCAB=' + json.dumps(';'.join(vparts)) + ';'
    open(os.path.join(OUT, 'vocab.js'), 'w', encoding='utf-8').write(vs)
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
    print('postings %.1f MB in %d shards (max %d KB, mean %d KB); vocab %d KB (%d words); meta %d KB; display %.1f MB in %d blocks (max %d KB); %.1fs'
          % (tot / 1e6, SHARDS, max(sizes) // 1024, tot // SHARDS // 1024, len(vs) // 1024, len(words), len(ms) // 1024,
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
