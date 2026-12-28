"""Fetch state administrative codes from the official sites that serve a whole chapter per page (PLANS/state-regs.md).

    python scripts/fetch_state_regs.py nv mn sd sc ia ky nc la nd mo in mi wv mt de nh ri ar [--refresh] [--only=<titles>]     # -> data/raw/regs/<st>/

Sources and their robots rules (all read Dec 21, 2026; a 401, 403 or 429 stops the run):
  nv  www.leg.state.nv.us/NAC/CHAPTERS.html, then NAC-<ch>.html. robots.txt closes only *.axd, Reports, ExhibitDocument,
      /App/Opinions and two fiscal-note folders.
  mn  www.revisor.mn.gov/rules/ (agencies), /rules/agency/<n> (chapters), then /rules/<ch>/full. robots.txt closes
      /alpha/, /beta/ and three search scripts.
  sd  sdlegislature.gov/api/Rules (articles), /api/Rules/<article> (chapters), then /api/Rules/<ch>.html?all=true.
      robots.txt closes the PDF viewer and lists a sitemap of the rules.
  sc  www.scstatehouse.gov/coderegs/statmast.php, then the Word file of each chapter (getfile.php). robots.txt closes other
      folders. The page says the unannotated regulations "may be copied from this website ... without need for permission".
  ia  www.legis.iowa.gov/law/administrativeRules/agencies, each agency's list of chapters, then the chapter's Word file
      (named .rtf). robots.txt closes only /chambers/. The disclaimer page limits photographs, not the rules.
  ky  apps.legislature.ky.gov/law/kar/titles, each title, each chapter, then a page for every regulation in force (the lists
      mark repealed ones). The host has no robots.txt.
  nc  reports.oah.state.nc.us/ncac.asp (titles, then chapters), then "chapter <n> rules.html", the whole chapter with its
      subchapters. The host has no robots.txt.
  la  www.doa.la.gov/doa/osr/louisiana-administrative-code/, then the Word files listed there, one for each title or range
      of parts. The host has no robots.txt.
  nd  ndlegis.gov/agency-rules/north-dakota-administrative-code (one page lists every chapter), then the PDF of each chapter.
      robots.txt closes site administration and search only.
  mo  www.sos.mo.gov/adrules/csr/csr (titles), each title's page, then the PDF of each chapter. robots.txt closes three other
      folders.

  in  the JSON that iar.iga.in.gov/code/current itself loads (drxya2s1hkmtl.cloudfront.net/api/): the tree of articles, then each
      article. robots.txt names three search engines and asks them for one request in five seconds; the same pace is kept here.
  mi  ars.apps.lara.state.mi.us/AdminCode, the list for each department, then the PDF of each rule set. The host has no
      robots.txt.
  wv  apps.sos.wv.gov/adlaw/csr/: one search for the rules marked active, each rule's page of filings, then the Word file (or, without
      one, the PDF) of its latest final text. robots.txt closes other folders.
  mt  rules.mt.gov: the JSON its own pages load lists titles, then chapters and subchapters, then rules; each rule has a record and
      its text as HTML. robots.txt allows everything (Dec 24, 2026). Kansas runs the same system but shows a captcha: left out.
  de  regulations.delaware.gov: the JSON its own pages load, the tree of each title and then each regulation. The host has no
      robots.txt (its address returns the site's page). Neither state says anything on reuse (Dec 24, 2026).
  nh  gc.nh.gov/rules/about_rules/listagencies.aspx, each agency's table of contents, then its chapters, Word pages saved as
      HTML. robots.txt asks for 11 seconds between requests. It answers GitHub's machines but not every other one.

  ri  rules.sos.ri.gov/Organizations, each subchapter's list, then the page of each part, which holds the whole regulation. No
      robots.txt, no terms on reuse (Dec 24, 2026).

  ar  codeofarrules.arkansas.gov, the official version: the tree its menu loads, then a page for each section. robots.txt closes
      only ChatGPT; no terms on reuse (Dec 24, 2026).
  ut  adminrules.utah.gov: the JSON its own pages load, a list of the rules in force and then the Word file of each. No robots.txt;
      utah.gov lets anyone copy and distribute its pages unchanged for informational use (Dec 24, 2026).

One request a second to each site (Missouri: one in twenty seconds; West Virginia: one in two; Indiana: one in five; New Hampshire: one in eleven; Rhode Island: one in ten). Pages are cached as served; --refresh downloads the lists again and any chapter whose
date in the list changed (Nevada) or every chapter (the others, which give no dates).
"""
import base64, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'regs')
UA = {'User-Agent': 'legal-research-index/1.0 (non-commercial legal-text index; 1 request/second)'}
REFRESH = '--refresh' in sys.argv
_last = [0.0]
_odd = [0]
PACE = [1.0]   # seconds between requests


def get(url, path, force=False, form=None, opener=None, broken=False):
    """The page at url, cached at path; None for a real 404. Timeouts are retried, never recorded as gaps.
    broken: also None, not cached, when the site answers three times that it has an error of its own (one bad file in Utah)."""
    if not force and os.path.exists(path):
        with open(path, 'rb') as f:
            return f.read()
    if not force and os.path.exists(path + '.404'):
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(7):
        time.sleep(max(0, PACE[0] - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            with (opener.open if opener else urllib.request.urlopen)(urllib.request.Request(url, form, UA), timeout=120) as r:
                data = r.read()
            with open(path + '.part', 'wb') as f:
                f.write(data)
            os.replace(path + '.part', path)
            _odd[0] = 0
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                with open(path + '.404', 'w') as f:
                    f.write(url)
                return None
            if e.code in (401, 403, 429):
                sys.exit(f'STOP: HTTP {e.code} from {url}')
            if broken and e.code == 500 and attempt == 2:
                return None
            if e.code == 405:      # Montana's answer for one section: no second try, and three in a row are a refusal
                _odd[0] += 1
                if _odd[0] > 2:
                    sys.exit(f'STOP: HTTP 405 three times in a row, last from {url}')
                print('  left out, HTTP 405', url, flush=True)
                return None
            print('  retry', e, url, flush=True)
        except OSError as e:
            print('  retry', e, url, flush=True)
        time.sleep(5 * (attempt + 1))
    sys.exit('giving up on ' + url)


def save(st, chapters):
    """chapters.json: [[chapter, heading, date shown in the list or '', group heading]] in reading order."""
    with open(os.path.join(RAW, st, 'chapters.json'), 'w', encoding='utf-8') as f:
        json.dump(chapters, f, ensure_ascii=False, indent=0)
    with open(os.path.join(RAW, st, 'got.txt'), 'w') as f:   # the reader's "as downloaded on" date
        f.write(time.strftime('%Y-%m-%d', time.gmtime()))


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def squash(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def pages(st, rows, url, stale=lambda c: REFRESH):
    gone = []
    for i, c in enumerate(rows, 1):
        if get(url(c), os.path.join(RAW, st, 'ch', c.replace(':', '-') + '.html'), stale(c)) is None:
            gone.append(c)
        if i % 100 == 0:
            print(st, i, 'of', len(rows), flush=True)
    print(st, len(rows), 'chapters;', len(gone), 'not found', gone[:10], flush=True)


def nv():
    base, lp = 'https://www.leg.state.nv.us/NAC/', os.path.join(RAW, 'nv', 'chapters.json')
    old = {}
    if os.path.exists(lp):
        with open(lp, encoding='utf-8') as f:
            old = {r[0]: r[2] for r in json.load(f)}
    page = get(base + 'CHAPTERS.html', os.path.join(RAW, 'nv', 'index.html'), REFRESH).decode('cp1252', 'replace')
    rows = []
    for tr in re.findall(r'<tr[ >].*?</tr>', page, re.S):
        m = re.search(r'href="NAC-([0-9A-Z]+)\.html"', tr)
        cells = [text(c) for c in re.findall(r'<td.*?</td>', tr, re.S)]
        if m and len(cells) == 3:
            rows.append([m.group(1), cells[1], cells[2], ''])
    now = {r[0]: r[2] for r in rows}
    pages('nv', list(now), lambda c: f'{base}NAC-{c}.html', lambda c: c in old and old[c] != now[c])
    save('nv', rows)


def mn():
    base = 'https://www.revisor.mn.gov/rules/'
    page = get(base, os.path.join(RAW, 'mn', 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, seen = [], set()
    for n, name in re.findall(r'<a[^>]*href="/rules/agency/(\d+)"[^>]*>(.*?)</a>', page, re.S):
        a = get(f'{base}agency/{n}', os.path.join(RAW, 'mn', 'agency', n + '.html'), REFRESH)
        if a is None:
            continue
        for c, h in re.findall(r'href="/rules/(\d{4}[A-Z]?)/?"[^>]*>.*?</a>(.*?)</tr>', a.decode('utf-8', 'replace'), re.S):
            if c not in seen:
                seen.add(c)
                rows.append([c, text(h), '', text(name)])
    pages('mn', [r[0] for r in rows], lambda c: f'{base}{c}/full')
    save('mn', rows)


def sd():
    base, rows = 'https://sdlegislature.gov/api/Rules', []
    arts = json.loads(get(base, os.path.join(RAW, 'sd', 'index.json'), REFRESH))
    for a in arts:
        if a['Status'] != 'Active':
            continue
        n = a['RuleNumber']
        d = json.loads(get(f'{base}/{n}', os.path.join(RAW, 'sd', 'art', n.replace(':', '-') + '.json'), REFRESH))
        for c in dict.fromkeys(re.findall(r'Rule=(%s:\d+[A-Z]?)"' % re.escape(n), d['Html'])):
            rows.append([c, '', '', f"{n} {a['Catchline']}" + (f" ({a['Agency']})" if a['Agency'] else '')])
    pages('sd', [r[0] for r in rows], lambda c: f'{base}/{c}.html?all=true')
    save('sd', rows)


def sc():
    host = 'https://www.scstatehouse.gov'
    page = get(host + '/coderegs/statmast.php', os.path.join(RAW, 'sc', 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, bad = [], []
    for tr in re.findall(r'<tr>.*?</tr>', page, re.S):
        m = re.search(r'getfile\.php\?TYPE=CODEOFREGS&(?:amp;)?CHAPTER=([^"]+)"', tr)
        if not m:
            continue
        name = text(re.sub(r'<!--.*?-->', '', tr.split('</td>')[0], flags=re.S))
        c = html.unescape(m.group(1)).strip()
        path = os.path.join(RAW, 'sc', 'ch', c.replace(' ', '_') + '.docx')
        d = get(f'{host}/getfile.php?TYPE=CODEOFREGS&CHAPTER={urllib.parse.quote(c)}', path, REFRESH)
        if not d or d[:2] != b'PK':
            bad.append(c)
        rows.append([c, re.sub(r'^CHAPTER\s+\S+\s*-\s*', '', name), '', ''])
    # chapter 61 is split over several Word files, listed on a page of its own; 61.<n>.docx keeps their order
    if '61' not in [r[0] for r in rows]:
        parts = get(host + '/coderegs/Chapter61Word.php', os.path.join(RAW, 'sc', 'ch61.html'), REFRESH).decode('utf-8', 'replace')
        letters = re.findall(r'getfile\.php\?TYPE=CODEOFREGS&(?:amp;)?CHAPTER=61&(?:amp;)?LETTER=([^"]+)"', re.sub(r'<!--.*?-->', '', parts, flags=re.S))
        for i, x in enumerate(letters):
            d = get(f'{host}/getfile.php?TYPE=CODEOFREGS&CHAPTER=61&LETTER={urllib.parse.quote(html.unescape(x))}', os.path.join(RAW, 'sc', 'ch', f'61.{i:02d}.docx'), REFRESH)
            if not d or d[:2] != b'PK':
                bad.append('61 ' + x)
        name = re.search(r'CHAPTER 61 - ([^<]+)', page)
        rows.append(['61', text(name.group(1)) if name else 'Environmental Services', '', ''])
        rows.sort(key=lambda r: int(re.match(r'\d+', r[0]).group(0)))
    print('sc', len(rows), 'chapters; no Word file for', bad, flush=True)
    m = re.search(r'Files are current through (State Register Volume \d+, Issue \d+, effective \w+ \d+, \d{4})', re.sub(r'<!--.*?-->', '', page, flags=re.S))
    print('  current through', m.group(1) if m else '?')
    save('sc', rows)


def ia():
    host = 'https://www.legis.iowa.gov'
    page = get(host + '/law/administrativeRules/agencies', os.path.join(RAW, 'ia', 'index.html'), REFRESH).decode('utf-8', 'replace')
    dates = os.path.join(RAW, 'ia', 'dates.json')   # chapter -> publication date its file was read at
    had = json.load(open(dates)) if os.path.exists(dates) else {}
    rows, bad, over = [], [], ''
    for tr in re.findall(r'<tr>.*?</tr>', page, re.S):
        a = re.search(r'class="level(\d)">([^<]+)</td>', tr)
        if not a:
            continue
        name = text(a.group(2))
        if a.group(1) == '0':
            over = re.sub(r'\[\d+\]$', '', name)
        k = re.search(r'chapters\?agency=(\d+)&(?:amp;)?pubDate=([\d-]+)', tr)
        if not k:
            continue
        ag, day = k.groups()
        lst = get(f'{host}/law/administrativeRules/chapters?agency={ag}&pubDate={day}', os.path.join(RAW, 'ia', 'ag', ag + '.html'), REFRESH).decode('utf-8', 'replace')
        name = re.sub(r'\s*\[(\d+)\]$', r' [\1]', name)
        group = name if a.group(1) == '0' or not over else over + ': ' + name
        for x in re.findall(r'<tr\b.*?</tr>', lst, re.S):
            m = re.search(r'/docs/iac/chapter/([\d-]+)\.(\d+)\.([\dA-Z]+)\.rtf', x)
            if not m:
                continue
            c = f'{ag}-{m.group(3)}'
            path = os.path.join(RAW, 'ia', 'ch', c + '.docx')
            d = get(host + m.group(0), path, REFRESH and had.get(c) != m.group(1))
            had[c] = m.group(1) if REFRESH or c not in had else had[c]
            if not d or d[:2] != b'PK':
                bad.append(c)
            rows.append([c, re.sub(r'^Chapter\s+\S+\s*', '', text(re.search(r'<td>(.*?)</td>', x, re.S).group(1))), '', group])
        with open(dates, 'w') as f:
            json.dump(had, f)
        print('ia', ag, len(rows), flush=True)
    print('ia', len(rows), 'chapters; no Word file for', bad, flush=True)
    save('ia', rows)


def ky():
    base = 'https://apps.legislature.ky.gov/law/kar/titles'
    def items(url, name, pat):
        t = get(url, os.path.join(RAW, 'ky', 'ls', name + '.html'), REFRESH).decode('utf-8', 'replace')
        t = t[t.index('<main'):]
        return [(m.group(1), text(m.group(2)), m.group(3) or '') for m in re.finditer(
            r'<li><a href="' + pat + r'/?"><div>.*?class="kar-name">(.*?)</span>(?:</span>)?</div>(?:<div class="kar-status (\w+)")?', t, re.S)]
    rows, regs = [], {}
    titles = items(base + '/', 'titles', r'(\d+)')
    for t, tn, _ in titles:
        for c, cn, _ in items(f'{base}/{t}/', t, r'(\d+)'):
            key = f'{int(t)} KAR {int(c)}'
            got = items(f'{base}/{t}/{c}/', f'{t}-{c}', rf'/law/kar/titles/{t}/{c}/([\dA-Za-z]+(?:/[A-Z]+)?)')
            regs[key] = got
            rows.append([key, cn, '', f'Title {int(t)}: {tn}'])
        print('ky', t, len(rows), sum(map(len, regs.values())), flush=True)
    with open(os.path.join(RAW, 'ky', 'regs.json'), 'w', encoding='utf-8') as f:
        json.dump(regs, f, ensure_ascii=False, indent=0)
    n = 0
    for key, got in regs.items():
        t, c = (f'{int(x):03d}' for x in key.split(' KAR '))
        for g, _, status in got:
            if status in ('current', 'emergency'):
                get(f'{base}/{t}/{c}/{g}/', os.path.join(RAW, 'ky', 'ch', f"{t}-{c}-{g.replace('/', '-')}.html"), REFRESH)
                n += 1
                if n % 100 == 0:
                    print('ky', n, 'regulations', flush=True)
    print('ky', len(rows), 'chapters', n, 'regulations in force', flush=True)
    save('ky', rows)


def nc():
    host = 'http://reports.oah.state.nc.us'
    def folder(name, file):
        t = get(host + '/ncac.asp?folderName=' + urllib.parse.quote(name), os.path.join(RAW, 'nc', 'ls', file), REFRESH)
        return html.unescape(t.decode('cp1252', 'replace'))
    top = folder('\\', 'titles.html')
    rows, bad = [], []
    for title in dict.fromkeys(re.findall(r'folderName=\\(Title [^"\\]+)"', top)):
        tn = re.match(r'Title (\w+) - (.*)', title)
        if not tn or re.search('Transferred|Repealed', title):
            continue
        n = 0
        for ch in dict.fromkeys(re.findall(r'folderName=\\Title ' + tn.group(1) + r' - [^"\\]*\\(Chapter [^"\\]+)"', folder('\\' + title, tn.group(1) + '.html'))):
            m = re.match(r'Chapter (\w+) - (.*)', ch)
            if not m:
                bad.append(title + ' / ' + ch)
                continue
            key = f'{tn.group(1)}-{m.group(1)}'
            lst = folder(f'\\{title}\\{ch}', key + '.html')
            f = re.search(r'href="(/ncac/[^"]*/chapter [^"/]* rules\.html)"', lst, re.I)
            if not f or not get(host + urllib.parse.quote(f.group(1)), os.path.join(RAW, 'nc', 'ch', key + '.html'), REFRESH):
                if 'Repealed' not in ch:
                    bad.append(key)
                continue
            rows.append([key, m.group(2), '', f'Title {tn.group(1)}: {tn.group(2)}'])
            n += 1
        print('nc', title, n, flush=True)
    print('nc', len(rows), 'chapters; no page for', bad, flush=True)
    save('nc', rows)


def la():
    host = 'https://www.doa.la.gov'
    t = get(host + '/doa/osr/louisiana-administrative-code/', os.path.join(RAW, 'la', 'index.html'), REFRESH).decode('utf-8', 'replace')
    names = {}
    for u, n in re.findall(r'<a[^>]*href="(/media/[^"]+\.docx)"[^>]*>(.*?)</a>', t, re.S):
        names[u] = names.get(u) or text(n)
    rows, bad = [], []
    for u, n in names.items():
        f = u.rsplit('/', 1)[1][:-5]
        d = get(host + u, os.path.join(RAW, 'la', 'ch', f + '.docx'), REFRESH)
        if not d or d[:2] != b'PK':
            bad.append(u)
            continue
        rows.append([f, n, '', ''])
        print('la', f, n, len(d), flush=True)
    print('la', len(rows), 'files; not Word files:', bad, flush=True)
    save('la', rows)


def nd():
    host = 'https://ndlegis.gov'
    t = get(host + '/prod/agency-rules/north-dakota-administrative-code/', os.path.join(RAW, 'nd', 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, bad, title, art = [], [], '', ''
    for m in re.finditer(r'<h2>(Title .*?)</h2>|<h3>(Article .*?)</h3>|<a href="/information/acdata/pdf/([\d.]+-[\d.]+-[\d.]+)\.pdf">[^<]*</a></td>\s*<td>(.*?)</td>', t, re.S):
        if m.group(1):
            title, art = re.sub(r'^Title (\S+) - ', r'Title \1: ', text(m.group(1))), ''
        elif m.group(2):
            art = text(m.group(2)).split(' - ', 1)[-1]
        else:
            c = m.group(3)
            d = get(f'{host}/information/acdata/pdf/{c}.pdf', os.path.join(RAW, 'nd', 'ch', c + '.pdf'), REFRESH)
            if not d or d[:4] != b'%PDF':
                bad.append(c)
                continue
            rows.append([c, text(m.group(4)), '', title + (': ' + art if art else '')])
            if len(rows) % 100 == 0:
                print('nd', len(rows), flush=True)
    print('nd', len(rows), 'chapters; no PDF for', bad, flush=True)
    save('nd', rows)


def mo():
    PACE[0] = 20.0   # the site asked for fewer requests (429) at one a second, and again after some 285 files at one in eight
    host = 'https://www.sos.mo.gov'
    top = get(host + '/adrules/csr/csr', os.path.join(RAW, 'mo', 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, bad, seen, again = [], [], set(), 0
    for u, n, name in re.findall(r'<a[^>]*href="(?:https://www\.sos\.mo\.gov)?(/adrules/csr/current/(\d+)csr/\d+csr)"[^>]*>(.*?)</a>', top, re.S):
        if n in seen:
            continue
        seen.add(n)
        t = get(host + u, os.path.join(RAW, 'mo', 'ls', n + '.html'), REFRESH).decode('utf-8', 'replace')
        for f, label in dict((html.unescape(a), text(b)) for a, b in re.findall(
                r'href="(?:(?:https?:)?//www\.sos\.mo\.gov)?(/[^"]*/current/[^"]*\.pdf)"(?:\s+aria-label="([^"]*)")?', t, re.I)).items():
            c = f.rsplit('/', 1)[1][:-4].lower()
            q = os.path.join(RAW, 'mo', 'ch', c + '.pdf')
            # all 1,650 files take nine hours at this pace, so a refresh asks again for those older than 25 days, at most 800 a run
            old = REFRESH and again < 800 and os.path.exists(q) and time.time() - os.path.getmtime(q) > 25 * 86400
            again += old
            d = get(host + urllib.parse.quote(f), q, old)
            if not d or d[:4] != b'%PDF':
                bad.append(f)
                continue
            div, _, ch = label.partition(' | ')
            name = re.sub(r'^Title\s+\d+\s*-\s*', '', text(name))
            rows.append([c, re.sub(r'^Chapter\s+\S+\s*-\s*', '', ch), '', f"Title {n}: {name}: {re.sub('^division', 'Division', div)}"])
        print('mo', n, name, len(rows), flush=True)
    print('mo', len(rows), 'files; no PDF for', bad, flush=True)
    save('mo', rows)


def indiana():
    PACE[0] = 5.0
    api = 'https://drxya2s1hkmtl.cloudfront.net/api/'
    eds = json.loads(get(api + 'adminCodeEditions', os.path.join(RAW, 'in', 'editions.json'), REFRESH))['iar_iac_edition_list']
    rows, year = [], 0
    for y in sorted({e['edition_year'] for e in eds} | {max(e['edition_year'] for e in eds) + 1}, reverse=True)[:3]:   # the current one may not be listed yet
        t = json.loads(get(f'{api}adminCodeTree?edition_year={y}&doc_stage=public', os.path.join(RAW, 'in', f'tree-{y}.json'), REFRESH) or '{}')
        if t.get('iar_iac_title_article_list'):
            year = y
            break
    for x in t['iar_iac_title_article_list']:
        for a in x['article']:
            if re.search(r'\((REPEALED|EXPIRED|TRANSFERRED|VOIDED|RESERVED)\b', a['article_name'], re.I):
                continue
            c = f"{x['title_num']} IAC {a['article_num']}"
            get(f"{api}adminCodeArticle?doc_stage=public&edition_year={year}&title_num={x['title_num']}&article_num={a['article_num']}",
                os.path.join(RAW, 'in', 'ch', c + '.json'), REFRESH)
            rows.append([c, re.sub(r'^ARTICLE\s+[\d.]+\s*', '', text(a['article_name'])), '', f"Title {x['title_num']}: {x['title_name']}"])
            if len(rows) % 50 == 0:
                print('in', year, len(rows), flush=True)
    print('in', year, len(rows), 'articles', flush=True)
    save('in', rows)


def mi():
    host = 'https://ars.apps.lara.state.mi.us/AdminCode/'
    top = get(host + 'AdminCode', os.path.join(RAW, 'mi', 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, bad, seen = [], [], set()
    for dep in re.findall(r'option value="([^"]*)"', re.search(r'id="DepartmentAdminCode".*?</select>', top, re.S).group(0)):
        dep = html.unescape(dep)
        if dep.startswith('Select'):
            continue
        t = get(f'{host}DeptBureauAdminCode?Department={urllib.parse.quote(dep)}&Bureau=All', os.path.join(RAW, 'mi', 'ls', dep + '.html'), REFRESH).decode('utf-8', 'replace')
        for tr in re.findall(r'<tr>.*?</tr>', t, re.S):
            m = re.search(r'DownloadAdminCodeFile\?FileName=([^"&]+\.pdf)"', tr, re.I)
            cells = [text(c) for c in re.findall(r'<td.*?</td>', tr, re.S)]
            if not m or len(cells) < 6 or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            c = urllib.parse.unquote(html.unescape(m.group(1)))[:-4].replace('/', '-')
            d = get(host + 'DownloadAdminCodeFile?FileName=' + html.unescape(m.group(1)), os.path.join(RAW, 'mi', 'ch', c + '.pdf'), REFRESH)
            if not d or d[:4] != b'%PDF':
                bad.append(c)
                continue
            rows.append([c, cells[1], '', dep + (': ' + cells[0] if cells[0] and cells[0] != dep else '')])
        print('mi', dep, len(rows), flush=True)
    print('mi', len(rows), 'rule sets; no PDF for', bad, flush=True)
    save('mi', rows)


WV_KIND = r'Final File|Technical Amendment|Emergency[^<]*|Withdrawn[^<]*|Repeal[^<]*'


def wv():
    PACE[0] = 2.0   # faster than this, the site drops connections
    host = 'https://apps.sos.wv.gov/adlaw/csr/'
    again = REFRESH or not os.path.exists(os.path.join(RAW, 'wv', 'list.html'))   # the form and its answer belong to one visit
    visit = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    form = get(host, os.path.join(RAW, 'wv', 'form.html'), again, None, visit).decode('utf-8', 'replace')
    ask = {html.unescape(n): html.unescape(v) for n, v in re.findall(r'<input[^>]*type="hidden"[^>]*name="([^"]*)"[^>]*value="([^"]*)"', form)}
    ask.update({n: '' for n in re.findall(r'<(?:select|input)[^>]*name="(ctl00[^"]*)"', form) if not n.endswith('btnReset')})
    at = 'ctl00$MainContent$'
    ask.update({at + 'ddlActive': 'Active Only', at + 'ddlFullTextType': 'Any Of The Words', at + 'btnSearch': 'Search'})
    t = get(host, os.path.join(RAW, 'wv', 'list.html'), again, urllib.parse.urlencode(ask).encode(), visit).decode('utf-8', 'replace')
    found = []
    for tr in re.findall(r'<tr><td>.*?</tr>', t, re.S):
        m = re.search(r'rule\.aspx\?rule=(\d+)-(\d+\w*)"', tr)
        d = re.search(r'ruleview\.aspx\?document=(\d+)[^>]*>(.*?)</a>', tr, re.S)
        if m and d and '>Active<' in tr:
            found.append([(m.group(1).lstrip('0'), m.group(2).lstrip('0') or '0'), d.group(1), text(d.group(2)), text(re.search(r'<td>.*?</td>', tr, re.S).group(0))])
    found = list({r[0]: r for r in sorted(found, key=lambda r: int(r[1]))}.values())   # 61-6B is listed twice, "6B" and "06B": the later document
    num = lambda x: [int(k) if k.isdigit() else k for k in re.findall(r'\d+|\D+', x)]
    found.sort(key=lambda r: (num(r[0][0]), num(r[0][1])))
    who = {}
    for r in found:
        who.setdefault(r[0][0], []).append(r[3])
    rows, gone, none, kinds = [], [], [], {}
    for (ti, se), d, name, _ in found:
        c = f'{ti}-{se}'
        p = get(f'{host}ruleview.aspx?document={d}&KeyWord=', os.path.join(RAW, 'wv', 'ls', d + '.html'), REFRESH).decode('utf-8', 'replace')
        for tr in re.findall(r'<tr[^>]*>(?:(?!</tr>).)*?readfile.*?</tr>', p, re.S):   # the newest filing first
            kind = re.search(r'<td>(?:<strong>)?\s*(%s)' % WV_KIND, tr)
            if not kind:
                continue
            kind = kind.group(1).strip()
            if re.match('Withdrawn|Repeal', kind):
                gone.append(c)
                break
            if kind.startswith('Emergency'):   # in force for a time only; the permanent text stands under it
                continue
            f = {k: i for i, k in re.findall(r'DocId=(\d+)&(?:amp;)?Format=(\w+)', tr)}
            ext = next((k for k in ('WORD', 'WP') if k in f), 'PDF')   # LibreOffice reads WordPerfect files too
            x = get(f'{host}readfile.aspx?DocId={f[ext]}&Format={ext}' + ('&KeyWord=' if ext == 'WORD' else ''), os.path.join(RAW, 'wv', 'ch', c + ('.pdf' if ext == 'PDF' else '.doc')), REFRESH) if ext in f else None
            if x and (x[:4] in (b'%PDF', b'PK\x03\x04', b'\xd0\xcf\x11\xe0', b'\xffWPC') or x[:5] == b'{\\rtf'):
                rows.append([c, name, '', f'Title {ti}: {max(who[ti], key=who[ti].count)}'])
                kinds[ext] = kinds.get(ext, 0) + 1
            else:
                none.append([c, f, (x or b'')[:12].decode('latin-1')])
            break
        else:
            none.append([c, 'no final text'])
        if len(rows) % 50 == 0:
            print('wv', c, len(rows), flush=True)
    print('wv', len(found), 'active rules;', len(rows), 'files', kinds, '; repealed', gone, '; no text', none, flush=True)
    # LibreOffice turns the older Word files into the newer format, in batches
    import shutil, subprocess
    ch, old = os.path.join(RAW, 'wv', 'ch'), []
    for r in rows:
        a = os.path.join(ch, r[0] + '.doc')
        if not os.path.exists(a) or os.path.exists(a + 'x') and os.path.getmtime(a + 'x') >= os.path.getmtime(a):
            continue
        with open(a, 'rb') as f:
            new = f.read(2) == b'PK'
        if new:
            shutil.copyfile(a, a + 'x')
        else:
            old.append(a)
    for i in range(0, len(old), 40):
        subprocess.run(['soffice', '--headless', '--convert-to', 'docx', '--outdir', ch] + old[i:i + 40], stdout=subprocess.DEVNULL, timeout=900)
    print('wv', 'converted', len(old), '; failed', [os.path.basename(a) for a in old if not os.path.exists(a + 'x')], flush=True)
    save('wv', rows)


ESPER = {'mt': ('https://rules.mt.gov', 'aec52c46-128e-4279-9068-8af5d5432d74', 'Title')}   # site, the code's id there, its top division


def esper(st):
    """Lists of divisions, a record for each rule, and the rule as HTML under its checksum,
    so that a refresh downloads only the texts that changed."""
    host, coll, top = ESPER[st]
    api = f'{host}/api/policy-library-public/collections/{coll}/'
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)   # a few top divisions, for a test
    ls, rows, odd, none = os.path.join(RAW, st, 'ls'), [], [], []

    def listing(u=''):
        got = get(api + 'sections' + (u and '/' + u), os.path.join(ls, (u or 'top') + '.json'), REFRESH)
        return json.loads(got) if got else {'childPolicies': [], 'childSections': []}

    def rules(d, sub):
        for p in d['childPolicies']:
            r = {'n': p['sectionId'], 'h': p['name'], 'st': p['effectiveStatus'], 'sub': p['substatuses'], 'g': sub, 'f': {x['key']: x['value'] for x in p['policyFields'] if x.get('value')}}
            if p['effectiveStatus'] == 'EFFECTIVE':
                q = json.loads(get(f"{api}policies/{p['uuid']}", os.path.join(RAW, st, 'rule', p['uuid'] + '.json'), REFRESH) or b'{"policy": {"policyVersions": [], "currentVersionUuid": ""}}')['policy']
                v = next((x for x in q['policyVersions'] if x['uuid'] == q['currentVersionUuid']), {})
                r['f'].update({x['key']: x['value'] for x in v.get('fields', []) if x.get('value')})
                sha = (v.get('accessibleHtmlDocument') or {}).get('contentHashSha256')
                t = get(f'{host}/policy-library-documents/text/html/{sha}', os.path.join(RAW, st, 'text', sha + '.html')) if sha else None
                if t is None:
                    none.append(r['n'])
                r['html'] = (t or b'').decode('utf-8', 'replace')
            yield r
        for k in d['childSections']:
            yield from rules(listing(k['uuid']), ' · '.join(x for x in (sub, squash(f"{k.get('sectionType') or ''} {k.get('sectionId') or ''}: {k['name']}")) if x))

    for t in listing()['childSections']:
        if only and t['sectionId'] not in only:
            continue
        d = listing(t['uuid'])
        odd += [p['sectionId'] for p in d['childPolicies']]
        for k in d['childSections']:
            got = list(rules(listing(k['uuid']), ''))
            c = k['sectionId'] if k['sectionId'].startswith(t['sectionId'] + '.') else f"{t['sectionId']}-{k['sectionId']}"
            if not got:
                continue
            path = os.path.join(RAW, st, 'ch', c + '.json')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(got, f, ensure_ascii=False)
            rows.append([c, squash(k['name']), '', f"{top} {t['sectionId']}: {squash(t['name'])}"])
        print(st, t['sectionId'], len(rows), 'chapters', flush=True)
    print(st, 'rules outside a chapter', odd, '; no text', none, flush=True)
    save(st, rows)


def mt():
    esper('mt')


def nh():
    """The list of agencies, each one's table of contents, then the pages it links to, most with one chapter each. The links
    still name the site's former hosts; the same file names are on this one. A short set of rules has no separate contents."""
    base = 'https://gc.nh.gov/rules/'
    PACE[0] = 11.0   # robots.txt asks for a pause of 11 seconds
    d = os.path.join(RAW, 'nh')
    page = get(base + 'about_rules/listagencies.aspx', os.path.join(d, 'index.html'), REFRESH).decode('utf-8', 'replace')
    rows, seen, gone, agencies = [], set(), [], []
    for m in re.finditer(r'(?is)<a\b[^>]*href="[^"]*state_agencies/([^"/]+?)\.html?(?:#[^"]*)?"[^>]*>(.*?)</a>', page):
        if m.group(1).lower() not in [a for a, _ in agencies]:
            agencies.append((m.group(1).lower(), text(m.group(2))))
    if len(agencies) < 100:
        sys.exit(f'STOP: only {len(agencies)} agencies on the list')
    for i, (a, name) in enumerate(agencies, 1):
        data = get(f'{base}state_agencies/{a}.html', os.path.join(d, 'ls', a + '.html'), REFRESH)
        if data is None:
            gone.append(a)
            continue
        s = data.decode('cp1252', 'replace')
        files = []
        for f in re.findall(r'(?i)href="(?:[^"]*/)?([a-z][\w.-]*?\d[\w.-]*)\.html?(?:#[^"]*)?"', s):
            if f.lower() not in files and not f.lower().startswith('source'):
                files.append(f.lower())
        if not files:   # the page is the rules themselves
            files = [a]
            os.makedirs(os.path.join(d, 'ch'), exist_ok=True)
            with open(os.path.join(d, 'ch', a + '.html'), 'wb') as f:
                f.write(data)
        rows += [[f, '', '', name] for f in files if f not in seen and not seen.add(f)]
        if i % 20 == 0:
            print('nh', i, 'of', len(agencies), 'agencies;', len(rows), 'files', flush=True)
    print('nh', len(agencies), 'agencies; not found', gone, flush=True)
    for a in agencies[:12]:
        print('  ', a, flush=True)
    save('nh', rows)
    pages('nh', [r[0] for r in rows], lambda f: f'{base}state_agencies/{f}.html')


def ri():
    """One page lists the titles, chapters and subchapters; each subchapter's page lists its parts; a part's page has the whole
    regulation. rows: ["100-RICR-40-00-1", name, date in force, title]."""
    base = 'https://rules.sos.ri.gov/'
    PACE[0] = 10.0   # at one a second it answered 429 (too many requests) after a minute; if it does again, leave Rhode Island out
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    d = os.path.join(RAW, 'ri')
    index = get(base + 'Organizations', os.path.join(d, 'index.html'), REFRESH).decode('utf-8', 'replace')
    subs = list(dict.fromkeys(re.findall(r'/Organizations/SubChapter/(\d{3}-\d{2,3}-\d\d)"', index)))
    if len(subs) < 200:
        sys.exit(f'STOP: only {len(subs)} subchapters on the list')
    rows = []
    for sub in subs:
        if only and sub[:3] not in only:
            continue
        s = (get(f'{base}Organizations/SubChapter/{sub}', os.path.join(d, 'ls', sub + '.html'), REFRESH) or b'').decode('utf-8', 'replace')
        t = re.search(r'(?s)&lt;&lt; Title (\d+)\s*<span> - </span>\s*(.*?)</a>', s)
        parts = {}
        for n, label in re.findall(r'(?s)regulations/Part/(%s-\d+[A-Z]?)"[^>]*>\s*<label[^>]*>(.*?)</label>' % sub, s, re.I):
            parts[n] = re.sub(r'\s*\(\d{3}-RICR[^)]*\)$', '', text(label))
        for n, name in parts.items():
            s = get(base + 'regulations/Part/' + n, os.path.join(d, 'ch', n.replace('-', '-RICR-', 1) + '.html'), REFRESH)
            if s is None:
                print('  not found', n, flush=True)
                continue
            if re.search(rb'<strong>\s*(IN)?ACTIVE RULE', s + b'<strong>ACTIVE RULE').group(1):   # no longer in force
                continue
            m = re.search(r'Effective\s*(\d\d)/\d\d/(\d{4})', text(s.decode('utf-8', 'replace')))
            rows.append([n.replace('-', '-RICR-', 1), '' if re.fullmatch(r'Part \w+', name) else name, f'{m.group(2)}-{m.group(1)}' if m else '', f'Title {t.group(1)}: {text(t.group(2))}' if t else 'Title ' + n[:3]])
        print('ri', sub, len(rows), flush=True)
    save('ri', rows)


def ar():
    """The tree the site's own menu loads, level by level, then a page for each section and appendix.
    rows: ["3 CAR pt. 1", name, '', title]; ch/<part>.json: [{n, h, g: subpart, html, notes, off}]."""
    base = 'https://codeofarrules.arkansas.gov/'
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    d = os.path.join(RAW, 'ar')
    below = {'TITLE': 'CHAPTER', 'CHAPTER': 'SUBCHAPTER', 'SUBCHAPTER': 'PART', 'PART': 'SUBPART', 'SUBPART': 'SECTION'}
    ids = ('titleID', 'chapterID', 'subchapterID', 'partID', 'subpartID')

    def tree(kind, node=None):
        q = [str(node.get(k) or '') if node else '' for k in ids]
        url = base + 'Home/GetRulesTreeViewData?levelType=' + kind + ('&' + '&'.join(f'{k}={v}' for k, v in zip(ids, q)) if node else '')
        got = json.loads(get(url, os.path.join(d, 'ls', '-'.join([kind] + [x for x in q if x]) + '.json'), REFRESH))
        if any(not x.get('nodeType') for x in got):
            sys.exit(f'STOP: the tree answered with an error at {url}')
        return got

    def walk(node):
        """The sections and appendixes under a node, each with the subpart it stands in."""
        for k in tree(below[node['nodeType']], node) if node['hasChildren'] else []:
            if k['nodeType'] in ('SECTION', 'APPENDIX'):
                yield k, node['nodeTextFull'] if node['nodeType'] == 'SUBPART' else ''
            else:
                yield from walk(k)

    def parts(node):
        for k in tree(below[node['nodeType']], node) if node['hasChildren'] else []:
            if k['nodeType'] == 'PART':
                yield k
            elif k['nodeType'] in below:
                yield from parts(k)

    rows, n = [], 0
    for t in tree('TITLE'):
        if only and str(t['titleID']) not in only:
            continue
        for p in parts(t):
            c, secs = squash(p['nodeCitation']), []
            for k, sub in walk(p):
                a = k['nodeType'] == 'APPENDIX'
                url = (f"{base}Rules/Rule?levelType={k['nodeType'].lower()}&titleID={k['titleID']}&chapterID={k.get('chapterID') or ''}&subChapterID={k.get('subchapterID') or ''}"
                       f"&partID={k.get('partID') or ''}&subPartID={'A%s' % k['nodeID'] if a else k.get('subpartID') or ''}&sectionID={'' if a else k['sectionID']}")
                page = (get(url, os.path.join(d, 'sec', f"{'A' if a else ''}{k['nodeID']}.html"), REFRESH) or b'').decode('utf-8', 'replace')
                m = re.search(r'(?s)<div id="docxContent">(.*?)</div>\s*<pre', page)
                x = re.search(r'(?s)<!--Section Notes-->(.*?)</main>', page)
                secs.append({'n': squash(k['nodeCitation']), 'h': squash(k['nodeTextFull']), 'g': squash(sub), 'html': m.group(1) if m else '', 'notes': x.group(1) if x else '',
                             'off': k.get('repealedDateTime') or '', 'reserved': bool(k.get('isReserved')), 'app': a})
                n += 1
                if n % 500 == 0:
                    print('ar', c, n, 'sections', flush=True)
            os.makedirs(os.path.join(d, 'ch'), exist_ok=True)
            with open(os.path.join(d, 'ch', c + '.json'), 'w', encoding='utf-8') as f:
                json.dump(secs, f, ensure_ascii=False)
            rows.append([c, re.sub(r'^Part \w+\.\s*', '', squash(p['nodeTextFull'])), '', re.sub(r'^(Title \d+)\.', r'\1:', squash(t['nodeTextFull']))])
    print('ar', len(rows), 'parts,', n, 'sections and appendixes', flush=True)
    save('ar', rows)


def ut():
    """The JSON the site's own page loads: every current rule, its details title by title, then its Word file (as base64).
    A file is asked for again only when the rule has a new version. rows: ["R51-3", name, date in force, title]."""
    api = 'https://adminrules.utah.gov/api/'
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    UA['Content-Type'] = 'application/json'
    d, rows, gone = os.path.join(RAW, 'ut'), [], []
    os.makedirs(os.path.join(d, 'ch'), exist_ok=True)
    found = json.loads(get(api + 'search', os.path.join(d, 'index.json'), REFRESH, b'{"searchTerm":"","ruleTypeId":51}'))   # 51: rules in force
    titles = sorted((t for a in found for t in a['titleResults']), key=lambda t: t['titleNumber'])
    if len(titles) < 150:
        sys.exit(f'STOP: only {len(titles)} titles on the list')
    for t in titles:
        if only and str(t['titleNumber']) not in only:
            continue
        ask = json.dumps({'ruleTypeId': 51, 'versionIds': [r['ruleVersionId'] for r in t['ruleResults']]}).encode()
        for r in json.loads(get(api + 'ruleVersion', os.path.join(d, 'ls', f"{t['titleNumber']}.json"), REFRESH, ask)):
            c, v = r['ruleReference'].strip().upper(), r['ruleVersionId']
            data = r['docxName'] and get(f"{api}ruleVersionFile/{v}/file/{r['docxName']}", os.path.join(d, 'files', f'{v}.json'), broken=True)
            if not data:
                gone.append(c)
                if len(gone) > 25:
                    sys.exit(f'STOP: {len(gone)} rules without a file: {gone}')
                continue
            with open(os.path.join(d, 'ch', c + '.docx'), 'wb') as f:
                f.write(base64.b64decode(json.loads(data)['fileContent']))
            rows.append([c, squash(r['ruleName']), (r['effectiveDate'] or '')[:7], f"R{t['titleNumber']}: {squash(r['agencyName'])}, {squash(r['titleName'])}"])
        print('ut', t['titleNumber'], len(rows), flush=True)
    print('ut without a file:', len(gone), gone[:20], flush=True)
    save('ut', rows)


def de():
    """The JSON the site's own page loads: the titles, each title's tree, then each regulation. These take a POST with the page's path."""
    api = 'https://regulations.delaware.gov/api/AdminCode/'
    only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
    UA['Content-Type'] = 'application/json'
    rows, empty = [], []

    def ask(kind, url, path):
        return json.loads(get(api + kind, os.path.join(RAW, 'de', path + '.json'), REFRESH, json.dumps({'regulationUrl': url}).encode()) or 'null')

    def leaves(u):
        for k in u.get('regulatoryUnits') or u.get('units') or []:
            if k['treeComponentTypeId'] == 3:
                yield k, u.get('regulationNumber')
            yield from leaves(k)

    for t in json.loads(get(api + 'titles', os.path.join(RAW, 'de', 'titles.json'), REFRESH)):
        if only and t['titleNumber'] not in only:
            continue
        seen = set()
        for k, up in leaves(ask('title', t['publicSiteRegulationUniqueUrl'], 'ls/' + t['titleNumber'])):
            url = k['publicSiteRegulationUniqueUrl']
            if k['isLinkUnit'] or not url or (k['regulationNumber'], k['regulationName']) in seen:   # listed a second time under another agency
                continue
            seen.add((k['regulationNumber'], k['regulationName']))
            c = f"{t['titleNumber']} DE Admin. Code {url.split('/')[-1]}"
            if re.fullmatch(r'\d+\.0', k['regulationNumber'] or ''):   # a section with a page of its own: "12.0" of regulation 1138, at /title7/120
                c = f"{t['titleNumber']} DE Admin. Code {up}-{k['regulationNumber']}"
            elif (k['regulationNumber'] or '').startswith('Part '):   # "Part 264" of regulation 1302
                c = f"{t['titleNumber']} DE Admin. Code {up} {url.split('/')[-1]}"
            d = ask('regulation', url, 'ch/' + c)
            if not d or not d.get('htmlBody'):
                empty.append(c)
            rows.append([c, squash(k['regulationName']), '', re.sub(r'^(Title \d+) ', r'\1: ', squash(t['regulationName']))])
        print('de', t['titleNumber'], len(rows), flush=True)
    print('de', len(rows), 'regulations; no text', empty, flush=True)
    save('de', rows)


if __name__ == '__main__':
    for st in [a for a in sys.argv[1:] if not a.startswith('-')]:
        os.makedirs(os.path.join(RAW, st), exist_ok=True)
        {'nv': nv, 'mn': mn, 'sd': sd, 'sc': sc, 'ia': ia, 'ky': ky, 'nc': nc, 'la': la, 'nd': nd, 'mo': mo, 'in': indiana, 'mi': mi, 'wv': wv, 'mt': mt, 'de': de, 'nh': nh, 'ri': ri, 'ar': ar, 'ut': ut}[st]()
