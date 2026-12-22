"""Page-by-page citator for Supreme Court decisions: for each page of a decision, the later Supreme Court opinions that cite that
page, with the sentence each one cites it for.

    python scripts/build_page_citator.py            # writes site-data/page-cites/<0-511>.js (served from R2) and docs/data/page-cites.js
    python scripts/build_page_citator.py --sample 40  # prints 40 random entries for a hand check

What counts: a U.S. Reports cite with a page ("475 U.S. 469, 483"), the short form ("475 U.S., at 483"), a case name with "supra, at
483", and "id., at 483" straight after one of these in the same paragraph. The sentence is the one the cite supports: its own, or
the one before when the cite stands alone. A cite whose page is outside the cited decision is left out.
Self-check: when that sentence quotes 5 or more words, the quotation is looked up on the cited page; the run prints how often it is there.

window.PAGE_CITES[<shard>] = {case id: {page: [number of citing decisions, [[citing id, opinion letter, sentence, its page], ...]]}}
Opinion letters: m the Court's, c a concurrence, d a dissent, x partly each. MAX decisions are kept per page: the ones with a clean
sentence, the Court's opinions and the most-cited first; a sentence the scan garbled is left empty. Opinion text (docs/data/op, data/raw/op_cache) is public domain.
"""
import collections, json, os, random, re, sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_case_passages as P

SHARDS, MAX, LONG = 512, 8, 420
KIND = {'majority': 'm', 'plurality': 'm', 'percuriam': 'm', 'per curiam': 'm', 'concurrence': 'c', 'dissent': 'd', 'part': 'x'}
DASH = '[-–—‑]'
FULL = re.compile(r'(\d{1,3}) U\. ?S\. (\d{1,4})((?:, (?:at )?(?:n\. ?)?\d{1,4}(?:' + DASH + r'\d{1,4})?(?! ?(?:U\.|S\.|F\.|L\.|Stat|Cal|N\.|A\.|P\.|So\.|How|Wall|Pet|Cranch|Wheat|Dall|Black|Otto|\d*d ))\b)*)')
SHORT = re.compile(r'(\d{1,3}) U\. ?S\., (?:supra, )?at (\d{1,4})((?:' + DASH + r'\d{1,4})?(?:, \d{1,4}(?:' + DASH + r'\d{1,4})?)*)')
SUPRA = re.compile(r"\b([A-Z][\w’'&-]{3,})(?: [\w.’'&-]+){0,6}?, supra, at (\d{1,4})((?:" + DASH + r'\d{1,4})?(?:, \d{1,4}(?:' + DASH + r'\d{1,4})?)*)')
ID = re.compile(r'\b[Ii]d\., at (\d{1,4})((?:' + DASH + r'\d{1,4})?(?:, \d{1,4}(?:' + DASH + r'\d{1,4})?)*)')
OTHER = re.compile(r'\b\d{1,4} (?:F\. ?(?:2d|3d|4th|Supp\.?)|S\. ?Ct\.|U\. ?S\. ?C\.|Fed\. Reg\.|Stat\.|L\. ?Rev\.|Harv|Yale|N\. ?[EWYJ]|So\.|P\. ?[23]?d?|A\. ?[23]d|Cal|Wall\.|How\.|Pet\.|Wheat\.|Cranch)')
QUOTE = re.compile(r'“([^“”]{25,500})”')
NOTE = re.compile(r'\bnn?\. ?\d+(?:[-–]\d+)?')


def pins(s):
    """The pages a pin names: '483', '483-485', '483, 490'. A range counts for each of its pages, up to six."""
    out = []
    for a, b in re.findall(r'(\d{1,4})(?:' + DASH + r'(\d{1,4}))?', NOTE.sub(' ', s)):
        x = int(a)
        y = int(a[:len(a) - len(b)] + b) if b and len(b) < len(a) else int(b) if b else x
        out += range(x, min(y, x + 5) + 1) if y >= x else [x]
    return out


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\[[^\]]*\]', ' ', s.lower())).strip()


_G = {}


def case_of(v, p):
    ps = _G['starts'].get(v)
    if not ps:
        return None
    import bisect
    i = bisect.bisect_right(ps, p) - 1
    return _G['by'][v, ps[i]] if i >= 0 else None


def fits(cid, p):
    a, b = _G['span'][cid]
    return a <= p <= b


def scan(path):
    """[(cited id, page, citing id, letter, sentence, citing page, quotation or '')] for one citing opinion file."""
    cid, d = P.load_op(path)
    out, names = [], {}
    for o in d['ops']:
        k, pg = KIND.get(o['k'], ''), d.get('first')
        for p in o['p']:
            t = p[0]
            events = []
            for m in FULL.finditer(t):
                c = _G['by'].get((int(m[1]), int(m[2])))
                events.append((m.start(), m.end(), c, pins(m[3]) if m[3] else []))
                if c and c != cid:
                    before = re.search(r"([A-Z][\w’'&-]{3,})[^.;“”]{0,80}? v\. [^;“”]{0,120}$", t[max(0, m.start() - 220):m.start()])
                    if before:
                        names[before[1]] = c if names.get(before[1], c) == c else None
            for m in SHORT.finditer(t):
                p1 = int(m[2])
                events.append((m.start(), m.end(), case_of(int(m[1]), p1), pins(m[2] + m[3])))
            for m in SUPRA.finditer(t):
                events.append((m.start(), m.end(), names.get(m[1]), pins(m[2] + m[3])))
            for m in OTHER.finditer(t):
                events.append((m.start(), m.end(), None, []))
            ids = [(m.start(), m.end(), 'id', pins(m[1] + m[2])) for m in ID.finditer(t)]
            if not events:
                if p[1]:
                    pg = p[1][-1][1]
                continue
            last, sents = None, None
            for a, b, c, ps in sorted(events + ids, key=lambda e: e[0]):
                if c == 'id':
                    c = last
                else:
                    last = c
                if not c or c == cid or not ps:
                    continue
                ps = [x for x in ps if fits(c, x)]
                if not ps:
                    continue
                sents = sents or P.sentences(t)
                i = next((i for i, (x, y) in enumerate(sents) if x <= a < y), None)
                if i is None:
                    continue
                s = t[sents[i][0]:sents[i][1]].strip()
                # words left when the citations are taken out: a cite that stands alone supports the sentence before it
                bare = re.sub(r"(?:See|Cf\.|Accord|E\. ?g\.|also|quoting|citing)|[A-Z][^.;“”]{0,90}? v\. [^;“”]{0,90}?(?=\d{1,3} U\. ?S)|\d+ U\. ?S\.[^;“”]*|[Ii]d\., at [\d\s,–-]+|supra[^;]*|\([^)]*\)", ' ', s)
                if len(re.findall(r'[A-Za-z]{2,}', bare)) < 6 and i:
                    s = t[sents[i - 1][0]:sents[i - 1][1]].strip()
                    head = s
                else:
                    head = t[sents[i][0]:a]
                q = QUOTE.findall(head)
                out.append((c, tuple(ps), cid, k, s, str(P.page_at(p, a, pg) or ''), q[-1] if q else ''))
            if p[1]:
                pg = p[1][-1][1]
    return out


def main():
    S = [c for c in P.load_js('docs/data/scotus.js')['cases']]
    by, starts = {}, collections.defaultdict(list)
    for c in S:
        m = re.match(r'^(\d+) U\.S\. (\d+)$', c.get('citUS') or c.get('cit') or '')
        if m and not c.get('sp'):   # sp: a second case that begins on the same page, which a bare cite does not mean
            by[int(m[1]), int(m[2])] = c['id']
    for v, p in by:
        starts[v].append(p)
    span = {}
    for v, ps in starts.items():
        ps.sort()
        for a, b in zip(ps, ps[1:] + [ps[-1] + 200]):
            span[by[v, a]] = (a, max(a, b))
    _G.update(by=by, starts=dict(starts), span=span)
    files = {}
    for dd in ('data/raw/op_cache', 'docs/data/op'):
        for f in sorted(os.listdir(dd)):
            if f.endswith('.js'):
                files[f] = os.path.join(dd, f)
    with Pool() as pool:
        rows = [r for rs in pool.imap_unordered(scan, files.values(), chunksize=200) for r in rs]
    rows.sort()
    year = {c['id']: int(c.get('y') or 0) for c in S}
    rows = [r for r in rows if r[2] in year and year[r[2]] >= year[r[0]]]
    # self-check: quotations of 5 or more words against the cited pages
    want = collections.defaultdict(list)
    for r in rows:
        if len(norm(r[6]).split()) >= 5:
            want[r[0]].append(r)
    ok = near = n = 0
    for c in random.Random(7).sample(sorted(want), min(1500, len(want))):
        f = files.get(c.replace('/', '_') + '.js')
        if not f:
            continue
        d = P.load_op(f)[1]
        if not str(d.get('cite') or '').startswith(str(next((v for (v, p), i in by.items() if i == c), ''))):
            continue
        text = collections.defaultdict(str)
        for o in d['ops']:
            pg = d.get('first')
            for p in o['p'] + [q for x in o.get('fn') or [] for q in x[1]]:
                at = 0
                for off, num in list(p[1] or []) + [[len(p[0]), None]]:
                    text[str(pg)] += ' ' + p[0][at:off]
                    at, pg = off, num if num is not None else pg
        N = {k: norm(v) for k, v in text.items()}
        whole = norm(' '.join(text.values()))
        for r in want[c]:
            words = ' '.join(norm(re.split(r'\. ?\. ?\.|\[', r[6])[0]).split()[:7])
            if len(words.split()) < 5 or words not in whole:
                continue   # a quotation of something else, or altered
            n += 1
            here = any(words in N.get(str(x), '') for x in r[1])
            ok += here
            near += here or any(words in N.get(str(x), '') or words in N.get(str(x - 1), '') + ' ' + N.get(str(x), '') or words in N.get(str(x), '') + ' ' + N.get(str(x + 1), '') for x in r[1])
    print(f'{len(rows)} page cites of {len({r[0] for r in rows})} decisions; quotation on the cited page: {ok} of {n}, counting page breaks {near} of {n}')
    I = P.load_js('docs/data/case_impact.js')['c']
    weight = {k: v[0] for k, v in I.items()}
    V = collections.Counter(w for r in rows for w in re.findall(r'[a-z]{2,}', r[4]))
    P._V = {w: x * 5 for w, x in V.items()}
    best = {}
    for c, ps, by_, k, s, pg, q in rows:
        good = 40 <= len(s) and not P.garbled(s)
        if len(s) > LONG:
            cut = s[:LONG].rsplit(' ', 1)[0]
            s = cut + ' …'
        for x in ps:
            r = (good, k == 'm', bool(q), weight.get(by_, 0), s if good else '', k, pg)
            key = (c, x, by_)
            if key not in best or r > best[key]:
                best[key] = r
    cells = collections.defaultdict(list)
    for (c, x, by_), r in best.items():
        cells[c, x].append((r, by_))
    out = collections.defaultdict(dict)
    for (c, x), rs in sorted(cells.items()):
        rs.sort(reverse=True)
        out[c][x] = [len(rs), [[b, r[5], r[4], r[6]] for r, b in rs[:MAX]]]
    if '--sample' in sys.argv:
        for c, x, b, r in random.Random(3).sample([(c, x, b, r) for (c, x), rs in cells.items() for r, b in rs if r[4]], int(sys.argv[sys.argv.index('--sample') + 1])):
            print('*', c, x, '<-', b, r[5], '|', r[4][:300])
    os.makedirs('site-data/page-cites', exist_ok=True)
    shards = collections.defaultdict(dict)
    for c, v in out.items():
        shards[shard(c)][c] = v
    size = 0
    for i in range(SHARDS):
        t = f'(window.PAGE_CITES=window.PAGE_CITES||{{}})[{i}]=' + json.dumps(shards.get(i, {}), ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';\n'
        size += len(t.encode())
        with open(f'site-data/page-cites/{i}.js', 'w', encoding='utf-8', newline='\n') as h:
            h.write(t)
    print(f'{len(out)} decisions, {sum(len(v) for v in out.values())} pages, {size / 1e6:.1f} MB in {SHARDS} files')


def shard(cid):
    """Same sum as pageShard in docs/app-opinion.js."""
    h = 0
    for ch in cid:
        h = (h * 31 + ord(ch)) % 65521
    return h % SHARDS


if __name__ == '__main__':
    main()
