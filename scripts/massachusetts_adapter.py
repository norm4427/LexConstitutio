"""Massachusetts General Laws corrections to the October outline and text."""
from datetime import datetime, date
import hashlib
import html
import json
from pathlib import Path
import re

from rhode_island_adapter import table
from tocqueville_adapter import ROOT, CFG, build_section, cite_key, clean_head, blocks

# The terms in these headings refer to the subject, not the status of the law.
SUBJECTS = {'51/35', '59/75', '82/34', '156D/4.02', '190B/2-302', '281/3'}
# Transcription differences against the December manifest (entities, leaked
# layout codes, superscripts and tables). No inference from the symbol codes.
DIRECT = {'6A/8C', '18/5L', '71B/3', '96/11A', '140/153', '140D/3', '149/44E', '149/44F',
          '190B/6-310', '201F/6', '233/79A', '244/17B', '255D/9', '272/95', '276/2B'}
AS_OF = date(2026, 12, 15)


def direct(key, row, manifest, folder):
    entry = manifest[row['source_url']]
    raw = (folder / entry['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry['sha256']:
        raise ValueError(key)
    m = re.search(r'<h2 [^>]*genLawHeading[^>]*>(.*?)</h2>(.*?)</div>\s*</div>', raw.decode('utf8'), re.S)
    content = m[2]
    content = re.sub(r'<centr>[^<>]*<\\/centr>', '', content)  # internal link codes
    content = content.replace('&sect;&sec ', '§§ ').replace('<sup>2</sup>', '²')
    tables = {}

    def save(part):
        token = f'\ue000{len(tables)}\ue001'
        tables[token] = table(part[0])
        return '</p>' + token + '</p>'

    content = re.sub(r'<table\b.*?</table>', save, content, flags=re.S)
    lines = [' '.join(html.unescape(re.sub('<[^>]*>', '', z)).split())
             for z in re.split(r'</p>|<br\b[^>]*>', content, flags=re.I)]
    lines = [z for z in lines if z]
    number = key.split('/', 1)[1]
    lines[0], count = re.subn(r'^Section ' + re.escape(number).replace(r'\-', '[-–]') + r'\.\s*', '', lines[0])
    if not count:
        raise ValueError((key, lines[0][:50]))
    out = blocks(lines, None, False, join=False)
    if ''.join(''.join(lines).split()) != ''.join(html.unescape(re.sub('<[^>]*>', '', ''.join(b[2] for b in out))).split()):
        raise ValueError(key)
    for b in out:
        b[2] = tables.get(b[2], b[2])
    if sum(b[2].startswith('<table ') for b in out) != len(tables):
        raise ValueError(key)
    sec = {'n': f'§ {number}.', 'h': clean_head(row['heading']), 'b': out}
    if key == '96/11A':
        sec['editionNote'] = 'The Legislature prints unresolved symbols in this formula. Check the printed General Laws.'
    return sec


def edition(key, note):
    if key == '258C/11' and not note:
        return 'Before July 1, 2025.', True
    if 'the later of:' in note:
        when = 'Before' if 'effective until' in note else 'Upon'
        return f'{when} the later of federal approvals or October 1, 2025. Check chapter 73 of 2025, § 198.', False
    lead = re.split(r'\. (?:See|For text)', note)[0]
    added = re.search(r'added by (\d{4}), (\d+)(?:, Sec\. (\d+))?', lead)
    label = ''
    if added:
        label = f'Added by chapter {added[2]} of {added[1]}' + (f', § {added[3]}' if added[3] else '') + '. '
    when = re.search(r'effective (until )?([A-Z]\w+ \d+, \d{4})', lead)
    earlier = False
    if when:
        label += ('Before ' if when[1] else 'Effective ') + when[2] + '.'
        earlier = bool(when[1] and datetime.strptime(when[2], '%B %d, %Y').date() <= AS_OF)
    if not label:
        raise ValueError((key, note[:80]))
    return label.strip(), earlier


def variants(row, number, text):
    key = row['cite'].split(',')[0].split()[-1] + '/' + number
    parts = re.split(r'(?m)^Chapter \w+: Section [\w.]+\. (.*?)\n', text)
    order = []
    for head, body in zip([row['heading']] + parts[1::2], parts[::2]):
        note, _, rest = body.partition('\n')
        if note.startswith('Section '):
            rest, note = body, ''
        label, earlier = edition(key, note)
        rest, count = re.subn(r'^Section ' + re.escape(number) + r'\.\s*', '', rest)
        if not count or not rest.strip():
            raise ValueError((key, rest[:60]))
        sec = build_section('ma', CFG['ma'], dict(row, text=rest, heading=head), number, f'§ {number}.')
        sec['editionNote'] = label
        order.append((earlier, sec))
    # Keep independent enactments in printed order. Move expired versions below the later text.
    result = [s for _, s in sorted(order, key=lambda pair: pair[0])]
    result[0]['versions'] = result[1:]
    return result[0]


def reconcile(tree, db):
    folder = ROOT.parent / 'Statutes Data' / 'Massachusetts'
    manifest = {m['url']: m for m in map(json.loads, (folder / 'manifest.jsonl').read_text(encoding='utf8').splitlines())}
    urls = dict(db.execute("SELECT id,source_url FROM nodes WHERE code_id='us-ma/gl' AND level='section'"))
    found = set()
    pair = {}
    for ident, url in urls.items():
        row = tree.n[ident]
        row['source_url'] = url
        chapter = row['cite'].split(',')[0].split()[-1]
        number = cite_key('ma', CFG['ma'], row)
        key = chapter + '/' + number
        content = '\n'.join(z for z in row['text'].splitlines() if z not in ('Previous Next', 'Previous', 'Next', 'Print Page'))
        if key in ('12/11I.5', '12/11I1/2'):
            pair[key] = row
        if key == '118E/10H.5':
            note, body = content.split('\n', 1)
            if 'effective January 1, 2026' not in note or not body.startswith('Section 10H1/2.'):
                raise ValueError(key)
            row['supplement'] = build_section('ma', CFG['ma'], dict(row, text=body), number, f'§ {number}.')
            row['supplement']['editionNote'] = 'Printed as § 10H½. Effective January 1, 2026.'
        elif key in DIRECT:
            row['supplement'] = direct(key, row, manifest, folder)
            found.add(key)
        elif re.search(r'(?m)^Chapter .+: Section ', content):
            row['supplement'] = variants(row, number, content)
        elif key in SUBJECTS:
            if not content.startswith('Section '):
                raise ValueError(key)
            row['status'] = 'in force'
        elif (not content.strip() or content == row['heading']) and row['status'] == 'in force':
            head = row['heading']
            if head.startswith('[There '):
                row['status'] = 'no section'
            elif head.startswith(('Inoperative', 'Terminated', 'Nullified')):
                row['status'] = head.split()[0].rstrip('.,').lower()
            elif key == '4/7A':
                row['status'] = 'special act'
            else:
                raise ValueError(key)
    # The Legislature serves two different texts, both printed as 11I1/2.
    later, other = pair['12/11I.5'], pair['12/11I1/2']
    text = later['text']
    before, note, after = text.partition('[ Subsections (g) to (i)')
    if 'effective November 5, 2025' not in after or not note:
        raise ValueError('Check chapter 12, § 11I½')
    before = before.split('Section 11I1/2. ', 1)[1].strip()
    earlier = other['text'].split('Section 11I1/2. ', 1)[1].strip()
    if before.replace('"', "''") != earlier.replace('"', "''"):
        raise ValueError('Compare both § 11I½ texts')
    updated = before + '\n' + after.split('\n', 1)[1]
    old = build_section('ma', CFG['ma'], dict(other, text=earlier), '11I1/2', '§ 11I1/2.')
    old['editionNote'] = 'The Legislature’s 11I1~2 page ends at subsection (f).'
    old['src'] = f'<a href="{other["source_url"]}" target="_blank" rel="noopener">Massachusetts Legislature</a>'
    for row, k in [(later, '11I.5'), (other, '11I1/2')]:
        sec = build_section('ma', CFG['ma'], dict(later, text=updated), k, f'§ {k}.')
        sec['editionNote'] = 'Printed as § 11I½. The 11I.5 page includes (g) through (i) effective November 5, 2025.'
        sec['versions'] = [old]
        row['supplement'] = sec
        row['source_url'] = later['source_url']
    if found != DIRECT:
        raise ValueError(DIRECT - found)


def source_links(tree, titles, chmap, finds):
    # "to" ranges, spaces and fractions are significant in the legislative URLs.
    by_title = {t['t']: t for t in titles}
    for node in tree.n.values():
        if node['level'] != 'section':
            continue
        chapter = node['cite'].split(',')[0].split()[-1]
        entry = by_title[chmap[chapter]]
        entry['sec'] = entry['sec'].replace('1/2/Section', '1~2/Section')
        prefix = entry['sec'].split('{k}')[0]
        url = node['source_url']
        if not url.startswith(prefix) or not re.fullmatch(r'[\w~,%.-]+', url[len(prefix):]):
            raise ValueError(url)
        k = cite_key('ma', CFG['ma'], node)
        sec = node.get('supplement', {})
        seen = {sec.get('h', '').casefold()}
        for alt in sec.get('versions', []):
            if alt['h'].casefold() not in seen:
                finds.append([alt['h'] + ' (alternate text)', entry['t'], k, 0])
                seen.add(alt['h'].casefold())
        if url != prefix + k or ',' in k:
            entry.setdefault('secKeys', {})[k] = url[len(prefix):]


def verify_archive(db):
    """Check each source, including URLs with tildes, spaces or commas skipped by the first job."""
    from concurrent.futures import ThreadPoolExecutor
    folder = ROOT.parent / 'Statutes Data' / 'Massachusetts'
    pages = {}
    for line in (folder / 'manifest.jsonl').read_text(encoding='utf8').splitlines():
        row = json.loads(line)
        if row['url'] in pages:
            raise ValueError(row['url'])
        pages[row['url']] = (folder / row['path'], row['sha256'])
    rows = db.execute("SELECT source_url,number,heading,text,cite FROM nodes WHERE code_id='us-ma/gl' AND level='section'")
    sections = {}
    for url, number, heading, text, cite in rows:
        info = (number, heading, text, cite.split(' (printed ')[0])
        if sections.setdefault(url, info) != info:
            raise ValueError(url)
    if sections.keys() != pages.keys():
        raise ValueError(f'Reconcile {len(sections.keys() ^ pages.keys())} Massachusetts URLs')

    def compact(s):
        return ''.join(s.split())

    def visible(s):
        return compact(html.unescape(re.sub('<[^>]*>', '', s)))

    def check(url):
        path, digest = pages[url]
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(path)
        m = re.search(r'<h2 [^>]*genLawHeading[^>]*>(.*?)</h2>(.*?)</div>\s*</div>', raw.decode('utf8'), re.S)
        number, heading, text, cite = sections[url]
        if not m or visible(m[1]).rstrip('.') != compact('Section' + number + ':' + heading).rstrip('.'):
            raise ValueError('Check caption ' + url)
        body = ''.join(z for z in text.splitlines() if z not in ('Previous Next', 'Previous', 'Next', 'Print Page'))
        if visible(m[2]) != compact(body):
            return cite.split(',')[0].split()[-1] + '/' + number

    with ThreadPoolExecutor(max_workers=5) as pool:
        changed = set(filter(None, pool.map(check, pages)))
    if changed != DIRECT:
        raise ValueError(f'Review transcription differences {changed ^ DIRECT}')
    print(f'Checked {len(pages)} General Laws pages. {len(changed)} use the legislative HTML directly.')


if __name__ == '__main__':
    import sqlite3
    path = ROOT.parent / 'Statutes Data/Tocqueville/us-ma.sqlite'
    verify_archive(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True))
