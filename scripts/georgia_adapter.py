"""2025 Official Code of Georgia, statutory text from the CC0 Georgia Commons release.

Source: https://github.com/shanejorr/georgiacommons-ocga-data/releases/tag/ocga-2025-supplement-v3
Put ocga-code.jsonl.gz and manifest.json in ../Statutes Data/Georgia. Pin the
pair together because the Assembly replaces some supplements at stable URLs.
Do not mix later partial updates into a statewide snapshot.
"""
import gzip
import hashlib
import html
import itertools
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'Statutes Data' / 'Georgia'
SHA256 = {
    'ocga-code.jsonl.gz': '5cc3304062371359a814c144b68105e0fa56a74992561e418b44bef6980ee3a5',
    'manifest.json': '70375f0b7df617bf425060ca66d33fc9a52d01fb18cc8bd0fe94fbcb1b9d4433',
}


def records():
    for name, digest in SHA256.items():
        with (DATA / name).open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(f'{name} does not match the 2025 supplement v3 release')
    with gzip.open(DATA / 'ocga-code.jsonl.gz') as f:
        for line in f:
            row = json.loads(line)
            # The extract mistook the first word of this heading for a status.
            # Volume 12 (2017), PDF page 78, prints "14-2-402. Reserved name."
            if row['citation'] == '14-2-402':
                row.update(status='active', catchline='Reserved name.')
            elif row['citation'] == '45-13-51':  # Volume 33 (2016), PDF page 388
                row['catchline'] = 'Reserved and redesignated.'
            yield row


def paragraphs(nodes, path=()):
    for n in nodes:
        label = n['label']
        here = path + (label[1:-1],) if label else path
        prefix = f'<b class="usc-num">{html.escape(label)}</b> ' if label else ''
        yield [len(here), '/'.join(here) if label else '', prefix + html.escape(n['text'] or '')]
        yield from paragraphs(n['children'], here)


def source(row):
    s = row['text_source']
    # A status-only replacement retains the former text's page in text_source.
    # Credit the page carrying the new status, without importing commentary.
    if row['merge_action'] == 'status_changed':
        s = next(x for x in row['annotation_sources'] if x['kind'] == 'supplement')
    edition = f"{s['supplement_year']} supplement" if s['kind'] == 'supplement' else f"{s['edition']} edition"
    start, end = s['page_start'], s['page_end']
    page = f'page {start}' if start == end else f'pages {start}–{end}'
    return f"OCGA volume {s['volume'][1:]}, {edition}, PDF {page}."


def section(key, versions):
    # The two editions of an entire article can be printed in sequence, so
    # duplicate citations need not be adjacent. Retain every dated text.
    primary = next((v for v in versions if v['status'] == 'active'), versions[0])
    heading = primary['catchline'].strip().rstrip('.') or primary['status'].capitalize()
    if primary['range_end']:
        heading = f"Through § {primary['range_end']} · {heading}"
    sec = {'n': f'§ {key}.', 'h': heading, 'b': []}
    if primary['status'] != 'active':
        sec['st'] = primary['status']
    credits = []
    for i, v in enumerate(versions, 1):
        multi = len(versions) > 1
        labels = []
        if multi:
            labels.append(f"Printing {v['printing']}" if v['printing'] else f'Version {i}')
            if v['catchline'] != primary['catchline']:
                labels.append(v['catchline'])
            if v['range_end']:
                labels.append(f"§§ {key} through {v['range_end']}")
        labels.append(v['effective_qualifier'])
        if v['status'] != 'active':
            labels.append(v['status'].replace('_', ' ').capitalize())
        caption = ' · '.join(x for x in labels if x)
        if caption:
            sec['b'].append([0, '', '<b>' + html.escape(caption) + '</b>'])
        sec['b'].extend(paragraphs(v['structure']))
        credit = source(v)
        if multi:
            credit = f'{labels[0]} · {credit}'
        credits.append(html.escape(credit))
    sec['src'] = '<br>'.join(credits)
    return sec


def build():
    from build_state_codes import U, or_case, write_jur
    titles, chmap = [], {}
    count = 0
    for num, group in itertools.groupby(records(), key=lambda r: r['title']):
        tk = f'ga{num}'
        tree, sections, by_key = [], [], {}
        for row in group:
            by_key.setdefault(row['citation'], []).append(row)
            count += 1
        for key, versions in by_key.items():
            row = next((v for v in versions if v['status'] == 'active'), versions[0])
            level = tree
            for kind in ('division', 'chapter', 'article', 'part', 'subpart'):
                n = str(row.get(kind) or '')
                h = or_case(row['headings'][kind] or '')
                if not (n or h):
                    continue
                if not level or level[-1][:3] != [kind, n, h]:
                    level.append([kind, n, h, []])
                level = level[-1][3]
            sec = section(key, versions)
            level.append([key, sec['h'], sec.get('st', ''), 0])
            sections.append((key, sec))
        write_jur(tk, tree, sections)
        title = or_case(row['headings']['title'])
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': title, 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': str(num), 'h': title, 'n': len(sections),
                       'live': sum(1 for _, sec in sections if not sec.get('st'))})
        chmap[str(num)] = tk
    total = sum(t['n'] for t in titles)
    if (count, total, len(titles)) != (29682, 29490, 53):
        raise ValueError(f'Unexpected Georgia coverage: {count} records, {total} keys, {len(titles)} titles')
    print(f'ga: {total} section entries from {count} records in {len(titles)} titles', flush=True)
    return {
        'name': 'Georgia Code (2025 historical edition)', 'short': 'Ga. Code Ann.',
        'cite': 'Ga. Code Ann. §', 'ex': '16-5-1', 'through': '', 'textOnly': True,
        'historical': True, 'edition': '2025 regular session',
        'law': 'Through the 2025 regular session. Later legislation is excluded',
        'src': 'Georgia General Assembly and Code Revision Commission, Official Code of Georgia Annotated. '
               'Unofficial 2025 statutory text from the Georgia Commons CC0 extract (2025 supplement v3). '
               'Annotations omitted. Check the printed volumes for tables, formatting and effective dates.',
        'home': 'https://www.legis.ga.gov/', 'titles': titles, 'chmap': chmap,
    }, []
