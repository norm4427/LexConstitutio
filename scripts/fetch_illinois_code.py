"""Mirror the Illinois Compiled Statutes from the General Assembly's public file repository (ftp.ilga.gov/ILCS/).

The repository holds one file per section (about 73,000) in Ch <chapter>/Act <act>/ folders. Its robots.txt asks every
bot for a 10-second crawl delay, so a full mirror takes about 8 days; run it detached:

    python scripts/fetch_illinois_code.py           # resumable; cached under data/raw/statecodes/il/ILCS/...

Every request (folder listings included) waits at least 10.5 seconds after the previous one. Timeouts and server
errors are retried with backoff, never skipped. A 403 or 429 stops the job and writes data/raw/statecodes/il/STOPPED.
Create data/raw/statecodes/il/PAUSED to pause it (it checks before each request). Progress goes to il/fetch.log.
"""
import os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'il')
BASE = 'https://ftp.ilga.gov'
DELAY = 10.5
UA = 'LexConstitutio-statutes-mirror/1.0 (public-domain statute text; honors robots crawl-delay)'
_last = [0.0]


def log(msg):
    with open(os.path.join(RAW, 'fetch.log'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + msg + '\n')


def get(path):
    while os.path.exists(os.path.join(RAW, 'PAUSED')):
        time.sleep(60)
    tries = 0
    while True:
        wait = _last[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(BASE + path, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                open(os.path.join(RAW, 'STOPPED'), 'w').write(f'{e.code} on {path}\n')
                log(f'STOP {e.code} {path}')
                sys.exit(1)
            if e.code == 404:
                log(f'404 {path}')
                return None
            err = f'HTTP {e.code}'
        except Exception as e:  # timeout, connection reset: retry
            err = repr(e)[:120]
        tries += 1
        log(f'retry {tries} {path}: {err}')
        time.sleep(min(600, 30 * tries))


def local(path):
    return os.path.join(RAW, *[urllib.parse.unquote(p) for p in path.strip('/').split('/')])


def listing(path):
    """Folder listing, cached as <folder>/.listing so a restart doesn't refetch it."""
    cache = os.path.join(local(path), '.listing')
    if os.path.exists(cache):
        html = open(cache, encoding='utf-8').read()
    else:
        b = get(path)
        if b is None:
            return [], []
        html = b.decode('utf-8', 'replace')
        os.makedirs(local(path), exist_ok=True)
        open(cache, 'w', encoding='utf-8').write(html)
    hrefs = [h for h in re.findall(r'(?i)href="([^"]+)"', html) if h.startswith(path) and h != path]
    return [h for h in hrefs if h.endswith('/')], [h for h in hrefs if not h.endswith('/')]


def main():
    os.makedirs(RAW, exist_ok=True)
    if os.path.exists(os.path.join(RAW, 'STOPPED')):
        print('STOPPED file present; read it and remove it before restarting')
        return
    log('start')
    stack, done, got = ['/ILCS/'], 0, 0
    while stack:
        path = stack.pop(0)
        dirs, files = listing(path)
        stack = dirs + stack            # depth-first, chapter by chapter
        for fp in files:
            dest = local(fp)
            done += 1
            if os.path.exists(dest):
                continue
            b = get(fp)
            if b is None:
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest + '.part', 'wb') as f:
                f.write(b)
            os.replace(dest + '.part', dest)
            got += 1
            if got % 100 == 0:
                log(f'{got} fetched this run; {done} files seen; at {fp}')
    open(os.path.join(RAW, 'DONE'), 'w').write(time.strftime('%Y-%m-%d %H:%M:%S\n'))
    log(f'done: {got} fetched this run, {done} files')


if __name__ == '__main__':
    main()
