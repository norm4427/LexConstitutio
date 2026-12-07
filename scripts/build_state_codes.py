"""State and local codes for the statutes section (PLANS/statutes.md, phase 4), in the same format as the U.S. Code
(build_uscode.py) so the #/code pages, search and citing references work for them too. One adapter per jurisdiction, each
used only after a license check recorded in PLANS/statutes.md.

  python scripts/build_state_codes.py [dc ...]      build (default: every adapter)
  python scripts/build_state_codes.py --upload      rclone the shards to r2:lex-audio/usc/text/

Jurisdictions (title keys are the prefix + the code's own title number: "dc22"):
  dc   Code of the District of Columbia, the Council's own codified XML (github.com/DCCouncil/law-xml-codified, latest
       publication branch, cloned to data/raw/statecodes/dc). Statute text and the Council's history and notes; the
       Uniform Commercial Code official comments (copyright ALI/ULC) are left out.
Outputs: docs/data/usc/states.js (window.USC_STATES), docs/data/usc/t<key>.js outlines, find.js entries appended by
build_uscode.py (run it after this script), shards in data/raw/uscode/shards/<key>/.
"""
import glob, html, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_uscode as U  # noqa: E402

RAW = os.path.join(ROOT, 'data', 'raw', 'statecodes')
DCNS = '{https://code.dccouncil.us/schemas/dc-library}'
XI = '{http://www.w3.org/2001/XInclude}'
SKIP_NOTES = {'Uniform Commercial Code Comment'}


def dtag(e):
    return e.tag.split('}')[-1]


def dc_inline(e):
    out = [U.esc(e.text)]
    for c in e:
        t = dtag(c)
        inner = dc_inline(c)
        if t in ('em', 'strong'):
            out.append(f'<{"i" if t == "em" else "b"}>{inner}</{"i" if t == "em" else "b"}>')
        elif t == 'cite':
            m = re.match(r'(?:D\.C\. Official Code )?§?\s*(\d+[A-Z]?)-([\d.]+[a-z]?)', ''.join(c.itertext()))
            p = c.get('path') or ''
            mp = re.match(r'§?(\d+[A-Z]?-[\d.]+[a-z]?)', p.lstrip('§'))
            if c.get('doc', '').startswith('D.C. Code') and mp:
                sec = mp.group(1)
                out.append(f'<a href="#/code/dc{sec.split("-")[0].lower()}/{sec}">{inner}</a>')
            else:
                out.append(inner)
        elif t == 'table':
            rows = ''.join('<tr>' + ''.join(f'<td>{dc_inline(td).strip()}</td>' for td in tr if dtag(td) in ('td', 'th')) + '</tr>' for tr in c.iter() if dtag(tr) == 'tr')
            out.append(f'<table class="usc-table">{rows}</table>')
        else:
            out.append(inner)
        out.append(U.esc(c.tail))
    return ''.join(out)


MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}


def iso(d):
    m = re.match(r'([A-Za-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})', d)
    if not m or m.group(1).lower() not in MONTHS:
        return ''
    return f'{m.group(3)}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'


def dc_section(path):
    r = ET.parse(path).getroot()
    num = (r.findtext(DCNS + 'num') or '').strip()
    head = (r.findtext(DCNS + 'heading') or '').strip()
    blocks = []

    def walk(e, depth, anchor):
        for c in e:
            t = dtag(c)
            if t == 'text':
                blocks.append([depth, anchor, dc_inline(c).strip()])
            elif t == 'para':
                n = (c.findtext(DCNS + 'num') or '').strip()
                a = '/'.join(x for x in [anchor] + re.findall(r'\(([0-9A-Za-z\-]{1,8})\)', n) if x)
                k0 = len(blocks)
                walk(c, depth + 1, a)
                lab = f'<b class="usc-num">{U.esc(n)}</b> '
                if len(blocks) > k0 and blocks[k0][1] == a:
                    blocks[k0][2] = lab + blocks[k0][2]
                else:
                    blocks.insert(k0, [depth + 1, a, lab.strip()])
            elif t == 'heading' and e is not r:
                blocks.append([depth, anchor, f'<span class="usc-sh">{dc_inline(c).strip()}</span>'])
            elif t == 'table':
                blocks.append([depth, anchor, dc_inline(ET.fromstring(f'<x>{ET.tostring(c, encoding="unicode")}</x>'))])
            elif t in ('num', 'heading', 'annotations', 'reason'):
                continue
            elif t in ('aftertext',):
                blocks.append([depth, anchor, dc_inline(c).strip()])
    walk(r, 0, '')
    sec = {'n': f'§ {num}.', 'h': head.rstrip('.')}
    reason = r.findtext(DCNS + 'reason')
    if re.search(r'\[(Repealed|Expired|Omitted|Transferred)\]', head, re.I) or reason:
        sec['st'] = (re.search(r'\[(\w+)\]', head) or re.search(r'(\w+)', reason or 'repealed')).group(1).lower()
    if blocks:
        sec['b'] = [b for b in blocks if b[2]]
    hist, notes = [], {}
    for a in r.iter(DCNS + 'annotation'):
        typ = a.get('type') or 'Note'
        txt = dc_inline(a).strip()
        if typ in SKIP_NOTES or not txt:
            continue
        if typ == 'History':
            d = re.search(r'([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})', html.unescape(re.sub('<[^>]+>', '', txt)))
            hist.append([html.unescape(re.sub('<[^>]+>', '', txt)), iso(d.group(1)) if d else '', '', ''])
        else:
            notes.setdefault(typ, []).append(txt)
    if hist:
        sec['hist'] = hist
        sec['src'] = '; '.join(U.esc(h[0]) for h in hist)
    if notes:
        sec['notes'] = [[t, t, ''.join(f'<p>{x}</p>' for x in v)] for t, v in notes.items()]
    return num, sec


def build_dc():
    base = os.path.join(RAW, 'dc', 'us', 'dc', 'council', 'code')
    root = ET.parse(os.path.join(base, 'index.xml')).getroot()
    rec = root.find(DCNS + 'meta/' + DCNS + 'recency')
    through = rec.get('through') if rec is not None else ''
    law = rec.findtext(DCNS + 'law') if rec is not None else ''
    lawdoc = rec.find(DCNS + 'law').get('doc') if rec is not None and rec.find(DCNS + 'law') is not None else ''
    titles, finds = [], []
    for inc in root.iter(XI + 'include'):
        tdir = os.path.dirname(os.path.join(base, inc.get('href')))
        tx = ET.parse(os.path.join(base, inc.get('href'))).getroot()
        tnum = tx.findtext(DCNS + 'num').strip()
        key = 'dc' + tnum.lower()
        sections = []

        def walk(node):
            kids = []
            for c in node:
                t = dtag(c)
                if t == 'container':
                    kids.append([(c.findtext(DCNS + 'prefix') or '').strip().lower() or 'part', (c.findtext(DCNS + 'num') or '').strip(),
                                 (c.findtext(DCNS + 'heading') or '').strip().rstrip('.'), walk(c)])
                elif c.tag == XI + 'include':
                    p = os.path.join(tdir, c.get('href'))
                    if os.path.exists(p):
                        num, sec = dc_section(p)
                        sections.append((num, sec))
                        kids.append([num, sec['h'], sec.get('st', ''), 0])
            return kids
        tree = walk(tx)
        # shards
        shard, size, idx, shard_of, out = {}, 0, 0, {}, []
        for num, sec in sections:
            s = len(json.dumps(sec, ensure_ascii=False))
            if size and size + s > U.SHARD_BYTES:
                out.append(shard); shard, size = {}, 0
            shard[num] = sec
            shard_of[num] = len(out)
            size += s
        if shard:
            out.append(shard)
        d = os.path.join(U.SHARDS, key)
        os.makedirs(d, exist_ok=True)
        for f in glob.glob(os.path.join(d, '*.js')):
            os.remove(f)
        for i, sh in enumerate(out):
            U.write_js(os.path.join(d, f'{i}.js'), 'USC_S', sh, f'{key}/{i}')

        def fill(n):
            for c in n:
                if isinstance(c[3], list):
                    fill(c[3])
                else:
                    c[3] = shard_of.get(c[0], 0)
        fill(tree)
        th = (tx.findtext(DCNS + 'heading') or '').strip().rstrip('.')
        U.write_js(os.path.join(U.OUT, f't{key}.js'), 'USC_T', {'t': key, 'h': th, 'pos': True, 'tree': tree}, key)
        titles.append({'t': key, 'num': tnum, 'h': th, 'n': len(sections), 'live': sum(1 for _, s in sections if not s.get('st'))})
        for num, sec in sections:
            for n in sec.get('notes', []):
                if n[0] == 'Short Title':
                    for m in re.finditer(r'(?:cited as|known as)\s+(?:the\s+)?[“"]([^”"]{6,160})[”"]', html.unescape(re.sub('<[^>]+>', '', n[2]))):
                        finds.append([m.group(1).strip().rstrip(',.'), key, num, 1])
        print(f'D.C. title {tnum}: {len(sections)} sections, {len(out)} shards', flush=True)
    titles.sort(key=lambda x: (int(re.match(r'\d+', x['num']).group()), x['num']))
    return {'name': 'Code of the District of Columbia', 'short': 'D.C. Code', 'through': through, 'law': lawdoc,
            'src': 'Code of the District of Columbia, published by the Council of the District of Columbia (code.dccouncil.gov; codified XML at github.com/DCCouncil/law-xml-codified). Statute text, history and the Council’s notes; the Uniform Commercial Code official comments are not reproduced.',
            'home': 'https://code.dccouncil.gov/us/dc/council/code', 'cite': 'D.C. Code §', 'titles': titles}, finds


ADAPTERS = {'dc': build_dc}


def main():
    if '--upload' in sys.argv:
        subprocess.run([U.RCLONE, 'copy', U.SHARDS, U.REMOTE, '--include', 'dc*/*.js', '--checksum', '--transfers', '16'], check=True)
        return
    want = [a for a in sys.argv[1:] if a in ADAPTERS] or list(ADAPTERS)
    path = os.path.join(U.OUT, 'states.js')
    states = {}
    if os.path.exists(path):
        s = open(path, encoding='utf-8').read()
        states = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    allfinds = []
    for j in want:
        states[j], finds = ADAPTERS[j]()
        allfinds += finds
        with open(os.path.join(RAW, f'{j}-finds.json'), 'w', encoding='utf-8') as f:
            json.dump(finds, f, ensure_ascii=False)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.USC_STATES=' + json.dumps(states, ensure_ascii=False, separators=(',', ':')) + ';')
    print('jurisdictions:', ', '.join(states))


if __name__ == '__main__':
    main()
