#!/usr/bin/env python3
"""Decisions of the Pennsylvania Environmental Hearing Board, for #/code/state-agency/paehb (docs/app-agency-text.js).

Source: the Board's own bound volumes since 1972 (ehb.pa.gov/opinion-and-adjudication-volumes) and its slip opinions since the last
volume. robots.txt allows all of it and says its content may be used for search and by AI systems. Decisions of a state tribunal
are government edicts, free to reuse; the volumes' covers, forewords and tables are left out.

    python scripts/pa_ehb.py --fetch [--minutes 240]   # the words of each volume, forty pages at a time -> data/raw/agency/paehb/
Runs weekly on GitHub (.github/workflows/pa-ehb.yml). Needs poppler and tesseract: most volumes are pictures of pages. The PDFs are
not kept, only their words.
"""
import datetime, gzip, html, json, multiprocessing, os, re, subprocess, sys, tempfile, time, urllib.parse

from build_bia import squash
from or_luba import get, lift

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'paehb')
SITE = 'https://ehb.pa.gov/'
VOLUMES, SLIPS = SITE + 'opinion-and-adjudication-volumes', SITE + '2024-slip-opinions'
STEP = 40


def fetch():
    end = time.time() + 60 * (int(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 240)
    os.makedirs(os.path.join(RAW, 'words'), exist_ok=True)
    links = lambda t: re.findall(r'<a [^>]*href="([^"]+/_files/ugd/[^"]+\.pdf)"[^>]*>(.*?)</a>', html.unescape(t), re.S)
    clean = lambda s: squash(re.sub(r'<[^>]+>', ' ', s))
    vols = {}
    for a, t in links(get(VOLUMES).decode('utf-8', 'replace')):
        m = re.match(r'(\d{4})-Vol (\d)(?: & \d)? \(pp\. ?(\d+)-(\d+)\)', clean(t))
        if m:
            vols[f'{m[1]}-{m[2]}'] = {'url': a, 'first': int(m[3]), 'last': int(m[4])}
        else:
            print('left out:', clean(t), a, flush=True)
    print(len(vols), 'volumes', flush=True)
    if len(vols) < 100:
        raise SystemExit('fewer volumes than expected: stopping')
    page = get(SLIPS).decode('utf-8', 'replace')
    with open(os.path.join(RAW, 'slips.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    p = os.path.join(RAW, 'volumes.json')
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for k, v in vols.items():
        if old.get(k, {}).get('url') == v['url']:
            v['pages'] = old[k].get('pages', 0)
    slips = {}
    for a, t in links(page):
        slips['s-' + re.sub(r'\W', '', urllib.parse.urlparse(a).path.rsplit('/', 1)[1][:-4])] = {'url': a, 'name': clean(t)}

    def save():
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({**vols, **slips}, f, ensure_ascii=False, indent=0)
    save()
    with multiprocessing.Pool() as pool, tempfile.TemporaryDirectory() as tmp:
        for k, v in [*slips.items(), *sorted(vols.items(), reverse=True)]:     # the newest first
            if v.get('pages') and all(os.path.exists(piece(k, n)) for n in range(1, v['pages'] + 1, STEP)) or 'name' in v and os.path.exists(piece(k, 1)):
                continue
            if time.time() > end:
                print('time is up; run again to go on', flush=True)
                break
            b = get(v['url'])
            if b[:1024].find(b'%PDF') < 0:
                print('NO PDF', k, v['url'], flush=True)
                continue
            q = os.path.join(tmp, k + '.pdf')
            with open(q, 'wb') as f:
                f.write(b)
            v['pages'] = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', q], capture_output=True).stdout.decode('utf-8', 'replace')).group(1))
            save()
            todo = [(q, n, min(n + STEP - 1, v['pages']), piece(k, n), end) for n in range(1, v['pages'] + 1, STEP) if not os.path.exists(piece(k, n))]
            pool.map(keep, todo, 1)
            os.remove(q)
            print(k, v['pages'], 'pages', flush=True)
    with open(os.path.join(RAW, 'got.txt'), 'w') as f:
        f.write(datetime.date.today().isoformat())


piece = lambda k, n: os.path.join(RAW, 'words', f'{k}.{n:04d}.json.gz')


def keep(job):
    q, a, b, out, end = job
    if time.time() > end + 600:
        return
    try:
        scan, pages = lift(q, (a, b))
    except Exception as e:
        print('cannot read', os.path.basename(out), type(e).__name__, str(e)[:100], flush=True)
        return
    with gzip.open(out + '.part', 'wt', encoding='utf-8') as f:
        json.dump({'scan': scan, 'pages': pages}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.part', out)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
