"""Fetch the Utah Code and Utah Constitution XML from the Legislature's code API (glen.le.utah.gov) into
data/raw/statecodes/ut/, for build_state_codes.py ut.

Needs UTAH_CODE_TOKEN in .keys.env (a developer token from the Utah Legislature). The token is never printed or saved
outside .keys.env. The Legislature asks that the XML be checked no more than once a day, so a file fetched in the last
24 hours is kept; titles and articles are fetched one at a time with a pause between them.

    python scripts/fetch_utah_code.py            # titles and articles missing or older than a day
    python scripts/fetch_utah_code.py --missing  # only files not yet on disk
"""
import os, re, sys, time, urllib.request, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_keys  # noqa: F401  (loads .keys.env)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw', 'statecodes', 'ut')
TOKEN = os.environ.get('UTAH_CODE_TOKEN', '')
DAY = 24 * 3600


def get(path, tries=4):
    url = f'https://glen.le.utah.gov/{path}/{TOKEN}'
    req = urllib.request.Request(url, headers={'User-Agent': 'LexConstitutio statute indexer'})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                sys.exit(f'{path}: refused ({e.code}); check UTAH_CODE_TOKEN')
            err = f'HTTP {e.code}'
        except Exception as e:  # timeouts and connection errors are retried
            err = str(e).replace(TOKEN, '<token>') if TOKEN else str(e)
        print(f'  {path}: {err}; retry {i + 1}', flush=True)
        time.sleep(30 * (i + 1))
    return None


def roman(r):
    v = {'I': 1, 'V': 5, 'X': 10, 'L': 50}
    n = 0
    for i, ch in enumerate(r):
        n += -v[ch] if i + 1 < len(r) and v[r[i + 1]] > v[ch] else v[ch]
    return n


def fresh(fp):
    return os.path.exists(fp) and os.path.getsize(fp) > 100 and (('--missing' in sys.argv) or time.time() - os.path.getmtime(fp) < DAY)


def save(fp, body):
    tmp = fp + '.part'
    with open(tmp, 'wb') as f:
        f.write(body)
    os.replace(tmp, fp)


def main():
    if not TOKEN:
        sys.exit('Add UTAH_CODE_TOKEN=<token> to .keys.env')
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for kind, lst, tag in (('code', 'list.xml', 'title'), ('const', 'constlist.xml', 'article')):
        fp = os.path.join(OUT, lst)
        if not fresh(fp):
            body = get(f'{kind}/list')
            if not body:
                sys.exit(f'could not fetch the {kind} list')
            save(fp, body)
        xml = open(fp, encoding='latin-1').read()
        for num in re.findall(rf'<{tag} number="([^"]+)"', xml):
            name = re.sub(r'\W+', '_', num)
            ident = num
            if kind == 'const':   # the service names articles "A6" (Arabic numerals)
                m = re.match(r'Article ([IVXL]+)$', num)
                if not m:
                    continue
                ident = f'A{roman(m.group(1))}'
            jobs.append((f'{kind}/{urllib.parse.quote(ident)}', os.path.join(OUT, f'{kind}_{name}.xml')))
    todo = [j for j in jobs if not fresh(j[1])]
    print(f'{len(jobs)} files, {len(todo)} to fetch', flush=True)
    for i, (path, fp) in enumerate(todo, 1):
        t0 = time.time()
        body = get(path)
        if body and len(body) > 100 and body.lstrip().startswith(b'<'):
            save(fp, body)
            print(f'[{i}/{len(todo)}] {path} {len(body):,} bytes, {time.time() - t0:.0f}s', flush=True)
        else:
            print(f'[{i}/{len(todo)}] {path} FAILED', flush=True)
        time.sleep(3)
    print('done', flush=True)


if __name__ == '__main__':
    main()
