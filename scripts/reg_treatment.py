#!/usr/bin/env python3
"""What courts have done to federal regulations: struck down, set aside in part, or upheld.

    python scripts/reg_treatment.py find [--sample DIR]   # passages that may decide a regulation's validity, for reading by hand
    python scripts/reg_treatment.py build                 # checks the hand-read list and writes the site's file

`find` runs in the "Administrative law search" workflow, where every opinion is on disk (artifact admin-cites,
treatment.json). It only gathers: each passage is one where the court's own opinion says "we vacate the rule",
"we hold that 40 C.F.R. § 713.7 is invalid" or the like. Nothing from it is published as it stands.

data/reg_treatment.json is the hand-read list. Each entry names the regulation, the opinion, what the court did, and the
sentence that did it. `build` refuses an entry whose sentence is not in the opinion word for word, or whose regulation is not
in the current CFR, and writes docs/data/reg-treatment.js:
    REG_TREATMENT = {built, rows: [[title, part, [sections], outcome, court, case id, date, name, citation, quotation, note, later]]}
outcome: v struck down or vacated; p in part; u upheld. Tests: python -m unittest tests.test_reg_treatment
"""
import argparse, collections, gzip, json, os, re, sys, time, urllib.error, urllib.request
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import admin_corpus as A                                                      # noqa: E402
LIST = os.path.join(ROOT, 'data', 'reg_treatment.json')
SITE = os.path.join(ROOT, 'docs', 'data', 'reg-treatment.js')
MOVED = os.path.join(ROOT, 'docs', 'data', 'circuit-moved.js')
CIRCUIT_INDEX_DIR = os.path.join(ROOT, 'docs', 'data', 'circuit-index')
R2 = 'https://opinions.lexconstitutio.com/'
_RX_MOVED_TARGET = re.compile(r'^([a-z0-9]+)/(\d{4})/([A-Za-z0-9_.-]+)$')
_MOVED_CACHE = {}
_INDEX_CACHE = {}

IN = r'(?:[^.;]|\.(?!\s+[A-Z“"\d])|\.\s?(?=[CFR]\.|Reg|§|Cir))'          # inside one sentence, over the full stops of a citation
REG = r'(?:[Rr]ules?|[Rr]egulations?|C\. ?F\. ?R\.|Fed\. ?Reg\.)'
ADV = r'(?:,? ?(?:therefore|thus|hereby|also|accordingly|now|must|too|instead|consequently|likewise|here|nonetheless|further|then|will),?){0,3} '
BAD = r'(?:invalid|unlawful|ultra vires|void|unenforceable|exceed(?:s|ed)|contrary to|arbitrary and capricious|inconsistent with|unconstitutional|conflicts? with|manifestly contrary|cannot stand|vacated|set aside)'
GOOD = r'(?:is valid|are valid|a valid|permissible|reasonable (?:interpretation|construction)|lawful|within (?:the|its)|consistent with|upheld|not (?:arbitrary|invalid|unlawful))'
FIND = [
    ('bad', re.compile(r'\b[Ww]e' + ADV + r'(?:vacate|set aside|strike down|invalidate|hold unlawful)\b(?! (?:the |its |and |in part |both )*(?:[\w.’\']+ ){0,4}(?:judgments?|decisions?|orders?|convictions?|sentences?|opinions?)\b)' + IN + r'{0,200}?\b' + REG)),
    ('bad', re.compile(r'\b[Ww]e' + ADV + r'(?:hold|conclude|agree|find|declare|determine)\b' + IN + r'{0,240}?' + REG + IN + r'{0,160}?\b' + BAD)),
    ('bad', re.compile(r'\b(?:[Rr]ule|[Rr]egulation|C\. ?F\. ?R\. ?§+ ?[\d.]+(?: ?\(\w+\))*) (?:is|are)' + ADV + r'?(?:invalid|vacated|set aside|void|ultra vires|unlawful)\b')),
    ('good', re.compile(r'\b[Ww]e' + ADV + r'uphold\b' + IN + r'{0,160}?\b' + REG)),
    ('good', re.compile(r'\b[Ww]e' + ADV + r'(?:hold|conclude|agree|find|determine)\b' + IN + r'{0,200}?' + REG + IN + r'{0,120}?\b' + GOOD)),
]
PARTS = None


def start():
    global PARTS, C
    import build_admin_cites as C
    C.start()
    PARTS = C.PARTS


def passages(text):
    """[(kind, start, end)] of the court's own words on a regulation's validity, bad news first"""
    out = []
    for kind, rx in FIND:
        for m in rx.finditer(text):
            if not any(m.start() < b and a < m.end() for _, a, b in out):
                out.append((kind, *m.span()))
    return out


def one(job):
    path, court, cid, date, name, cite = job
    try:
        with open(path, encoding='utf-8') as f:
            s = f.read()
        if not re.search(r'C\. ?F\. ?R|CFR', s):
            return []
        o = json.loads(s[s.index('"]=') + 3:].rstrip().rstrip(';'))
    except (OSError, ValueError):
        return []
    for kind, text in C.opinion_texts(o):
        if C.bit(kind) != 1:
            continue
        text = text.translate(C.DASH)
        got = passages(text)
        if not got:
            continue
        parts = sorted(((n, k, sorted(secs)[:6]) for k, (n, secs, _) in C.scan_cfr(text, PARTS).items()), reverse=True)[:4]
        if parts:
            return [[court, cid, date, name, cite, parts, [[k, text[max(0, a - 260):a], text[a:b], text[b:b + 260]] for k, a, b in got[:5]]]]
    return []


def find(sample):
    start()
    jobs, _ = C.opinions(sample)
    t0, out = time.time(), []
    with Pool(os.cpu_count() or 2, start) as pool:
        for r in pool.imap_unordered(one, jobs, 100):
            out += r
    out.sort(key=lambda r: (all(x[0] != 'bad' for x in r[6]), -r[5][0][0]))
    d = os.path.join(C.A.RAW, 'out')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'treatment.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{len(jobs)} opinions, {len(out)} with a passage {collections.Counter(r[6][0][0] for r in out)}; {time.time() - t0:.0f}s')


# ---------------------------------------------------------------- the hand-read list
def plain(s):
    """the words alone: scans and web copies differ in spacing, dashes and quotation marks"""
    s = re.sub(r'\*\d+|[\u00ad]', ' ', s.translate(str.maketrans({'“': '"', '”': '"', '‘': "'", '’': "'", '–': '-', '—': '-', '\xa0': ' '})))
    return re.sub(r'[\s"\']+', '', s).lower()


def sections_of(t, p):
    """the section numbers of a part of the current CFR, as the site shows it; None when there is no such part"""
    try:
        return {x[0] for x in A.js(A.get(f'{A.STAT}cfr/part/{t}/{p}.js').decode('utf-8'))['s']}
    except urllib.error.HTTPError:
        return None


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out and out[k] != v:
            raise ValueError(f'Ambiguous duplicate redirect key {k!r}: {out[k]!r} vs {v!r}')
        out[k] = v
    return out


def load_circuit_moved(path=MOVED):
    """Load and validate the repository's circuit-moved.js redirect map."""
    try:
        mtime = os.path.getmtime(path)
        cached = _MOVED_CACHE.get(path)
        if cached and cached[0] == mtime:
            return cached[1]
        with open(path, encoding='utf-8') as f:
            s = f.read()
        eq = s.index('=')
        data = json.loads(s[eq + 1:].rstrip().rstrip(';'), object_pairs_hook=_no_dup_pairs)
    except (OSError, ValueError) as exc:
        raise ValueError(f'Failed to load circuit redirect map {path}: {exc}') from exc
    if not isinstance(data, dict):
        raise ValueError(f'Malformed circuit redirect map {path}: expected object')
    _MOVED_CACHE[path] = (mtime, data)
    return data


def _load_circuit_shard(shard_path):
    mtime = os.path.getmtime(shard_path)
    cached = _INDEX_CACHE.get(shard_path)
    if cached and cached[0] == mtime:
        return cached[1]
    with open(shard_path, encoding='utf-8') as f:
        s = f.read()
    i = s.index(']=') + 2 if ']=' in s[:80] else s.index('=') + 1
    rows = json.loads(s[i:].rstrip().rstrip(';'))
    if not isinstance(rows, list):
        raise ValueError(f'Malformed circuit-index shard {shard_path}')
    by_id = {str(r['i']): r for r in rows if isinstance(r, dict) and 'i' in r}
    _INDEX_CACHE[shard_path] = (mtime, by_id)
    return by_id


def resolve_opinion_target(court, cid, date, moved=None, index_dir=CIRCUIT_INDEX_DIR):
    """Return the R2 opinion JS URL for (court, cid, date), resolving moved circuit IDs.

    Supreme Court paths are never rewritten via circuit-moved.js. Redirected circuit IDs
    must match a well-formed single-hop canonical target in the same court and year (and
    exist in circuit-index when index_dir is provided), failing closed otherwise.
    """
    if not isinstance(court, str) or not court or not isinstance(cid, str) or not cid:
        raise ValueError(f'Malformed opinion lookup key: court={court!r}, cid={cid!r}')
    if court == 'sc':
        return f'{R2}scotus/op/{cid.replace("/", "_")}.js'
    if not re.match(r'^[a-z0-9]+$', court) or not re.match(r'^[A-Za-z0-9_.-]+$', cid):
        raise ValueError(f'Malformed circuit lookup key: court={court!r}, cid={cid!r}')
    if not isinstance(date, str) or len(date) < 4 or not date[:4].isdigit():
        raise ValueError(f'Malformed opinion date for {court}/{cid}: {date!r}')

    moved_map = load_circuit_moved() if moved is None else moved
    if not isinstance(moved_map, dict):
        raise ValueError('Malformed circuit redirect map: expected dict')

    if cid not in moved_map:
        return f'{R2}circuit/op/{court}/{date[:4]}/{cid}.js'

    target = moved_map[cid]
    if not isinstance(target, str):
        raise ValueError(f'Malformed redirect target for {cid}: {target!r}')
    m = _RX_MOVED_TARGET.match(target)
    if not m:
        raise ValueError(f'Malformed redirect target for {cid}: {target!r}')
    tcourt, tyear, tcid = m.groups()
    if tcourt != court:
        raise ValueError(f'Redirect court mismatch for {cid}: expected {court}, got {tcourt}')
    if tyear != date[:4]:
        raise ValueError(f'Redirect year mismatch for {cid}: expected {date[:4]}, got {tyear}')
    if tcid != cid and tcid in moved_map and moved_map[tcid] != target:
        raise ValueError(f'Ambiguous chained redirect for {cid}: {target} -> {moved_map[tcid]}')

    if index_dir is not None:
        shard_path = os.path.join(index_dir, f'{tcourt}-{tyear}.js')
        if not os.path.isfile(shard_path):
            raise ValueError(f'Missing circuit-index shard for canonical target {target}')
        try:
            by_id = _load_circuit_shard(shard_path)
        except (OSError, ValueError) as exc:
            raise ValueError(f'Failed to read circuit-index shard {shard_path}: {exc}') from exc
        rec = by_id.get(tcid)
        if rec is None:
            raise ValueError(f'Canonical redirect target {target} not found in {shard_path}')
        if len(date) >= 10 and rec.get('d') and rec['d'] != date[:10]:
            raise ValueError(f'Redirect target date mismatch for {target}: expected {date[:10]}, got {rec["d"]}')

    return f'{R2}circuit/op/{tcourt}/{tyear}/{tcid}.js'


def opinion(court, cid, date, moved=None, index_dir=CIRCUIT_INDEX_DIR):
    url = resolve_opinion_target(court, cid, date, moved=moved, index_dir=index_dir)
    b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
    s = (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')
    from build_cfr_links import opinion_texts
    return '\n'.join(t for _, t in opinion_texts(json.loads(s[s.index('"]=') + 3:].rstrip().rstrip(';'))))


def problems(e, text, sections):
    """why an entry can't be published, or []"""
    bad = [f'section {s} is not in the part' for s in e['sections'] if s not in sections] if sections is not None else ['no such part']
    if not isinstance(e.get('outcome'), str) or e['outcome'] not in ('v', 'p', 'u'):
        bad.append('outcome')
    p_text = plain(text)
    at = 0
    for piece in e['quote'].split(' … '):          # an ellipsis stands for words left out, in order, non-overlapping
        p_piece = plain(piece)
        i = p_text.find(p_piece, at) if p_piece else -1
        if i < 0 or len(piece) < 12:
            bad.append('not in the opinion: ' + piece[:60])
            break
        at = i + len(p_piece)
    return bad


def build():
    with open(LIST, encoding='utf-8') as f:
        rows = json.load(f)
    out, wrong = [], 0
    for e in rows:
        bad = problems(e, opinion(e['court'], e['case'], e['date']), sections_of(e['title'], e['part']))
        if bad:
            wrong += 1
            print(e['name'], e['title'], e['part'], bad)
            continue
        out.append([e['title'], e['part'], e['sections'], e['outcome'], e['court'], e['case'], e['date'], e['name'], e['cite'], e['quote'], e.get('note', ''), e.get('later', '')])
    if wrong:
        sys.exit(f'{wrong} entries need another look; nothing written')
    out.sort(key=lambda r: r[6], reverse=True)
    with open(SITE, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.REG_TREATMENT = ' + json.dumps({'built': time.strftime('%Y-%m-%d'), 'rows': out}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(len(out), 'entries', collections.Counter(r[3] for r in out))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['find', 'build'])
    ap.add_argument('--sample')
    a = ap.parse_args()
    find(a.sample) if a.what == 'find' else build()
