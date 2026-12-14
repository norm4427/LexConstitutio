"""Wyoming Legislature title PDFs, July 2026. Run with --fetch to cache titles."""
import html
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/wy'
HOME = 'https://www.wyoleg.gov/stateStatutes/StatutesDownload'
NUMBER = re.compile(r'^(\d+(?:\.1)?-[\w.]+-\w+(?:\.\d+)?)\.?\s+(.+)')


def fetch():
    ROOT.mkdir(parents=True, exist_ok=True)
    for title in [*range(1, 35), 34.1, *range(35, 43), 99]:
        file = ROOT / f'{title}.pdf'
        if file.exists():
            continue
        url = f'https://wyoleg.gov/statutes/compress/Title{str(title).zfill(2)}.pdf'
        for attempt in range(5):
            time.sleep(1 + attempt * 4)
            try:
                with urllib.request.urlopen(url, timeout=60) as response:
                    pdf = response.read()
                if not pdf.startswith(b'%PDF') or b'%%EOF' not in pdf[-1024:]:
                    raise ValueError(url)
                file.write_bytes(pdf)
                break
            except urllib.error.HTTPError as exc:
                if exc.code < 500 or attempt == 4:
                    raise
            except OSError:
                if attempt == 4:
                    raise


def paragraphs(rows):
    buf = []
    for pg, bold, text in rows + [[0, False, '']]:
        if not text and buf:
            yield page, heading, ' '.join(buf)
            buf = []
        if text:
            if not buf:
                page, heading = pg, bold
            buf.append(text)


def read_pdf(path):
    import pymupdf
    cache = path.with_suffix('.json')
    if not cache.exists() or cache.stat().st_mtime < path.stat().st_mtime:
        rows = []
        with pymupdf.open(path) as pdf:
            for page in pdf:
                for block in page.get_text('dict', flags=0)['blocks']:
                    for line in block.get('lines', []):
                        spans = line['spans']
                        text = ''.join(s['text'] for s in spans).strip()
                        bold = any('Bold' in s['font'] for s in spans if s['text'].strip())
                        rows.append([page.number + 1, bold, text])
        cache.write_text(json.dumps(rows))
    return paragraphs(json.loads(cache.read_text()))


def body_lines(paras):
    path = []
    for text in paras:
        m = re.match(r'^\(([a-zA-Z]+)\)\s+', text)
        if not m:
            yield [0, '', html.escape(text)]
            continue
        label = m[1]
        depth = 0 if len(label) == 1 and label.islower() and label not in ('i', 'v', 'x') else 1
        if label.isupper():
            depth = 2 if len(label) == 1 and label not in ('I', 'V', 'X') else 3
        path = path[:depth] + [label]
        yield [depth, '/'.join(path), f'<span class="usc-num">({label})</span> ' + html.escape(text[m.end():])]


def parse_title(t):
    url = f'https://wyoleg.gov/statutes/compress/Title{t.zfill(2)}.pdf'
    entries, labels, duplicates = {}, {}, set()
    current = None
    rows = read_pdf(ROOT / (t + '.pdf'))
    name = next(rows)[2].split(' - ', 1)[1]
    for page, bold, text in rows:
        if bold:
            m = NUMBER.fullmatch(text)
            if not m or not m[1].startswith(t + '-'):
                raise ValueError((t, page, text))
            key = m[1]
            if key in entries:
                duplicates.add(key)
            current = []
            entries[key] = (page, m[2], current)
            continue
        if re.match(r'^(?:(?:Part|Division) \d+\. |Subarticle [A-Z]\. )', text) and t in ('17','35','40','41') and text[-1] != '.':
            continue
        if t == '17' and re.match(r'^[A-Z]\. \S', text) and text[-1] != '.':
            continue
        text = text.replace('REVISED ARTICLE - 5 -', 'REVISED ARTICLE 5 -')
        group = re.match(r'^(CHAPTER|(?:REVISED )?ARTICLE|PART) ([\d.]+[A-Z]?)\s*(?:-|\.)?\s+(.+)', text)
        if group:
            if group[1] == 'CHAPTER' or (t == '34.1' and group[1].endswith('ARTICLE')):
                labels[group[2].rstrip('.')] = group[3]
            current = None
        elif current is not None:
            current.append(text)
    sections, groups = [], {}
    for key, (page, h, paras) in entries.items():
        chapter = key.split('-')[1]
        status = re.match(r'^(?:Amended and )?(Repealed|Renumbered|Reserved|Terminated|Vetoed)\b', h, re.I)
        link = f'<a href="{url}#page={page}" target="_blank" rel="noopener">Wyoming Legislature, Title {t}, PDF page {page}</a>'
        sec = dict(n=key+'.', h=h, src=link, b=[])
        if key in duplicates or key == '35-11-320' or '\ufffd' in str(paras) or (not paras and not status):
            sec.update(st='Source only', h='Consult the Wyoming Legislature', b=[[0, '', link]])
            print('Source only', key, page)
        elif status:
            sec['st'] = status[1].lower()
            sec['b'] = list(body_lines(paras))
        else:
            sec['b'] = list(body_lines(paras))
        groups.setdefault(chapter, []).append([key, sec['h'], sec.get('st',''), 0])
        sections.append((key, sec))
    tree = [['article' if t == '34.1' else 'chapter', c, labels.get(c,''), kids] for c,kids in groups.items()]
    return name, url, tree, sections


def build_wy():
    from build_state_codes import U, write_jur, or_case
    titles = []
    for num in [*range(1,35), 34.1, *range(35,43), 99]:
        t = str(num)
        tk = 'wy' + t
        name, url, tree, sections = parse_title(t)
        name = or_case(name)
        if not sections:
            raise ValueError(t)
        write_jur(tk, tree, sections)
        U.write_js(str(Path(U.OUT)/f't{tk}.js'), 'USC_T', dict(t=tk,h=name,pos=True,tree=tree), tk)
        titles.append(dict(t=tk,num=t,h=name,n=len(sections),live=sum('st' not in s for _,s in sections),sec=url))
    print('Wyoming', len(titles), sum(t['n'] for t in titles), sum(t['live'] for t in titles))
    return dict(name='Wyoming Statutes',short='Wyo. Stat.',cite='Wyo. Stat. \u00a7',ex='1-1-101',
                through='2026-07-01',law='2026 Budget Session',home=HOME,textOnly=True,titles=titles,
                src='Wyoming Legislature, downloadable Wyoming Statutes. This public service copy is unofficial. Check the linked PDF for original formatting, tables and source-only entries. Title 99 contains noncodified water projects.'), []


if __name__ == '__main__' and '--fetch' in sys.argv:
    fetch()
