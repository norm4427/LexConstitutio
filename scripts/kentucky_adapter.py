"""Kentucky Revised Statutes. Input from fetch_kentucky_code.py, official PDFs only."""
import html
import json
import multiprocessing as mp
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/ky'
HOME = 'https://apps.legislature.ky.gov/law/statutes/'


def extract(item):
    import pymupdf
    cid, sid, _ = item
    with pymupdf.open(ROOT / 'sections' / cid / (sid + '.pdf')) as pdf:
        if not pdf.is_pdf:
            raise ValueError(f'Invalid PDF for {sid}')
        return '\n'.join(page.get_text() for page in pdf)


def paragraphs(text, heading):
    # Remove the catchline only if the chapter index agrees with the printed text.
    body = re.split(r'(?im)^\s*(?:History:|Legislative Research Commission\s+Notes?\b|Notes?[:.]|Catchline at repeal:|Official Comment)', text)[0]
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    for n in range(1, min(len(lines), 20) + 1):
        if ' '.join(' '.join(lines[:n]).split()) == heading:
            lines = lines[n:]
            break
    result, path = [], []
    for line in lines:
        m = re.fullmatch(r'\((\d+|[a-z])\)', line)
        if m:
            label = m[1]
            path = [label] if label.isdigit() else path[:1] + [label]
            result.append([len(path) - 1, '/'.join(path), '<span class="usc-num">' + line + '</span>'])
        elif not result or line.startswith('Effective:'):
            result.append([0, '', html.escape(line)])
        else:
            result[-1][2] += ('' if result[-1][2].endswith('-') else ' ') + html.escape(line)
    return result


def build_ky():
    from build_state_codes import U, write_jur, or_case
    data = json.loads((ROOT / 'lists.json').read_text(encoding='utf8'))
    index = (ROOT / 'statutes_index.html').read_text(encoding='utf8')
    title_names, chapters, by_id = {}, {}, {}
    for m in re.finditer(r'id="title">TITLE ([IVXL]+) ([^<]+)|chapter\.aspx\?id=(\d+)">CHAPTER (\w+) ([^<]+)', index):
        roman, title, cid, chapter, name = m.groups()
        if roman:
            tk = 'ky' + roman.lower()
            title_names[tk] = or_case(html.unescape(title))
        else:
            chapters[chapter] = (tk, or_case(html.unescape(name)), {})
    for cid, label in data['chapters']:
        if label.startswith('CHAPTER '):
            chapter = label.split()[1]
        if label != 'KENTUCKY RULES OF EVIDENCE':
            by_id[cid] = chapter
    rows = [row for row in data['sections'] if row[0] in by_id]
    skipped = []
    with mp.Pool(5) as pool:
        for (cid, sid, label), raw in zip(rows, pool.imap(extract, rows, 32), strict=True):
            chapter = by_id[cid]
            suffix, _, heading = html.unescape(label).partition(' ')
            key = chapter + suffix
            printed, _, body = raw.strip().lstrip(chr(96)).partition(' ')
            if printed != key or not body.strip() or '\ufffd' in body:
                skipped.append((key, sid))
                continue
            heading = ' '.join(heading.split()) or body.splitlines()[0].strip()
            status = re.match(r'\[?(Repealed|Renumb(?:ered|eed|erd)|Recompiled|Expired|Transferred|Superseded|Number not yet utilized|Reserved)\b', heading, re.I)
            link = f'<a href="{HOME}statute.aspx?id={sid}" target="_blank" rel="noopener">KRS {key} (PDF)</a>'
            sec = {'h': heading, 'n': key, 'src': link, 'b': paragraphs(body, heading)}
            if status:
                sec['st'] = 'renumbered' if status[1].lower().startswith('renumb') else status[1].lower()
            entries = chapters[chapter][2]
            if key in entries:
                old = entries[key]
                if status and not old.get('st'):
                    continue
                if not old.get('st'):
                    # Keep both versions under one citation, including their effective dates.
                    old['b'] += [[0, '', '<strong>' + html.escape(heading) + '</strong>']] + sec['b']
                    old['src'] += ' / ' + link
                    continue
            entries[key] = sec
    print('KY exclusions:', skipped)
    if len(skipped) > 50:
        raise ValueError('Unexpected Kentucky section mismatches')
    titles, chmap = [], {}
    for tk, name in title_names.items():
        tree, sections = [], []
        for ch, (parent, h, entries) in chapters.items():
            if parent == tk and entries:
                chmap[ch] = tk
                tree.append(['chapter', ch, h, [[k, s['h'], s.get('st', ''), 0] for k, s in entries.items()]])
                sections.extend(entries.items())
        if not sections:
            raise ValueError(f'Empty title {tk}')
        write_jur(tk, tree, sections)
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': name, 'pos': True, 'tree': tree}, tk)
        titles.append({'t': tk, 'num': tk[2:].upper(), 'h': name, 'n': len(sections),
                       'live': sum(1 for _, s in sections if not s.get('st'))})
    print('Kentucky:', len(titles), len(chmap), sum(t['n'] for t in titles), sum(t['live'] for t in titles))
    return {'textOnly': True, 'name': 'Kentucky Revised Statutes', 'short': 'KRS', 'through': '', 'ex': '61.878', 'cite': 'KRS',
            'law': 'Kentucky Revised Statutes through the 2026 Regular Session, December 12, 2026 edition',
            'src': 'Kentucky Legislative Research Commission. Text extracted from section PDFs. Some sections are omitted. Check the original PDF for tables and formatting.',
            'home': HOME, 'chmap': chmap, 'titles': titles}, []


if __name__ == '__main__':
    (ROOT.parent / 'ky-meta.json').write_text(json.dumps(build_ky()[0]), encoding='utf8')
