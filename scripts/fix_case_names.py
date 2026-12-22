"""Correct misspelled or cut-off Supreme Court case names ("Pembauer", "Tilghman v. Procto") wherever the data files hold them.

data/case_name_fixes.json lists {case id: [name the source gave, corrected name]}. A name goes on the list when later opinions
that cite the case, or its own opinion, spell the party another way. The old name is replaced only as a whole string next to that
case's id, so another case of the same name keeps its own. Safe to run again; run it after a full rebuild of scotus.js.

    python scripts/fix_case_names.py            # then build_search_v2.py, build_feeds.py, build_downloads.py, build_seo.py
    python scripts/fix_case_names.py --find     # lists new suspects: names that citing opinions spell differently
"""
import collections, json, os, re, subprocess, sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
FIXES = json.load(open('data/case_name_fixes.json', encoding='utf-8'))
TEXT = ('docs/data/op/', 'docs/data/art/', 'docs/data/sx/', 'docs/data/circuit', 'site-data/article', 'site-data/state', 'site-data/ccit', 'site-data/lib')
NEAR = 300
CITE = re.compile(r"((?:[A-Z][\w.'’&-]*,? |of |the |and |for |ex rel\. |& )*?[A-Z][\w.'’-]*,?) v\. ((?:[A-Z][\w.'’&-]*,? ?|of |the |and |for |& ){1,8}?),? ?(\d{1,3}) U\. ?S\. (\d{1,4})\b")


def fix_file(f):
    s = open(f, encoding='utf-8', newline='').read()
    new, n = s, 0
    for cid, (old, name) in FIXES.items():
        if old not in new:
            continue
        a, b = json.dumps(old, ensure_ascii=False), json.dumps(name, ensure_ascii=False)
        ids = (cid, cid.replace('/', '_'))
        lite = f.endswith('scotus-lite.js')   # names in one list, ids in another: a listed name belongs to one case only
        i = new.find(a)
        while i >= 0:
            around = new[max(0, i - NEAR):i + len(a) + NEAR]
            if lite or any(x in around for x in ids):
                new, n = new[:i] + b + new[i + len(a):], n + 1
            i = new.find(a, i + 1)
    if n:
        with open(f, 'w', encoding='utf-8', newline='') as h:
            h.write(new)
    return f, n


def cites_in(f):
    return [(int(m[3]), int(m[4]), m[1] + ' ' + m[2]) for m in CITE.finditer(open(f, encoding='utf-8').read())]


def apart(a, b):
    """Edits between two words."""
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def find():
    import build_case_passages as P
    fs = [os.path.join(d, f) for d in ('docs/data/op', 'data/raw/op_cache') if os.path.isdir(d) for f in os.listdir(d) if f.endswith('.js')]
    said = collections.defaultdict(collections.Counter)
    with Pool() as pool:
        for rows in pool.imap_unordered(cites_in, fs, chunksize=300):
            for v, p, names in rows:
                for w in set(re.findall(r"[A-Z][A-Za-z'-]{3,}", names.replace('’', "'"))):
                    said[v, p][w] += 1
    for c in P.load_js('docs/data/scotus.js')['cases']:
        m = re.match(r'(\d+) U\.S\. (\d+)', c.get('citUS') or c.get('cit') or '')
        W = said.get((int(m[1]), int(m[2]))) if m and not c.get('sp') else None
        if not W:
            continue
        mine = {w.lower() for w in re.findall(r"[A-Z][A-Za-z'-]{3,}", c['n'].replace('’', "'"))}
        for w in mine:
            here = sum(n for x, n in W.items() if x.lower() == w)
            for x, n in W.items():
                y = x.lower()
                if n >= 3 and n >= 5 * max(here, .3) and y not in mine and y.rstrip('s') != w.rstrip('s') and apart(w, y) <= (2 if len(w) > 6 else 1):
                    print(f"{c['id']}\t{c['n']}\t{w} -> {x} ({n} opinions)")


def main():
    if '--find' in sys.argv:
        return find()
    fs = [f for f in subprocess.run(['git', 'ls-files', 'docs/data', 'site-data'], capture_output=True, text=True).stdout.split('\n') if f.endswith('.js') and not f.startswith(TEXT)]
    with Pool() as pool:
        done = [(f, n) for f, n in pool.imap_unordered(fix_file, fs, chunksize=100) if n]
    print(f'{len(FIXES)} names; {sum(n for _, n in done)} places in {len(done)} files')


if __name__ == '__main__':
    main()
