"""Official U.S. Reports syllabus for cases that ALSO have an Oyez summary (case_summaries.py only builds summaries for
cases without one). The case page shows both, each labelled with its source.

Source: the Library of Congress U.S. Reports PDFs (public domain), read the same way as loc_syllabus.py (first pages only)
into data/raw/loc_syl_both/<case id>.txt, parsed with case_summaries.py's three syllabus readers; a reading that is
scanning noise is dropped (the case then simply shows the Oyez summary alone).

Output, loaded lazily by decade (like the AI briefs): docs/data/syllabi/<decade>.js
  window.SYLLABI = {<case id>: {h, cite, src:'loc'}}   and   docs/data/syllabi-index.js = window.SYLLABI_INDEX (decades)

Run from the repo root:
  python scripts/syllabi_both.py fetch [limit]   # resumable; about 3,100 PDFs, three at a time
  python scripts/syllabi_both.py build           # parse the cache and write docs/data/syllabi/
"""
import collections, glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import case_summaries as cs
import loc_syllabus as ls

CACHE = 'data/raw/loc_syl_both'
OUT = 'docs/data/syllabi'


def cases():
    D = cs.Data()
    return D, [c for c in D.cases if c.get('s') != 1 and D.has_oyez(c) and ls.pdf_url(c)]


def fetch(limit=None):
    ls.OUT = CACHE
    os.makedirs(CACHE, exist_ok=True)
    D, cc = cases()
    jobs = [(c['id'], ls.pdf_url(c)) for c in sorted(cc, key=lambda c: str(c.get('dec') or ''), reverse=True)
            if not os.path.exists(f"{CACHE}/{c['id'].replace('/', '_')}.txt")]
    if limit:
        jobs = jobs[:limit]
    print(len(jobs), 'PDFs to read', flush=True)
    with ThreadPoolExecutor(3) as ex:
        for k, _ in enumerate(ex.map(ls.one, jobs)):
            if k % 100 == 0:
                print(k, '/', len(jobs), flush=True)
    print('done', flush=True)


def vocab():
    """Word frequencies from the Oyez summaries already on the site (clean modern prose), to repair lost ligatures."""
    import re
    v = collections.Counter()
    for f in glob.glob(cs.OYEZ + '/*.json'):
        d = json.load(open(f, encoding='utf-8'))
        for k in ('facts_of_the_case', 'question', 'conclusion'):
            v.update(w.lower() for w in re.findall(r"[A-Za-z]{3,}", re.sub(r'<[^>]+>', ' ', d.get(k) or '')))
    return v


AMBIG = {'fled': 'filed', 'fles': 'files', 'fling': 'filing', 'flings': 'filings'}


def fix_lig(t, V):
    """The LoC text layer of modern volumes drops the i of the fi/ffi ligatures ("frst", "offcials", "fled"). Put it back
    where the word is not a word but exactly one insertion after an f makes one; where the text shows the loss, also fix
    the few real words it collides with ("fled" for "filed")."""
    import re
    n = [0]

    def word(m):
        w = m.group(0)
        if w.lower() in V or 'f' not in w.lower() or w.isupper():
            return w
        best = None
        for i, ch in enumerate(w):
            if ch.lower() != 'f':
                continue
            for ins in ('i', 'l', 'fi', 'fl', 'ffi', 'ffl'):
                c = w[:i + 1] + ins + w[i + 1:]
                if V.get(c.lower(), 0) >= 3 and (best is None or V[c.lower()] > V[best.lower()]):
                    best = c
        if best:
            n[0] += 1
            return best
        return w
    t = re.sub(r"[A-Za-z]{3,}", word, t)
    if n[0] >= 2:
        t = re.sub(r"\b(?:fled|fles|fling|flings)\b", lambda m: AMBIG[m.group(0)], t)
        t = re.sub(r"\bFled\b", "Filed", t)
    t = re.sub(r"(?<=\d)\ufffd(?=\d)", "\u2013", t).replace("\ufffd", "")
    return t


def build():
    D, cc = cases()
    V = vocab()
    out = {}
    for c in cc:
        f = f"{CACHE}/{c['id'].replace('/', '_')}.txt"
        if not os.path.exists(f):
            continue
        raw = open(f, encoding='utf-8', errors='replace').read()
        t = cs.strip_footnotes(raw)
        for parse in (cs.loc_parse, cs.loc_parse2, cs.loc_parse3):
            h = cs.tidy(cs.polish(parse(raw if parse is cs.loc_parse3 else t, c)))
            # a real syllabus only: at least 200 characters (short orders are not shown beside a full Oyez summary)
            if h and len(h) >= 200 and not cs.garbled(h, 8 if len(h) > 300 else 3):
                h = fix_lig(h, V)
                out[c['id']] = {'h': h, 'cite': c.get('cit'), 'src': 'loc'}
                break
    by = collections.defaultdict(dict)
    for cid, r in out.items():
        by[str(int(D.by_id[cid]['y']) // 10 * 10)][cid] = r
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(f'{OUT}/*.js'):
        os.remove(f)
    for d, rr in by.items():
        open(f'{OUT}/{d}.js', 'w', encoding='utf-8').write('window.SYL_HEADNOTES=window.SYL_HEADNOTES||{};Object.assign(window.SYL_HEADNOTES,' +
                                                            json.dumps(rr, ensure_ascii=False, separators=(',', ':')) + ');')
    open('docs/data/syllabi-index.js', 'w', encoding='utf-8').write('window.SYLLABI_INDEX=' + json.dumps(sorted(by)) + ';')
    print(len(out), 'cases with both an Oyez summary and a syllabus;', {d: len(r) for d, r in sorted(by.items())})


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'build'
    if cmd == 'fetch':
        fetch(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        build()
