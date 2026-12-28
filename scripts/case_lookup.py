"""What a checking worker may look things up in: the site's own record of a Supreme Court case and the words of its opinions.

  python scripts/case_lookup.py "Miller v. Alabama" 2012      cite, vote, author, official holding, Oyez's line, later overruling
  python scripts/case_lookup.py --text 2011/10-9646 mandatory parole     the three passages holding most of those words
  python scripts/case_lookup.py --holding 2011/10-9646        up to seven sentences in which the Court says what it holds (picked by pattern)

Opinions come from docs/data/op, else from the site's store (R2), kept in data/raw/op_lookup. Read-only otherwise.
"""
import json, os, re, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D, KEEP = os.path.join(ROOT, 'docs', 'data'), os.path.join(ROOT, 'data', 'raw', 'op_lookup')
STORE = 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/scotus/op/'
COURT = ('majority', 'plurality', 'percuriam', 'per curiam', 'opinion', 'judgment', 'lead')
ABBR = re.compile(r"\b(?:v|U\.\s?S|Mr|Mrs|Ms|Dr|St|Co|Inc|Corp|Jr|Sr|Nos?|Art|Stat|Cong|Sess|Ct|Cir|Supp|ed|al|Gen|cl|amend|ch|pp?|seq|e\.\s?g|i\.\s?e|cf|[Ii]d|App|Rev|Ann|[Aa]nte|Ed|Dist|[Ss]ec|Fed|Reg|[A-Z])\.$")
HOLDS = re.compile(r"\b[Ww]e(?: therefore| thus| now| accordingly| also)? (?:hold|conclude|decide|reject|affirm|reverse|vacate|overrule)\b|\b[Oo]ur holding\b|\b(?:is|are) (?:affirmed|reversed|vacated|unconstitutional|dismissed)\b|\b(?:does|do|did|may) not (?:violate|offend|require|permit|authorize|bar)\b|\bviolates?\b")


def load(name):
    s = open(os.path.join(D, name), encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s, re.search(r'=\s*(?=[\[{])', s).end())[0]


def opinion(cid):
    """[(kind, author, [paragraph, ...]), ...], or [] when the site has no text"""
    name = cid.replace('/', '_') + '.js'
    path = next((p for p in (os.path.join(D, 'op', name), os.path.join(KEEP, name)) if os.path.exists(p)), None)
    if not path:
        try:
            b = urllib.request.urlopen(urllib.request.Request(STORE + name, headers={'User-Agent': 'LexConstitutio-build/1.0'}), timeout=40).read()
        except Exception:
            return []
        os.makedirs(KEEP, exist_ok=True)
        path = os.path.join(KEEP, name)
        open(path, 'wb').write(b)
    s = open(path, encoding='utf-8').read()
    o = json.JSONDecoder().raw_decode(s, re.search(r'\]\s*=\s*(?=\{)', s).end())[0]
    return [(x['k'], x.get('a') or '', [p[0] if isinstance(p, list) else p for p in x['p']]) for x in o['ops']]


def sentences(t):
    out, s = [], 0
    for m in re.finditer(r"[.!?][”’\"')\]]*\s+(?=[“‘\"(\[]?[A-Z])", t):
        if t[m.start()] == '.' and ABBR.search(t[s:m.start() + 1]):
            continue
        out.append(t[s:m.end()].strip())
        s = m.end()
    return [x for x in out + [t[s:].strip()] if x]


def holding(cid, most=7, words=230):
    """the sentences of the opinion of the Court that most look like a ruling, in order"""
    ops = opinion(cid)
    ss = [s for k, a, p in ([x for x in ops if x[0] in COURT] or ops[:1]) for t in p for s in sentences(t)]
    rank = []
    for n, s in enumerate(ss):
        m = HOLDS.findall(s)
        if m and 6 <= len(s.split()) <= 75:
            rank.append((len(m) + 2 * bool(re.search(r"\b[Ww]e(?: \w+)? hold\b|[Oo]ur holding", s)) + n / len(ss) + (n < len(ss) * .12), n, s))
    pick, total = [], 0
    for v, n, s in sorted(rank, reverse=True):
        if len(pick) < most and total + len(s.split()) <= words:
            pick.append((n, s))
            total += len(s.split())
    return [s for n, s in sorted(pick)]


def record(name, year=None):
    V = load('votes.js')
    over = {}
    for x in load('overruled.js')['pairs']:
        over.setdefault(x['o'][0], []).append(f"{x['g'][1]} ({x['g'][3]}){' in part' if x['p'] else ''}")
    want = [w for w in re.findall(r"[a-z']{3,}", name.lower()) if w not in ('the', 'inc', 'united', 'states')] or ['united']
    for c in load('scotus.js')['cases']:
        if (year and str(c.get('y')) != year) or not all(w in c['n'].lower() for w in want):
            continue
        r = V['c'].get(c['id'])
        author = ', '.join(V['j'][i][0] for i, k in r[2] if k == 1) if r else ''
        print(f"{c['id']} | {c['n']} | {c.get('citUS') or c.get('cit')} | {c.get('y')} | vote {f'{r[0]}-{r[1]}' if r else 'none'} | opinion: {author or 'none signed'}")
        for k, t in (('h', 'Court'), ('ds', 'Oyez')):
            if c.get(k):
                print(f'    {t}: {c[k]}')
        if c['id'] in over:
            print('    OVERRULED by', '; '.join(over[c['id']]))


def passages(cid, words):
    W, hits = [w.lower() for w in words], []
    for k, a, p in opinion(cid):
        for t in p:
            n = sum(w in t.lower() for w in W)
            if n:
                hits.append((n, k, a, t))
    for n, k, a, t in sorted(hits, key=lambda h: -h[0])[:3]:
        at = min(t.lower().find(w) for w in W if w in t.lower())
        print(f'[{k}: {a}] ({n}/{len(W)} words)', t[max(0, at - 250):at + 450], '\n')
    if not hits:
        print('no passage')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == '--text':
        passages(a[1], a[2:])
    elif a[0] == '--holding':
        print('\n'.join(holding(a[1])) or 'no opinion text')
    else:
        record(' '.join(a[:-1] if re.fullmatch(r'\d{4}', a[-1]) else a), a[-1] if re.fullmatch(r'\d{4}', a[-1]) else None)
