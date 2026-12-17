"""Cache full Vermont chapters, one request per 30 seconds. Run with --fetch.

Checked Dec 14, 2026: legislature.vermont.gov/robots.txt asks for a 30s
delay and disallows four bill paths, not statutes. The site's disclaimers
(/home/site-resources/disclaimers) don't restrict reading or bulk access.
State website copyright applies to site materials. Use only statutory text,
never annotations. The legislature marks the online edition unofficial.
"""
import html
import json
from pathlib import Path
import re
import sys
from statefetch_common import Fetcher

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/vt'
HOST = 'https://legislature.vermont.gov'


def fetch():
    ROOT.mkdir(exist_ok=True, parents=True)
    if (ROOT / 'supplement/DENIED').exists():
        raise SystemExit('Stopped after access denial')
    folder = ROOT / 'supplement'
    folder.mkdir(exist_ok=True)
    lock = (folder / 'lock').open('a+')
    if sys.platform == 'win32':
        import msvcrt
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    f = Fetcher(delay=30.5)
    f.last = max((p.stat().st_mtime for p in ROOT.rglob('*') if p.suffix in ('.html', '.txt', '.404')), default=0)

    def get(url, name):
        path = ROOT / name
        if (ROOT / 'PAUSED').exists():
            raise SystemExit('Paused')
        try:
            data = f.get(HOST + url, str(path))
        except SystemExit as exc:
            if 'STOP' in str(exc):
                (folder / 'DENIED').write_text(str(exc))
            raise
        if not data:
            raise ValueError(f'No content at {url}')
        text = data.decode('utf-8')
        if 'Access Denied' in text:
            (folder / 'DENIED').write_text(url)
            raise SystemExit('Access denied')
        if 'The Vermont Statutes Online' not in text or '</html>' not in text:
            raise ValueError(f'Unexpected page at {url}')
        return text

    home = get('/statutes/', 'index.html')
    titles = list(dict.fromkeys(re.findall(r'href="/statutes/title/(\d+[A-Z]?)"', home)))
    if len(titles) < 33:
        raise ValueError('Check title list')
    chapters = []
    for t in titles:
        title = get(f'/statutes/title/{t}', f'titles/{t}.html')
        chs = chapter_ids(t, title)
        if not chs:
            raise ValueError(f'No chapters: {t}')
        print(f'Title {t}: {len(chs)} chapters', flush=True)
        for c in chs:
            get(f'/statutes/fullchapter/{t}/{c}', extra_chapter(t, c) if '*' in c else f'chapters/{t}/{c}.html')
            chapters.append((t, c))
            print(f'{len(chapters)} chapters cached, latest {t}/{c}', flush=True)
    supplement(get)
    (ROOT / 'lists.json').write_text(json.dumps(chapters))
    (ROOT / 'DONE').write_text(f'{len(chapters)} chapters')


def plain(fragment):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', fragment)).split())


ITEM = re.compile(r'<li>\s*<p></p>\s*(?:<div>(.*?)</div>\s*)?</li>', re.S)
HEADER = re.compile(r'<b>§+\s*([\w,.\-–— ]+?)\.(?:\s+|(?=</b>))(.*?)</b>', re.S)
HISTORY = re.compile(r'\s*\(((?:Added|Amended|Repealed|Renumbered|Redesignated|Recodified|Enacted|Repealed by|Repealed\.) \d{4}\b.*)\)\s*$')
NOTICE = re.compile(r'^\[?(Repealed|Reserved|Recodified|Redesignated|Omitted|Expired|Renumbered|Transferred|Deleted|Eliminated|Reclassified)\b', re.I)
# Later entry is the controlling notice, or has an effective date before this snapshot.
LAST = {('03', '2222d'), ('04', '38'), ('10', '2675'), ('16', '2959a'), ('18', '1671'),
        ('16', '1692'), ('26', '661')}
GAPS = {('16', '005'): ['201-205', '205'], ('26', '037'): ['2071-2074', '2111-2114', '2151-2159'],
        ('18', '231'): ['9700']}


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def chapter_ids(t, title):
    return list(dict.fromkeys(re.findall(fr'href="/statutes/chapter/{t}/([\w.*-]+)"', title)))


def extra_chapter(t, c):
    return f'supplement/fullchapter/{t}/{c.replace("*", "_star")}.html'


def supplement(get):
    """Resume after the first archive. Use a Windows-safe filename for literal stars."""
    for t, c in GAPS:
        get(f'/statutes/chapter/{t}/{c}', f'supplement/chapter/{t}/{c}.html')
    get('/statutes/section/18/231/09700', 'supplement/section/18/231/09700.html')
    for c in APP_GAPS:
        get(f'/statutes/chapter/24APPENDIX/{c}', f'supplement/chapter/24APPENDIX/{c}.html')
    for path in APP_SAMPLES:
        get(f'/statutes/section/24APPENDIX/{path}', f'supplement/section/24APPENDIX/{path}.html')
    for t in re.findall(r'href="/statutes/title/(\d+APPENDIX)"', read('index.html')):
        title = get(f'/statutes/title/{t}', f'supplement/title/{t}.html')
        if t == '03APPENDIX':  # Executive orders
            continue
        for c in chapter_ids(t, title):
            get(f'/statutes/fullchapter/{t}/{c}', extra_chapter(t, c))


def link(path):
    return f'<a href="{HOST}/statutes/{html.escape(path)}" target="_blank" rel="noopener">Vermont General Assembly</a>'


def text_blocks(body):
    from tocqueville_adapter import blocks
    from rhode_island_adapter import table, compact
    tables = {}

    def capture(m):
        tag = f'\ue000{len(tables)}\ue001'
        tables[tag] = table(m[0])
        return f'</p>{tag}</p>'

    marked = re.sub(r'<table\b[^>]*>.*?</table>', capture, body, flags=re.S)
    lines = [v for x in re.split(r'</(?:p|div|center)>|<br\b[^>]*>', marked) if (v := plain(x))]
    hist = ''
    if lines and (m := HISTORY.search(lines[-1])):
        hist = m[1]
        lines[-1] = lines[-1][:m.start()].strip()
        if not lines[-1]:
            lines.pop()
    out = blocks(lines, None, False, join=False)
    for b in out:
        if b[2] in tables:
            b[2] = tables.pop(b[2])
    rendered = ''.join(b[2] for b in out) + (f'({html.escape(hist)})' if hist else '')
    if tables or compact(rendered) != compact(body):
        raise ValueError('Vermont body mismatch')
    return out, hist



APP_GAPS = {'108C': 5, '110': 1, '114G': 1, '151': 35}
APP_SAMPLES = ('108C/00108B-5', '114G/00114G.', '151/00707')
# Preserve links to older ranges and accept both numbers printed in the
# Burlington text and the local numbers used in its chapter index.
APP_ALIASES = {
    'vt16appendix': {'9/9-1-': '9/9-1-9-10'},
    'vt24appendix': {
        '3/3-92': '3/92', '3/3-330': '3/330', '3/3-374': '3/374',
        '3/374-400': '3/375-400', '283/1-21': '283/1-21,24-26,and28-31',
        **{f'108C/108B-{i}': f'108C/{i}' for i in range(1, 6)},
    },
}


def appendix_names(tk, chapters):
    from tocqueville_adapter import flatten_leaves
    for chapter in chapters:
        first = None
        for key, name, status, _ in flatten_leaves([chapter]):
            if not status or status == 'earlier edition':
                if not first:
                    first = key, status
                if status:
                    yield [name, tk, key, 0]
        if first and tk != 'vt10appendix':
            suffix = ' [2025 session]' if first[1] else ''
            yield [chapter[2] + ' charter' + suffix, tk, first[0], 1]


def appendix_gaps(c, page, old):
    """Resolve each blank in place, including the repeated St. Johnsbury 707."""
    if c not in APP_GAPS:
        return []
    source = read(f'supplement/chapter/24APPENDIX/{c}.html')
    anchors = re.findall(r'<a href="/statutes/section/24APPENDIX/([^"]+)">(.*?)</a>', source, re.S)
    result = []
    for (path, label), x in zip(anchors, ITEM.findall(page), strict=True):
        if x:
            continue
        if path.split('/')[0] != c:
            raise ValueError(path)
        line = plain(label)
        if c == '110':
            if not line.startswith('App. § 110-1-5. Repealed.'):
                raise ValueError(line)
            result.append(('1-5', {'n': '§ 110/1-5.', 'h': line.split('. ', 2)[2], 'st': 'repealed',
                                   'b': [[0, '', html.escape(line)]], 'src': link('chapter/24APPENDIX/110')}))
            continue
        if path in APP_SAMPLES and items_present(read(f'supplement/section/24APPENDIX/{path}.html')):
            raise ValueError(f'Review restored {path}')
        k = path.split('/')[1].lstrip('0').rstrip('.')
        if c == '108C':
            # The Legislature files Calais as 108C but prints 108B in its links.
            k = k.removeprefix('108B-')
        if (c, k) == ('151', '707') and result and result[-1][0] == k:
            result.append(None)
            continue
        sec = old.get(f'{c}/{k}')
        if sec is None:
            if old:
                raise ValueError(path)
            result.append(None)  # --check has no prior edition.
            continue
        note = '2025-session copy. The Legislature’s 2026 chapter page has no text for this entry.'
        if c == '108C':
            note += ' The state index files Calais under chapter 108C but prints 108B in its section numbers.'
        if (c, k) == ('151', '707'):
            note += ' The index lists a contingent version and another effective January 1, 2031. Check applicability.'
        sec['editionNote'] = note
        sec['h'] += ' [2025 session]'
        sec['st'] = 'earlier edition'
        sec['src'] = (sec.get('src', '') + ' ' + link(f'chapter/24APPENDIX/{c}')).strip()
        result.append((k, sec))
    if len(result) != APP_GAPS[c]:
        raise ValueError((c, len(result)))
    return result


def section(t, c, x, old):
    from tocqueville_adapter import hist_rows, first_words
    x = x.split('<h5><u>Notes</u></h5>', 1)[0]
    appendix = t.endswith('APPENDIX')
    if t == '16APPENDIX' and c == '023' and 'Editor’s note—2004.' in x:
        # Winooski § 23-17 ends before the note quoting separate city elections.
        x = x[:x.rindex('<p', 0, x.index('Editor’s note—2004.'))]
        if '§ 23-17.' not in x or 'May 3, 2012.' not in x:
            raise ValueError('Review Winooski charter boundary')
    head = HEADER.search(x)
    if appendix and not head:
        head = re.search(r'<b>§+\s*([\w.-]+)\s+(.*?)</b>', x, re.S)
    if not head or re.search(r'<h[1-6]|<img|<script|editor.s note', x, re.I):
        raise ValueError((t, c, plain(x)[:65]))
    key = re.sub(r'\s+', '', head[1]).replace('–', '-').replace('—', '-')
    label = plain(head[2])
    if t == '24APPENDIX' and c == '003' and key in ('3-92', '3-374'):
        key = key[2:]
    address = c.lstrip('0') + '/' + key if appendix else key
    if (t, key) == ('24', '9999') and 'For INDEX see INDEX VOLUMES' in x:
        return None  # Publisher's index pointer
    body, hist = text_blocks(x[head.end():])
    notice = NOTICE.match(label)
    status = notice[1].lower() if notice else ''
    if status and body and body[0][2] == '()' and len(body) == 1:
        body = []
    if appendix and status and len(body) == 1 and body[0][2].startswith('(Renumbered '):
        if hist or not body[0][2].endswith(')'):
            raise ValueError(address)
        hist = html.unescape(body[0][2][1:-1])
        body = []
    if body and not (status == 'repealed' and body[0][2].startswith('(')):
        status = ''  # § 1652, Reserved name, has operative text.
    elif ' [' in label and re.search(r'\[(?:Contingently )?(?:Repealed|Renumbered)\b', label, re.I):
        status = 'renumbered' if 'Renumbered' in label else 'repealed'
    if (t, key) == ('24', '314') and status and body:
        if len(body) != 1 or not body[0][2].startswith('(2023 No. 30,'):
            raise ValueError('Review 24 V.S.A. § 314')
        hist = body[0][2][1:-1]
        body = []
    if appendix and not body and not status:
        if not (label.startswith('[') or '[Transitional' in label or (t == '16APPENDIX' and c == '005')):
            raise ValueError((t, c, key, label))
        heading = old.get(address, {}).get('h') or 'Heading only'
        sec = {'n': f'§ {address}.', 'h': heading, 'st': 'heading only',
               'b': [[0, '', 'The Legislature provides a heading without provision text.']],
               'src': link(f'fullchapter/{t}/{c}')}
        if hist:
            sec['src'] = html.escape(hist) + ' ' + sec['src']
            sec['hist'] = hist_rows(hist)
        return key, sec
    if not body and not status:
        raise ValueError((t, c, key, label))
    # Reuse existing attributed headings only where they still match. New
    # sections get their opening words, not newly scraped editorial catchlines.
    prev = old.get(address, {})
    name = label.split(' [')[0].rstrip('.')
    heading = prev.get('h', '').split(' [')[0] if prev else ''
    if status:
        heading = label if notice else label.split(' [', 1)[1].rstrip(']')
    elif not heading or name != heading.rstrip('.'):
        heading = first_words(' '.join(plain(b[2]) for b in body)) or 'Section ' + key
    note = plain(x[:head.start()])
    if note and (t, key) not in {('08', '6043'), ('06', '2676')}:
        raise ValueError((t, key, note))
    if not status and ' [' in label:
        heading += ' [' + label.split(' [', 1)[1]
    if t == '24APPENDIX':
        heading = {'3/374': 'Burlington Office of Racial Equity, Inclusion, and Belonging',
                   '129F/5': 'Panton recall of elected town officers',
                   '171/21': 'Williston property assessments and assessor qualifications'}.get(address, heading)
    if (t, key) == ('01', '379'):
        heading = 'Vermont Libraries Day'
    sec = {'n': f'§ {address}.', 'h': heading,
           'b': body or [[0, '', html.escape(heading)]],
           'src': (html.escape(hist) + ' ' if hist else '') + link(f'fullchapter/{t}/{c}')}
    if hist:
        sec['hist'] = hist_rows(hist)
    if status:
        sec['st'] = status
    if t == '21' and label.endswith('[Repealed effective July 1, 2026]'):
        sec['st'] = 'repealed'
    if (t, key) in {('32', '8522'), ('32', '7737')}:
        sec['st'] = 'future change'
        sec['editionNote'] = 'The Legislature lists a change effective July 1, 2027. This entry is a notice.'
    if note:
        sec['editionNote'] = note if t == '08' else 'Consult the Legislature for the effective date of the amendment.'
    return key, sec


def gaps(t, c):
    ids = GAPS.get((t, c), [])
    if not ids:
        return []
    source = read(f'supplement/chapter/{t}/{c}.html')
    anchors = re.findall(r'<a href="/statutes/section/.*?">(.*?)</a>', source, re.S)
    result = []
    for k, a in zip(ids, anchors[:len(ids)], strict=True):
        line = plain(a)
        if not line.lstrip('§ ').startswith(k + '. '):
            raise ValueError((t, c, line))
        if k == '9700':
            if items_present(read('supplement/section/18/231/09700.html')):
                raise ValueError('Review restored 9700 text')
            result.append(None)
        elif 'Repealed.' in line:
            result.append(f'<b>{html.escape(line)}</b>')
    if len(result) != len(ids):
        raise ValueError((t, c, ids))
    return result


def items_present(s):
    return plain(s.split('<ul class="item-list statutes-detail">')[1].split('</ul>')[0])


def title(tk, kids, out):
    """Rebuild in legislative order. Keep one address per printed number."""
    from tocqueville_adapter import flatten_leaves
    t = re.sub(r'^\d+', lambda m: m[0].zfill(2), tk[2:].upper())
    old = {leaf[0]: out.pop((tk, leaf[0])) for leaf in flatten_leaves(kids)}
    chapters, entries = [], {}
    appendix = t.endswith('APPENDIX')
    index = 'supplement/title' if appendix else 'titles'
    ids = chapter_ids(t, read(f'{index}/{t}.html'))
    if not ids:
        raise ValueError(f'No chapters in title {t}')
    for c in ids:
        s = read(extra_chapter(t, c) if appendix or '*' in c else f'chapters/{t}/{c}.html')
        if 'actions of the 2026 session' not in s or f'href="/statutes/chapter/{t}/{c}"' not in s:
            raise ValueError((t, c))
        main = s.split('class="statute-chapter"')[1]
        name = plain(re.search(r'<span class="caps">(.*?)</span>', main, re.S)[1])
        rows = []
        chapters.append(['chapter', c.lstrip('0'), name, rows])
        missing = appendix_gaps(c, s, old) if t == '24APPENDIX' else gaps(t, c)
        found = 0
        for i, part in enumerate(main.split('<ul class="item-list statutes-list">')):
            group = rows
            if i:
                sub = re.search(r'Subchapter <span class="dirty">(.*?)</span>: <span class="caps">(.*?)</span>', part, re.S)
                group = []
                rows.append(['subchapter', plain(sub[1]).lstrip('0'), plain(sub[2]), group])
            for item in ITEM.finditer(part):
                x = item[1]
                if x is None and appendix:
                    result = missing.pop(0)
                else:
                    if x is None:
                        x = missing.pop(0)
                        if x is None:
                            continue
                    else:
                        found += 1
                    result = section(t, c, x, old)
                if not result:
                    continue
                key, sec = result
                if appendix:
                    key = c.lstrip('0') + '/' + key
                elif item[1] is None:
                    sec['src'] = link(f'chapter/{t}/{c}')
                leaf = [key, sec['h'], sec.get('st', ''), 0]
                entries.setdefault(key, []).append((sec, group, leaf))
                group.append(leaf)
        if missing or (not found and (t, c) not in GAPS and not (appendix and c in APP_GAPS)) or found != main.count('<b>§'):
            raise ValueError((t, c, found))

    for key, choices in entries.items():
        sec, _, leaf = choices.pop(-1 if (t, key) in LAST else 0)
        for other, parent, row in choices:
            parent[:] = [item for item in parent if item is not row]
            sec.setdefault('versions', []).append(other)
        if (t, key) == ('32', '7737') and key in old:
            prior = old[key]
            prior['editionNote'] = '2025-session text. The Legislature lists renumbering to § 7703 effective July 1, 2027.'
            prior['versions'] = [sec]
            prior['src'] = (prior.get('src', '') + ' ' + sec['src'][sec['src'].index('<a '):]).strip()
            sec = prior
            leaf[1:3] = [sec['h'], '']
        out[tk, key] = sec
    if appendix:
        aliases = APP_ALIASES.get(tk, {})
        if old and (old.keys() - entries.keys() - aliases.keys() or
                    any(alias in entries or target not in entries for alias, target in aliases.items())):
            raise ValueError(f'Review changed appendix addresses in {tk}')
        return chapters
    for chapter in chapters:
        chapter[3][:] = [row for row in chapter[3] if row[0] != 'subchapter' or row[3]]
    chapters = [ch for ch in chapters if ch[3]]
    earlier = []
    for k, sec in old.items():
        if k in entries:
            continue
        note = '2025-session copy. No separate text appears under this number in the 2026 chapter files.'
        combined = {'1395a': '1395,1395a', '1400': '1399,1400'}.get(k) if t == '10' else None
        if combined:
            notice = out[tk, combined]
            if notice.get('st') != 'repealed':
                raise ValueError(combined)
            note = f'2025-session copy. The Legislature lists a repeal under §§ {combined.replace(",", ", ")}.'
            sec['src'] = (sec.get('src', '') + ' ' + link('fullchapter/10/048')).strip()
            sec['st'] = 'repealed'
        sec['editionNote'] = note
        sec['st'] = sec.get('st') or 'earlier edition'
        sec['h'] = sec['h'] + ' [2025 session]'
        earlier.append([k, sec['h'], sec['st'], 0])
        out[tk, k] = sec
    if earlier:
        chapters.append(['division', '', 'Earlier edition · 2025 session', earlier])
    return chapters


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    if '--check' in sys.argv:
        for t in re.findall(r'href="/statutes/title/(\d+(?:APPENDIX|[A-Z])?)"', read('index.html')):
            if t == '03APPENDIX':
                continue
            out = {}
            title('vt' + t.lstrip('0').lower(), [], out)
            print(t, len(out))
