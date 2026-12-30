"""Circuit courts, phase 1 (PLANS/circuit-courts.md): CourtListener bulk files -> published federal court of appeals opinions.

No API requests (the CourtListener key's quota belongs to courtlistener_daily.py): only the public quarterly bulk dumps
(Free Law Project, data CC0, opinion text public domain), downloaded with HTTP Range resume into data/raw/cl-bulk/.

  python scripts/circuit_bulk.py download   fetch dockets, clusters and opinions dumps (resumable; ~63 GB)
  python scripts/circuit_bulk.py dockets    dockets dump -> data/raw/circuits/dockets.jsonl (13 courts of appeals only)
  python scripts/circuit_bulk.py clusters   clusters dump -> data/raw/circuits/clusters.jsonl (published, filed >= 2010)
  python scripts/circuit_bulk.py opinions   opinions dump -> data/raw/circuits/op/<court>-<year>.jsonl (text of kept clusters)
  python scripts/circuit_bulk.py all        every filter stage in order, each waiting for its download; complete stages are skipped
Run from the repo root, detached (scripts/local_llm_worker.ps1 starts it); log in data/raw/circuits/bulk.log.
Each stage writes <output>.part and renames it when finished, so a killed stage simply reruns from the start of its dump.
"""
import bz2, csv, io, json, os, shutil, subprocess, sys, threading, time, urllib.request

DATE = '2026-09-30'                      # latest quarterly dump (probe storage.courtlistener.com for newer ones)
BASE = 'https://storage.courtlistener.com/bulk-data/'
RAW = 'data/raw/cl-bulk'
OUT = 'data/raw/circuits'
COURTS = {'ca1', 'ca2', 'ca3', 'ca4', 'ca5', 'ca6', 'ca7', 'ca8', 'ca9', 'ca10', 'ca11', 'cadc', 'cafc'}
FIRST_YEAR = 2010
csv.field_size_limit(2 ** 31 - 1)


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def fname(table):
    return f'{table}-{DATE}.csv.bz2'


def download(table):
    url, path = BASE + fname(table), os.path.join(RAW, fname(table))
    os.makedirs(RAW, exist_ok=True)
    total = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=60).headers['Content-Length'])
    tries = 0
    while True:
        have = os.path.getsize(path) if os.path.exists(path) else 0
        if have >= total:
            log('downloaded', fname(table), total)
            return path
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={have}-', 'User-Agent': 'LexConstitutio-bulk/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r, open(path, 'ab') as f:
                t0, n = time.time(), 0
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
                    n += len(b)
                    if n % (1 << 30) < (1 << 20):
                        log(f'{fname(table)}: {(have + n) / 1e9:.1f}/{total / 1e9:.1f} GB, {n / 1e6 / max(1, time.time() - t0):.1f} MB/s')
            tries = 0
        except Exception as e:                       # timeouts and resets are retried, never skipped
            tries += 1
            log('retry', fname(table), repr(e)[:200])
            time.sleep(min(600, 15 * tries))


def wait_for(table):
    """The filter stages never download: they wait for the `download` process to complete the file."""
    url, path = BASE + fname(table), os.path.join(RAW, fname(table))
    total = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=60).headers['Content-Length'])
    while not (os.path.exists(path) and os.path.getsize(path) >= total):
        time.sleep(300)


def rows(table):
    """CourtListener's dumps are Postgres CSV with backslash escapes (ESCAPE '\\')."""
    f = io.TextIOWrapper(bz2.open(os.path.join(RAW, fname(table)), 'rb'), encoding='utf-8', errors='replace', newline='')
    return csv.DictReader(f, escapechar='\\', doublequote=False)


def ranged(url, w, block=64 << 20):
    """Copy a URL to the file object w, asking again for the rest after a dropped connection (never skipping a byte)."""
    total = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=60).headers['Content-Length'])
    at, tries, mark = 0, 0, time.time()
    while at < total:
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={at}-', 'User-Agent': 'LexConstitutio-bulk/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r:
                if at and r.status != 206:
                    raise OSError('server ignored the range request')
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    w.write(b)
                    at += len(b)
                    tries = 0
                    if time.time() - mark > 300:
                        mark = time.time()
                        log(f'{url.rsplit("/", 1)[1]}: {at / 1e9:.1f}/{total / 1e9:.1f} GB')
        except BrokenPipeError:              # the reader stopped early
            raise
        except Exception as e:
            tries += 1
            if tries > 20:
                raise
            log('retry at', at, repr(e)[:200])
            time.sleep(min(300, 10 * tries))


def records(table, cols, stream=False):
    """Dicts of the named columns only: several times faster than rows(). Uses lbzip2 (all cores) when it is installed.
    stream=True reads the dump from storage.courtlistener.com without keeping a copy (the GitHub Actions build)."""
    path, tool, feed, failed = os.path.join(RAW, fname(table)), shutil.which('lbzip2'), None, []
    if stream:
        proc = subprocess.Popen([tool or 'bzip2', '-dc'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1 << 20)

        def pump():
            try:
                ranged(BASE + fname(table), proc.stdin)
            except Exception as e:
                failed.append(e)
            finally:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
        feed = threading.Thread(target=pump, daemon=True)
        feed.start()
        raw = proc.stdout
    elif tool:
        proc = subprocess.Popen([tool, '-dc', path], stdout=subprocess.PIPE, bufsize=1 << 20)
        raw = proc.stdout
    else:
        proc, raw = None, bz2.open(path, 'rb')
    r = csv.reader(io.TextIOWrapper(raw, encoding='utf-8', errors='replace', newline=''), escapechar='\\', doublequote=False)
    head = next(r)
    ix = [(c, head.index(c)) for c in cols if c in head]
    need = max(i for _, i in ix)
    for x in r:
        if len(x) <= need:                             # cut off in the middle of a row: a damaged download
            if proc:
                proc.kill()
            raise RuntimeError(f'{table}: a row with {len(x)} of {len(head)} columns, so the download was damaged; run it again')
        yield {c: x[i] for c, i in ix}
    if feed:
        feed.join()
    if failed or (proc and proc.wait() != 0):          # a cut-off dump must not pass for a complete one
        raise RuntimeError(f'{table}: dump not read to the end: {failed or proc.returncode}')


def finish(part, n, kept):
    os.replace(part, part[:-5])
    log('done', part[:-5], 'read', n, 'kept', kept)


def stage_dockets():
    out = os.path.join(OUT, 'dockets.jsonl')
    if os.path.exists(out):
        return log('skip (complete)', out)
    wait_for('dockets')
    n = kept = 0
    with open(out + '.part', 'w', encoding='utf-8') as w:
        for r in rows('dockets'):
            n += 1
            if r.get('court_id') in COURTS:
                kept += 1
                w.write(json.dumps({k: r.get(k) for k in ('id', 'court_id', 'docket_number', 'case_name', 'case_name_short',
                        'case_name_full', 'slug', 'appeal_from_str', 'appeal_from_id', 'panel_str', 'date_argued', 'date_filed', 'nature_of_suit', 'cause')},
                        ensure_ascii=False) + '\n')
            if n % 2000000 == 0:
                log('dockets', n, kept)
    finish(out + '.part', n, kept)


def stage_clusters():
    out = os.path.join(OUT, 'clusters.jsonl')
    if os.path.exists(out):
        return log('skip (complete)', out)
    wait_for('opinion-clusters')
    cites = {}                               # cluster id -> reporter citations (small dump; only this stage fetches it)
    download('citations')
    for r in rows('citations'):
        cites.setdefault(r.get('cluster_id'), []).append(f"{r.get('volume')} {r.get('reporter')} {r.get('page')}")
    log('citations', len(cites))
    dk = {}
    for line in open(os.path.join(OUT, 'dockets.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        dk[d['id']] = d
    n = kept = 0
    with open(out + '.part', 'w', encoding='utf-8') as w:
        for r in rows('opinion-clusters'):
            n += 1
            d = dk.get(r.get('docket_id'))
            if d and r.get('precedential_status') == 'Published' and (r.get('date_filed') or '')[:4] >= str(FIRST_YEAR):
                kept += 1
                c = {k: r.get(k) for k in ('id', 'date_filed', 'case_name', 'case_name_short', 'case_name_full', 'judges',
                     'disposition', 'syllabus', 'summary', 'posture', 'history', 'citation_count', 'scdb_id', 'slug', 'attorneys')}
                c['court'], c['docket'], c['docket_number'] = d['court_id'], d['id'], d['docket_number']
                c['appeal_from'] = d.get('appeal_from_str') or ''
                c['panel'], c['argued'] = d.get('panel_str') or '', d.get('date_argued') or ''
                c['cites'] = cites.get(r.get('id'), [])
                w.write(json.dumps(c, ensure_ascii=False) + '\n')
            if n % 2000000 == 0:
                log('clusters', n, kept)
    finish(out + '.part', n, kept)


TEXT_FIELDS = ('html_with_citations', 'html_lawbox', 'html_columbia', 'html_anon_2020', 'xml_harvard', 'html', 'plain_text')


def stage_opinions():
    done = os.path.join(OUT, 'op', 'DONE')
    if os.path.exists(done):
        return log('skip (complete)', done)
    wait_for('opinions')
    cl = {}
    for line in open(os.path.join(OUT, 'clusters.jsonl'), encoding='utf-8'):
        c = json.loads(line)
        cl[c['id']] = (c['court'], c['date_filed'][:4])
    os.makedirs(os.path.join(OUT, 'op'), exist_ok=True)
    files, n, kept = {}, 0, 0
    try:
        for r in rows('opinions'):
            n += 1
            k = cl.get(r.get('cluster_id'))
            if k:
                fld = next((f for f in TEXT_FIELDS if (r.get(f) or '').strip()), None)
                o = {'id': r.get('id'), 'cluster': r.get('cluster_id'), 'type': r.get('type'), 'author': r.get('author_str'),
                     'author_id': r.get('author_id'), 'per_curiam': r.get('per_curiam'), 'joined': r.get('joined_by_str'),
                     'url': r.get('download_url'), 'fmt': fld, 'text': r.get(fld) if fld else ''}
                key = f'{k[0]}-{k[1]}'
                if key not in files:
                    files[key] = open(os.path.join(OUT, 'op', key + '.jsonl.part'), 'w', encoding='utf-8')
                files[key].write(json.dumps(o, ensure_ascii=False) + '\n')
                kept += 1
            if n % 500000 == 0:
                log('opinions', n, kept)
    finally:
        for f in files.values():
            f.close()
    for key in files:
        p = os.path.join(OUT, 'op', key + '.jsonl')
        os.replace(p + '.part', p)
    open(done, 'w').write(f'read {n} kept {kept}\n')
    log('done opinions read', n, 'kept', kept)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd == 'download':
        import threading                        # all three at once; each resumes where it stopped
        ts = [threading.Thread(target=download, args=(t,)) for t in ('dockets', 'opinion-clusters', 'opinions')]
        [t.start() for t in ts]
        [t.join() for t in ts]
        log('finished downloads')
    elif cmd == 'dockets':
        stage_dockets()
    elif cmd == 'clusters':
        stage_clusters()
    elif cmd == 'opinions':
        stage_opinions()
    elif cmd == 'all':
        stage_dockets()
        stage_clusters()
        stage_opinions()
        log('finished all')
