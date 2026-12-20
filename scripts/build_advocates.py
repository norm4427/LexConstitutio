"""Build docs/data/advocates-index.js and sharded docs/data/advocates/<xx>.js from oral argument transcripts.

Reads docs/data/argstats/*.js (built by scripts/build_argument_analysis.py, October Term 2004 on),
docs/data/scotus.js (case names, citations, dates, summaries/holdings), docs/data/votes.js (vote splits),
and docs/data/docket.js (pending status). If run on the PC with SCDB data present, it can be extended to
attach partyWinning/caseDisposition directly; otherwise outcomes reflect only verified public vote splits
and explicit disposition wording in the case record (never guessed).

    python scripts/build_advocates.py
"""
import collections, glob, json, os, re, unicodedata

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'docs', 'data')
OUT_INDEX = os.path.join(D, 'advocates-index.js')
OUT_DIR = os.path.join(D, 'advocates')
SHARDS = 32


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_argstats(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('{', s.index('||{}') + 4):].rstrip().rstrip(');'))


def slugify(name):
    s = re.sub(r'^\s*(?:by|general|mr\.?|ms\.?|mrs\.?|miss|dr\.?|prof\.?|hon\.?)\s+', '', str(name or ''), flags=re.I)
    s = unicodedata.normalize('NFD', s.lower())
    s = re.sub(r'[\u0300-\u036f]', '', s)
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s


def fnv_shard(slug):
    h = 0x811c9dc5
    for b in slug.encode('utf-8'):
        h ^= b
        h = (h * 0x01000193) & 0xffffffff
    return '%02x' % (h % SHARDS)


def parse_minutes(st, en):
    if not st or not en:
        return None
    try:
        m1 = int(st[:2]) * 60 + int(st[3:5])
        m2 = int(en[:2]) * 60 + int(en[3:5])
        d = m2 - m1
        return d if 0 < d < 400 else None
    except Exception:
        return None


DISP_RE = re.compile(
    r'\b(reversed and remanded|vacated and remanded|affirmed in part|reversed in part|reversed|vacated|affirmed|dismissed)\b',
    re.I,
)


def extract_disposition(c):
    if not c:
        return ''
    # Only trust explicit trailing/holding disposition language; never guess who won.
    txt = ' '.join(x for x in [c.get('ds') or '', c.get('h') or ''] if x)
    # Match phrases clearly tied to the judgment/lower court
    m = re.search(
        r'(?:and|judgment|court|decision|ruling|case)\s+(?:is\s+|was\s+)?(reversed and remanded|vacated and remanded|affirmed in part|reversed in part|reversed|vacated|affirmed|dismissed)\b',
        txt, re.I,
    )
    if m:
        return m.group(1).capitalize()
    return ''


def main():
    sc = load_js(os.path.join(D, 'scotus.js'))
    cases = {c['id']: c for c in sc.get('cases') or []}

    votes = {}
    vp = os.path.join(D, 'votes.js')
    if os.path.exists(vp):
        v = load_js(vp)
        votes = v.get('c') or {}

    pending = set()
    dp = os.path.join(D, 'docket.js')
    if os.path.exists(dp):
        dk = load_js(dp)
        for c in dk.get('cases') or []:
            if c.get('id') and not (cases.get(c['id']) or {}).get('dec'):
                pending.add(c['id'])
            if c.get('id') and c['id'] not in cases:
                cases[c['id']] = c

    # Merge exact same normalized slug (preserves the most frequent transcript spelling)
    names = collections.defaultdict(collections.Counter)
    entries = collections.defaultdict(list)   # slug -> list of case dicts

    files = sorted(glob.glob(os.path.join(D, 'argstats', '*.js')))
    for fp in files:
        term = os.path.splitext(os.path.basename(fp))[0]
        data = load_argstats(fp)
        for cid, sessions in data.items():
            c = cases.get(cid) or {}
            v = votes.get(cid)
            vote_str = ('%d–%d' % (v[0], v[1])) if v and len(v) >= 2 and (v[0] or v[1]) else ''
            disp = 'Pending' if cid in pending else extract_disposition(c)
            outcome = (' · '.join(x for x in [disp, vote_str] if x)) if (disp or vote_str) else ''
            for sess in sessions or []:
                sp = sess.get('sp') or []
                segs = sess.get('a') or []
                if not segs:
                    continue
                dur = parse_minutes(sess.get('st'), sess.get('en'))
                # Compute total advocate page span in this session for proportional lectern time estimate
                p_spans = [max(1, (s[4] - s[3] + 1)) for s in segs if len(s) >= 5 and s[4] >= s[3]]
                tot_span = sum(p_spans) or 1
                by_adv = {}
                for s in segs:
                    si, side, role, p0, p1, words, jturns = (list(s) + [0] * 7)[:7]
                    if si >= len(sp) or not str(sp[si]).startswith('A:'):
                        continue
                    raw_name = str(sp[si])[2:].strip()
                    raw_name = re.sub(r'\s+', ' ', raw_name)
                    slug = slugify(raw_name)
                    if not slug:
                        continue
                    names[slug][raw_name] += 1
                    span = max(1, (p1 - p0 + 1)) if p1 >= p0 else 1
                    est_min = (dur * span / tot_span) if dur else 0.0
                    rec = by_adv.get(slug)
                    if not rec:
                        rec = {
                            'id': cid,
                            't': term,
                            'n': c.get('n') or cid,
                            'cit': c.get('cit') or '',
                            'dt': sess.get('dt') or c.get('dec') or '',
                            'side': side if side in (0, 1) else -1,
                            'reb': 0,
                            'p': [],
                            'w': 0,
                            'jt': 0,
                            'min': 0.0,
                            'out': outcome,
                            'pdf': sess.get('f') or '',
                        }
                        by_adv[slug] = rec
                    if role == 'r':
                        rec['reb'] = 1
                    elif rec['side'] == -1 and side in (0, 1):
                        rec['side'] = side
                    rec['p'].append([p0, p1])
                    rec['w'] += int(words or 0)
                    rec['jt'] += int(jturns or 0)
                    rec['min'] += est_min
                for slug, rec in by_adv.items():
                    rec['min'] = round(rec['min'], 1)
                    entries[slug].append(rec)

    # Sort each advocate's appearances newest first and build summary index + shards
    os.makedirs(OUT_DIR, exist_ok=True)
    shards = collections.defaultdict(dict)
    index = []
    for slug, recs in entries.items():
        recs.sort(key=lambda r: (r['dt'] or r['t'], r['id']), reverse=True)
        disp_name = names[slug].most_common(1)[0][0]
        terms = sorted({int(r['t']) for r in recs if r['t'].isdigit()})
        tot_w = sum(r['w'] for r in recs)
        tot_min = round(sum(r['min'] for r in recs), 1)
        tot_jt = sum(r['jt'] for r in recs)
        n_pet = sum(1 for r in recs if r['side'] == 0)
        n_res = sum(1 for r in recs if r['side'] == 1)
        sh = fnv_shard(slug)
        shards[sh][slug] = {
            'name': disp_name,
            'n': len(recs),
            't0': terms[0] if terms else 0,
            't1': terms[-1] if terms else 0,
            'w': tot_w,
            'min': tot_min,
            'jt': tot_jt,
            'pet': n_pet,
            'res': n_res,
            'cases': [
                [r['id'], r['n'], r['cit'], r['dt'], r['t'], r['side'], r['reb'], r['p'], r['w'], r['jt'], r['min'], r['out'], r['pdf']]
                for r in recs
            ],
        }
        index.append([slug, disp_name, len(recs), terms[0] if terms else 0, terms[-1] if terms else 0, tot_min, tot_w, sh])

    index.sort(key=lambda x: (-x[2], x[1].lower()))
    idx_str = 'window.ADVOCATES_INDEX=' + json.dumps(
        {'built': __import__('time').strftime('%Y-%m-%d'), 'n': len(index), 'shards': SHARDS, 'list': index},
        ensure_ascii=False, separators=(',', ':'),
    ) + ';'
    open(OUT_INDEX, 'w', encoding='utf-8').write(idx_str)

    # Clear old shards and write new ones
    for f in os.listdir(OUT_DIR):
        if re.match(r'^[0-9a-f]{2}\.js$', f):
            os.remove(os.path.join(OUT_DIR, f))
    tot_sh = 0
    for sh, data in sorted(shards.items()):
        s = 'window.ADVOCATES_S=window.ADVOCATES_S||{};window.ADVOCATES_S["%s"]=%s;' % (
            sh, json.dumps(data, ensure_ascii=False, separators=(',', ':')),
        )
        open(os.path.join(OUT_DIR, sh + '.js'), 'w', encoding='utf-8').write(s)
        tot_sh += len(s.encode('utf-8'))

    print('advocates: %d; index: %.1f KB; %d shards: %.1f KB total' % (
        len(index), len(idx_str.encode('utf-8')) / 1024, len(shards), tot_sh / 1024,
    ))
    print('top 5:', [(x[0], x[1], x[2], x[5]) for x in index[:5]])


if __name__ == '__main__':
    main()
