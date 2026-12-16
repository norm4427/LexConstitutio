"""New Jersey Legislature bulk ZIP. Use RTF paragraph styles to delimit the parallel plain text."""
import re
import zipfile
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[2] / 'Statutes Data/New Jersey/STATUTES-TEXT.zip'
URL = 'https://pub.njleg.state.nj.us/Statutes/STATUTES-TEXT.zip'
# Numbered headings printed inside an ordinary paragraph in the c.90 file.
PLAIN = {'18A:7G-44', '18A:62-56', '30:4-140', '34:16-43', '36:2-262',
         '45:15-16.69', '56:8-215', *(f'18A:37-37.{i}' for i in range(1, 6))}
# The published captions disagree with their location in the source. Keep the
# printed number visible and use the containing title/chapter for navigation.
PLACEMENT = {('49', '48:3-89'): '49:3-89', ('58', '52:12A-44'): '58:12A-44'}
PUNCT = {'9-3A-7': '9:3A-7', '52:24.4.1': '52:24-4.1', 'App.A:9:43.17': 'App.A:9-43.17'}


def boundaries(lines, rtf):
    # Hard wraps in the RTF can split control words. Confirm every style
    # against a literal prefix in the TXT and fail on any unexplained drift.
    line = 0
    marks = {}
    for tag in re.finditer(r'\\(?:line\b|par\b|pard +\\s([23])\b)', rtf):
        if not tag[1]:
            line += 1
            continue
        fragment = rtf[tag.start():tag.start() + 250]
        prefix = re.search(r'\\cf' + tag[1] + r' ([^\\}]{0,48})', fragment)[1]
        if not prefix.strip() or fragment.startswith(r'\pard \s3 \line \tab '):
            # Two numbered paragraphs and one empty line styled as headings.
            if tag[1] == '3' and lines[line-1].startswith(('18A:62-55 ', '36:2-261 ', '45:8B-92 ')):
                continue
            raise ValueError(fragment[:80])
        for offset in (0, 1, -1):
            if lines[line + offset].startswith(prefix):
                line += offset
                break
        else:
            raise ValueError(f'RTF / TXT mismatch near line {line+1}: {prefix}')
        marks[line] = tag[1]
    last = ''
    for i, text in enumerate(lines):
        if i in marks:
            last = text.split()[0].rstrip('.,')
        elif re.match(r'^ ?(?:\d+\w*|App\.A):', text):
            num = text.split()[0].rstrip('.,')
            if num in PLAIN and num != last:
                marks[i] = '3'
                last = num
            elif num != last and not text.startswith('12A:9-625 (c) (2) for its failure'):
                raise ValueError(f'Check possible heading on line {i+1}: {text[:65]}')
    return sorted(marks.items())


def sections(lines, marks):
    title = None
    for (i, style), (end, _) in zip(marks, marks[1:] + [(len(lines), None)]):
        label = ' '.join(lines[i].split())
        body = '\n'.join(l.strip() for l in lines[i+1:end] if l.strip())
        if style == '2':
            kind, title, name = label.split(' ', 2)
            if kind == 'APPENDIX':
                title = 'App.' + title   # exclude the unnumbered revision note
                if body and not body.startswith('Revision Note.'):
                    raise ValueError(body[:70])
            elif kind != 'TITLE' or body:
                raise ValueError(label)
            yield title, None, name, '', ''
            continue
        status = 'in force'
        if label.startswith('THE SECTION PREVIOUSLY ALLOCATED AS '):
            key = label.split()[5]
            caption = label
        else:
            printed, caption = label.split(' ', 1)
            printed = printed.removeprefix('C.').rstrip('.,')
            if printed == '52:9H':
                num, caption = caption.split(' ', 1)
                printed += ' ' + num
            key = PLACEMENT.get((title, printed), PUNCT.get(printed, printed.replace(' ', '-')))
            if key != printed:
                caption = f'{caption} [Printed as {printed}]'
        if not re.fullmatch(re.escape(title) + r':\d[\w.]*-\d[\w.]*(?:\(\d+\))?', key):
            raise ValueError((title, label))
        if not body:
            if re.search(r're(?:allocated|located)', label, re.I):
                status = 'renumbered'
            elif 'Repealed' in label:
                status = 'repealed'
            else:
                raise ValueError(label)
            body = label
        if key == '34:13A-31' and 'has been reallocated' in label and body.startswith(key + '  Short title.'):
            yield title, key, caption, label, 'renumbered'
            caption, body = 'Short title', body.split('\n', 1)[1]
        if body.startswith(label + '\n'):
            body = body[len(label)+1:]
        yield title, key, caption, body, status
        former = re.search(r'\(recodified [^()]+, formerly C\.([\w:.-]+)\)', body)
        if former:
            yield title, former[1], f'Renumbered as {key}', body.splitlines()[-1], 'renumbered'


def load(db, code):
    from tocqueville_adapter import Tree
    with zipfile.ZipFile(ARCHIVE) as z:
        lines = z.read('STATUTES.TXT').decode('cp1252').replace('\r', '').split('\n')
        rtf = z.read('STATUTES.RTF').decode('cp1252').replace('\r', '').replace('\n', '')
    stamp = re.fullmatch(r'\(UPDATED THROUGH\s+(P\.L\.\d{4}, c\.\d+, and J\.R\.\d+)\)', lines[1])
    if not stamp:
        raise ValueError(lines[1][:100])
    marks = boundaries(lines, rtf)
    del rtf
    rows, keys = [], set()

    def add(parent, level, num, heading, body='', status=''):
        idx = len(rows)
        cite = 'N.J.S.A. ' + num if level == 'section' else ''
        rows.append((idx, parent, level, num, cite, heading, body, status, idx, idx))
        return idx

    parents = {}
    for title, key, heading, body, status in sections(lines, marks):
        if key is None:
            parents[title] = add(code, 'title', title, heading)
            continue
        chapter = key.split('-')[0].upper()
        if chapter not in parents:
            parents[chapter] = add(parents[title], 'chapter', key.split('-')[0], '')
        add(parents[chapter], 'section', key, heading, body, status)
        keys.add(key)
    # Two earlier provisions disappeared without an explicit recodification.
    # Retain old links, distinguishing that edition from the later enactment.
    for key in ('39:3-27.152', '39:3-27.153'):
        if key not in keys:
            heading, body = db.execute("select heading,text from nodes where code_id=? and level='section' and number=?",
                                       (code, key)).fetchone()
            add(parents['39:3'], 'section', key, heading, body, 'historical text (P.L.2026, c.50)')
    return Tree(db, code, rows), ('New Jersey Legislature', URL, 'Updated through ' + stamp[1])
