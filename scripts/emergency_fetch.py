"""The emergency docket: applications to the Supreme Court, or to a single justice, for a stay, an injunction or an order
vacating one, decided without full briefing or argument. Writes docs/data/emergency.js for the Emergency docket page
(#/emergency).

Source: the Court's own docket pages, https://www.supremecourt.gov/docket/docketfiles/html/public/<yy>A<n>.html, where
<yy> is the Term's year (26A1, 26A2, ... for October Term 2026). Application numbers run in order, so the script walks
them from 1 until about 15 numbers in a row have no page. Pages are cached in data/raw/emergency/; a cached page is
fetched again only while its application is still open (and not more than once a day), so a daily run asks for a
handful of pages. About 1 request per second, with the same User-Agent as the other docket scripts.

Applications to extend the time to file a petition (the large majority of A-numbers) are counted but not listed.
The file is rewritten only when the list changes, so its "updated" date is the day the list last changed.

Run from the repo root:
    python scripts/emergency_fetch.py               # fetch new and open applications, then build
    python scripts/emergency_fetch.py --no-fetch    # build from the cache only
    python scripts/emergency_fetch.py --term 2025   # another Term (writes docs/data/emergency/<term>.js + index)
    python scripts/emergency_fetch.py --terms 2017-2025  # fetch a range of Terms (respects Crawl-delay: 1, resumable)
    python scripts/emergency_fetch.py --migrate-current  # seed docs/data/emergency/<term>.js + index from emergency.js
    python scripts/emergency_fetch.py --max-new 50  # fetch at most 50 new numbers this run
    python scripts/emergency_fetch.py --parse FILE  # print what the parser reads from one saved docket page
    python scripts/emergency_fetch.py --selftest    # check the parser on made-up pages written in the docket's layout
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

RAW = 'data/raw/emergency'
OUT = 'docs/data/emergency.js'
OUT_DIR = 'docs/data/emergency'
OUT_INDEX = 'docs/data/emergency-index.js'
UA = {'User-Agent': 'Mozilla/5.0 LexConstitutio/1.0 (academic research index)'}
URL = 'https://www.supremecourt.gov/docket/docketfiles/html/public/{}.html'
MISSES = 15          # stop after this many numbers in a row with no docket page
REFETCH_DAYS = 1     # refetch an open application's page at most this often

JUSTICES = ['Roberts', 'Thomas', 'Alito', 'Sotomayor', 'Kagan', 'Gorsuch', 'Kavanaugh', 'Barrett', 'Jackson',
            'Breyer', 'Ginsburg', 'Kennedy']   # the last three for the Terms since 2017 they sat in
DISSENT = r'dissent|would (?:have )?(?:deny|denied|grant)'
MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}


def strip(s):
    s = re.sub(r'<br\s*/?>', ' ', s or '', flags=re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def iso(text):
    """'Aug 01 2026', 'August 1, 2026' -> '2026-08-01'."""
    m = re.search(r'([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})', text or '')
    if not m or m.group(1).lower() not in MONTHS:
        return None
    return f'{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'


def justice_in(text):
    """'Justice Kagan' / 'The Chief Justice' -> 'Kagan' / 'Roberts'."""
    if re.search(r'Chief Justice', text or '', re.I):
        return 'Roberts'
    return next((n for n in re.findall(r'(?i:Justice)\s+([A-Z][A-Za-z]+)', text or '') if n.title() in JUSTICES), '').title() or None


def dissenters(text):
    """Justices an order says dissent or would have ruled the other way. Some orders print names in capitals; the justice an
    application was presented or submitted to is not one of them."""
    out = []
    for seg in re.split(r'(?<=\.)\s+', re.sub(r'(?i)\b(?:presented|submitted) to (?:the chief )?justice(?: [a-z]+)?', '', text)):
        if re.search(DISSENT, seg, re.I):
            names = [n.title() for n in re.findall(r'(?i:Justice)\s+([A-Z][A-Za-z]+)', seg)]
            if re.search(r'Chief Justice', seg, re.I):
                names.append('Roberts')
            out += [n for n in names if n in JUSTICES and n not in out]
    return out


def info(h, label):
    m = re.search(label + r':\s*(?:</span>)?\s*</td>\s*<td[^>]*>(.*?)</td>', h, re.I | re.S)
    return strip(m.group(1)) if m else ''


def proceedings(h):
    """[(iso date, text, [(link text, pdf url)])] in docket order. The document links sit either in the entry's own cell
    or in the next row, whose date cell is empty; both are read."""
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', h, re.S | re.I):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S | re.I)
        if len(tds) < 2:
            continue
        cell = tds[1]
        links = [(strip(t), u) for u, t in re.findall(r'<a\s+href=\s*"?([^"\s>]+\.pdf)"?[^>]*>(.*?)</a>', cell, re.I | re.S)]
        m = re.fullmatch(r'\s*([A-Z][a-z]{2}\s+\d{1,2}\s+\d{4})\s*', strip(tds[0]))
        if m:
            text = strip(re.split(r'<span class="documentlinks"|<a\s', cell, maxsplit=1, flags=re.I)[0])
            rows.append((iso(m.group(1)), text, links))
        elif rows and links and not strip(tds[0]):
            rows[-1][2].extend(links)
    return rows


def kind_of(text):
    t = text.lower()
    if re.search(r'extend the time|extension of time', t):
        return 'extension'
    if re.search(r'in excess of (?:the )?(?:page|word)|consolidated brief|leave to file', t) and not re.search(r'\b(?:bail|stay|injunction|vacate)\b', t):
        return 'extension'   # requests about filings (longer briefs and the like): counted with the extensions, not listed
    if re.search(r'\bbail\b|release pending', t):
        return 'bail'
    if re.search(r'injunctive relief', t):
        return 'injunction'
    if re.search(r'\bvacate\b', t):
        return 'vacate'
    if re.search(r'\binjunction\b', t) and not re.search(r'\bstays?\b', t):
        return 'injunction'
    if re.search(r'\bstays?\b', t):
        return 'stay'
    if re.search(r'\binjunction\b', t):
        return 'injunction'
    return 'other'


def parse(h, docket):
    """Read one application's docket page. Returns None if the page isn't an application docket."""
    rows = proceedings(h)
    title = info(h, 'Title')
    if not rows and not title:
        return None
    a = {'d': docket, 'title': title, 'lower': info(h, 'Lower Ct'), 'docketed': iso(info(h, 'Docketed')),
         'docket': URL.format(docket)}
    first = next((t for _, t, _ in rows if re.match(r'Application\b', t, re.I)), rows[0][1] if rows else '')
    a['kind'] = kind_of(first)
    a['ask'] = re.sub(r'\s*,?\s*submitted to .*$', '', re.sub(r'^Application\s*\([^)]*\)\s*', '', first, flags=re.I)).strip(' .,') or first
    a['filed'] = rows[0][0] if rows else a['docketed']
    a['cj'] = justice_in(re.search(r'submitted to (.+?)(?:\.|$)', first).group(1)) if re.search(r'submitted to', first) else None
    a['us'] = bool(re.match(r'(?:[^v]|v(?!\.\s))*?\b(United States|President of the United States|Secretary of(?! State of)|Department of|Attorney General|Administrator|Commissioner of|Federal\b|(?:[A-Z][a-z]+ )+(?:Service|Agency|Bureau|Administration)\b|National Labor Relations Board|Securities and Exchange Commission|Federal \w+ Commission)',
                            title.split(' v. ')[0] if ' v. ' in title else title, re.I))
    outcome, by, decided, order, dissent, admin = 'pending', None, None, None, [], None
    for d, t, links in rows:
        tl = re.sub(r'\bno\. ?(?=\d)', 'no ', t.lower())   # "(No. 21A477)": its period is not the end of the sentence
        if re.search(r'referred to the court', tl):
            a['referred'] = d
        # entered by the Court or a justice, not a filing about one ("Opposition to Request for Administrative Stay filed")
        if (re.search(r'administratively stayed|administrative stay[^.]*\b(?:entered|granted)\b', tl) and not re.search(r'\bfiled\.?$', tl) or re.match(r'order entered by (?:the chief justice|justice \w+)\b.*\bis (?:hereby )?stayed pending further order', tl)) and not admin:
            admin = d
        if re.search(r'\bresponse to application\b.*\brequested\b|\bresponse requested\b', tl):
            a.setdefault('response', d)
        m = re.search(r'application[^.]*?\b(granted in part and denied in part|denied as moot|granted|denied|withdrawn|dismissed(?: as moot)?)\b(?: by (the court|justice \w+|the chief justice))?', tl)
        if m and 'is deferred' not in tl[:m.end()] and not re.search(r'\b(response|motion|reply|letter)\b[^.]*\bapplication\b', tl[:m.start()]):
            word = m.group(1)
            outcome = {'granted in part and denied in part': 'partial', 'granted': 'granted', 'denied': 'denied', 'withdrawn': 'withdrawn', 'denied as moot': 'moot'}.get(word, 'dismissed')
            who = m.group(2) or ('the court' if re.search(r'referred to the court (?:is|are) (?:granted|denied)', tl) or a.get('referred') else '')
            by = 'court' if 'court' in who else ('justice' if who else by)
            decided = d
            pdf = next((u for lab, u in links if re.search(r'order|opinion|main document', lab, re.I)), links[0][1] if links else None)
            if pdf:
                order = pdf if pdf.startswith('http') else 'https://www.supremecourt.gov/' + re.sub(r'^(\.\./)+|^/', '', pdf)
        elif outcome == 'pending' and re.search(r'\bletter\b.*\bwithdrawing\b.*\bapplication', tl):
            outcome, decided = 'withdrawn', d
        elif outcome == 'pending' and re.match(r'application (?:\(\w+\) )?(?:closed|completed)\b', tl):
            outcome = 'closed'
        # dissents noted with the order: "Justice Sotomayor, with whom Justice Kagan and Justice Jackson join, dissenting",
        # "Justice Gorsuch would deny the application", "Justice Alito dissents"
        if re.search(DISSENT, tl) and (outcome != 'pending' and d == decided):
            dissent += [n for n in dissenters(t) if n not in dissent]
    if outcome == 'moot':
        dissent = []   # dissents printed with a joint order belong to the application decided on the merits
    joint = sorted({x.upper() for d, t, _ in rows if d == decided for x in re.findall(r'\bNo\. (\d+A\d+)', t)} - {docket.upper()}) if decided else []
    a.update(outcome=outcome, by=by, decided=decided, order=order, dissent=dissent, adminStay=admin, joint=joint,
             jointDissent=dissenters(' '.join(t for d, t, _ in rows if d == decided)) if decided else [])
    if decided and a['filed']:
        a['days'] = (datetime.date.fromisoformat(decided) - datetime.date.fromisoformat(a['filed'])).days
    return {k: v for k, v in a.items() if v not in (None, '', [])} | {'us': a['us']}


def short_name(title):
    t = re.sub(r',?\s*(Applicants?|Respondents?|Petitioners?)\b', '', title)
    t = re.sub(r'\s+v\.\s+', ' v. ', t)
    parts = t.split(' v. ')
    clip = lambda s: re.split(r',\s+(?:et al|Individually|in (?:his|her|their) official|President of|Secretary of|Attorney General|Governor of)', s.strip(), maxsplit=1)[0].strip(' ,')
    return ' v. '.join(clip(p) for p in parts[:2]) if parts else title


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception:
        return 0, b''


def is_page(b):
    return len(b) > 3000 and (b'ProceedingDate' in b or b'Docketed' in b or b'DOCKETED' in b)


def fetch(term, max_new):
    yy = term % 100
    os.makedirs(RAW, exist_ok=True)
    now = time.time()
    n = misses = new = refreshed = 0
    blocked = 0
    while misses < MISSES:
        n += 1
        dk = f'{yy}A{n}'
        dest = f'{RAW}/{dk}.html'
        if os.path.exists(dest):
            misses = 0
            h = open(dest, encoding='utf-8', errors='replace').read()
            a = parse(h, dk)
            if a and a['kind'] != 'extension' and a['outcome'] == 'pending' and now - os.path.getmtime(dest) > REFETCH_DAYS * 86400 - 3600:
                st, b = get(URL.format(dk)); time.sleep(1)
                if st == 200 and is_page(b):
                    open(dest, 'wb').write(b); refreshed += 1
            continue
        if max_new is not None and new >= max_new:
            break
        st, b = get(URL.format(dk)); time.sleep(1)
        if st == 0:   # no answer (timeout, dropped connection): retry this number twice, then stop for today
            blocked += 1
            if blocked >= 3:
                print('  stopped: supremecourt.gov did not answer three times; try again later', flush=True)
                break
            n -= 1; time.sleep(10)
            continue
        if st in (403, 429):
            print(f'  stopped: supremecourt.gov answered {st}; not retrying', flush=True)
            break
        blocked = 0
        if st == 200 and is_page(b):
            open(dest, 'wb').write(b); new += 1; misses = 0
        else:
            misses += 1
    print(f'  fetched {new} new and {refreshed} open application page(s); last number tried {yy}A{n}', flush=True)


def dissents_by_justice(apps):
    c = {}
    for a in apps:
        for j in a.get('dissent') or []:
            c[j] = c.get(j, 0) + 1
    return dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))


def write_index():
    os.makedirs(OUT_DIR, exist_ok=True)
    terms = []
    for f in sorted(os.listdir(OUT_DIR)):
        m = re.fullmatch(r'(\d{4})\.js', f)
        if not m:
            continue
        raw = open(os.path.join(OUT_DIR, f), encoding='utf-8').read()
        data = json.loads(raw[raw.rindex('=') + 1:].rstrip().rstrip(';'))
        s = dict(data.get('summary') or {})
        if 'dissents' not in s:
            s['dissents'] = dissents_by_justice(data.get('apps') or [])
        s['term'] = int(data['term'])
        s['updated'] = data.get('updated') or ''
        s['decided'] = int(s.get('granted', 0)) + int(s.get('denied', 0)) + int(s.get('other', 0))
        terms.append(s)
    terms.sort(key=lambda x: x['term'], reverse=True)
    idx = {'current': terms[0]['term'] if terms else current_term(), 'terms': terms}
    with open(OUT_INDEX, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.EMERGENCY_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';')
    print(f'emergency-index.js: {len(terms)} term(s) indexed ({", ".join("OT" + str(t["term"]) for t in terms)})')


def write_term_file(out):
    os.makedirs(OUT_DIR, exist_ok=True)
    term = str(out['term'])
    dest = os.path.join(OUT_DIR, f'{term}.js')
    if os.path.exists(dest):
        try:
            old_raw = open(dest, encoding='utf-8').read()
            old = json.loads(old_raw[old_raw.rindex('=') + 1:].rstrip().rstrip(';'))
            if {k: v for k, v in old.items() if k != 'updated'} == {k: v for k, v in out.items() if k != 'updated'}:
                print(f'emergency/{term}.js: unchanged ({len(out.get("apps") or [])} applications)')
                return False
        except (ValueError, OSError):
            pass
    with open(dest, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.EMERGENCY_TERMS=window.EMERGENCY_TERMS||{};'
                 + f'window.EMERGENCY_TERMS["{term}"]='
                 + json.dumps(out, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';')
    print(f'emergency/{term}.js: OT{term}, {len(out.get("apps") or [])} applications')
    return True


def migrate_current():
    if not os.path.exists(OUT):
        print(f'{OUT} not found')
        return 1
    raw = open(OUT, encoding='utf-8').read()
    out = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
    out.setdefault('summary', {})
    out['summary']['dissents'] = dissents_by_justice(out.get('apps') or [])
    write_term_file(out)
    write_index()
    return 0


def build(term):
    yy = term % 100
    apps, ext = [], 0
    names = sorted((f for f in os.listdir(RAW) if re.fullmatch(rf'{yy}A\d+\.html', f)), key=lambda f: int(re.search(r'A(\d+)', f).group(1))) if os.path.isdir(RAW) else []
    for f in names:
        dk = f[:-5]
        a = parse(open(f'{RAW}/{f}', encoding='utf-8', errors='replace').read(), dk)
        if not a:
            continue
        if a['kind'] == 'extension':
            ext += 1
            continue
        a['n'] = short_name(a.get('title', dk))
        if a['outcome'] == 'pending' and term < current_term() and (datetime.date.today() - datetime.date.fromisoformat(a['filed'])).days > 180:
            a['outcome'] = 'closed'   # an old application whose docket page never lists a ruling is not pending
        apps.append(a)
    by_no = {a['d'].upper(): a for a in apps}
    for a in apps:
        for other in a.pop('joint', []):
            b = by_no.get(other)
            if b and b.get('outcome') not in ('moot', 'dismissed', 'pending', 'closed') and b.get('decided') == a.get('decided') and not b.get('dissent') and a.get('jointDissent'):
                b['dissent'] = list(a['jointDissent'])
    for a in apps:
        a.pop('jointDissent', None)
    apps.sort(key=lambda a: (a.get('decided') or a.get('filed') or '9999'), reverse=True)
    count = lambda **kw: sum(all(a.get(k) == v for k, v in kw.items()) for a in apps)
    summary = {
        'total': len(apps), 'extensions': ext, 'pending': count(outcome='pending'),
        'granted': count(outcome='granted') + count(outcome='partial'), 'denied': count(outcome='denied'),
        'other': count(outcome='withdrawn') + count(outcome='dismissed') + count(outcome='moot') + count(outcome='closed'),
        'byCourt': count(by='court'), 'us': count(us=True),
        'usGranted': sum(a['us'] and a['outcome'] in ('granted', 'partial') for a in apps),
        'usDecided': sum(a['us'] and a['outcome'] in ('granted', 'partial', 'denied') for a in apps),
        'dissents': dissents_by_justice(apps),
    }
    out = {'term': term, 'updated': datetime.date.today().isoformat(), 'src': 'supremecourt.gov docket pages', 'summary': summary, 'apps': apps}
    write_term_file(out)
    write_index()
    if term == current_term():
        if os.path.exists(OUT):   # keep the file (and its date) as it is when nothing in the list changed, so a daily run commits nothing
            try:
                old = open(OUT, encoding='utf-8').read()
                old = json.loads(old[old.index('{'):old.rindex('}') + 1])
                if {k: v for k, v in old.items() if k != 'updated'} == {k: v for k, v in out.items() if k != 'updated'}:
                    print(f'emergency.js: unchanged ({len(apps)} applications)')
                    return
            except (ValueError, OSError):
                pass
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('window.EMERGENCY = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';')
        print(f'emergency.js: OT{term}, {len(apps)} applications ({summary["pending"]} pending), {ext} extension requests not listed')


# Made-up pages in the layout of the Court's docket pages, for --selftest. Not real cases. Check the parser against real
# saved pages (--parse) before relying on it: the Court's wording varies.
def _page(no, title, docketed, lower, rows, split_links=False):
    trs = []
    for d, t, links in rows:
        a = ''.join(f'<a href="{u}" target="_blank">{lab}</a> ' for lab, u in links)
        if split_links and a:
            trs.append(f'<tr><td class="ProceedingDate">{d}</td><td>{t}</td></tr><tr><td></td><td>{a}</td></tr>')
        else:
            trs.append(f'<tr><td class="ProceedingDate">{d}</td><td>{t}<br><span class="documentlinks">{a}</span></td></tr>')
    return (f'<html><body><table id="docketinfo"><tr><td colspan="2"><span>No. {no}</span></td></tr>'
            f'<tr><td class="InfoTitle"><span>Title:</span></td><td class="InfoTitle"><span class="title">{title}</span></td></tr>'
            f'<tr><td><span>Docketed:</span></td><td>{docketed}</td></tr><tr><td><span>Lower Ct:</span></td><td>{lower}</td></tr></table>'
            f'<table id="proceedings"><tr><th>Date</th><th>Proceedings and Orders</th></tr>{"".join(trs)}</table>' + 'x' * 3000 + '</body></html>')


SELFTEST = [
    (_page('26A10', 'Secretary of Homeland Security, et al., Applicants<br>v.<br>Jane Roe, et al.', 'October 6, 2026',
           'United States Court of Appeals for the Ninth Circuit', [
        ('Oct 03 2026', 'Application (26A10) for a stay of the injunction issued by the United States District Court for the Northern District of California, submitted to Justice Kagan.', [('Main Document', 'https://www.supremecourt.gov/DocketPDF/26/26A10/1/app.pdf')]),
        ('Oct 04 2026', 'Response to application (26A10) requested by Justice Kagan, due by 4 p.m. (EDT) on October 14, 2026.', []),
        ('Oct 09 2026', 'Application (26A10) referred to the Court.', []),
        ('Oct 30 2026', 'Application (26A10) granted by the Court. Justice Sotomayor, with whom Justice Kagan and Justice Jackson join, dissenting from the grant of the application.', [('Order', '../opinions/26pdf/26a10_abcd.pdf')]),
    ], split_links=True), {'kind': 'stay', 'cj': 'Kagan', 'us': True, 'outcome': 'granted', 'by': 'court', 'decided': '2026-10-30', 'days': 27,
                           'dissent': ['Sotomayor', 'Kagan', 'Jackson'], 'referred': '2026-10-09', 'order': 'https://www.supremecourt.gov/opinions/26pdf/26a10_abcd.pdf'}),
    (_page('26A11', 'John Smith, Applicant<br>v.<br>Texas', 'October 7, 2026', 'Court of Criminal Appeals of Texas', [
        ('Oct 07 2026', 'Application (26A11) for a stay of execution of sentence of death, submitted to Justice Alito.', []),
        ('Oct 07 2026', 'Application (26A11) denied by Justice Alito.', []),
    ]), {'kind': 'stay', 'cj': 'Alito', 'us': False, 'outcome': 'denied', 'by': 'justice', 'days': 0}),
    (_page('26A12', 'Acme Corp., Applicant<br>v.<br>Jones', 'October 8, 2026', 'United States Court of Appeals for the Fifth Circuit', [
        ('Oct 08 2026', 'Application (26A12) to extend the time to file a petition for a writ of certiorari from October 20, 2026 to December 19, 2026, submitted to Justice Alito.', []),
        ('Oct 09 2026', 'Application (26A12) granted by Justice Alito extending the time to file until December 19, 2026.', []),
    ]), {'kind': 'extension', 'outcome': 'granted', 'by': 'justice'}),
    (_page('26A13', 'State of Ohio, et al., Applicants<br>v.<br>Environmental Protection Agency, et al.', 'October 9, 2026',
           'United States Court of Appeals for the District of Columbia Circuit', [
        ('Oct 09 2026', 'Application (26A13) for an injunction pending review, submitted to The Chief Justice.', []),
        ('Oct 10 2026', 'ADMINISTRATIVE STAY entered by The Chief Justice.', []),
    ]), {'kind': 'injunction', 'cj': 'Roberts', 'us': False, 'outcome': 'pending', 'adminStay': '2026-10-10'}),
    (_page('26A14', 'Donald J. Trump, President of the United States, et al., Applicants<br>v.<br>Doe', 'October 9, 2026',
           'United States Court of Appeals for the First Circuit', [
        ('Oct 09 2026', 'Application (26A14) to vacate the order entered by the United States District Court for the District of Massachusetts, submitted to Justice Jackson.', []),
        ('Nov 02 2026', 'Application (26A14) granted in part and denied in part by the Court. Justice Gorsuch would deny the application.', []),
    ]), {'kind': 'vacate', 'cj': 'Jackson', 'us': True, 'outcome': 'partial', 'by': 'court', 'dissent': ['Gorsuch']}),
]


def selftest():
    bad = 0
    for h, want in SELFTEST:
        dk = re.search(r'No\. (\d+A\d+)', h).group(1)
        got = parse(h, dk)
        for k, v in want.items():
            if got.get(k) != v:
                bad += 1
                print(f'  {dk} {k}: got {got.get(k)!r}, want {v!r}')
    print('selftest:', 'all passed' if not bad else f'{bad} mismatch(es)', f'({len(SELFTEST)} pages)')
    return 1 if bad else 0


def current_term():
    t = datetime.date.today()
    return t.year if t.month >= 10 else t.year - 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    if '--migrate-current' in argv:
        return migrate_current()
    if '--parse' in argv:
        f = argv[argv.index('--parse') + 1]
        print(json.dumps(parse(open(f, encoding='utf-8', errors='replace').read(), os.path.basename(f).rsplit('.', 1)[0]), indent=1, ensure_ascii=False))
        return
    max_new = int(argv[argv.index('--max-new') + 1]) if '--max-new' in argv else None
    if '--terms' in argv:
        spec = argv[argv.index('--terms') + 1]
        if '-' in spec:
            a, b = spec.split('-', 1)
            terms = list(range(int(a), int(b) + 1))
        else:
            terms = [int(x.strip()) for x in spec.split(',') if x.strip()]
    else:
        terms = [int(argv[argv.index('--term') + 1]) if '--term' in argv else current_term()]
    for term in terms:
        if '--no-fetch' not in argv:
            print(f'OT{term}: emergency applications', flush=True)
            fetch(term, max_new)
        build(term)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
