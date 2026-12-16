"""Build Kansas from the Revisor's December 2026 chapter indexes and section pages."""
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re

from tocqueville_adapter import DATA, blocks, hist_rows, tkey

ROOT = DATA.parent / 'Kansas'
HOST = 'https://www.ksrevisor.gov'
HOME = HOST + '/ksa.html'
CLOSE = re.compile(r'</div>\s*</div>')
CAPTION = re.compile(r'<span class="stat_caption">(?:[^<]|<span[^>]*>.*?</span>|<(?!/span>))*?</span>')
HISTORY = re.compile(r'<p class="ksa_stat_hist\b[^>]*>|<p class="ksa_stat">\s*<span class="history">\s*History')
STATUS = {'Repealed', 'Reserved', 'Expired', 'Invalid', 'Transferred'}
TABLE = re.compile(r'<table\b[^>]*>(.*?)</table>')
IMAGE = re.compile(r'<img\b[^>]*\balt="([^"]*)"[^>]*>')


def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', '', s)).split())


def compact(s):
    return ''.join(plain(s).split())


def read(f):
    raw = (ROOT / f['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != f['sha256']:
        raise ValueError(f['url'])
    return ' '.join(raw.decode('utf8').split())


def archive():
    manifest = [json.loads(x) for x in (ROOT/'manifest.jsonl').read_text(encoding='utf8').splitlines()]
    files = {f['url']: f for f in manifest}
    if not (ROOT/'DONE').exists() or len(files) != len(manifest):
        raise ValueError('Incomplete Kansas download')
    home = read(files.pop(HOME))
    if '2026 legislative session' not in home:
        raise ValueError('Check Kansas edition')
    for path in re.findall(r'href="(/statutes/ksa_ch\w+\.html)"', home):
        index = read(files.pop(HOST + path))
        ch, title = re.search(r'<h2> Chapter (\w+)\.—(.*?) </h2>', index).groups()
        for article in index.split('<a aria-controls=')[1:]:
            label = plain(article.split('>', 1)[1].split('</a>', 1)[0])
            num, name = re.fullmatch(r'Article ([\w,]+)\.[— ](.+)', label).groups()
            for number, link, heading in re.findall(r'<li> (.*?) <a href="(/statutes/chapters/[\w/]+\.html)">(.*?)</a>', article):
                url = HOST + link
                page = read(files.pop(url))
                _, marker, content = page.partition('<div id="print">')
                if not marker:
                    raise ValueError(url)
                # The section itself gives the end of this repeal range.
                printed = '17-3503 through 17-3505' if number == '17-3503' else plain(number)
                yield ch, plain(title), num, name, printed, plain(heading), url, content
    if files:
        raise ValueError(f'Unindexed Kansas URLs: {list(files)[:3]}')


def aliases(number):
    """Index listed pairs and unambiguous ranges. Never infer a different chapter."""
    if ' through ' not in number:
        return [k for k in re.split(r',? ', number) if k.split('-')[0] == number.split('-')[0]]
    first, last = number.split(' through ')
    if number == '17-12a613 through 17-12a702':
        # The index also prints a separate pair for 701 and 702.
        return [f'17-12a{i}' for i in range(613, 701)]
    if first.split('-')[0] != last.split('-')[0]:
        return [first]
    if first[:-1] == last[:-1] and first[-1].isalpha() and last[-1].isalpha():
        return [first[:-1] + chr(n) for n in range(ord(first[-1]), ord(last[-1]) + 1)]
    # In 9-598 through 9-5,100 the middle number is 9-599. The comma
    # separates the article from a three-digit ordinal, not thousands.
    if ',' in last:
        prefix, end = last.split(',')
        if first.startswith(prefix) and re.fullmatch(r',?\d{2,3}', first[len(prefix):]):
            start = int(first[len(prefix):].strip(','))
            return [prefix + (f',{i}' if i >= 100 else f'{i:02}') for i in range(start, int(end) + 1)]
        return [first, last]
    left, right = (re.fullmatch(r'(.+?[-a-z])(\d+)', k) for k in (first, last))
    if left and right and left[1] == right[1]:
        a, b = int(left[2]), int(right[2])
        if 0 < b - a < 100 and a // 100 == b // 100:
            numbers = [left[1] + str(i).zfill(len(left[2])) for i in range(a, b + 1)]
            if numbers[0] == first and numbers[-1] == last:
                return numbers
    return [first, last]


def paragraphs(text):
    """Rebuild tables from cell text and numeric spans. Preserve list rows in order."""
    from rhode_island_adapter import table
    tables = {}

    def embed(m):
        key = f'\ue000{len(tables)}\ue001'
        tables[key] = table(m[1])
        return '<p>' + key + '</p>'

    marked = TABLE.sub(embed, text).replace('</span><span class="ksa_stat_8pt_right">', '</span> <span>')
    lines = [line for x in re.split(r'</(?:p|li|div)>|<br\s*/?>', marked) if (line := plain(x))]
    rows = blocks(lines, None, False, join=False)
    for row in rows:
        if row[2] in tables:
            row[2] = tables[row[2]]
    if compact(''.join(x[2] for x in rows)) != compact(text):
        raise ValueError('Kansas paragraph or table mismatch')
    return rows


def dated_text(number, tail, later, link):
    """Extract the earlier statute only between its printed number and history."""
    marker = f'effective until January 1, 2027: </p>'
    if marker not in tail:
        if number != '65-28a18':
            raise ValueError('Missing prior text')
        return later
    start = tail.split(marker, 1)[1]
    earlier, history = re.split(r'<p class="ksa_8pt_body">\s*(?:<b>)?History:', start, 1)
    history = 'History: ' + plain(history.split('</p>', 1)[0])
    _, header, text = plain(earlier).split('. ', 2)
    if not plain(earlier).startswith(number + '. ') or not text or 'ksa_8pt_title' in earlier:
        raise ValueError('Check dated section boundaries')
    raw = earlier.split(header + '.', 1)[1]
    rows = paragraphs(raw)
    if compact(''.join(x[2] for x in rows)) != compact(text):
        raise ValueError('Prior text mismatch')
    return dict(n=later['n'], h=header + ' [Effective until January 1, 2027.]',
                b=rows, hist=hist_rows(history), src=html.escape(history) + ' ' + link,
                versions=[later])


def section(number, label, url, source):
    # Statutory text ends at the two closing containers. Case annotations,
    # commentary and cross references follow them, including on repealed pages.
    source = re.sub(r'<!--.*?-->', '', source)
    content, tail = CLOSE.split(source, 1)
    if re.search(r'ksa_8pt_(?:title|body|ca)|rightbarTitle', content):
        raise ValueError('Notes inside statutory boundaries')
    content = content.split('<span class="stat_number">', 1)[1]
    history = ''
    if m := HISTORY.search(content):
        history = plain(content[m.start():])
        content = content[:m.start()]
    # Empty caption spans can occur inside a form or a table far into the body.
    captions = [m for m in CAPTION.finditer(content) if plain(m[0])]
    cut = captions[-1].end() if captions else len(content)
    header, text = plain(content[:cut]), content[cut:]
    match = re.match(''.join(re.escape(c) + r'\s*' for c in number if not c.isspace()) + r'(?:\.|$)', header)
    if not match:
        raise ValueError((number, header[:70]))
    heading = header[match.end():].strip().rstrip('.') or label.rstrip('.')
    if heading == "[See Revisor's Note]":
        heading = label.rstrip('.')
    key = number.split(' through ')[0].replace(' ', '')
    sec = {'n': f'§ {number}.', 'h': heading}
    if number in ('82a-810a, 82-810b', '72-5375 through 75-5377'):
        sec['editionNote'] = 'The Revisor prints different chapter numbers in this transfer entry. Check the original page.'
    if url.endswith('/016_002_0002.html'):
        # Keep the earlier link distinct from the unrelated live 16-102.
        key = '16-202'
        sec['editionNote'] = ('The Article 2 repeal page prints 16-102, also used in Article 1. '
                              'This record retains the October index key 16-202 for lookup.')
    if '<img' in text:
        sec['editionNote'] = 'For the graphics, see the Revisor’s original page linked below.'
        text = IMAGE.sub(r' [Graphic: \1] ', text)
    if number == '16-205':
        # Render the stacked fraction in reading order.
        text, count = re.subn(r'<div style="text-align: center">2mc</div> <div [^>]+> R = <hr [^>]+> where </div> <div [^>]+>p\(n \+ 1\)</div>',
                              '<p>R = 2mc / (p(n + 1)) where</p>', text)
        if count != 1:
            raise ValueError('Check fraction in 16-205')
    if 'History:' in plain(text):
        raise ValueError('Unparsed history')
    rows = paragraphs(text)
    if not rows:
        if heading in STATUS:
            sec['st'] = heading.lower()
        elif heading == "Revisor's Note" or number in ('77-104', '77-123', '64-1101'):
            sec['st'] = 'heading only' if number == '64-1101' else 'reference only'
        else:
            raise ValueError(f'No body for {number}: {heading}')
        if heading == 'Transferred':
            # Extract only the factual destination numbers, never the note.
            dest = re.search(r'transferred to (\d+[a-z]?-[\da-z,-]+(?: (?:through |and )?\d+[a-z]?-[\da-z,-]+)*)\.', plain(tail), re.I)
            if dest:
                sec['h'] = 'Transferred to ' + dest[1]
        rows = [[0, '', html.escape(sec['h'])]]
    sec['b'] = rows
    if history:
        sec['hist'] = hist_rows(history)
    link = f'<a href="{url}" target="_blank" rel="noopener">Kansas Office of Revisor of Statutes</a>'
    sec['src'] = (html.escape(history) + ' ' + link).strip()
    if history.endswith('January 1, 2027.'):
        sec['h'] += ' [Effective January 1, 2027.]'
        sec = dated_text(number, tail, sec, link)
    return key, sec


def build(U, write_jur, or_case):
    stats, titles, chmap, finds = Counter(), [], {}, []
    groups, names, lookup, entries = {}, {}, {}, {}
    for ch, title, art, name, number, label, url, page in archive():
        tk = tkey('ks', ch)
        names[ch], names[ch, art] = or_case(title), or_case(name)
        ids = groups.setdefault(ch, {}).setdefault(art, [])
        try:
            key, sec = section(number, label, url, page)
        except Exception as exc:
            raise ValueError(url) from exc
        if key in entries or not key.startswith(ch + '-'):
            raise ValueError(key)
        entries[key] = sec
        ids.append(key)
        if ' ' in number:
            for alt in aliases(number):
                if alt != key:
                    lookup.setdefault(ch, {}).setdefault(alt, set()).add(key)
            sec['h'] = number + ' — ' + sec['h']
        short = re.search(r'cited as (?:the )?[“"]?([\w ’,–-]{4,100} (?:act|code))\b', plain(sec['b'][0][2]), re.I)
        if short:
            finds.append([short[1], tk, key, 1])
    # The new index starts Article 27 at 21-2705a. Retain the earlier transfer.
    groups['21']['27'].insert(0, '21-2701')
    entries['21-2701'] = dict(n='§ 21-2701 through 21-2705.', h='21-2701 through 21-2705 — Transferred',
                              st='transferred', b=[[0, '', 'Transferred to 41-2701 through 41-2705.']],
                              src='October 14, 2026 transfer record via the Tocqueville Project (CC BY 4.0).')
    for alt in aliases('21-2701 through 21-2705'):
        lookup['21'][alt] = {'21-2701'}
    for ch, articles in groups.items():
        tk = chmap[ch.upper()] = tkey('ks', ch)
        outline, ordered = [], []
        for art, ids in articles.items():
            leaves = []
            for k in ids:
                s = entries[k]
                leaves.append([k, s['h'], s.get('st', ''), 0])
                ordered.append((k, s))
            outline.append(['article', art, names[ch, art], leaves])
        write_jur(tk, outline, ordered)
        extra = {k: next(iter(v)) for k, v in lookup.get(ch, {}).items() if k not in entries and len(v) == 1}
        stats['aliases'] += len(extra)
        data = {'t': tk, 'h': names[ch], 'pos': True, 'tree': outline, 'aliases': extra}
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', data, tk)
        titles.append(dict(t=tk, num=ch, h=names[ch], n=len(ordered), live=sum('st' not in s for _, s in ordered)))
    return (titles, chmap, len(entries), stats), finds
