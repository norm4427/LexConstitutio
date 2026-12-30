"""The word index behind "Find authority for a point" (#/authority): every description of a decision that later courts give when they
cite it (scripts/build_parentheticals.py), so a legal point finds the cases courts cite for it.

    python scripts/build_points_index.py                 # data/raw/paren/points.json -> site-data/points and docs/data/points-meta.js
    python scripts/build_points_index.py --circuits      # points-circuits.json -> site-data/points-cir and docs/data/points-cir-meta.js (PC_P, PC_D)

    python scripts/build_points_index.py --older         # the appeals index again, from its own rows and the decisions the site only
                                                          # describes (site-data/older, build_older_appeals.py); run it after --circuits

The words are split, weighted and stored as in the search inside opinions (scripts/build_fulltext_index.py explains the format):
  p-<n>.js  PT_P[n] = {"word": [descriptions with it, "postings"]}
  r-<n>.js  PT_D[n] = [[description, "Case, 475 U.S. 469 (1986)", decisions saying so, case id, prior, [the first of them], bad history when it has any (appeals)], ...]
"""
import argparse, collections, hashlib, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
os.chdir(ROOT)
from build_fulltext_index import words, fnv, LEVELS, K1, B  # noqa: E402  one tokenizer for every index
from build_article_text_search import postings  # noqa: E402
from build_case_passages import load_js  # noqa: E402

SHARDS = 256
ROWS = 32         # descriptions per r- file: a search reads forty scattered ones, so small files save about a megabyte
CIR = {'cadc': 'D.C. Cir.', 'cafc': 'Fed. Cir.', 'ca1': '1st Cir.', 'ca2': '2d Cir.', 'ca3': '3d Cir.', **{f'ca{n}': f'{n}th Cir.' for n in range(4, 12)}}


# one form for "liable" and "liability", "search" and "searches"; must match stem() in docs/app-search-text.js
SUFFIX = re.compile(r'^(.{3,}?)(?:izations?|ations?|atory|ating|ated|ates?|itions?|ements?|ments?|ities|ity|ingly|edly|ings?|ives?|ions?|ies|ied|ees?|ers?|ors?|ally|ly|ed|es|s|al|e|y)$')


def stem(w):
    if len(w) < 5 or w == 'police':
        return w[:-1] if len(w) == 4 and w[-1] == 's' and w[-2] != 's' else w
    w = re.sub(r'bilit(?:y|ies)$', 'bl', w)
    m = SUFFIX.match(w)
    return m.group(1) if m else w


def supreme():
    S = load_js('docs/data/scotus-lite.js')['cols']
    return {i: f'{n}, {u or c} ({str(y or "")[:4]})' if u or c else f'{n} ({str(y or "")[:4]})' for i, n, c, u, y in zip(S['id'], S['n'], S['cit'], S['citUS'], S['y'])}


def appeals(ids):
    """{'ca9/2020/123': 'Doe v. Trump, 984 F.3d 848 (9th Cir. 2020)'}"""
    out = {}
    for key in {i.rsplit('/', 1)[0] for i in ids}:
        c, y = key.split('/')
        with open(f'docs/data/circuit-index/{c}-{y}.js', encoding='utf-8') as f:
            t = f.read()
        for r in json.loads(t[t.index(']=[') + 2:].rstrip().rstrip(';')):
            out[f'{key}/{r["i"]}'] = f'{r["n"]}{", " + r["c"] if r.get("c") else ", No. " + r["no"] if r.get("no") else ""} ({CIR[c]} {y})'
    return out


def fates(ids):
    """{appeals decision: 'Reversed'} where later decisions say it was reversed, overruled or superseded (site-data/ccit)."""
    out, cc = {}, {}
    for key in {i.rsplit('/', 1)[0] for i in ids}:
        p = f"site-data/ccit/{key.replace('/', '-')}.js"
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                t = f.read()
            cc[key] = json.loads(t[t.index('})(') + 3:].rstrip().rstrip(';').rstrip(')'))
    for i in ids:
        key, n = i.rsplit('/', 1)
        r = cc.get(key, {}).get(n) or {}
        if r.get('s') in ('r', 'o') and r['f']:
            out[i] = r['f'][0][2] + (' in part' if r.get('p') and 'part' not in r['f'][0][2] else '')
    return out


def older():
    """The rows of the appeals index as they stand, corrections and all, then those of the decisions the site has no opinion for ("o/<cite>")."""
    D = []
    read = lambda p: open(p, encoding='utf-8').read()  # noqa: E731
    for n in range(len([f for f in os.listdir('site-data/points-cir') if f[:2] == 'r-'])):
        s = read(f'site-data/points-cir/r-{n}.js')
        D += [r for r in json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';')) if not r[3].startswith('o/')]
    for n in range(512):
        s = read(f'site-data/older/r/{n}.js')
        for k, L in json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';')).items():
            for i, (name, court, date, _, _, rows) in enumerate(L):
                total = sum(r[1] for r in rows)
                for text, count, src in rows:
                    D.append([text, f'{name}, {k.replace("-", " ")} ({court} {date[:4]})', count, f'o/{k}{f":{i + 1}" if i else ""}',
                              round(min(1, math.log10(1 + total) / 5 + math.log10(1 + count) / 4), 2), src[0]])
    return D


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--circuits', action='store_true')
    ap.add_argument('--older', action='store_true')
    a = ap.parse_args()
    cir = a.circuits or a.older
    name, v = ('points-cir', 'PC') if cir else ('points', 'PT')
    points, D = {}, older() if a.older else []
    if not a.older:
        with open(f'data/raw/paren/points{"-circuits" if cir else ""}.json', encoding='utf-8') as f:
            points = json.load(f)
    case = appeals(points) if cir else supreme()
    fate = fates(points) if cir else {}
    for cid, (_, rows) in sorted(points.items()):
        if cid not in case:
            continue
        total = sum(r[1] for r in rows)
        for text, count, src in rows:
            # how often courts cite the case, and how often for this
            prior = round(min(1, math.log10(1 + total) / 5 + math.log10(1 + count) / 4), 2)
            D.append([text, case[cid], count, cid, prior, src[0] if src else None] + ([fate[cid]] if cid in fate else []))
    write(name, v, D)


def write(name, v, D):
    """The rows and their word index"""
    OUT, META = f'site-data/{name}', f'docs/data/{name}-meta.js'
    P, sizes = collections.defaultdict(list), []
    for at, row in enumerate(D):
        ws = [stem(w) for w in words(row[0])]
        for w, c in collections.Counter(ws).items():
            P[w].append((at, c, [0]))
        sizes.append(len(ws))
    avg = sum(sizes) / len(sizes)
    norm = [K1 * (1 - B + B * x / avg) for x in sizes]
    files, shards = {}, collections.defaultdict(dict)
    for w, L in P.items():
        shards[fnv(w) % SHARDS][w] = [len(L), postings(L, norm, len(D))]
    say = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    for k in range(SHARDS):
        files[f'p-{k}.js'] = f'window.{v}_P=window.{v}_P||{{}};{v}_P[{k}]={say(shards.get(k, {}))};'
    for b in range(0, len(D), ROWS):
        files[f'r-{b // ROWS}.js'] = f'window.{v}_D=window.{v}_D||{{}};{v}_D[{b // ROWS}]={say(D[b:b + ROWS])};'
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f not in files:
            os.remove(f'{OUT}/{f}')
    seen = hashlib.md5()
    for f, s in files.items():
        seen.update(s.encode())
        with open(f'{OUT}/{f}', 'w', encoding='utf-8', newline='\n') as h:
            h.write(s)
    meta = {'v': seen.hexdigest()[:10], 'N': len(D), 'cases': len({d[3] for d in D}), 'avgdl': round(avg, 1), 'cap': len(D), 'shards': SHARDS, 'block': ROWS, 'rows': 'r',
            'levels': LEVELS, 'k1': K1, 'b': B, 'generated': time.strftime('%Y-%m-%d')}
    with open(META, 'w', encoding='utf-8', newline='\n') as h:
        h.write(f'window.POINTS{"_CIR" if v == "PC" else ""}_META={say(meta)};')
    big = [len(s.encode()) for f, s in files.items() if f[0] == 'p']
    print(f"{len(D):,} descriptions of {meta['cases']:,} cases, {len(P):,} words; {sum(len(s.encode()) for s in files.values()) / 1e6:.0f} MB, largest word file {max(big) // 1000} KB")


if __name__ == '__main__':
    main()
