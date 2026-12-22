"""Build the federal employee labor decisions reader (#/code/agency/flra, docs/app-agency-text.js) from what fetch_flra.py saved.

    python scripts/build_flra.py [--check]     # build; --check: report only
    python scripts/build_flra.py --upload      # send the built files to r2:opinions/agency/flra/ (needs boto3 and the R2_* keys)

Output, data/raw/agency/flra-out/: the same files as scripts/build_bia.py makes (see there), with an id "<volume>-<page>", the
kind of case in place of who decided, the case number, and no headnotes or later treatment, which the Authority doesn't print.
The pages come in three layouts: plain text to about volume 30, simple HTML to volume 70, and Word's HTML since.
"""
import collections, json, os, re, sys

import lxml.html
from build_bia import SUP, Links, squash, supreme, upload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'agency', 'flra')
OUT = os.path.join(ROOT, 'data', 'raw', 'agency', 'flra-out')
CITE = r'(?<![\d-])(\d{1,2})\s*F\.?L\.?R\.?A\.?\s*(?:at\s*)?((?:N[oO]\.?\s*)?\d{1,4})(?!\d)'
KINDS = [('AR', 'Arbitration'), ('NG', 'Negotiability'), ('C[AO]', 'Unfair labor practice'), ('R[OADP]|CU|AC|UC|DR', 'Representation'), ('PS|DP|MC', 'Policy or procedure')]
BLOCK = {'p', 'div', 'center', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'ul', 'ol', 'table', 'tr', 'hr', 'dl', 'dd', 'dt'}
MARK = re.compile(r'\[\s*v\d+\s*p(\d+)\s*\]')
APART = re.compile(r'(dissent|concurr|separate opinion)', re.I)


class Own(Links):
    """74 FLRA 682 is a page; 74 FLRA No. 92 is the volume's 92nd decision."""
    numbers = {}

    def place(self, v, p):
        n = re.match(r'N\D*(\d+)', p, re.I)
        return self.numbers.get((int(v), int(n.group(1)))) if n else self.dec(int(v), int(p))


def kind(no):
    for k, label in KINDS:
        if re.search(rf'(?:^|-)(?:{k})-', no.upper()):
            return label
    return 'Other'


def sup(s):
    return ''.join(SUP.get(c, c) for c in s)


def title(s):
    """"44:0559(47)AR - - Justice, INS and AFGE - - 1992 FLRAdec AR - - v44 p559" -> "Justice, INS and AFGE"."""
    s = re.sub(r'^\s*\d+:\d+\s*\(\w+\)\s*\w*\s*[\s-]*', '', s)
    s = re.sub(r'\s*[-–\s]*\s*\d{4}\s*FLRAdec.*$', '', s)
    s = re.sub(r'\s*\((?:Agency|Union|Respondent|Charging Party(?:/Union)?|Activity|Petitioner(?:/[A-Za-z ]+)?|Exclusive Representative|Labor Organization|Incumbent(?: Union)?|Intervenor)\)', '', s)
    s = squash(s).strip(' -').replace(' & Clc', ' & CLC')
    if len(s) > 200:
        s = re.split(r',? and(?= [A-Z][^,]*$)|,? and [^,]*$', s[:190])[0].rstrip(' ,;(') + ' and others'
    return s or 'Untitled'


def paragraphs(main):
    """[(kind, runs, page marks)] of an HTML page; runs are [text, italic]."""
    out, buf = [], []

    def flush(how):
        if squash(''.join(t for t, _ in buf)):
            out.append([how, [list(x) for x in buf]])
        buf.clear()

    def walk(el, it, mid, quote, how):
        tag = el.tag if isinstance(el.tag, str) else ''
        if not tag or tag in ('script', 'style'):
            return
        if tag == 'pre':
            flush(how)
            out.append(['pre', el.text_content()])
            return
        block = tag in BLOCK
        if block:
            flush(how)
        cls = (el.get('class') or '') + ' ' + (el.get('align') or '') + ' ' + (el.get('style') or '')
        mid = mid or tag == 'center' or 'center' in cls
        quote = quote or tag in ('blockquote', 'dd')
        it = it or tag in ('em', 'i', 'u')
        now = 'h' if mid or tag[:1] == 'h' and tag[1:].isdigit() else 'q' if quote else 'p'
        if tag == 'a' and '_ftnref' in (el.get('href') or ''):
            buf.append(('\x01', False))
        if tag == 'br':
            buf.append(('\n' if mid else ' ', False))
        if tag == 'sup':
            t = squash(el.text_content())
            n = re.sub(r'[\[\]\s]', '', t)
            buf.append((sup(n) if n.isdigit() else t, False))
        else:
            if el.text:
                buf.append((re.sub(r'\s+', ' ', el.text), it))
            for k in el:
                walk(k, it, mid, quote, now)
                if k.tail:
                    buf.append((re.sub(r'\s+', ' ', k.tail), it))
        if block:
            flush(now)
    walk(main, False, False, False, 'p')
    return out


def plain(text):
    """The same from a page of plain text, where a blank line ends a paragraph and an indented block is a quotation."""
    out, top = [], True
    for chunk in re.split(r'\n[ \t]*\n', text.replace('\r', '').replace('\t', '    ')):
        lines = [x.rstrip() for x in chunk.split('\n') if x.strip()]
        if not lines:
            continue
        dent = [len(x) - len(x.lstrip()) for x in lines]
        t = squash(re.sub(r'(?<=[a-z])-\n\s*(?=[a-z])', '-', '\n'.join(lines)))
        if re.fullmatch(r'[-_=*\s]*(?:FOOTNOTES\$?)?[-_=*\s]*', t):
            continue
        if top and (len(t) > 200 or re.match(r'(This|The|In|On|Upon|Pursuant|After|I\.|Statement)\b', t, re.I) and len(t) > 90):
            top = False
        how = 'h' if top or len(lines) <= 3 and min(dent) >= 14 and len(t) < 160 or len(t) < 70 and t.upper() == t and re.search('[A-Z]{4}', t) and not re.search(r'[.;:,]$', t) else 'q' if min(dent) >= 5 and len(t) > 40 else 'p'
        out.append([how, [[t, False]]])
    return out


def parse(html_):
    root = lxml.html.fromstring(html_)
    body = root.xpath('//*[contains(@class,"c-field--name-body")]')
    paras = []
    for how, x in paragraphs(body[0] if body else root):
        paras += plain(x) if how == 'pre' else [[how, x]]
    items, notes, foot, page = [], [], False, 0
    for how, runs in paras:
        runs = [[x.replace('\u2011', '-'), i] for x, i in runs]
        ref = any(t == '\x01' for t, _ in runs)
        runs = [[re.sub(r'\s/(\d{1,3})/(?=[\s.,;:)]|$)', lambda m: sup(m.group(1)), t), i] for t, i in runs if t != '\x01']
        t = squash(''.join(x for x, _ in runs))
        m = MARK.search(t)
        if m:
            page = int(m.group(1))
            runs = [[MARK.sub('', x), i] for x, i in runs]
            t = squash(''.join(x for x, _ in runs))
        if not t or re.fullmatch(r'[_\s.*-]*', t) and len(t) < 40 or re.search(r'The decision of the Authority follows|^\d+:\d+\(\d+\)|If blank, the decision does not have footnotes|^FOOTNOTES?:?$', t):
            continue
        old = re.match(r'Footnote\s*#?\s*(\d+)\s*for \d+ FLRA', t) or re.match(r'(?:/(\d{1,3})|(\*))/\s*', t)
        if ref or old:
            foot = True
            if old:
                cut, left = len(t) if t[0] == 'F' else old.end(), []
                for x, i in runs:   # drop the label, keep what follows it
                    x = re.sub(r'\s+', ' ', x) if left or cut <= 0 else re.sub(r'^\s+', '', re.sub(r'\s+', ' ', x))
                    left.append([x[max(0, cut):], i])
                    cut -= len(x)
                notes.append([[sup(old.group(1) or '*') + ' ', False]] + [x for x in left if x[0]])
            else:
                notes.append(runs)
            continue
        if foot and APART.search(t) and (how == 'h' or len(t) < 120):
            foot = False
        if foot:
            notes[-1] += [[' ', False]] + runs
            continue
        items.append([how, runs, page])
    # the caption is printed a line at a time
    out = []
    for how, runs, page in items:
        t = squash(''.join(x for x, _ in runs))
        if re.match(r'(?:[IVX]+|[A-H])\.\s', t) and len(t) < 90 and t[-1] != '.' or not out and re.match(r'\d+ FLRA No', t):
            how = 'h'
        if how == 'h' and any('\n' in x for x, _ in runs):
            runs = [[x.replace('\n', ' '), i] for x, i in runs]
        if len(out) and len(out) < 25 and how == 'h' and out[-1][0] == 'h' and not any(o[0] != 'h' for o in out):
            a, b = squash(''.join(x for x, _ in out[-1][1])), squash(''.join(x for x, _ in runs))
            if a.isupper() and (b.isupper() or b[0] == '(') and not re.search(r'^(DECISION|ORDER|BEFORE|CASE|AND$)|FLRA|^\S*\d-[A-Z]{2}-', b) and not re.search(r'^(AND|DECISION.*|ORDER.*|FEDERAL LABOR RELATIONS AUTHORITY|WASHINGTON, D\. ?C\.)$|FLRA', a):
                out[-1][1] += [[' ', False]] + runs
                continue
        out.append([how, runs, page])
    return out, notes


def main():
    check = '--check' in sys.argv
    with open(os.path.join(RAW, 'list.json'), encoding='utf-8') as f:
        S = json.load(f)
    from fetch_flra import name as saved
    rows, seen = [], collections.Counter()
    for v, p, no, day, case, arb, name, url, pdf, digest in sorted(S['rows'].values(), key=lambda r: (r[0], r[1], str(r[2]).zfill(5))):
        if not v or not p or not day:
            continue
        seen[(v, p)] += 1
        rows.append({'id': f'{v}-{p}' + ('' if seen[(v, p)] == 1 else 'abcdefghijkl'[min(seen[(v, p)], 12) - 1]), 'v': v, 'p': p, 'no': no, 'day': day, 'y': int(day[:4]), 'case': case,
                     'name': title(name), 'url': url or pdf, 'pdf': pdf, 'digest': digest, 'file': os.path.join(RAW, 'h', saved((0,) * 7 + (url,))) if url else ''})
    L = Own([r for r in rows if r['id'][-1].isdigit()], supreme(), CITE, 2010)
    L.numbers = {(r['v'], int(r['no'])): r['id'] for r in rows if str(r['no']).isdigit()}
    texts, citedby = {}, collections.defaultdict(list)
    for r in rows:
        if not r['file'] or not os.path.exists(r['file']):
            continue
        with open(r['file'], encoding='utf-8') as f:
            items, notes = parse(f.read())
        if sum(len(x) for i in items for x, _ in i[1]) < 300:
            print('  hardly any text:', r['id'], r['url'])
            continue
        cited, out, last = [], [], 0
        for how, runs, page in items:
            pcs = L.mark(runs, r['y'], r['id'], cited)
            if not pcs:
                continue
            out.append(['h', pcs] if how == 'h' else ['p', pcs, page if page != last else 0, 1 if how == 'q' else 0])
            last = page if how != 'h' else last
        foot = [f for f in (L.mark(n, r['y'], r['id'], cited) for n in notes) if f]
        texts[r['id']] = {'p': out, 'f': foot, 'cites': list(dict.fromkeys(cited)), 'scan': 0}
        for c in texts[r['id']]['cites']:
            citedby[c].append(r['id'])
    print(len(rows), 'decisions;', len(texts), 'with text;', sum(len(t['cites']) for t in texts.values()), 'links between decisions;', dict(collections.Counter(kind(r['case']) for r in rows)))
    if check:
        return rows, texts

    def write(name, obj):
        p = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    vols = []
    for v in sorted({r['v'] for r in rows}):
        rs = [r for r in rows if r['v'] == v]
        vols.append([v, len(rs), min(r['y'] for r in rs), max(r['y'] for r in rs)])
        write(f'v/{v}.json', [[r['id'], r['name'], kind(r['case']), r['y'], r['case'], r['url'], [], [], len(citedby[r['id']]), 1 if r['id'] in texts else 0, r['day'], r['no'], r['digest']] for r in rs])
    for k, t in texts.items():
        t['by'] = citedby[k]
        write(f'tx/{k}.json', t)
    write('names.json', {r['id']: [r['name'], kind(r['case']), r['y']] for r in rows})
    with open(os.path.join(RAW, 'got.txt')) as f:
        write('index.json', {'got': f.read().strip(), 'total': len(rows), 'texts': len(texts), 'vols': vols, 'full': S['full']})


if __name__ == '__main__':
    upload(OUT, 'agency/flra/') if '--upload' in sys.argv else main()
