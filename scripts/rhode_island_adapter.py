"""Read the General Assembly's General Laws pages from the private December archive."""
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
from urllib.parse import urljoin

from tocqueville_adapter import DATA, blocks, build_section, hist_rows, tkey

HOME = 'https://webserver.rilegislature.gov/Statutes/'
ROOT = DATA.parent / 'Rhode Island'
CITE = re.compile(r'R\.I\. Gen\. Laws § ((\d+[A-Z]?(?:\.\d+)?)-(\d+[A-Z]?(?:\.\d+)*)-\.?\d+(?:\.\d+)*[A-Z]?)\.?$')
NOTICE = re.compile(r'\b(repealed|reserved|renumbered|obsolete|superseded|transferred|expired|rejected|deleted|omitted)\b', re.I)
START = re.compile(r'<p style="margin-left:0px"><b>§(?:&nbsp;|\s)')
CONTENT = re.compile(r'<(p|table)\b[^>]*>(.*?)</\1>', re.S)
TABLE = re.compile(r'<(?:td|th)\b([^>]*)>(.*?)</(?:td|th)>', re.S)
FUTURE = re.compile(r'\beffective (\w+ \d{1,2}, 20(?:2[7-9]|[3-9]\d))', re.I)
REPEAL_ONLY = {'7-16-75', '7-16-76', '19-14.4-5.1'}


def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>', '', re.sub(r'<br\b[^>]*>', ' ', s))).split())


def pages():
    manifest = [json.loads(line) for line in (ROOT/'manifest.jsonl').read_text(encoding='utf8').splitlines()]
    urls = {item['url'].lower() for item in manifest}
    if not (ROOT/'DONE').exists() or len(urls) != len(manifest) or HOME.lower() not in urls:
        raise ValueError('Incomplete Rhode Island archive')
    for item in manifest:
        url = item['url']
        if not url.startswith(HOME) or not re.fullmatch(r'[\w./%-]*', url[len(HOME):]):
            raise ValueError(url)
        raw = (ROOT/item['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item['sha256']:
            raise ValueError(url)
        text = raw.decode('utf8')
        if url == HOME or url.lower().endswith('/index.htm'):
            for link in re.findall(r'href="([^"]+)"', text, re.I):
                if urljoin(url, link).lower() not in urls:
                    raise ValueError(f'Missing Rhode Island page {urljoin(url, link)}')
            continue
        yield url, text


def table(text):
    """Rebuild only rows, cell text and numeric spans. Never replay source HTML."""
    rows = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', text, re.S):
        cells = []
        for attrs, value in TABLE.findall(row):
            span = ''.join(f' {k}="{n}"' for k, n in re.findall(r'\b(colspan|rowspan)="(\d+)"', attrs))
            cells.append(f'<td{span}>{html.escape(plain(value))}</td>')
        rows.append('<tr>' + ''.join(cells) + '</tr>')
    out = '<table class="usc-statute-table">' + ''.join(rows) + '</table>'
    if not rows or compact(out) != compact(text):
        raise ValueError('Rhode Island table text mismatch')
    return out


def compact(s):
    return ''.join(plain(s).split())


def fragments(text):
    # Some forms span a table and several unwrapped signature or address
    # lines. Keep those fragments in the same position relative to the cells.
    pos = 0
    for m in CONTENT.finditer(text):
        for value in text[pos:m.start()].split('<br>'):
            if plain(value):
                yield 'line', value
        yield m.groups()
        pos = m.end()
    for value in text[pos:].split('<br>'):
        if plain(value):
            yield 'line', value


def paragraphs(text):
    # Preserve the Assembly's paragraph breaks and the positions of tables.
    lines, tables = [], {}
    for tag, value in fragments(text):
        if tag == 'table':
            marker = f'\ue000{len(tables)}\ue001'
            tables[marker] = table(value)
            lines.append(marker)
        else:
            value = re.sub(r'<(/?)(sub|sup)>', '\ue100' + r'\1\2' + '\ue101', value)
            if line := plain(value):
                lines.append(line)
    result = blocks(lines, None, False, join=False)
    for row in result:
        if row[2] in tables:
            row[2] = tables[row[2]]
        else:
            row[2] = re.sub('\ue100(/?)(sub|sup)\ue101', r'<\1\2>', row[2])
    if compact(''.join(row[2] for row in result)) != compact(text):
        raise ValueError('Unexpected material outside statutory paragraphs')
    return result


def versions(url, source):
    # The filename is not a citation. Some pages share a filename across
    # chapters, others contain two versions or have a mislabeled URL.
    top, body = source.rsplit('</h3>', 1)
    printed = plain(top.rsplit('<h3>', 1)[1]).replace('–', '-')
    if printed in ('R.I. Gen. Laws Chs. 3-8', 'R.I. Gen. Laws Chs. 18-25'):
        return  # unnumbered chapter-level repeal notices
    key, title, ch = CITE.fullmatch(printed).groups()
    chapter = title + '-' + ch
    names = []
    for level, kind, number in [(1, 'Title', title), (2, 'Chapter', ch)]:
        label = plain(re.search(fr'<h{level}>(.*?)</h{level}>', top, re.S)[1])
        names.append(re.fullmatch(kind + ' ' + re.escape(number) + r'\.? (.+)', label, re.I)[1])
    parts = START.split(body)
    if len(parts) < 2:
        raise ValueError('No section heading')
    for part in parts[1:]:
        caption, text = part.split('</p>', 1)
        caption = plain(caption)
        # A trailing orphan § 3 contains only a duplicate history line.
        if key == '27-29.1-7' and caption == '3' and plain(text).startswith('History of Section.'):
            continue
        if not caption.startswith(key):
            raise ValueError(caption)
        heading = caption[len(key):].removeprefix('.').strip()
        if heading.startswith(('—', ',')):
            heading = caption   # retain both ends of a range
        # Exclude the publisher's notes following the history paragraph.
        text, _, tail = text.partition('<p>History of Section.')
        history = 'History of Section. ' + plain(tail.split('</p>', 1)[0]) if tail else ''
        # A few histories include narrative annotations inline. Refer to the
        # Assembly for these rather than reproducing the annotated paragraph.
        dates = list(dict.fromkeys(FUTURE.findall(history)))
        if re.search(r'\b(?:[a-z]{3,} ){3}[a-z]{3,}\b|\. (?:For |See |The |Section |Chapter )', history):
            history = ''
        rows = paragraphs(text)
        sec = {'n': f'§ {key}.', 'h': heading.rstrip('.'), 'b': rows}
        if dates:
            sec['editionNote'] = 'The source history lists changes effective ' + ' and '.join(dates) + '.'
        if not rows:
            if '[Repealed effective January 1, 2028.]' in heading:
                pass  # scheduled repeal printed alongside the pre-2028 text
            elif notice := NOTICE.search(heading):
                sec['st'] = notice[1].lower()
            elif chapter == '23-27.3':
                sec['st'] = 'heading only'
            else:
                raise ValueError(f'No statutory text: {caption}')
            sec['b'] = [[0, '', html.escape(caption)]]
        if history:
            sec['hist'] = hist_rows(history)
        link = f'<a href="{html.escape(url)}" target="_blank" rel="noopener">Rhode Island General Assembly</a>'
        sec['src'] = (html.escape(history) + ' ' + link).strip()
        yield title, chapter, names, key, sec


def earlier_texts(db, cfg, sections, stats):
    """Keep dated comparisons when the Assembly provides only the later text."""
    query = "select id,number,heading,text,status from nodes where code_id=? and level='section'"
    for row in db.execute(query, (cfg['code'],)):
        key = row[1]
        sec = sections.get(key)
        if not sec or 'editionNote' not in sec or 'versions' in sec:
            continue
        node = dict(zip(('id', 'number', 'heading', 'text', 'status'), row))
        prev = build_section('ri', cfg, node, key, sec['n'])
        if prev.get('st') or compact(''.join(x[2] for x in prev['b'])) == compact(''.join(x[2] for x in sec['b'])):
            continue
        prev['h'] += ' [October 14, 2026 copy]'
        prev['src'] = (prev.get('src', '') + ' October 14, 2026 copy via the Tocqueville Project (CC BY 4.0).').strip()
        if key in REPEAL_ONLY:
            date = FUTURE.search(sec['editionNote'])[1]
            prev['editionNote'] = f'The Legislature lists a repeal effective {date}. The text below is from October 14, 2026.'
            prev['src'] += ' <a ' + sec['src'].split('<a ', 1)[1]
            prev['versions'] = [sec]
            sections[key] = prev
        else:
            sec['versions'] = [prev]
        stats['October comparisons'] += 1


def build(U, write_jur, db, cfg):
    stats, groups, names, sections, chmap = Counter(), {}, {}, {}, {}
    for url, source in pages():
        try:
            for title, chapter, labels, key, sec in versions(url, source):
                names[title], names[chapter] = labels
                ids = groups.setdefault(title, {}).setdefault(chapter, [])
                if key not in sections:
                    # Two supplemental downloads were appended to the manifest.
                    if key in ('6A-9-102', '31-41.2-3'):
                        previous = {'6A-9-102': '6A-9-101', '31-41.2-3': '31-41.2-2'}[key]
                        ids.insert(ids.index(previous) + 1, key)
                    else:
                        ids.append(key)
                    sections[key] = sec
                else:
                    # Show the dated text applicable at collection first in these two cases.
                    if key in ('21-28-3.32', '46-23-12'):
                        sections[key], sec = sec, sections[key]
                    sections[key].setdefault('versions', []).append(sec)
                    stats['additional texts'] += 1
        except Exception as exc:
            raise ValueError(url) from exc
    earlier_texts(db, cfg, sections, stats)
    titles, finds = [], []
    for title, chapters in groups.items():
        tk = chmap[title] = tkey('ri', title)
        outline, ordered = [], []
        for chapter, ids in chapters.items():
            leaves = []
            for key in ids:
                sec = sections[key]
                leaves.append([key, sec['h'], sec.get('st', ''), 0])
                ordered.append((key, sec))
                if 'short title' in sec['h'].lower() and not sec.get('st'):
                    m = re.search(r'cited as (?:the )?[“"]([^"”]{4,135})[”"]', plain(sec['b'][0][2]), re.I)
                    if m:
                        finds.append([m[1].rstrip('.'), tk, key, 1])
            outline.append(['chapter', chapter, names[chapter], leaves])
        write_jur(tk, outline, ordered)
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': names[title], 'pos': True, 'tree': outline}, tk)
        titles.append(dict(t=tk, num=title, h=names[title], n=len(ordered), live=sum('st' not in s for _, s in ordered)))
    return (titles, chmap, len(sections), stats), finds
