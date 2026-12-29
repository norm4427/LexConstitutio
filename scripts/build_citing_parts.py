"""Which opinion in a later Supreme Court decision cites a case: the Court's, a concurrence or a dissent.
Feeds the "Opinion" filter on a case page's citing list (docs/app-citator.js).

Reads the citing lists (docs/data/citator/<year>.js, build_citator.py) and the opinion text the site shows (docs/data/op/ and the
R2 mirror, docs/data/op-index.js), and looks in each opinion of the citing decision for the cited case's U.S. Reports cite
(or its old reporter: 1 Cranch 137) and for its first party's name when no other case in that citing list shares it.

Writes docs/data/citator-parts/<year of the cited case>.js: CITATOR_PARTS[case id] = {citing id: letters}, letters among
  m the opinion of the Court (or a plurality), c a concurrence, d a dissent, x partly each
A pair is left out when the text is not on the site or the cite is not found in it, so the page can say "not known".

Run: python scripts/build_citing_parts.py [cache folder]      (run it after build_citator.py; about 5 minutes the first time)
"""
import collections, concurrent.futures, gzip, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from citator_evidence import audit
from build_citator import cite_hits, site_cites, party_key, HEAD, SEPARATE

ROOT = os.path.join(os.path.dirname(__file__), '..')
DATA = os.path.join(ROOT, 'docs', 'data')
CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'raw', 'op_cache')
KIND = {'majority': 'm', 'plurality': 'm', 'percuriam': 'm', 'concurrence': 'c', 'dissent': 'd', 'part': 'x'}


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def js(path):
    return json.loads(read(path).split('=', 1)[1].rstrip().rstrip(';'))


def fetch(url, out):
    if os.path.exists(out):
        return
    for i in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'lexbuild', 'Accept-Encoding': 'gzip'}), timeout=60).read()
            if b[:2] == b'\x1f\x8b':
                b = gzip.decompress(b)
            with open(out + '.part', 'wb') as f:
                f.write(b)
            os.replace(out + '.part', out)
            return
        except Exception as e:
            if i == 3:
                print('  not read:', url.rsplit('/', 1)[1], e)
            time.sleep(1 + i)


def parts(path):
    """[(letter, text)] of one opinion file; a separate opinion left inside the Court's text is cut off as unknown."""
    t = read(path)
    d = json.loads(re.search(r'\]\s*=\s*(\{.*\})\s*;?\s*$', t, re.S).group(1))
    out = []
    for o in d.get('ops') or []:
        k = KIND.get(o.get('k'), '?')
        paras = [p[0] for p in o.get('p') or []] + [q[0] for n in o.get('fn') or [] for q in n[1]]
        text = '\n'.join(paras)
        if k == 'c' and re.search(r'dissenting in part|dissent(?:s|ing) in part', str(o.get('a')) + ' ' + text[:400], re.I):
            k = 'x'
        if k == 'm':
            h, s = HEAD.search(text), SEPARATE.search(text)
            cut = min([m.start() for m in (h, s) if m] or [len(text)])
            out.append(('m', text[:cut]))
            if cut < len(text):
                out.append(('?', text[cut:]))
        else:
            out.append((k, text))
    return out


def main():
    ix = js(os.path.join(DATA, 'op-index.js'))
    local, r2 = set(ix['ids']), set(ix['r2'])
    cases = js(os.path.join(DATA, 'scotus.js'))
    cases = cases if isinstance(cases, list) else cases.get('cases')
    byid = {c['id']: c for c in cases}
    names = site_cites(cases)
    lists, by_citing = {}, collections.defaultdict(list)
    for fn in sorted(os.listdir(os.path.join(DATA, 'citator'))):
        s = read(os.path.join(DATA, 'citator', fn))
        lists[fn] = json.loads(s[s.index('CITATOR,') + 8:].rstrip().rstrip(';').rstrip(')'))
        for tid, rec in lists[fn].items():
            for r in rec.get('l', []):
                by_citing[r[0]].append(tid)
    os.makedirs(CACHE, exist_ok=True)
    want = [i for i in by_citing if i in r2 and i not in local]
    print(f'{len(by_citing)} citing decisions, {sum(i in local or i in r2 for i in by_citing)} with text here', flush=True)
    with concurrent.futures.ThreadPoolExecutor(24) as ex:
        list(ex.map(lambda i: fetch(ix['base'] + i.replace('/', '_') + '.js', os.path.join(CACHE, i.replace('/', '_') + '.js')), want))
    found = collections.defaultdict(dict)
    pairs = known = 0
    for cid, targets in by_citing.items():
        pairs += len(targets)
        p = os.path.join(DATA, 'op', cid.replace('/', '_') + '.js') if cid in local else os.path.join(CACHE, cid.replace('/', '_') + '.js')
        if not os.path.exists(p):
            continue
        ps = parts(p)
        cites = {}
        for tid in targets:
            for x in names.get(tid, []):
                cites[x] = tid
        keys = {tid: party_key(byid[tid]['n']) for tid in targets if tid in byid}
        shared = collections.Counter(k for k in keys.values() if k)
        got = collections.defaultdict(set)
        for k, text in ps:
            for _, _, ck in cite_hits(text):
                if ck in cites:
                    got[cites[ck]].add(k)
        for tid, key in keys.items():   # later mentions by name, only once the full cite is in the decision
            if tid in got and key and shared[key] == 1 and len(key) >= 5:
                rx = re.compile(r'\b' + re.escape(key) + r"\b(?=,? (?:supra|at \d|\d+ U\. ?S)|\s+v\.)")
                for k, text in ps:
                    if k not in got[tid] and rx.search(text):
                        got[tid].add(k)
        for tid, s in got.items():
            if '?' in s and not s - {'?'}:
                continue
            if '?' in s:
                s = s - {'?'}
            found[tid][cid] = ''.join(k for k in 'mcdx' if k in s)
            known += 1
    out = os.path.join(DATA, 'citator-parts')
    os.makedirs(out, exist_ok=True)
    keep = set()
    for fn, recs in lists.items():
        d = {t: found[t] for t in recs if t in found}
        if d:
            keep.add(fn)
            with open(os.path.join(out, fn), 'w', encoding='utf-8', newline='\n') as f:
                f.write('window.CITATOR_PARTS=window.CITATOR_PARTS||{};Object.assign(window.CITATOR_PARTS,' + json.dumps(d, separators=(',', ':')) + ');\n')
    for fn in os.listdir(out):
        if fn not in keep:
            os.remove(os.path.join(out, fn))
    _, withheld = audit(write=True)
    print(f'{len(withheld)} separate-opinion conflicts withheld. Run build_citator_extras.py next.')
    c = collections.Counter(v for t in found.values() for v in t.values())
    print(f'{known} of {pairs} listed citations placed;', dict(c.most_common(8)))


if __name__ == '__main__':
    main()
