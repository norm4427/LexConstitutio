"""Test the candidate official-link patterns in data/state_laws/links.json on real session laws, from a machine that can
reach the state legislature sites (the PC; the cloud is refused by every state host).

    python scripts/check_state_law_links.py                 test every 'candidate' entry, print what each link gave
    python scripts/check_state_law_links.py --states wi,mi  only these states
    python scripts/check_state_law_links.py --n 12          laws per pattern (default 8, spread over the years covered)
    python scripts/check_state_law_links.py --write         also record the result in links.json (status and 'checked')
    python scripts/check_state_law_links.py --all           test the 'ok' entries again too

The laws come from each state's index (data/raw/uscode/state-laws/<st>/index.js after state_session_laws.py, else the
copy on the statutes mirror), so every link tested is a law the state code on the site cites. A link passes when the page
answers 200 and is the law: a PDF, or a page whose text has the law's number and no "not found" message. Nothing is read
from an address robots.txt bars (scripts/robots_ok.py); one request every 2 seconds; a 401, 403 or 429, a bot check, or
a refused connection stops that state, and its entries stay candidates with what happened in 'checked'.

With --write: an entry whose sampled laws all pass from some year on gets status 'ok' and 'from' set to the earliest
passing year (when at least half the sample passes); otherwise status 'failed'. Then run state_session_laws.py --upload
so the law pages get the links.
"""
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robots_ok  # noqa: E402
import state_session_laws as S  # noqa: E402

UA = 'LexConstitutio-research/1.0 (non-commercial legal-text index; link check, 1 request every 2 seconds)'
MIRRORS = ('https://statutes.lexconstitutio.com/usc/state-laws/',                     # the statutes bucket, and its r2.dev address
           'https://pub-5930371dc67b4fc1a53cbb336a43c187.r2.dev/usc/state-laws/')
NOT_FOUND = re.compile(r'page not found|file not found|cannot be found|could not be found|no (?:such )?(?:document|record)s? (?:was |were )?found|error 404|does not exist', re.I)
BOT = re.compile(r'captcha|are you a robot|verify you are human|attention required|access denied|request unsuccessful', re.I)


def index(st):
    local = os.path.join(S.OUT, st, 'index.js')
    if os.path.exists(local):
        t = open(local, encoding='utf-8').read()
    else:
        for i, m in enumerate(MIRRORS):
            try:
                with urllib.request.urlopen(urllib.request.Request(m + f'{st}/index.js', headers={'User-Agent': UA}), timeout=60) as r:
                    t = r.read().decode('utf-8')
                break
            except (urllib.error.URLError, socket.timeout):
                if i == len(MIRRORS) - 1:
                    raise
    return json.loads(t[t.rindex(']=') + 2:].rstrip().rstrip(';'))['laws']


def sample(rows, n):
    """Up to n laws spread over the years: the oldest, the newest and evenly between."""
    rows = sorted(rows, key=lambda r: (r[2], r[0]))
    if len(rows) <= n:
        return rows
    return [rows[round(i * (len(rows) - 1) / (n - 1))] for i in range(n)]


def number(law):
    """The law's own number, as it would appear on its page (the last number in the id)."""
    m = re.findall(r'\d+', law)
    return str(int(m[-1])) if m else ''


LAST = {}


def check(url, law):
    host = url.split('/')[2]
    wait = LAST.get(host, 0) + 2 - time.time()
    if wait > 0:
        time.sleep(wait)
    LAST[host] = time.time()
    try:
        with robots_ok.open_url(url, UA, 60) as r:
            body = r.read(400000)
            ctype = r.headers.get('Content-Type', '')
            code = r.status
    except PermissionError as e:
        return 'barred', str(e)
    except urllib.error.HTTPError as e:
        return ('stop' if e.code in (401, 403, 429) else 'fail'), f'HTTP {e.code}'
    except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
        return 'stop', f'no connection ({getattr(e, "reason", e)})'
    if body[:5] == b'%PDF-' or 'pdf' in ctype.lower():
        return ('pass', f'{code} PDF') if body[:5] == b'%PDF-' else ('fail', f'{code} says PDF but is not one')
    text = re.sub(r'<[^>]+>', ' ', body.decode('utf-8', 'replace'))
    if BOT.search(text[:5000]):
        return 'stop', f'{code} bot check or access page'
    if NOT_FOUND.search(text):
        return 'fail', f'{code} a not-found page'
    if not re.search(r'(?<!\d)0*' + number(law) + r'(?!\d)', text):
        return 'fail', f'{code} a page without the law number {number(law)}'
    return 'pass', f'{code} page with the law number'


def main():
    args = sys.argv[1:]
    only = set(args[args.index('--states') + 1].split(',')) if '--states' in args else None
    n = int(args[args.index('--n') + 1]) if '--n' in args else 8
    status = ('candidate', 'ok', 'failed') if '--all' in args else ('candidate',)
    D = json.load(open(S.LINKS, encoding='utf-8'))
    today = time.strftime('%b %-d, %Y') if os.name != 'nt' else time.strftime('%b %d, %Y')
    for st, entries in D['states'].items():
        if only and st not in only:
            continue
        todo = [e for e in entries if e.get('status') in status]
        if not todo:
            continue
        try:
            rows = index(st)
        except Exception as e:
            print(f'{st}: no index of its laws ({e})')
            continue
        stopped = ''
        for e in todo:
            rx = re.compile(re.sub(r'\(\?<(?![=!])', '(?P<', e['id']))
            fit = [r for r in rows if rx.match(r[0]) and (not r[2] or e.get('from', 0) <= r[2] <= e.get('to', 9999))]
            res = []
            for r in sample(fit, n):
                if stopped:
                    break
                url = S.law_link(st, r[0], r[2], {st: [(rx, e)]})
                if not url:
                    continue
                kind, what = check(url, r[0])
                res.append((r[2], kind, url, what))
                print(f'  {st} {r[1]} ({r[2]}): {kind}, {what} · {url}')
                if kind in ('stop', 'barred'):
                    stopped = f'{what} at {url.split("/")[2]}'
            passed = [y for y, k, _, _ in res if k == 'pass']
            if stopped or not res:
                note = f'{today}: not tested, {stopped or "no laws in the index fit the pattern"}'
                verdict = e['status']
            else:
                frm = next((y for y in sorted({y for y, _, _, _ in res}) if all(k == 'pass' for yy, k, _, _ in res if yy >= y)), None)
                if frm is not None and len(passed) * 2 >= len(res):
                    verdict, e['from'] = 'ok', max(frm, e.get('from', 0))
                else:
                    verdict = 'failed'
                note = f'{today}, from the PC: {len(passed)} of {len(res)} laws from {min(y for y, *_ in res)} to {max(y for y, *_ in res)} open as the law'
            print(f'{st} {e["id"]}: {verdict} ({note})')
            if '--write' in args:
                e['status'], e['checked'] = verdict, note
    if '--write' in args:
        with open(S.LINKS, 'w', encoding='utf-8') as f:
            json.dump(D, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print('links.json updated; run python scripts/state_session_laws.py --upload')


if __name__ == '__main__':
    main()
