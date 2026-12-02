"""Merge variant spellings of the same author in docs/data/articles.js (e.g. "Cass R. Sunstein" and "Cass Robert Sunstein").

Usage:
  python scripts/merge_authors.py            # report only: prints counts and writes data/raw/authors/merge_report.json
  python scripts/merge_authors.py --apply    # also rewrites articles.js (a.a names) and stores the redirect map in DATA.authorAliases

The data carries no OpenAlex author IDs, so the rule is name-based and deliberately conservative (err on exclusion):
  1. Names are folded (case, punctuation, diacritics, "Jr." suffix) into given-name tokens + surname. Identical folded names are one person.
  2. Two variants are COMPATIBLE when surname and first given name match (a bare initial matches the full name that starts with
     it) and every middle token present in both matches (initial <-> full name that starts with it). Both full and different
     ("Cass Robert" vs "Cass Ronald"), or different suffixes (Jr. / III), are a conflict.
  3. AMBIGUITY GUARD: a variant is merged only if everything compatible with it is also compatible with each other. "J. Smith" is
     compatible with "John Smith" and "James Smith", who conflict, so it stays alone; "Cass R. Sunstein" is compatible only with
     "Cass Robert Sunstein", so they merge.
  4. STRONG links (same number of given-name tokens, middle initial <-> matching full middle name) merge with no further evidence.
     WEAK links (a middle name present in one and missing in the other, or an initial standing for the first name) merge only with
     evidence: a shared co-author, or a shared journal with publication years within 5 years of each other (only for surnames borne by 12 or fewer indexed authors).
The canonical form is the most frequent spelling among the variants that spell out the first name (ties: more given-name tokens).
Also tidies obvious scraping debris ("&"-joined bylines, leading commas, "Jr., Fred Smith").
data/raw/authors/ holds the report; the map is recomputed from the data each run, so the script is idempotent and survives rebuilds
(run it after scripts/build.ps1 and anything else that rewrites articles.js).
"""
import json, os, re, sys, unicodedata, collections, itertools

ART = 'docs/data/articles.js'
OUT = 'data/raw/authors'
SUFFIXES = {'jr', 'sr', 'ii', 'iii', 'iv', 'v'}
PARTICLES = {'van', 'von', 'de', 'del', 'della', 'der', 'den', 'di', 'da', 'du', 'la', 'le', 'ter', 'ten', 'bin', 'al', 'el', 'dos', 'das', 'st'}
TITLES = {'prof', 'professor', 'hon', 'judge', 'dr', 'mr', 'ms', 'mrs', 'justice', 'esq'}
ORG = re.compile(r'\b(review|editors?|board|journal|university|school|committee|staff|association|institute|center|council|foundation|society|commission|law)\b', re.I)


def load():
    s = open(ART, encoding='utf-8').read()
    i = s.index('{')
    return s[:i], json.loads(s[i:s.rindex('}') + 1]), s


def dump(prefix, D):
    return prefix + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';'


def fold(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.replace('’', "'").replace('`', "'")


DEGREES = re.compile(r'[,\s]*(S\.\s?Ed\.|J\.\s?S\.\s?D\.|J\.\s?D\.|Ph\.\s?D\.|LL\.\s?M\.|M\.\s?D\.|Esq\.?)(?=[\s,]|$)', re.I)


def clean_names(names):
    """Tidy scraping debris; returns a new list of author strings."""
    out = []
    for n in names:
        n = re.sub(r'\s+', ' ', DEGREES.sub('', n)).strip(' ,;')
        n = re.sub(r'^(Hon\.|Honorable|Judge|Justice|Professor|Prof\.|Dr\.)\s+', '', n)
        m = re.match(r'^(Jr|Sr|II|III|IV)\.?,\s*(.+)$', n)
        if m:
            n = m.group(2) + ', ' + m.group(1) + ('.' if m.group(1) in ('Jr', 'Sr') else '')
        parts = [p.strip() for p in n.split(' & ')]
        if len(parts) > 1 and all(len(p.split()) >= 2 for p in parts) and not re.search(r'\b(v\.|and)\b', n):
            out.extend(parts)
        else:
            out.append(n)
    return out


def parse(n):
    """-> (given tokens, surname key, suffix) or None if not a personal name with a given name."""
    if ORG.search(n) or re.search(r'[\d()/:#]', n):
        return None
    toks = re.sub(r"[.,]", ' ', fold(n)).split()
    toks = [t.lower() for t in toks]
    toks = [t for t in toks if t not in TITLES]
    suffix = ''
    for t in [t for t in toks if t in SUFFIXES]:
        suffix = t
    toks = [t for t in toks if t not in SUFFIXES]
    if len(toks) < 2:
        return None
    sur = [toks.pop()]
    while toks and toks[-1] in PARTICLES and len(toks) > 1:
        sur.insert(0, toks.pop())
    if len(sur[-1]) < 2 or (len(sur) == 1 and len(sur[0]) < 3 and len(toks) and False):
        return None
    given = [t.replace("'", '').replace('-', ' ') for t in toks]
    given = [g for t in given for g in t.split()]
    surname = re.sub(r"[-'\s]", '', ''.join(sur))
    return given, surname, suffix


def tok_compat(a, b):
    """compatible given-name tokens (initial <-> name starting with it)."""
    if a == b:
        return True
    if len(a) == 1 or len(b) == 1:
        return a[0] == b[0]
    return False


def compat(A, B):
    """-> None (conflict) or 'same' / 'strong' / 'weak'."""
    ga, gb = A['given'], B['given']
    if A['suffix'] and B['suffix'] and A['suffix'] != B['suffix']:
        return None
    if not tok_compat(ga[0], gb[0]):
        return None
    # "J. Harvie Wilkinson" is not "James Wilkinson" or "Julia D. Mahoney": when an initial stands for the first name and the same
    # side spells out a later name, the other side must spell out that name too.
    for X, Y in ((ga, gb), (gb, ga)):
        if len(X[0]) == 1 and len(Y[0]) > 1:
            for i, t in enumerate(X[1:], 1):
                if len(t) > 1 and not (i < len(Y) and Y[i] == t):
                    return None
    for x, y in zip(ga[1:], gb[1:]):
        if not tok_compat(x, y):
            return None
    if ga == gb:
        return 'same'
    weak = len(ga) != len(gb) or (len(ga[0]) == 1) != (len(gb[0]) == 1) or (len(ga[0]) == 1 and ga[0] != gb[0] and False)
    if ga[0] != gb[0] and (len(ga[0]) == 1 or len(gb[0]) == 1):
        weak = True
    return 'weak' if weak else 'strong'


def main():
    apply = '--apply' in sys.argv
    prefix, D, raw = load()
    arts = D['articles']
    # 1. tidy debris
    changed_debris = 0
    for a in arts:
        if a.get('a'):
            new = clean_names(a['a'])
            if new != a['a']:
                changed_debris += 1
                a['a'] = new
    # 2. profiles per raw variant
    prof = {}
    for a in arts:
        names = a.get('a') or []
        for n in names:
            p = prof.setdefault(n, {'raw': n, 'n': 0, 'journals': set(), 'co': set(), 'years': []})
            p['n'] += 1
            p['journals'].add(a.get('j'))
            p['years'].append(a.get('y') or 0)
            for m in names:
                if m != n:
                    p['co'].add(fold(m).lower().replace('.', '').replace(',', ''))
    # 3. fold variants into identities (identical folded names = same person)
    ident = {}  # key -> identity
    for n, p in prof.items():
        r = parse(n)
        if not r:
            continue
        given, sur, suf = r
        key = (tuple(given), sur, suf)
        I = ident.setdefault(key, {'key': key, 'given': given, 'sur': sur, 'suffix': suf, 'raws': collections.Counter(),
                                   'journals': set(), 'co': set(), 'years': [], 'n': 0})
        I['raws'][n] += p['n']; I['n'] += p['n']
        I['journals'] |= p['journals']; I['co'] |= p['co']; I['years'] += p['years']
    # suffix: an identity without a suffix may be compatible with one with Jr.
    groups = collections.defaultdict(list)
    for I in ident.values():
        groups[(I['sur'], I['given'][0][0])].append(I)

    sur_n = collections.Counter(I['sur'] for I in ident.values())

    def evidence(A, B):
        if A['co'] & B['co']:
            return 'shared co-author'
        ya = [y for y in A['years'] if y]; yb = [y for y in B['years'] if y]
        if sur_n[A['sur']] <= 12 and A['journals'] & B['journals'] and ya and yb and not (max(ya) < min(yb) - 5 or max(yb) < min(ya) - 5):
            return 'shared journal, years within 5 (surname not common)'
        return None

    parent = {}
    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    cands, merged, rejected = [], [], []
    for gk, G in groups.items():
        for A, B in itertools.combinations(G, 2):
            c = compat(A, B)
            if not c:
                continue
            pair = {'a': A['raws'].most_common(1)[0][0], 'b': B['raws'].most_common(1)[0][0], 'kind': c}
            cands.append(pair)
            # ambiguity guard: everything compatible with A, and with B, must be mutually compatible
            amb = None
            for X in (A, B):
                others = [Z for Z in G if Z is not X and compat(X, Z)]
                for Z1, Z2 in itertools.combinations(others, 2):
                    if not compat(Z1, Z2):
                        amb = f'{X["raws"].most_common(1)[0][0]} also fits conflicting {Z1["raws"].most_common(1)[0][0]} / {Z2["raws"].most_common(1)[0][0]}'
                        break
                if amb:
                    break
            if amb:
                pair['why'] = 'ambiguous: ' + amb; rejected.append(pair); continue
            if c == 'weak':
                ev = evidence(A, B)
                if not ev:
                    pair['why'] = 'weak link, no shared co-author or journal/years'; rejected.append(pair); continue
                pair['evidence'] = ev
            else:
                pair['evidence'] = 'initial/name consistent' if c == 'strong' else 'same folded name'
            merged.append(pair)
            parent[find(A['key'])] = find(B['key'])
    # same-folded-name identities are already one identity; clusters:
    clusters = collections.defaultdict(list)
    for I in ident.values():
        clusters[find(I['key'])].append(I)
    alias = {}
    cl_report = []
    for root, members in clusters.items():
        # transitive-conflict check
        if any(not compat(x, y) for x, y in itertools.combinations(members, 2)):
            rejected.append({'a': members[0]['raws'].most_common(1)[0][0], 'b': '(cluster)', 'kind': 'cluster', 'why': 'transitive conflict, left unmerged'})
            continue
        allraws = collections.Counter()
        for m in members:
            allraws.update(m['raws'])
        if len(allraws) < 2:
            continue
        full = [(r, n) for r, n in allraws.items() if parse(r) and len(parse(r)[0][0]) > 1]
        pool = full or list(allraws.items())
        def score(rn):
            r, n = rn
            g = parse(r)[0]
            return (n, len(g), r.count('.'), r)
        canon = max(pool, key=score)[0]
        # keep a suffix if any variant has one
        sufs = [parse(r)[2] for r in allraws if parse(r)[2]]
        if sufs and not parse(canon)[2]:
            withs = [(r, n) for r, n in allraws.items() if parse(r)[2] and len(parse(r)[0][0]) > 1]
            if withs:
                canon = max(withs, key=score)[0]
        for r in allraws:
            if r != canon:
                alias[r] = canon
        cl_report.append({'canonical': canon, 'variants': dict(allraws)})
    os.makedirs(OUT, exist_ok=True)
    rep = {'identities': len(ident), 'candidate_pairs': len(cands), 'merged_pairs': len(merged), 'rejected_pairs': len(rejected),
           'clusters': cl_report, 'merged': merged, 'rejected': rejected, 'debris_articles_tidied': changed_debris}
    json.dump(rep, open(f'{OUT}/merge_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    authors_before = len({n for a in arts for n in a.get('a', [])})
    print(f'raw author strings: {authors_before}; parsed identities: {len(ident)}; articles with tidied bylines: {changed_debris}')
    print(f'candidate pairs: {len(cands)}; merged: {len(merged)}; rejected: {len(rejected)}; clusters merged: {len(cl_report)}; variant spellings re-pointed: {len(alias)}')
    if not apply:
        return
    # 4. rewrite names and store redirect map (keys/values are the app's normName: lowercase, no . or ,)
    for a in arts:
        if a.get('a'):
            seen, new = set(), []
            for n in a['a']:
                n = alias.get(n, n)
                if n not in seen:
                    seen.add(n); new.append(n)
            a['a'] = new
    nn = lambda s: re.sub(r'\s+', ' ', re.sub(r'[.,]', '', s.lower())).strip()
    redirects = {nn(v): nn(c) for v, c in alias.items() if nn(v) != nn(c)}
    # also old keys of tidied debris names would 404; harmless
    D['authorAliases'] = dict(sorted(redirects.items()))
    if dump(prefix, json.loads(raw[raw.index('{'):raw.rindex('}') + 1])) != raw:
        print('note: articles.js serialization differs from the canonical form (will be normalized)')
    out = dump(prefix, D)
    open(ART, 'w', encoding='utf-8', newline='').write(out)
    print(f'wrote {ART}: {len({n for a in arts for n in a.get("a", [])})} distinct author strings (was {authors_before}); {len(redirects)} URL redirects')


if __name__ == '__main__':
    main()
