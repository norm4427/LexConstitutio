"""Publish the Code of Federal Regulations reader data (#/code/cfr) and upload it to the R2 bucket "statutes" under cfr/.

Input: one gzipped JSON list per part, data/raw/cfr/src/<title>/<part>.json.gz, items ["h", text] (headings),
["p", text], ["row", [cells]] (table rows) and ["note", text]. Codex built these from the GovInfo eCFR bulk XML (public
domain) with scripts/build_cfr.py and scripts/package_cfr.py and pushed them to the orphan branch codex/cfr-data; refresh with
    git archive origin/codex/cfr-data | tar -x -C data/raw/cfr/src
Part and chapter headings come from the eCFR's structure API (www.ecfr.gov/api/versioner/v1, public domain), cached under
data/raw/cfr/structure/.

Output (data/raw/cfr/out, uploaded gzip-encoded to r2:statutes/cfr/, read by docs/app-cfr.js as <script> files, so no CORS rule is needed):
    data/titles.js       window.CFR_TITLES = {ed, titles: [{t, h, parts, secs}]}
    data/t<N>.js         window.CFR_T[N] = [[group label, group heading, [[part, heading, sections, state]]]]; state 0 text, 1 reserved, 2 no text
    part/<N>/<part>.js   window.CFR_P["N/part"] = {h, n: chunks, s: [[section, heading, chunk]]}
    text/<N>/<part>.<i>.js  window.CFR_X["N/part/i"] = [items]  (chunks of about 120 KB, split between sections)

    python scripts/publish_cfr_r2.py            # build and upload
    python scripts/publish_cfr_r2.py --no-upload
"""
import gzip, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'cfr')
SRC, STRUCT, OUT, STAGE = (os.path.join(RAW, x) for x in ('src', 'structure', 'out', 'gz'))
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
API = 'https://www.ecfr.gov/api/versioner/v1/'
CHUNK = 120_000
UA = {'User-Agent': 'LexConstitutio-build/1.0'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def js(path, var, key, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        if key is None:
            f.write(f'window.{var} = {body};\n')
        else:
            f.write(f'window.{var} = window.{var} || {{}}; window.{var}[{json.dumps(key)}] = {body};\n')


def structure(t, date):
    p = os.path.join(STRUCT, f'{t}.json')
    if not os.path.exists(p):
        os.makedirs(STRUCT, exist_ok=True)
        data = get(f'{API}structure/{date}/title-{t}.json')
        with open(p, 'wb') as f:
            f.write(data)
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def clean(s):
    return re.sub(r'\s+', ' ', (s or '').strip())


def outline(node):
    """[[group label, heading, [[part, heading, reserved]]]] from chapter/subchapter nodes (parts in reading order)."""
    groups = []

    def walk(n, trail):
        if n.get('type') == 'part':
            key = tuple(trail)
            if not groups or groups[-1][0] != key:
                groups.append([key, []])
            groups[-1][1].append([n['identifier'], clean(n.get('label_description')), 0, 1 if n.get('reserved') else 0])
            return
        here = trail + [(clean(n.get('label_level')), clean(n.get('label_description')))] if n.get('type') in ('chapter', 'subchapter', 'subtitle') else trail
        for c in n.get('children') or []:
            walk(c, here)

    walk(node, [])
    res = []
    for key, parts in groups:
        lab = ', '.join(a for a, _ in key)
        hd = key[-1][1] if key else ''
        if len(key) > 1:
            hd = ' · '.join(b for _, b in key if b)
        res.append([lab, hd, parts])
    return res


SEC = re.compile(r'^§§?\s*([0-9A-Za-z.\-]+?)[.,]?(?:\s|$)')
NOSEC = lambda p: re.compile(rf'^({re.escape(p)}\.[0-9][0-9A-Za-z.\-]*?)[.,]?\s')   # Title 48 (FAR) headings carry no §


def build_part(t, p, items):
    """Split into chunks at section headings; return meta."""
    secs, chunks, cur, size = [], [], [], 0
    for it in items:
        m = (SEC.match(it[1]) or NOSEC(p).match(it[1])) if it[0] == 'h' and isinstance(it[1], str) else None
        if m and cur and size > CHUNK:
            chunks.append(cur); cur, size = [], 0
        if m:
            secs.append([m.group(1).rstrip('.'), clean(it[1][m.end():]) if m.end() < len(it[1]) else '', len(chunks)])
        cur.append(it)
        size += len(json.dumps(it, ensure_ascii=False))
    if cur or not chunks:
        chunks.append(cur)
    for i, c in enumerate(chunks):
        js(os.path.join(OUT, 'text', t, f'{p}.{i}.js'), 'CFR_X', f'{t}/{p}/{i}', c)
    return {'n': len(chunks), 's': secs}


def upload():
    n = 0
    for d, _, files in os.walk(OUT):
        for fn in files:
            a = os.path.join(d, fn)
            b = os.path.join(STAGE, os.path.relpath(a, OUT))
            if os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            with open(a, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            with open(b, 'wb') as f:
                f.write(data)
            n += 1
    print(f'{n} files gzipped', flush=True)
    subprocess.run([RCLONE, 'copy', STAGE, 'r2:statutes/cfr/', '--include', '*.js', '--checksum',
                    '--s3-no-check-bucket', '--transfers', '32', '--checkers', '32',
                    '--header-upload', 'Content-Encoding: gzip',
                    '--header-upload', 'Content-Type: application/javascript; charset=utf-8'], check=True)


def main():
    meta = json.loads(get(API + 'titles.json'))
    ed = max(x.get('up_to_date_as_of') or '' for x in meta['titles'])
    names = {str(x['number']): x['name'] for x in meta['titles']}
    asof = {str(x['number']): x.get('up_to_date_as_of') or ed for x in meta['titles']}
    titles, missing, extra = [], 0, 0
    for t in sorted(os.listdir(SRC), key=int):
        st = structure(t, asof.get(t, ed))
        groups = outline(st)
        have = {fn[:-8] for fn in os.listdir(os.path.join(SRC, t)) if fn.endswith('.json.gz')}
        listed = set()
        nsec = 0
        for g in groups:
            for row in g[2]:
                pid = row[0]
                listed.add(pid)
                row[1] = re.sub(r'<[^>]+>', ' ', row[1]).replace('] ]', ']').strip()
                if pid not in have:
                    alt = pid.split('-')[0] if re.match(r'^\d+-\d+$', pid) else ('note-1' if pid.startswith('ECFR') else '')
                    if alt in have and alt not in listed:   # outline range "1240-1259" whose text is filed as "1240"; a note filed as note-1
                        pid = row[0] = alt; listed.add(alt)
                if pid not in have and ('[Reserved]' in row[1] or pid.startswith('S ')):
                    row[3] = 1; continue
                if pid not in have:
                    row[3] = row[3] or 2; missing += not row[3] == 1
                    continue
                with gzip.open(os.path.join(SRC, t, pid + '.json.gz')) as f:
                    items = json.load(f)
                if not items:
                    row[3] = 1
                    continue
                m = build_part(t, pid, items)
                m['h'] = row[1]
                js(os.path.join(OUT, 'part', t, pid + '.js'), 'CFR_P', f'{t}/{pid}', m)
                row[2], row[3] = len(m['s']), 0
                nsec += len(m['s'])
        for pid in sorted(have - listed):   # parts in the text but not in the eCFR outline: keep them, unheaded
            with gzip.open(os.path.join(SRC, t, pid + '.json.gz')) as f:
                items = json.load(f)
            if not any(x[0] == 'p' for x in items):
                continue
            extra += 1
            m = build_part(t, pid, items); m['h'] = ''
            js(os.path.join(OUT, 'part', t, pid + '.js'), 'CFR_P', f'{t}/{pid}', m)
            groups.append(['Other parts', '', [[pid, '', len(m['s']), 0]]])
        js(os.path.join(OUT, 'data', f't{t}.js'), 'CFR_T', t, groups)
        nparts = sum(1 for g in groups for r in g[2] if r[3] == 0)
        titles.append({'t': t, 'h': names.get(t, ''), 'parts': nparts, 'secs': nsec})
        print(f'title {t}: {nparts} parts, {nsec} sections', flush=True)
    js(os.path.join(OUT, 'data', 'titles.js'), 'CFR_TITLES', None, {'ed': ed, 'titles': titles})
    print(f'{len(titles)} titles; {missing} outline parts without text; {extra} text parts not in the outline')
    if '--no-upload' not in sys.argv:
        upload()


if __name__ == '__main__':
    main()
