"""Decisions on the Supreme Court's own opinions pages (supremecourt.gov/opinions/slipopinion/<yy>) that the site does not list.

Oyez, the site's source for recent cases, leaves out many unsigned (per curiam) decisions made without argument: summary reversals
and opinions on emergency applications (Tandon v. Newsom, Trump v. J. G. G.). The Court's page for each Term lists them all, with the
date, docket number, name and U.S. Reports citation. missing() returns them in scotus.js form, with the id Oyez would use
(<Term>/<docket>), so a later Oyez record fills the same entry. `s: 1` says Oyez has no record of the case.

scotus_daily.py calls it for the current and last Term. By hand, for earlier Terms (the lists go back to October Term 2017):
    python scripts/court_list.py 17 18 19 20 21 22 23 24 25 26
"""
import datetime, html, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_votes import dk_norm  # noqa: E402

path = lambda p: os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), p)
SITE = 'https://www.supremecourt.gov'
# printed page 1 of the volume part is this many PDF pages in (from the cases the site links in the same file)
PART = {'589US1PP': 41, '589US2PP': -108, '590US2PP': -412, '591US2PP': -441, '592US1PP': 40}


def us_report(value):
    """The Court also prints '591 U. S. 894' (OT19) and '608 U.S 278' (OT25)."""
    m = re.fullmatch(r'(\d{1,3})\s+U\.\s*S\.?\s+(\d{1,4})', (value or '').strip())
    return f'{m[1]} U.S. {m[2]}' if m else ''


def rows(page, yy):
    """The Court's list for one Term: [{d, n, dec, cit, pdf, h}], newest first. An empty Term's address shows another Term's
    list, so rows dated outside the Term are left out."""
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', page, re.S):
        td = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        a = re.search(r'''href\s*=\s*["'](/opinions/[^"']+?\.pdf)[^"']*["']''', tr)
        if len(td) < 6 or not a or not re.fullmatch(r'\d{1,2}/\d{1,2}/\d\d', td[1]):
            continue
        m, day, y = map(int, td[1].split('/'))
        try:
            dec = datetime.date(2000 + y, m, day)
        except ValueError:
            continue
        if not datetime.date(2000 + yy, 9, 25) <= dec <= datetime.date(2001 + yy, 10, 10):
            continue
        h = re.search(r'title="([^"]*)"', tr)
        out.append({'d': re.sub(r',?\s*Orig\.?$', '-orig', td[2]).split(' ')[0].rstrip(','), 'n': td[3], 'dec': dec.isoformat(), 'cit': us_report(td[5]),
                    'pdf': a.group(1), 'h': html.unescape(h.group(1)).strip() if h else ''})
    return out


def missing(page, yy, cases):
    """The rows of one Term's list that no case on the site matches by docket number, as scotus.js entries."""
    have = {(dk_norm(c.get('d')), int(c['t'])) for c in cases if str(c.get('t')).isdigit()}
    cites = {c['cit'] for c in cases if c.get('cit')}
    out = []
    for r in rows(page, yy):
        k, t = dk_norm(r['d']), 2000 + yy
        if any((k, t + i) in have for i in (-1, 0, 1)) or r['cit'] in cites:
            continue
        pdf = SITE + r['pdf']
        part = next((v for p, v in PART.items() if p in r['pdf']), None)
        if part is not None and r['cit']:
            pdf += f"#page={int(r['cit'].rsplit(' ', 1)[1]) + part}"
        o = {'id': f"{t}/{r['d'].lower()}", 'n': r['n'], 't': str(t), 'y': int(r['dec'][:4]), 'dec': r['dec'], 'cit': r['cit'], 'd': r['d'], 'pdf': pdf, 'h': r['h'], 's': 1}
        out.append({k2: v for k2, v in o.items() if v})
    return out


def fill(page, yy, cases):
    """Decision dates and U.S. Reports citations the site lacks or has wrong, from the same list (same Term and docket number).
    An S. Ct. citation stays, with the U.S. one beside it (citUS). Returns the ids changed."""
    by = {(dk_norm(c.get('d')), str(c.get('t'))): c for c in cases}
    done = []
    for r in rows(page, yy):
        c = by.get((dk_norm(r['d']), str(2000 + yy)))
        if not c:
            continue
        old = (c.get('dec'), c.get('cit'), c.get('citUS'))
        days = abs((datetime.date.fromisoformat(c['dec']) - datetime.date.fromisoformat(r['dec'])).days) if c.get('dec') else 0
        if days <= 31:      # a later date is another decision under the same number
            c['dec'], c['y'] = r['dec'], int(r['dec'][:4])
            if r['cit'] and (not c.get('cit') or '___' in c['cit']):
                c['cit'] = r['cit']
            elif r['cit'] and ' S. Ct. ' in c['cit']:
                c['citUS'] = r['cit']
        if old != (c.get('dec'), c.get('cit'), c.get('citUS')):
            done.append(c['id'])
    return done


def main():
    p = path('docs/data/scotus.js')
    s = open(p, encoding='utf-8').read()
    head, S = s[:s.index('=') + 1], json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    n = 0
    for yy in map(int, sys.argv[1:]):
        f = path(f'data/raw/scotus/slip-{yy:02d}.html')
        if not os.path.exists(f):
            os.makedirs(os.path.dirname(f), exist_ok=True)
            req = urllib.request.Request(f'{SITE}/opinions/slipopinion/{yy:02d}', headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            open(f, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
            time.sleep(1)
        page = open(f, encoding='utf-8', errors='replace').read()
        new, done = missing(page, yy, S['cases']), fill(page, yy, S['cases'])
        n += len(done)
        if done:
            print('dates and citations filled:', ', '.join(done))
        for o in new:
            print(o['dec'], o['id'], o['n'], o.get('cit', ''))
        S['cases'] += new
        n += len(new)
    S['cases'].sort(key=lambda c: c.get('dec') or '', reverse=True)
    if n:
        open(p, 'w', encoding='utf-8', newline='\n').write(head + json.dumps(S, separators=(',', ':'), ensure_ascii=False) + ';')
    print(f'{n} added or filled; {len(S["cases"])} cases')


if __name__ == '__main__':
    main()
