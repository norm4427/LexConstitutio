"""Who wrote each opinion of a Supreme Court decision, for the Opinions box on case pages.

    python scripts/build_opinion_authors.py          # writes docs/data/op-who/<decade>.js

window.OP_WHO[<case id>] = [[kind, author, first page or 0, justice's id], ...] (kind 'joint': an opinion several justices
signed; 'label': an order or a note, with its name for the author) in the order of the Opinion tab, so entry N opens ?tab=opinion&op=N.
Read from the opinion files (docs/data/op, data/raw/op_cache, and data/raw/op_r2 for decisions just added; public domain).
"""
import collections, datetime, difflib, json, os, random, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
import build_case_passages as P
from court_text import LABELS

OUT = 'docs/data/op-who'


def seats():
    """[(last name, id, first day, last day, chief)] for every seat a justice held."""
    day = lambda t: datetime.datetime.strptime(t, '%B %d, %Y').strftime('%Y-%m-%d') if re.search(r'\d{4}', t or '') else '9999'  # noqa: E731
    return [(re.sub(r',? (?:Jr\.?|I+)$', '', j['last']), j['id'], day(r['start']), day(r.get('end')), 'Chief' in r['pos'])
            for j in P.load_js('docs/data/justices.js')['justices'] for r in j['roles']]


def plain(t):
    t = unicodedata.normalize('NFKD', t)
    return re.sub(r'[^a-z]+', ' ', re.sub(r'[’‘\'"-]', '', t).lower()).strip()


def like(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def who(a, date, bench):
    """(name, justice id) of the author line. Scans garble names ('Mr. Justice Blatcheord'), so the name is the justice sitting on
    the day of decision it is closest to; ('', '') when none is close or two are."""
    head = plain(re.split(r', ?(?:with whom|whom|in which|joined|dissent|concurr)|delivered\b|\bwith\W*whom\b', a or '')[0])
    words = head.split()
    if not words:
        return '', ''
    if like(head[:10], 'per curiam') > .7 or like(head, 'the court') > .85 or 'per curiam' in head or head in ('by the court', 'opinion of the court'):
        return 'Per curiam', ''
    sitting = [x for x in bench if x[2] <= date <= x[3]] or [x for x in bench if x[2][:4] <= date[:4] <= x[3][:4]]
    named = [x for x in sitting if re.search(r'\b' + plain(x[0]) + r'\b', head)]
    if len(named) > 1 and re.search(r'\band\b', head):                                      # a joint opinion
        last = sorted((x[0] for x in named), key=lambda n: head.index(plain(n)))
        return 'Justices ' + ', '.join(last[:-1]) + ' and ' + last[-1], ''
    parts = words + [x + y for x, y in zip(words, words[1:])]
    score = sorted(((max(like(w, plain(x[0]).replace(' ', '')) for w in parts if w not in ('mr', 'justice', 'chief', 'the')) if set(words) - {'mr', 'justice', 'chief', 'the'} else 0, x)
                    for x in sitting), key=lambda z: (-z[0], -len(z[1][0])))
    if score and score[0][0] >= .62 and (len(score) < 2 or score[0][0] == 1 or score[0][0] - score[1][0] >= .1):
        x = score[0][1]
    elif re.fullmatch(r'(?:mr |me |mb )?(?:the )?chief justice', head):
        x = next((x for x in sitting if x[4]), None)
    else:
        x = None
    return (('Chief Justice ' if x[4] else 'Justice ') + x[0], x[1]) if x else ('', '')


def number(x):
    return int(re.sub(r'\D', '', str(x)) or 0)


def main():
    S = P.load_js('docs/data/scotus-lite.js')['cols']
    year = dict(zip(S['id'], S['y']))
    date = {i: d or f'{y}-06-30' for i, d, y in zip(S['id'], S['dec'], S['y'])}
    bench, known = seats(), {}
    files = {f: d + f for d in ('data/raw/op_r2/', 'data/raw/op_cache/', 'docs/data/op/') if os.path.isdir(d)
             for f in os.listdir(d) if f.endswith('.js')}
    out, odd, snap = collections.defaultdict(dict), collections.Counter(), collections.Counter()
    for f in sorted(files):
        cid, d = P.load_op(files[f])
        if cid not in year:
            continue
        rows, page = [], d.get('first') or 0
        for o in d['ops']:
            # it begins on the page last turned to, unless a new page starts with its first words
            top = [m[1] for p in o['p'][:1] for m in p[1] if m[0] == 0]
            page = number(top[0]) if top and rows else page
            # some files print the opinions out of order: then the page before says nothing
            turns = [number(m[1]) for p in o['p'] for m in p[1]]
            sure = not rows or (page <= turns[0] <= page + 1 if turns else not (o['k'] == 'concurrence' and rows[-1][0] in ('dissent', 'part')))
            k = (o.get('a') or '', date[cid])
            n, j = known.setdefault(k, None) or ((k[0], '') if k[0] in LABELS else who(*k, bench))
            known[k] = n, j
            odd[n or '? ' + (o.get('a') or '')[:60]] += 1
            if n and plain(n).split()[-1] not in plain(o.get('a') or ''):
                snap[(o.get('a') or '')[:40] + ' > ' + n] += 1
            rows.append(['label' if k[0] in LABELS else 'joint' if n.startswith('Justices ') and o['k'] == 'majority' else o['k'], n, page if sure else 0, j])
            for p in o['p']:
                for m in p[1]:
                    page = number(m[1]) or page
        out[int(year[cid] or 0) // 10 * 10][cid] = rows
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):                    # a checkout without data/raw/op_cache (the refresh on GitHub) keeps the rows it can't rebuild
        t = open(f'{OUT}/{f}', encoding='utf-8').read()
        for cid, rows in json.loads(t[t.index('},') + 2:t.rindex(')')]).items():
            if cid in year:
                out[int(year[cid] or 0) // 10 * 10].setdefault(cid, rows)
    for dec, rows in out.items():
        rows = dict(sorted(rows.items()))
        with open(f'{OUT}/{dec}.js', 'w', encoding='utf-8', newline='\n') as w:
            w.write('window.OP_WHO=Object.assign(window.OP_WHO||{},' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + ');\n')
    if '--names' in sys.argv:
        print([x for x in odd.most_common() if x[0][0] == '?'][:120])
        print(random.Random(3).sample(sorted(snap), 90), len(snap), sum(snap.values()))
    print(sum(map(len, out.values())), 'decisions,', sum(odd.values()), 'opinions')


if __name__ == '__main__':
    main()
