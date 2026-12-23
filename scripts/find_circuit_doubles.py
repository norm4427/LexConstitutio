"""Decisions the courts of appeals index lists twice: CourtListener often holds the slip opinion from the court's own site and the
reporter's copy as two records ("Matthew Claussen v. Michael Pence" and "Claussen v. Pence, 826 F.3d 381").

Two records are one decision when they share the court and a docket number, are at most a week apart, do not carry two
different reporter cites (an opinion and its amended version are both kept), and their texts match: runs of five words, the
share of each text found in the other. On the same day it is enough that one text sits inside the other (a slip copy without the
dissent) or that both largely agree (scan differences); on different days, or
under names that share no party (consolidated appeals), both must agree closely; so must decisions of one day and name under
different docket numbers, and those must be of some length (short orders in related cases read alike).

Writes data/circuit_doubles.json {id: [from, to, kept id]} (court-year), read by fix_circuit_courts.py and build_circuits.py --index
like the "same" list of data/circuit_fixes.json. Earlier findings stay. The copy with the reporter cite is kept, unless the other
text is much more complete.

    python scripts/find_circuit_doubles.py [--cache DIR]     then fix_circuit_courts.py and what it names
Opinions are read from the public mirror and cached in data/raw/circuits/doubles. Run it after new bulk data is added.
"""
import collections, concurrent.futures as cf, datetime, glob, gzip, json, os, re, sys, time, unicodedata, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'circuit_doubles.json')
R2 = 'https://opinions.lexconstitutio.com/circuit/op/'
CACHE = os.path.join(ROOT, 'data', 'raw', 'circuits', 'doubles')
DAYS = 7
PLAIN = {'united', 'states', 'america', 'city', 'county', 'state', 'department', 'board', 'inc', 'llc', 'corp', 'company', 'the', 'and',
         'for', 'new', 'york', 'national', 'commission', 'district', 'commissioner', 'secretary', 'warden', 'attorney', 'general', 'usa',
         'association', 'insurance', 'american', 'international', 'group', 'services', 'matter', 'estate', 'others', 'holder', 'lynch',
         'sessions', 'barr', 'garland', 'mukasey', 'gonzales', 'whitaker', 'ashcroft', 'colvin', 'astrue', 'berryhill', 'saul'}


def dockets(s):
    return {re.sub(r'^20(?=\d\d-)', '', d).lstrip('0') for d in re.findall(r'\d{2,4}-\d{2,6}', s or '')}      # 2013-3177 is 13-3177


def words(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.findall(r'[a-z]{2,}', s.replace('- ', ''))


def same_name(a, b):
    """The names share a word that names someone; initials and short forms ("Lulac" / "League of United Latin Am. Citizens") do not
    count against them when nothing distinctive is left to compare."""
    A, B = ({w for w in words(x) if len(w) > 2 and w not in PLAIN} for x in (a, b))
    return bool(A & B) or not A or not B


def reporter(c):
    """The cite that identifies a decision: U.S. App. D.C. and database cites run beside a reporter one"""
    return '' if not c or re.search(r'U\.S\. App\. D\.C\.|WL|LEXIS', c) else c


def day(d):
    return datetime.date.fromisoformat(d).toordinal() if re.fullmatch(r'\d{4}-\d\d-\d\d', d or '') else 0


def load_index():
    out = {}
    for p in glob.glob(os.path.join(ROOT, 'docs', 'data', 'circuit-index', '*.js')):
        s = open(p, encoding='utf-8').read()
        for e in json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';')):
            out[str(e['i'])] = (os.path.basename(p)[:-3], e)
    return out


def candidates(I):
    by = collections.defaultdict(set)
    for i, (k, e) in I.items():
        for d in dockets(e.get('no')):
            by[k.split('-')[0], d].add(i)
        if day(e['d']):          # appeals decided together, each filed under its own number
            by[k.split('-')[0], ' '.join(words(e['n'])), e['d']].add(i)
    out = set()
    for ids in by.values():
        ids = sorted(ids, key=lambda i: I[i][1]['d'])
        for n, a in enumerate(ids):
            for b in ids[n + 1:]:
                x, y = I[a][1], I[b][1]
                if day(y['d']) - day(x['d']) > DAYS:
                    break
                c, d = reporter(x.get('c')), reporter(y.get('c'))
                if not (c and d and c != d) and (a.isdigit() or b.isdigit()):      # circuit_daily.py keeps its own feed copies apart
                    out.add(tuple(sorted((a, b))))
    return sorted(out)


def fetch(i, key, cache):
    f = os.path.join(cache, i + '.js')
    for n in range(5):
        if os.path.exists(f):
            return True
        try:
            req = urllib.request.Request(f'{R2}{key.replace("-", "/")}/{i}.js', headers={'Accept-Encoding': 'gzip', 'User-Agent': 'LexConstitutio static site build'})
            b = urllib.request.urlopen(req, timeout=60).read()
            open(f, 'wb').write(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
            return True
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return False
            time.sleep(2 ** n)
        except OSError:
            time.sleep(2 ** n)
    sys.exit(f'{i}: not read, run again')


def text_of(i, cache):
    f = os.path.join(cache, i + '.js')
    if not os.path.exists(f):
        return []
    s = open(f, encoding='utf-8').read()
    d = json.loads(s[s.index('={', s.index(']')) + 1:].rstrip().rstrip(';'))
    return words(' '.join(q[0] for o in d['ops'] for q in o['p']))


def compare(job):
    a, b, cache = job
    x, y = text_of(a, cache), text_of(b, cache)
    X, Y = ({tuple(t[n:n + 5]) for n in range(len(t) - 4)} for t in (x, y))
    if not X or not Y:
        return a, b, 0, 0, len(x), len(y)
    n = len(X & Y)
    return a, b, n / len(X), n / len(Y), len(x), len(y)


def one_decision(same_day, named, p, q, m, n, docket=True):
    lo, hi = sorted((p, q))
    if not docket:
        return lo >= .9 and min(m, n) >= 300
    if same_day and named:
        return hi >= .85 or hi >= .7 and lo >= .5
    return named and lo >= .93 or lo >= .8 and min(m, n) >= 300


def main():
    cache = sys.argv[sys.argv.index('--cache') + 1] if '--cache' in sys.argv else CACHE
    os.makedirs(cache, exist_ok=True)
    I = load_index()
    P = candidates(I)
    ids = sorted({i for p in P for i in p})
    with cf.ThreadPoolExecutor(12) as ex:
        have = list(ex.map(lambda i: fetch(i, I[i][0], cache), ids))
    with cf.ProcessPoolExecutor() as ex:
        R = list(ex.map(compare, [(a, b, cache) for a, b in P], chunksize=20))
    print(len(P), 'pairs to compare;', have.count(False), 'opinions without text')
    group, size = {}, {}

    def root(i):
        while group.get(i, i) != i:
            i = group[i]
        return i
    n = 0
    for a, b, p, q, x, y in R:
        size[a], size[b] = x, y
        if one_decision(I[a][1]['d'] == I[b][1]['d'], same_name(I[a][1]['n'], I[b][1]['n']), p, q, x, y,
                        bool(dockets(I[a][1].get('no')) & dockets(I[b][1].get('no')))):
            n += 1
            group.setdefault(a, a), group.setdefault(b, b)
            group[root(a)] = root(b)
    sets = collections.defaultdict(list)
    for i in group:
        sets[root(i)].append(i)
    out = json.load(open(OUT, encoding='utf-8'))['same'] if os.path.exists(OUT) else {}
    new, skipped = {}, 0
    for L in sets.values():
        if len({reporter(I[i][1].get('c')) for i in L} - {''}) > 1:      # one slip copy between two reported versions
            skipped += 1
            continue
        top = max(size[i] for i in L)

        def rank(i):
            e = I[i][1]
            return (i.isdigit(), not (size[i] * 1.5 < top and size[i] + 300 < top), bool(reporter(e.get('c'))), bool(e.get('c')), bool(e.get('rv')), size[i], i)
        keep = max(L, key=rank)
        new.update({i: [I[i][0], I[keep][0], keep] for i in L if i != keep})
    for i, m in out.items():
        if m[2] in new:
            m[1:] = new[m[2]][1:]
    out.update(new)
    json.dump({'about': 'Decisions CourtListener holds twice, found by scripts/find_circuit_doubles.py: {id: [from, to, kept id]}.',
               'same': dict(sorted(out.items(), key=lambda x: x[0]))}, open(OUT, 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    print(n, 'pairs are one decision;', len(new), 'copies to join;', skipped, 'groups left alone (two reported versions);', len(out), 'listed')


if __name__ == '__main__':
    main()
