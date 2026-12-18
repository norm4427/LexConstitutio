"""Arizona Revised Statutes from the Legislature's own pages (azleg.gov), to replace the volunteer-mirror text now on the site.

RETIRED Dec 18, 2026 (Jack): the site's Arizona text now comes from AZLex (scripts/azlex_adapter.py), which already holds
azleg.gov's 2026 compilation. Kept for reference; worker item 30 no longer starts it.

  python scripts/fetch_arizona_code.py            resume the crawl (runs until every section is saved; restartable)
  python scripts/fetch_arizona_code.py --status   counts only

Rules (Jack, Dec 17, 2026): robots.txt allows /arsDetail/ and /ars/ and asks for a 120-second crawl delay, so one request every
121 seconds, one worker, with a user agent that names the site. Python's default user agent is refused (HTTP 403); an
identifying one is served. Any 403, 429 or a robots.txt change that disallows /ars/ stops the crawl (flag file STOPPED with the
reason); never work around it. About 25,000 sections: roughly five weeks.

Order: the titles the 50-state maps use first (12 courts, 13 criminal, 36 health, 41 state government, 44 trade, 16 elections,
15 education), then the rest. Cache: data/raw/statecodes/az/<title>/<file>.htm and titles/<n>.html, manifest.jsonl
(url, path, bytes, sha256, time). Started by scripts/local_llm_worker.ps1 (item 28). When DONE exists, a session adds an
official-text adapter and rebuilds az (build_state_codes.py az, state_constitutions.py az).
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'raw' / 'statecodes' / 'az'
UA = 'LexConstitutio-research/1.0 (+https://lexconstitutio.com)'
BASE = 'https://www.azleg.gov'
DELAY = 121
FIRST = ['12', '13', '36', '41', '44', '16', '15']
_last = [0.0]


def stop(reason):
    (OUT / 'STOPPED').write_text(reason + '\n', encoding='utf-8')
    print('STOPPED:', reason, flush=True)
    sys.exit(0)


def get(url):
    wait = _last[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                _last[0] = time.time()
                return r.read()
        except urllib.error.HTTPError as e:
            _last[0] = time.time()
            if e.code in (401, 403, 429):
                stop(f'HTTP {e.code} for {url} at {time.strftime("%Y-%m-%d %H:%M")}')
            if e.code == 404:
                return None
            time.sleep(DELAY * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            _last[0] = time.time()
            time.sleep(DELAY * (attempt + 1))
    return None


def save(url, path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    with open(OUT / 'manifest.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps({'url': url, 'path': str(path.relative_to(OUT)).replace('\\', '/'), 'bytes': len(data),
                            'sha256': hashlib.sha256(data).hexdigest(), 'time': time.strftime('%Y-%m-%dT%H:%M:%S')}) + '\n')


def robots_ok():
    data = get(BASE + '/robots.txt') or b''
    txt = data.decode('utf-8', 'replace')
    block = txt.split('User-agent: *', 1)[-1]
    for line in block.splitlines():
        m = re.match(r'(?i)disallow:\s*(\S+)', line.strip())
        if m and ('/ars/'.startswith(m.group(1)) or '/arsdetail'.startswith(m.group(1).lower())):
            return False
        m = re.match(r'(?i)crawl-delay:\s*(\d+)', line.strip())
        if m and int(m.group(1)) > DELAY:
            return False
    return True


def titles():
    p = OUT / 'titles' / 'index.html'
    if not p.exists():
        data = get(BASE + '/arstitle/')
        if not data:
            stop('title list unavailable')
        save(BASE + '/arstitle/', p, data)
    nums = re.findall(r'arsDetail\?title=([\d.]+)"', p.read_text(encoding='utf-8', errors='replace'))
    nums = list(dict.fromkeys(nums))
    return FIRST + [n for n in nums if n not in FIRST]


def sections(t):
    p = OUT / 'titles' / f'{t}.html'
    if not p.exists():
        url = f'{BASE}/arsDetail/?title={t}'
        data = get(url)
        if not data:
            return []
        save(url, p, data)
    html = p.read_text(encoding='utf-8', errors='replace')
    return list(dict.fromkeys(re.findall(r'docName=(https://www\.azleg\.gov/ars/[\d.]+/[\w.-]+\.htm)', html)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / 'STOPPED').exists():
        print('stopped earlier:', (OUT / 'STOPPED').read_text().strip())
        return
    todo = done = missing = 0
    status = '--status' in sys.argv
    if not status and not robots_ok():
        stop('robots.txt now disallows /ars/ or asks for a longer delay')
    for t in titles():
        urls = sections(t) if (OUT / 'titles' / f'{t}.html').exists() or not status else []
        for url in urls:
            path = OUT / url.split('/ars/', 1)[1]
            if path.exists():
                done += 1
                continue
            todo += 1
            if status:
                continue
            data = get(url)
            if data is None:
                missing += 1
            else:
                save(url, path, data)
                done += 1
                if done % 50 == 0:
                    print(f'{done} sections saved; title {t}', flush=True)
    print(f'{done} sections saved, {todo} to go' if status else f'finished: {done} sections, {missing} not served (rerun retries them)', flush=True)
    if not status and missing == 0:
        (OUT / 'DONE').write_text(time.strftime('%Y-%m-%d') + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
