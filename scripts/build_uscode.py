"""Build the whole U.S. Code for the site (PLANS/statutes.md, phase 1) from the Office of the Law Revision Counsel's USLM XML.

  python scripts/build_uscode.py --download      fetch the current release point zip from uscode.house.gov (public domain)
  python scripts/build_uscode.py                 parse it and write the outputs below
  python scripts/build_uscode.py --upload        gzip the text shards to r2:statutes/usc/text/ (r2_statutes_sync.py)
  Away from the PC (GitHub: workflow "U.S. Code rebuild"): --download, then --cloud (keeps the live search list's state entries), then
  --compare to list the files that differ from the live ones, or --publish to replace those (needs the R2 keys; deletes nothing)

Outputs
  docs/data/usc/titles.js        window.USC_TITLES  release point, titles (heading, positive law, counts)
  docs/data/usc/t<T>.js          window.USC_T[T]    one title's outline: [kind, num, heading, children] nodes and
                                                    [key, heading, status, shard] leaves (sections, court rules, plans)
  docs/data/usc/find.js          window.USC_FIND    every leaf heading plus popular names (from the Code's Short Title notes)
  data/raw/uscode/shards/<T>/<n>.js   window.USC_S["T/n"] = {key: section}   text, history, notes, cross references
                                 (uploaded to R2: public-domain government work)
A section record: {n: "§ 1983.", h: heading, st: status, b: [[depth, anchor, html]], src: source credit html,
  hist: [[label, date, stat, href]], notes: [[topic, heading, html]], xo: [out refs "T/key"], xi: [in refs]}
Keys: a section's number ("1983", "2000e-2"); a court rule "<set>-<num>" ("Civil-12", "Civil-A" for the admiralty rules,
"Civil-SS1" for the Social Security rules); a reorganization plan "plan-<id>". No key may be used twice in a title: see fold().
"""
import glob, gzip, html, json, os, re, subprocess, sys, time, urllib.error, zipfile
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'uscode')
OUT = os.path.join(ROOT, 'docs', 'data', 'usc')
SHARDS = os.path.join(RAW, 'shards')
UA = {'User-Agent': 'LexConstitutio/1.0 (static site build script)'}
NS = '{http://xml.house.gov/schemas/uslm/1.0}'
XH = '{http://www.w3.org/1999/xhtml}'
RCLONE = os.path.join(os.path.dirname(ROOT), 'rclone-v1.76.0-windows-amd64', 'rclone-v1.76.0-windows-amd64', 'rclone.exe')
REMOTE = 'r2:lex-audio/usc/text/'
LIVE = 'https://statutes.lexconstitutio.com/usc/'
SHARD_BYTES = 350_000

CONTAINERS = {'title', 'subtitle', 'chapter', 'subchapter', 'part', 'subpart', 'division', 'subdivision', 'article',
              'appendix', 'compiledAct', 'courtRules', 'reorganizationPlans'}
LEAVES = {'section', 'courtRule', 'reorganizationPlan'}
SKIP_GROUP = {'notes', 'note', 'toc', 'quotedContent', 'sourceCredit', 'meta', 'num', 'heading'}   # never outline groupings
LEVELS = ['subsection', 'paragraph', 'subparagraph', 'clause', 'subclause', 'item', 'subitem', 'subsubitem', 'level']
SET_NAMES = {'App': 'Federal Rules of Appellate Procedure', 'Civil': 'Federal Rules of Civil Procedure',
             'Evid': 'Federal Rules of Evidence', 'Crim': 'Federal Rules of Criminal Procedure',
             'Bkr': 'Federal Rules of Bankruptcy Procedure'}


def tag(e):
    t = e.tag
    if t.startswith(NS):
        return t[len(NS):]
    if t.startswith(XH):
        return 'x:' + t[len(XH):]
    return t


def esc(s):
    return html.escape(s or '', quote=False)


def tkey(t):
    return t.lower()


def leaf_key(ident):
    """'/us/usc/t42/s1983' -> ('42', '1983'); court rules and plans get readable keys."""
    m = re.match(r'/us/usc/t(\w+?)/(.*)$', ident or '')
    if not m:
        return None, None
    t, rest = tkey(m.group(1)), m.group(2)
    m2 = re.match(r's([^/]+)', rest)
    if m2:
        return t, m2.group(1).replace('–', '-')
    m2 = re.match(r'courtRules/(\w+)/rule([^/]+)', rest)
    if m2:
        return t, f'{m2.group(1)}-{m2.group(2)}'
    m2 = re.match(r'reorganizationPlans/(?:.*/)?([^/]+)$', rest)
    if m2:
        return t, 'plan-' + m2.group(1)
    return t, None


def words_of(e):
    """An element's words on one line, without the editors' footnotes ("So in original")."""
    out = []

    def go(x):
        out.append(x.text or '')
        for c in x:
            if not (tag(c) == 'note' and c.get('type') == 'footnote') and not (tag(c) == 'ref' and 'footnoteRef' in (c.get('class') or '')):
                go(c)
            out.append(c.tail or '')
    if e is not None:
        go(e)
    return ' '.join(''.join(out).split())


def fold(first, sec, num):
    """Congress has used some numbers twice (28 U.S.C. 1932): both sections stand under the one number, the first on top. The
    second one's text carries no subsection anchors, because "(a)" means the first section's."""
    first.setdefault('b', []).append([0, '', f'<span class="usc-sh">The Code has two sections numbered {esc(num)}. The second is: {esc(sec["h"].rstrip("."))}.</span>'])
    first['b'] += [[d, '', x] for d, a, x in sec.get('b', [])]
    if sec.get('src'):
        first['b'].append([0, '', sec['src']])
    for k in ('notes', 'xo', 'xn'):          # not its history: "last amended" would mix the two
        first[k] = first.get(k, []) + [x for x in sec.get(k, []) if x not in first.get(k, [])]
        if not first[k]:
            del first[k]
    if sec['h'].rstrip('.').lower() != first['h'].rstrip('.').lower():
        first['h'] = first['h'].rstrip('.') + '; ' + sec['h']


def ref_target(href):
    """USLM href -> (kind, value): usc section (with subsection path), public law, Statutes at Large page."""
    m = re.match(r'/us/usc/t(\w+?)/s([^/]+)((?:/[^/]+)*)$', href or '')
    if m:
        return 'usc', (tkey(m.group(1)), m.group(2).replace('–', '-'), m.group(3).strip('/'))
    m = re.match(r'/us/pl/(\d+)/(\d+)', href or '')
    if m:
        return 'pl', (int(m.group(1)), int(m.group(2)))
    m = re.match(r'/us/stat/(\d+)/(\d+)', href or '')
    if m:
        return 'stat', (int(m.group(1)), int(m.group(2)))
    return None, None


def link_for(href):
    k, v = ref_target(href)
    if k == 'usc':
        t, s, sub = v
        return f'#/code/{t}/{s}' + (f'/{sub}' if sub else ''), True
    if k == 'pl' and v[0] >= 104:
        return f'https://www.govinfo.gov/link/plaw/{v[0]}/public/{v[1]}', False
    if k == 'stat':
        return f'https://www.govinfo.gov/link/statute/{v[0]}/{v[1]}', False
    return None, False


class Ctx:
    def __init__(self):
        self.refs = []   # (title, key) targets seen while rendering


def inline(e, ctx, skip_num=False):
    """Render an element's mixed content as small safe HTML."""
    out = [esc(e.text)]
    for c in e:
        t = tag(c)
        if t == 'ref':
            href = c.get('href')
            url, internal = link_for(href)
            inner = inline(c, ctx)
            k, v = ref_target(href)
            if k == 'usc':
                ctx.refs.append((v[0], v[1]))
            if url:
                out.append(f'<a href="{esc(url)}"' + ('' if internal else ' target="_blank" rel="noopener"') + f'>{inner}</a>')
            else:
                out.append(inner)
        elif t in ('i', 'b', 'sup', 'sub'):
            out.append(f'<{t}>{inline(c, ctx)}</{t}>')
        elif t == 'num' and skip_num:
            pass
        elif t in ('x:table', 'table'):
            out.append(table(c, ctx))
        elif t in ('p', 'x:p'):
            out.append(' ' + inline(c, ctx) + ' ')
        elif t == 'br' or t == 'x:br':
            out.append('<br>')
        elif t in ('footnote',):
            out.append(f' <small>[{inline(c, ctx)}]</small>')
        else:
            out.append(inline(c, ctx))
        out.append(esc(c.tail))
    return ''.join(out)


def table(e, ctx):
    rows = []
    for tr in e.iter():
        if tag(tr) in ('x:tr', 'tr'):
            cells = [f'<{"th" if tag(td).endswith("th") else "td"}>{inline(td, ctx).strip()}</{"th" if tag(td).endswith("th") else "td"}>'
                     for td in tr if tag(td) in ('x:td', 'x:th', 'td', 'th')]
            rows.append('<tr>' + ''.join(cells) + '</tr>')
    return '<table class="usc-table">' + ''.join(rows) + '</table>' if rows else ''


def body(e, ctx, depth, out, anchor):
    """Walk a leaf's text: one block per level (subsection, paragraph ...) and per paragraph of content."""
    for c in e:
        t = tag(c)
        if t in LEVELS:
            ident = c.get('identifier') or ''
            m = re.match(r'/us/usc/t\w+?/(?:s[^/]+|courtRules/\w+/rule[^/]+)/(.*)$', ident)
            a = m.group(1) if m else ''
            num = c.find(NS + 'num')
            head = c.find(NS + 'heading')
            lab = (esc(num.text).strip() if num is not None and num.text else '')
            h = inline(head, ctx).strip() if head is not None else ''
            first = f'<b class="usc-num">{lab}</b> ' + (f'<span class="usc-sh">{h}</span> ' if h else '')
            n0 = len(out)
            body(c, ctx, depth + 1, out, a)
            if len(out) > n0 and out[n0][1] == a and not out[n0][3]:
                out[n0][2] = first + out[n0][2]
                out[n0][3] = True
            else:
                out.insert(n0, [depth, a, first.strip(), True])
        elif t in ('content', 'chapeau', 'continuation', 'proviso'):
            paras = [p for p in c if tag(p) in ('p', 'x:p')]
            if paras and not (c.text or '').strip():
                for p in paras:
                    out.append([depth, anchor, inline(p, ctx).strip(), False])
                    if (p.tail or '').strip():
                        out.append([depth, anchor, esc(p.tail.strip()), False])
            else:
                out.append([depth, anchor, inline(c, ctx).strip(), False])
        elif t in ('x:table', 'table', 'layout'):
            out.append([depth, anchor, table(c, ctx), False])
        elif t in ('p',):
            out.append([depth, anchor, inline(c, ctx).strip(), False])
        elif t in ('num', 'heading', 'sourceCredit', 'notes', 'note', 'toc'):
            continue
        else:
            body(c, ctx, depth, out, anchor)


def history(sc):
    """Source credit -> [[label, date, stat, href]] in order."""
    rows, cur = [], None
    text_before = esc(sc.text)
    for c in sc:
        t = tag(c)
        if t == 'ref':
            k, v = ref_target(c.get('href'))
            label = ''.join(c.itertext()).strip()
            if k == 'stat':
                if cur is None:
                    cur = [label, '', '', '']
                    rows.append(cur)
                if not cur[2]:
                    cur[2] = label
                    cur[3] = f'https://www.govinfo.gov/link/statute/{v[0]}/{v[1]}'
            elif k == 'pl' or (c.get('href') or '').startswith('/us/act/'):
                cur = [label, '', '', '']
                if k == 'pl' and v[0] >= 104:
                    cur[3] = f'https://www.govinfo.gov/link/plaw/{v[0]}/public/{v[1]}'
                rows.append(cur)
        elif t == 'date' and cur is not None and not cur[1]:
            cur[1] = c.get('date') or ''.join(c.itertext())
    rs = re.match(r'\(?\s*(R\.\s?S\.\s?§+\s?[\w\-–, ]+?)[;,)]', html.unescape(text_before or ''))
    if rs:
        rows.insert(0, [html.unescape(rs.group(1)), '', '', ''])
    return [r for r in rows if r[0]]


NOTE_SKIP = {'crossHeading', 'miscellaneous'}


def notes(e, ctx):
    out = []
    for ns in e.findall(NS + 'notes'):
        for n in ns.findall(NS + 'note'):
            if n.get('role') == 'crossHeading':
                continue
            topic = n.get('topic') or 'note'
            head = n.find(NS + 'heading')
            h = ''.join(head.itertext()).strip() if head is not None else ''
            parts = []
            for c in n:
                if tag(c) == 'heading':
                    continue
                if tag(c) in ('p', 'x:p'):
                    parts.append('<p>' + inline(c, ctx).strip() + '</p>')
                elif tag(c) == 'quotedContent':
                    parts.append('<blockquote>' + ''.join('<p>' + esc(' '.join(x.split())) + '</p>' for x in quoted_paras(c)) + '</blockquote>')
                else:
                    parts.append('<p>' + inline(c, ctx).strip() + '</p>')
            body_html = ''.join(p for p in parts if p not in ('<p></p>',))
            if body_html:
                out.append([topic, h, body_html])
    return out


def quoted_paras(e):
    out = []
    for c in e.iter():
        if tag(c) in ('p', 'content', 'chapeau', 'heading') and len(list(c)) <= 6:
            s = ''.join(c.itertext()).strip()
            if s:
                out.append(s)
    return out[:200]


SHORT = re.compile(r'(?:may be cited as|be known as|referred to as|may be referred to as)\s+(?:the\s+)?[“"‘]([^”"’]{6,160})[”"’]')


def parse_title(path, titles, outline, finds, shards_out, refs_out):
    tree = ET.parse(path)
    root = tree.getroot()
    main = root.find(NS + 'main')
    tnode = None
    if main is None:
        tnode = root.find(NS + 'appendix')   # title appendices (5a, 11a, 18a, 28a): court rules and reorganization plans
    else:
        for c in main:
            if tag(c) == 'title':
                tnode = c
    if tnode is None or not tnode.get('identifier'):
        return
    if tnode is None:
        return
    t = tkey(re.match(r'/us/usc/t(\w+)', tnode.get('identifier')).group(1))
    meta = root.find(NS + 'meta')
    pos = any(p.get('role') == 'is-positive-law' and (p.text or '').strip() == 'yes' for p in meta.findall(NS + 'property'))
    th = ''.join(tnode.find(NS + 'heading').itertext()).strip() if tnode.find(NS + 'heading') is not None else ''
    if '[ELIMINATED]' in th.upper():
        return
    th = {'18a': 'Title 18—Appendix: Federal Rules of Criminal Procedure',
          '28a': 'Title 28—Appendix: Federal Rules of Appellate Procedure, Civil Procedure and Evidence'}.get(t, th)
    sections, seen = [], {}

    def walk(node, kind, ss=False):
        num = node.find(NS + 'num')
        head = node.find(NS + 'heading')
        rec = [kind, (num.get('value') if num is not None else '') or '', words_of(head), []]
        # these eight supplemental rules carry the identifiers of Federal Rules of Civil Procedure 1 to 8
        ss = ss or 'RULES FOR SOCIAL SECURITY' in rec[2].upper()
        for c in node:
            k = tag(c)
            if k in CONTAINERS:
                if k == 'courtRules':
                    m = re.search(r'courtRules/(\w+)', c.get('identifier') or '')
                    sub = walk(c, k)
                    sub[1] = m.group(1) if m else ''
                    rec[3].append(sub)
                else:
                    rec[3].append(walk(c, k, ss))
            elif k not in LEAVES and k not in SKIP_GROUP and any(tag(g) in LEAVES for g in c):
                # an unnumbered grouping between containers, e.g. the "General Provisions" sections 701-718 that open
                # 29 U.S.C. chapter 16 before its subchapters: keep it as an outline node so its sections are not lost
                rec[3].append(walk(c, 'group', ss))
            elif k in LEAVES:
                tt, key = leaf_key(c.get('identifier'))
                if not key:
                    continue
                if ss:
                    key = key.replace('Civil-', 'Civil-SS')
                h = words_of(c.find(NS + 'heading'))
                st = c.get('status') or ''
                ctx = Ctx()
                blocks = []
                body(c, ctx, 0, blocks, '')
                blocks = [[b[0], b[1], b[2]] for b in blocks if b[2]]
                sc = c.find(NS + 'sourceCredit')
                ctx_n = Ctx()
                nn = notes(c, ctx_n)
                sec = {'n': words_of(c.find(NS + 'num')), 'h': h}
                if st:
                    sec['st'] = st
                if blocks:
                    sec['b'] = blocks
                if sc is not None:
                    sec['src'] = inline(sc, ctx).strip()
                    hh = history(sc)
                    if hh:
                        sec['hist'] = hh
                if nn:
                    sec['notes'] = nn
                out_text = list(dict.fromkeys(f'{a}/{b}' for a, b in ctx.refs if (a, b) != (t, key)))
                out_notes = list(dict.fromkeys(f'{a}/{b}' for a, b in ctx_n.refs if (a, b) != (t, key) and f'{a}/{b}' not in out_text))
                if out_text:
                    sec['xo'] = out_text
                if out_notes:
                    sec['xn'] = out_notes
                for r in out_text + out_notes:
                    refs_out.setdefault(r, set()).add(f'{t}/{key}')
                for n in nn:
                    if n[0] in ('shortTitle', 'shortTitleOfAmendment'):
                        for m in SHORT.finditer(html.unescape(re.sub(r'<[^>]+>', '', n[2]))):
                            finds.append([m.group(1).strip().rstrip(',.'), t, key, 1 if n[0] == 'shortTitle' else 2])
                if key in seen:
                    if '-' in key and key.split('-')[0] in SET_NAMES:
                        sys.exit(f'title {t}: two court rules share the key {key}; give one set its own')
                    old, leaf = seen[key]
                    fold(old, sec, key)
                    leaf[1] = old['h']
                    print(f'title {t}: two sections numbered {key}, shown together', flush=True)
                    continue
                sections.append((key, sec))
                leaf = [key, h, st, 0]
                rec[3].append(leaf)
                seen[key] = (sec, leaf)
        return rec

    out = walk(tnode, 'title')
    if not sections:
        return
    # shards: consecutive leaves up to SHARD_BYTES each
    shard, size, idx, shard_of = {}, 0, 0, {}
    os.makedirs(os.path.join(SHARDS, t), exist_ok=True)

    def flush():
        nonlocal shard, size, idx
        if shard:
            shards_out.append((t, idx, shard))
            idx += 1
        shard, size = {}, 0
    for key, sec in sections:
        s = len(json.dumps(sec, ensure_ascii=False))
        if size and size + s > SHARD_BYTES:
            flush()
        shard[key] = sec
        shard_of[key] = idx
        size += s
    flush()

    def fill(node):
        for c in node[3]:
            if isinstance(c[3], list):
                fill(c)
            else:
                c[3] = shard_of.get(c[0], 0)
    fill(out)
    outline[t] = {'t': t, 'h': th, 'pos': pos, 'tree': out[3]}
    nsec = sum(1 for k, s in sections if not s.get('st'))
    titles.append({'t': t, 'h': re.sub(r'^Title \w+—', '', th).strip(), 'pos': pos, 'n': len(sections), 'live': nsec,
                   'top': [[c[0], c[1], c[2]] for c in out[3] if isinstance(c[3], list)][:200]})
    for key, sec in sections:
        finds.append([sec['h'], t, key, 0])
    print(f'title {t}: {len(sections)} leaves, {idx} shards', flush=True)


def write_js(path, var, obj, key=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        if key is None:
            f.write(f'window.{var}={s};')
        else:
            f.write(f'window.{var}=window.{var}||{{}};window.{var}[{json.dumps(key)}]={s};')


def sort_title(t):
    m = re.match(r'(\d+)(\w*)', t)
    return (int(m.group(1)), m.group(2))


def download():
    page = urllib.request.urlopen(urllib.request.Request('https://uscode.house.gov/download.html', headers=UA), timeout=60).read().decode('utf-8', 'replace')
    m = re.search(r'releasepoints/us/pl/(\d+)/(\w+)/xml_uscAll@([\w\-]+)\.zip', page)
    if not m:
        sys.exit('no release point link found on uscode.house.gov/download.html')
    rp = m.group(3)
    os.makedirs(os.path.join(RAW, 'dl'), exist_ok=True)
    z = os.path.join(RAW, 'dl', f'xml_uscAll@{rp}.zip')
    if not os.path.exists(z):
        url = f'https://uscode.house.gov/download/releasepoints/us/pl/{m.group(1)}/{m.group(2)}/xml_uscAll@{rp}.zip'
        print('downloading', url, flush=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(z + '.part', 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.replace(z + '.part', z)
    th = re.search(r'current through Public Law ([\d\-–]+) \(([^)]+)\)', page, re.I)
    with open(os.path.join(RAW, 'dl', 'release.json'), 'w', encoding='utf-8') as f:
        json.dump({'rp': rp, 'through': th.group(1) if th else rp, 'date': th.group(2) if th else ''}, f)
    xd = os.path.join(RAW, 'dl', 'xml')
    with zipfile.ZipFile(z) as zf:
        zf.extractall(xd)
    print('release point', rp)


def main():
    if '--refresh-headings' in sys.argv:
        # Keep federal headings, rebuild state entries from the current outlines.
        with open(os.path.join(OUT, 'find.js'), encoding='utf-8') as f:
            old = json.loads(f.read().split('=', 1)[1].strip().rstrip(';'))
        return write_find([r for r in old if r[1][0].isdigit()])
    if '--download' in sys.argv:
        return download()
    if '--compare' in sys.argv or '--publish' in sys.argv:
        return publish('--publish' in sys.argv)
    if '--upload' in sys.argv:
        import r2_statutes_sync; r2_statutes_sync.main(['text', 'data'])   # gzipped, to the "statutes" bucket
        return
    rel = {}
    rp_file = os.path.join(RAW, 'dl', 'release.json')
    if os.path.exists(rp_file):
        rel = json.load(open(rp_file, encoding='utf-8'))
    else:
        zs = sorted(glob.glob(os.path.join(RAW, 'dl', 'xml_uscAll@*.zip')))
        rp = re.search(r'@([\w\-]+)\.zip', zs[-1]).group(1) if zs else ''
        rel = {'rp': rp, 'through': rp, 'date': ''}
    titles, outline, finds, shards, refs = [], {}, [], [], {}
    for p in sorted(glob.glob(os.path.join(RAW, 'dl', 'xml', 'usc*.xml'))):
        parse_title(p, titles, outline, finds, shards, refs)
    # incoming cross references
    by_shard = {}
    heads = {f'{t}/{key}': h for h, t, key, kind in finds if not kind}
    for t, i, sh in shards:
        for key, sec in sh.items():
            inc = sorted(refs.get(f'{t}/{key}', ()), key=lambda r: (sort_title(r.split('/')[0]), r))
            if inc:
                sec['xi'] = inc[:300]
                if len(inc) > 300:
                    sec['xiN'] = len(inc)
            xh = {r: heads[r] for r in sec.get('xo', []) + sec.get('xn', []) + sec.get('xi', []) if r in heads}
            if xh:
                sec['xh'] = xh   # headings of the cross-referenced sections (a missing one is a former section number)
        by_shard[(t, i)] = sh
    import shutil
    for d in glob.glob(os.path.join(SHARDS, '*')):   # U.S. Code titles only; state codes (build_state_codes.py) are kept
        if re.fullmatch(r'\d+a?', os.path.basename(d)):
            shutil.rmtree(d)
    for (t, i), sh in by_shard.items():
        write_js(os.path.join(SHARDS, t, f'{i}.js'), 'USC_S', sh, f'{t}/{i}')
    titles.sort(key=lambda x: sort_title(x['t']))
    for x in titles:
        x['sets'] = {k: v for k, v in SET_NAMES.items()} if x['t'] in ('28a', '18a', '11a') else None
        if not x['sets']:
            del x['sets']
    write_js(os.path.join(OUT, 'titles.js'), 'USC_TITLES', {'built': time.strftime('%Y%m%d%H%M'), 'rp': rel.get('rp'), 'through': rel.get('through'), 'date': rel.get('date'),
             'src': 'United States Code, Office of the Law Revision Counsel of the U.S. House of Representatives (uscode.house.gov), USLM XML; public domain.',
             'titles': titles})
    for t, o in outline.items():
        write_js(os.path.join(OUT, f't{t}.js'), 'USC_T', o, t)
    write_find(finds)
    print(f'{len(titles)} titles, {sum(x["n"] for x in titles)} leaves, {len(by_shard)} shards')


def live(path):
    """A statutes file as the site reads it now ('' when there is none)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(f'{LIVE}{path}?x={time.time():.0f}', headers={**UA, 'Accept-Encoding': 'gzip'}), timeout=120) as r:
            b = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ''
        raise
    return (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8')


def publish(upload):
    """Compare what was built with what the site reads and, with upload, replace the files that differ. Deletes nothing."""
    files = [(p, 'text/' + os.path.relpath(p, SHARDS).replace(os.sep, '/')) for p in glob.glob(os.path.join(SHARDS, '*', '*.js')) if re.fullmatch(r'\d+a?', os.path.basename(os.path.dirname(p)))]
    files += [(p, 'data/' + os.path.basename(p)) for p in glob.glob(os.path.join(OUT, '*.js')) if re.fullmatch(r'(t\d+a?|find|titles)\.js', os.path.basename(p))]

    def differs(f):
        return live(f[1]) != open(f[0], encoding='utf-8').read()
    with ThreadPoolExecutor(24) as ex:
        changed = [f for f, d in zip(files, ex.map(differs, files)) if d]
    print(f'{len(changed)} of {len(files)} files differ from the live ones:', ' '.join(f[1] for f in changed), flush=True)
    if not upload:
        return
    import boto3
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')
    for p, key in sorted(changed, key=lambda f: (f[1].startswith('data/'), f[1] == 'data/titles.js')):   # titles.js last: its build time renews the cached text
        with open(p, 'rb') as f:
            s3.put_object(Bucket='statutes', Key='usc/' + key, Body=gzip.compress(f.read(), 9, mtime=0), ContentEncoding='gzip',
                          ContentType='application/javascript; charset=utf-8')
    print(len(changed), 'files uploaded')


def write_find(finds):
    # state codes (build_state_codes.py): their headings and short titles join the search index
    for fp in glob.glob(os.path.join(RAW, '..', 'statecodes', '*-finds.json')):
        finds += json.load(open(fp, encoding='utf-8'))
    stp = os.path.join(OUT, 'states.js')
    if '--cloud' in sys.argv:   # no state outlines here: keep the live list's state entries
        finds = finds + [r for r in json.loads(live('data/find.js').split('=', 1)[1].strip().rstrip(';')) if not re.fullmatch(r'\d+a?', r[1])]
    st_titles = [x['t'] for j in (json.loads(open(stp, encoding='utf-8').read().split('=', 1)[1].rstrip(';')).values() if '--cloud' not in sys.argv and os.path.exists(stp) else []) for x in j['titles'] if not x.get('nohead')]
    for op in [os.path.join(OUT, f't{x}.js') for x in st_titles]:
        o = json.loads(open(op, encoding='utf-8').read().split(']=', 1)[1].rstrip(';'))
        def walk_s(n):
            for c in n:
                if isinstance(c[3], list):
                    walk_s(c[3])
                elif not c[2]:
                    finds.append([c[1], o['t'], c[0], 0])
        walk_s(o['tree'])
    # popular names also from the site's statute pages (docs/data/statutes.js: names and Wikipedia titles of 137 acts)
    sp = os.path.join(ROOT, 'docs', 'data', 'statutes.js')
    if os.path.exists(sp):
        s = open(sp, encoding='utf-8').read()
        for x in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['statutes']:
            m = re.search(r'govinfo\.gov/link/uscode/(\w+)/([\w\-]+)', (x.get('link') or {}).get('url', ''))
            if not m:
                continue
            for nm in {x.get('n', ''), (x.get('wiki') or {}).get('title', '')}:
                nm = re.sub(r'\s*\((?:United States|U\.S\.)\)$', '', nm or '').strip()
                if nm and not re.match(r'\d+ U\.S\.C', nm):
                    finds.append([nm, m.group(1).lower(), m.group(2), 1])
    # search: headings of live sections, then popular names (short titles first)
    seen, names = set(), []
    for nm, t, key, kind in sorted(finds, key=lambda x: (0 if x[3] == 1 else 1 if x[3] == 2 else 2)):
        if kind and (nm.lower(), t) in seen:
            continue
        seen.add((nm.lower(), t))
        names.append([nm, t, key, kind])
    write_js(os.path.join(OUT, 'find.js'), 'USC_FIND', names)
    print(f'{len(names)} search entries, {sum(1 for n in names if n[3])} popular names')


if __name__ == '__main__':
    main()
