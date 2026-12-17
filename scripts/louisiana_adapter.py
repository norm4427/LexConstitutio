"""Louisiana article codes. Use the Tocqueville outline and document IDs only.
Read text, captions, history and version boundaries from the Legislature pages.
The second private manifest holds the December 17 retries of 13 empty pages.
"""
from collections import defaultdict
import hashlib
import html
import json
from pathlib import Path
import re

from rhode_island_adapter import table
from tocqueville_adapter import blocks, clean_head, hist_rows, CFG, KIND, ROOT

CODES = {
    'cc': ('CC', 'Civil Code', 'La. Civ. Code'),
    'ccp': ('CCP', 'Code of Civil Procedure', 'La. Code Civ. Proc.'),
    'ccrp': ('CCrP', 'Code of Criminal Procedure', 'La. Code Crim. Proc.'),
    'ce': ('CE', 'Code of Evidence', 'La. Code Evid.'),
    'chc': ('ChC', "Children’s Code", 'La. Child. Code'),
}
FOOTNOTES = {'ccp/2785': 'H.B. 1145', 'ccrp/29': 'LSA-C.C.P.', 'ccrp/648': 'R.S. 14:80 changed',
             'chc/791.2': 'As appears in enrolled bill.'}
LEVELS = dict(KIND, book='book', section='section', subsection='subsection', paragraph='paragraph')
EMPTY = {'ccp/1067', 'ccrp/1021'}
FORMS = {'ccrp/894.5', 'ccrp/996', 'chc/925', 'chc/1036.2', 'chc/1107.8'}
# Size in paragraphs of each alternative printed between effective-date markers.
ALTERNATES = {'cc/783': [2], 'chc/1273': [2], 'chc/1519': [2], 'chc/1269.3': [34],
              'chc/1270': [1, 2], 'chc/1283.2': [1], 'chc/1285.2': [1],
              'chc/512': [1], 'chc/522': [1], 'ce/902': [1], 'ccrp/973': [1]}


def clean(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', s)).split())


def compact(s):
    return ''.join(s.split())


def manifest(root):
    return {row['url']: (root / row['path'], row['sha256']) for row in
            map(json.loads, (root / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}


def document(entry):
    path, sha = entry
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(path)
    page = raw.decode('utf-8')
    body = page.split('id="ctl00_PageBody_LabelDocument">')[1]
    return re.split(r'</span>\s*</div>\s*</div>', body)[0]


def variants(key, ps):
    if key not in ALTERNATES:
        if any('eff. until' in z for z in ps):
            raise ValueError(key)
        return [(ps, '')]
    if key == 'ccrp/973':
        labels = ['Paragraph E before the legislative appropriation under Act 454 of 2023.',
                  'Paragraph E upon that appropriation. Check the Legislature for applicability.']
    else:
        date = 'January 1, 2025' if key == 'cc/783' else 'October 1, 2027'
        labels = ['Before ' + date + '.', 'Effective ' + date + '.']
    options = [ps[:], ps[:]]
    for width in reversed(ALTERNATES[key]):
        positions = [i for i, z in enumerate(ps) if z.startswith('NOTE:') and 'eff.' in z]
        i, j = positions[-2:]
        if j - i != width + 1 or 'until' not in ps[i] or 'until' in ps[j]:
            raise ValueError(key)
        for option, start in zip(options, (i, j)):
            option[i:j+width+1] = ps[start+1:start+width+1]
        ps = ps[:i]
    result = list(zip(options, labels))
    return result[::-1] if key == 'cc/783' else result


def article(key, row, source):
    num, url = row['number'], row['source_url']
    # Both numeric superscripts refer to editorial footnotes, not statutory numbers.
    if key in FOOTNOTES:
        source = re.sub(r'<sup>1</sup>', '', source, flags=re.I)
    tables = {}

    def save(m):
        token = f'\ue000{len(tables)}\ue001'
        tables[token] = table(m[0])
        return f'</p>{token}</p>'

    text = re.sub(r'<table\b.*?</table>', save, source, flags=re.I | re.S)
    ps = [z for part in re.split(r'</p>|<br\b[^>]*>', text, flags=re.I) if (z := clean(part))]
    if compact(''.join(ps)) != compact(clean(text)):
        raise ValueError(key)
    warning = ''
    if any('Unconstitutional Statutes' in z for z in ps):
        warning = 'Flagged in the Louisiana Legislature’s March 2016 unconstitutional statutes report. Check applicability.'
    elif any('35th state' in z and z.startswith('NOTE:') for z in ps):
        action = 'Repeal' if any('repealed by Acts 2010' in z for z in ps) else 'Enactment'
        warning = action + ' under Act 893 of 2010 depends on adoption of the compact by 35 states.'
    elif key == 'ccrp/985.2':
        warning = 'Effective upon legislative appropriation under Act 454 of 2023.'
    elif key in {'ccrp/903', 'ccrp/903.1', 'ccrp/903.2', 'ccrp/903.3'}:
        warning = 'See the source notice on expiration of the 2013 provisions on August 1, 2020 under Act 199 of 2015.'
    header = re.compile(r'^(?:Art(?:icle)?s?\.?|§+)\s*' + re.escape(num).replace(r'\-', r'\s*-\s*') +
                        r'(?!\w|\.\d)\.?\s*', re.I)
    versions = []
    for paragraphs, note in variants(key, ps):
        start, = [i for i, z in enumerate(paragraphs) if header.match(z)]
        caption = header.sub('', paragraphs[start])
        # Omit cross-references, editorial and translation notes, retaining instructions in statutory forms.
        body = [z for z in paragraphs[start+1:] if not (
            (key not in FORMS and re.match(r'^(?:\{\{)?note:', z, re.I)) or
            (z.startswith('*') and z != '*'))]
        if key in FOOTNOTES:
            if not body[-1].startswith(FOOTNOTES[key]):
                raise ValueError(key)
            body.pop()
        if key == 'ccp/1436.1' and body[-1] == '§1.':
            body[-2:] = [' '.join(body[-2:])]
        hist = []
        while body and re.match(r'^(?:Redesignated from C\.C\.P\.|(?:See |\(?Amended by |Added by |Re-?enacted by )?'
                                r'Acts? (?:of )?\d{4}\b)', body[-1]):
            hist.insert(0, body.pop())
        status = row['status']
        if key in {'cc/1095', 'cc/1097'}:
            status = 'in force'  # "Vacant succession" is a subject, not a vacancy.
        if key == 'cc/3218':
            status = 'repealed'
        if not body and status == 'in force':
            raise ValueError((key, caption, hist))
        bl = blocks(body, CFG['la']['dots'], False, join=False)
        if compact(''.join(clean(b[2]) for b in bl)) != compact(''.join(body)):
            raise ValueError(key)
        for b in bl:
            b[2] = tables.get(b[2], b[2])
        if sum('<table ' in b[2] for b in bl) != len(tables):
            raise ValueError(key)
        history = ' '.join(hist)
        sec = {'n': f'Art. {num}.', 'h': caption, 'b': bl,
               'src': (html.escape(history) + ' ' if history else '') +
                      f'<a href="{url}" target="_blank" rel="noopener">Louisiana Legislature</a>'}
        if status != 'in force':
            sec['st'] = status
        if history:
            sec['hist'] = hist_rows(history)
        if warning or note:
            sec['editionNote'] = note or warning
        versions.append(sec)
    if len(versions) > 1:
        versions[0]['versions'] = versions[1:]
    return versions[0]


def add_codes(db, titles, finds, U, write_jur):
    pages = manifest(ROOT.parent / 'Statutes Data' / 'Louisiana')
    retries = manifest(ROOT / 'data/raw/statecodes/la-articles')
    total = 0
    for code, (abbrev, name, cite) in CODES.items():
        root = 'us-la/' + code
        children, secs = defaultdict(list), []
        rows = db.execute('SELECT id,parent_id,level,number,heading,status,source_url FROM nodes '
                          'WHERE code_id=? ORDER BY ord,rowid', (root,))
        for values in rows:
            row = dict(zip((col[0] for col in rows.description), values))
            children[row['parent_id']].append(row)

        def branch(parent):
            out = []
            for node in children[parent]:
                k = node['number']
                if node['level'] != 'article':
                    sub = branch(node['id'])
                    if sub:
                        out.append([LEVELS[node['level']], k or '', clean_head(node['heading']), sub])
                    continue
                key = code + '/' + k
                url = node['source_url']
                if not re.fullmatch(r'https://legis.la.gov/Legis/Law\.aspx\?d=\d+', url):
                    raise ValueError(key)
                text = document(pages[url])
                if not clean(text):
                    text = document(retries.pop(url))
                if not clean(text) and key in EMPTY:
                    continue
                sec = article(key, node, text)
                secs.append((k, sec))
                out.append([k, sec['h'], sec.get('st', ''), 0])
            return out

        tr = branch(root)
        tk = 'la' + code
        if len(dict(secs)) != len(secs) or not secs:
            raise ValueError(code)
        write_jur(tk, tr, secs)
        U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T', {'t': tk, 'h': name, 'pos': True, 'tree': tr}, tk)
        titles.append({'t': tk, 'num': abbrev, 'h': name, 'cite': cite, 'art': 1,
                       'n': len(secs), 'live': sum(not sec.get('st') for _, sec in secs)})
        finds.append(['Louisiana ' + name, tk, secs[0][0], 1])
        total += len(secs)
    if total != 5888 or retries:
        raise ValueError('Reconcile changed Louisiana article coverage')
    return total
