"""The words Congress first enacted, for each section of the U.S. Code (the "As enacted" tab of a section page).

Source: the Statutes at Large as GovInfo publishes them in structured text (www.govinfo.gov/bulkdata/STATUTE/<volume>/, Government
Publishing Office; public domain, no key). The text before 2003 was digitized from the printed volumes, so a misprint is possible.

How a section is matched: the Law Revision Counsel's source credit names the law, the law's own section number and the Statutes at
Large page ("Pub. L. 88-352, title VII, § 703, July 2, 1964, 78 Stat. 255"). A provision is taken only when a section with that
number starts on that page of that volume, in that law, and is the only one there. Where no later law changed the section, the text
must also match today's. A credit that says "as added" or "added" points
into the law that added the section, and only its quoted new text counts there. Titles enacted as law (18, 28, ...) number their
sections as the Code does. Anything else is left out.

    python scripts/build_enacted.py [--vol 78,88] [--jobs 4] [--keep]     needs data/raw/uscode/shards (build_usc_search.py --fetch-site)
Volumes are fetched one at a time and deleted after reading (--keep keeps them in data/raw/uscode/stat).
Output (r2_statutes_sync.py enacted -> r2:statutes/usc/enacted/), file names as build_usc_history.file_key:
    data/raw/uscode/enacted/<title>/<section>.js   window.USC_EN["42/2000e-2"] = {law, l, d, s, n, h, a, p}: act id (docs/app-acts.js), its label,
                                                   date, Statutes at Large page, section number there, heading, 1 when a later law added
                                                   the section, paragraphs [[level, text]]
    data/raw/uscode/enacted/i<title>.js            window.USC_EN_I["42"] = "key key ...": the sections that have one
Tests: python -m unittest tests.test_enacted
"""
import argparse, collections, concurrent.futures, difflib, glob, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import usc_credits as U                                       # noqa: E402
from build_usc_history import file_key                        # noqa: E402
SHARDS = os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'enacted')
VOLS = os.path.join(ROOT, 'data', 'raw', 'uscode', 'stat')
URL = 'https://www.govinfo.gov/bulkdata/STATUTE/{0}/STATUTE-{0}.xml'
UA = {'User-Agent': 'LexConstitutio-build/1.0'}
LEVEL = {'section': 0, 'subsection': 1, 'paragraph': 2, 'subparagraph': 3, 'clause': 4, 'subclause': 5, 'item': 6, 'subitem': 6}
SKIP = {'sidenote', 'page', 'footnote', 'ref-note', 'toc', 'meta'}
GONE = {'repealed', 'omitted', 'transferred', 'reserved', 'vacant', 'renumbered'}
MAX = 400000          # characters; no section worth reading is longer


def num(s):
    return re.sub(r'[\s.“”"\'‘’—]+', '', (s or '').replace('–', '-').replace('‑', '-')).lower()


def stat_of(rec, raw):
    """(volume, page) of a credit entry, with the inner page of a long law ("112 Stat. 2681-739")."""
    m = re.match(r'(\d+) Stat\. (\d+)$', rec.get('stat') or '')
    if not m:
        return None
    x = re.search(r'\b%s Stat\. %s[–-](\d+[A-Z]?(?:-\d+)?)' % m.groups(), raw)
    inner = x and (int(re.match(r'\d+', x[1])[0]) < int(m[2]))        # a smaller second number is an inner page, a larger one a range
    return m[1], m[2] + ('-' + x[1] if inner else '')


# titles enacted as law
POSITIVE = set('1 3 4 5 9 10 11 13 14 17 18 23 28 31 32 35 36 37 38 39 40 41 44 46 49 51 54'.split())


def targets(t, k, s):
    """What to look for: {'vol', 'page', 'num', 'sub', 'quoted', ...} or None."""
    c = U.parse_credit(s.get('src') or '')
    base, add = c['base'], c['added']
    if not base or base['law'] == 'rs' or s.get('st') in GONE:
        return None
    own = re.match(r'\s*Added\b', c['raw'], re.I)                  # a title enacted as law: the new section has the Code's number
    where = add or base
    at = stat_of(where, c['raw'])
    if not at:
        return None
    if t in POSITIVE and not add:                                 # "Pub. L. 103-272, § 1(e)" enacted title 49 section by section
        own = True
    n = k if own else base['sec']
    if not n:
        if add or base['parts']:
            return None
        n = k                                                     # "(June 25, 1948, ch. 645, 62 Stat. 683)"
    m = re.fullmatch(r'([^()]+)((?:\([^()]+\))*)', n)
    if not m:
        return None
    head = re.split(r';|\bas added\b|\brenumbered\b', c['raw'])[0]      # "§ 705, formerly § 605": Congress first wrote it as 605
    was = [num(x) for x in re.findall(r'formerly[^§;]{0,30}§\s?(\d+[A-Za-z]*(?:[–-]\d+[A-Za-z]*)*)', head)]
    # a section no later law changed must still read as it was enacted: the check on the match
    now = '' if c['am'] else re.sub(r'<[^>]+>', ' ', ' '.join(p[2] for p in s['b']))
    return {'now': now, 'was': was[::-1], 'single': not own and not base['sec'], 'key': f'{t}/{k}', 'vol': at[0], 'page': at[1], 'num': num(m[1]), 'sub': re.findall(r'\(([^()]+)\)', m[2]), 'quoted': bool(add),
            'whole': n == k and not re.match(r'\s*Added\b', c['raw'], re.I),
            'by': num(re.sub(r'\(.*', '', add['sec'])) if add else '', 'law': where['law'], 'label': where['label'], 'date': where['date'], 'n': n}


def load_targets():
    by = collections.defaultdict(list)
    for f in glob.glob(os.path.join(SHARDS, '*', '*.js')):
        s = open(f, encoding='utf-8').read()
        t = os.path.basename(os.path.dirname(f))
        for k, x in json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';')).items():
            g = targets(t, k, x) if x.get('b') else None
            if g:
                by[g['vol']].append(g)
    return by


def tag(e):
    return e.tag.rsplit('}', 1)[-1] if isinstance(e.tag, str) else ''


def flat(e, out, skip=()):
    """The text of an element without margin notes and page marks; a word broken around one is joined."""
    if e.text:
        out.append(e.text)
    for c in e:
        g = tag(c)
        if g in SKIP or not g or g in skip:
            out.append(GAP)
        else:
            flat(c, out, skip)
            if g in ('p', 'td', 'th', 'li', 'listItem', 'br'):
                out.append(' ')
        if c.tail:
            out.append(c.tail)
    return out


GAP = '\x01'                   # where a margin note or page mark was


def tidy(s):
    s = re.sub(r'([a-z])-\s*(?:\x01\s*)+(?=[a-z])', r'\1', s).replace(GAP, '')
    s = re.sub(r'\s+', ' ', s).strip()
    return re.sub(r'\s+([,.;:)])', r'\1', s)


def paragraphs(e, e_sub=False):
    """[[level, text]] for a provision, its number and heading in the first paragraph of each part. A section's own number and
    heading are left out (the record has them); a subsection's stay (e_sub)."""
    out = []

    def walk(x, lvl):
        run = []

        def flush():
            s = tidy(''.join(run))
            run.clear()
            if s:
                out.append([lvl, s])
        if x.text and x.text.strip():
            run.append(x.text)
        for c in x:
            g = tag(c)
            if g in SKIP or not g or x is e and g in ('num', 'heading') and not e_sub:
                run.append(GAP)
            elif g in LEVEL and g != 'section':
                flush()
                walk(c, LEVEL[g])
            elif g in ('quotedContent', 'table', 'level', 'section', 'layout'):
                flush()
                if g == 'table':
                    for tr in c.iter('{*}tr'):
                        s = tidy(' '.join(tidy(''.join(flat(td, []))) for td in tr if tag(td) in ('td', 'th')))
                        if s:
                            out.append(['t', s])
                else:
                    walk(c, min(6, lvl + 1) if g != 'level' else lvl)
            elif any(tag(d) in LEVEL or tag(d) in ('quotedContent', 'table') for d in c.iter() if d is not c):
                flush()
                walk(c, lvl)
            else:
                if g in ('continuation', 'proviso') and run:
                    flush() if g == 'continuation' else None
                run.append(' ')
                run.append(''.join(flat(c, [])))
                run.append(' ')
            if c.tail and c.tail.strip():
                run.append(c.tail)
        flush()
    walk(e, LEVEL.get(tag(e), 0))
    return out


def unquote(ps):
    """New text is printed in quotation marks, one opening each paragraph: take off those, and the last closing one."""
    out = []
    for i, (l, s) in enumerate(ps):
        whole = s[:1] == '“' and re.search(r'^“[^“”]*”[.;,]*(?:\s*and)?$', s)         # one paragraph in one pair of marks
        if re.match(r'[“"]+\s*\(', s) or s.count('“') > s.count('”') or whole and i in (0, len(ps) - 1):
            s = re.sub(r'^[“"]+\s*', '', s)
        out.append([l, s])
    if out and out[-1][1].count('”') > out[-1][1].count('“'):
        out[-1][1] = re.sub(r'”(?=[.;,]*(?:\s*and)?$)', '', out[-1][1])
        out[-1][1] = re.sub(r'([.;,])[.;,]+(?:\s*and)?$', r'\1', out[-1][1])
    return out


def reads_alike(ps, now):
    """Most of today's words are in the enacted text, in order (the Code changes references such as "this Act")."""
    a, b = (re.findall(r'\w+', x.lower()) for x in (' '.join(p[1] for p in ps), now))
    if not b or len(a) * len(b) > 2e7:
        return True
    if len(a) > 3 * len(b) + 60:
        return False
    return sum(m.size for m in difflib.SequenceMatcher(None, a, b, False).get_matching_blocks()) >= 0.7 * len(b)


def same_law(l, g):
    """The law a volume says it is printing is the one the credit names."""
    if l.get('private'):
        return False
    if g['law'].startswith('pl-'):
        return l.get('pl') == g['law']
    ch = re.search(r'-ch(\d+)', g['law'])
    return l.get('date') == g['date'] and not (ch and l.get('ch') and l['ch'] != ch[1])


def read_volume(vol, want, root):
    """{key: record} for the wanted provisions of one parsed volume, and why the rest were left out."""
    need = {x for g in want for x in (g['num'], *g['was'])} | {'1'}
    sections = collections.Counter()            # law -> how many sections of its own it has
    found = collections.defaultdict(list)       # section number -> [(element, pages it may start on, quoted, number of the section quoting it, law)]
    page, quoted, law, outer, first = '', 0, {}, '', False

    def walk(e):
        nonlocal page, quoted, law, outer, first
        g = tag(e)
        if g == 'page':
            m = re.search(r'/stat/[^/]+/(.+)$', e.get('identifier') or '')
            if m:
                page = m[1].replace('–', '-')
            return
        if g == 'meta':
            v = {tag(c): (c.text or '').strip() for c in e}
            if v.get('approvedDate') or v.get('docNumber') or v.get('date'):
                law = {'date': v.get('approvedDate') or v.get('date', ''), 'pl': f"pl-{v.get('congress', '')}-{v.get('docNumber', '')}",
                       'ch': v.get('docNumber', '') if v.get('type') == 'Chapter' else '', 'private': v.get('publicPrivate') == 'private'}
                first, outer = True, ''
            return
        q = g == 'quotedContent'
        quoted += q
        was = outer
        n = next((c for c in e if tag(c) == 'num'), None)
        if g in ('section', 'level') or n is not None and re.match(r'[\s“"]*(§|sec)', ''.join(n.itertext()), re.I):
            v = ''
            if n is not None and (m := re.search(r'\d.*', num(''.join(flat(n, [])).replace(GAP, '')) or num(n.get('value')))):
                v = m[0]                                         # as printed: the `value` attribute is sometimes misread
            elif n is None and g == 'section' and first and not quoted:
                v = '1'                                          # "That ...": the first section of an act is often printed without a number
            if g == 'section' and not quoted:
                first, outer = False, v
                sections[id(law)] += 1
            if v in need:
                pages = {page}
                for c in e:                                      # a page can turn between the number and the text
                    if tag(c) == 'page' and c.get('identifier'):
                        pages.add(c.get('identifier').rsplit('/', 1)[-1].replace('–', '-'))
                    elif tag(c) not in ('num', 'sidenote', 'heading'):
                        break
                found[v].append((e, pages, quoted > 0, outer, law))
        for c in e:
            walk(c)
        if quoted:
            outer = was
        quoted -= q

    walk(root)
    out, why = {}, collections.Counter()
    for g in want:
        hits, n = [], g['n']
        for want_num in (g['num'], *g['was'], *(['1'] if g['single'] else [])):
            same = [x for x in found[want_num] if (x[2] == g['quoted'] or g['whole']) and same_law(x[4], g)]
            if g['single'] and want_num == '1':                  # a credit with no section number names a one-section act
                same = [x for x in same if sections[id(x[4])] == 1]
            hits = [x[0] for x in same if g['page'] in x[1]]
            if not hits and g['by']:                             # the page is where the adding section starts; its new text can be pages on
                hits = [x[0] for x in same if x[3] == g['by']]
            if hits:
                n = g['n'] if want_num == g['num'] else '' if g['single'] else want_num
                break
        if len(hits) != 1:
            why['not on that page' if not hits else 'more than one'] += 1
            continue
        e = hits[0]
        for x in g['sub']:                                   # "§ 3(a)": only that subsection
            kids = [c for c in e.iter() if tag(c) in LEVEL and c is not e and any(tag(d) == 'num' and num(d.get('value')) == x.lower() for d in c)]
            kids = [c for c in kids if LEVEL[tag(c)] == min(LEVEL[tag(k)] for k in kids)]
            e = kids[0] if len(kids) == 1 else None
            if e is None:
                break
        if e is None:
            why['subsection not found'] += 1
            continue
        ps = paragraphs(e, bool(g['sub']))
        if g['quoted'] or any(s[:1] == '“' for _, s in ps[:1]):
            ps = unquote(ps)
        runs = next((i for i, (_, s) in enumerate(ps) if i and re.match(r'(?i)%ssec(tion|\.) ?\d+[a-z]*(-\d+)?\. ' % ('[“"]?' if g['quoted'] else ''), s)), 0)
        if runs:                                              # the next section is printed inside this one
            why['runs into the next section'] += 1
            continue
        size = sum(len(s) for _, s in ps)
        if not 20 <= size <= MAX:
            why['empty or too long'] += 1
            continue
        if g['now'] and not reads_alike(ps, g['now']):
            why['not the text the Code has'] += 1
            continue
        h = next((tidy(''.join(flat(c, []))) for c in e if tag(c) == 'heading'), '').strip('“" ')
        out[g['key']] = {'law': g['law'], 'l': g['label'], 'd': g['date'], 's': f"{vol} Stat. {g['page']}", 'n': n, 'h': re.sub(r'^[^A-Za-z]*[a-z]', lambda m: m[0].upper(), h), 'a': int(g['quoted']), 'p': ps}
        why['found'] += 1
    return out, why


def fetch(vol, keep):
    p = os.path.join(VOLS, f'{vol}.xml')
    if os.path.exists(p):
        return p
    os.makedirs(VOLS, exist_ok=True)
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(vol), headers=UA), timeout=300) as r, open(p + '.part', 'wb') as f:
                while b := r.read(1 << 20):
                    f.write(b)
            os.replace(p + '.part', p)
            return p
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                raise SystemExit(f'{e.code} from GovInfo: stopping')
            if e.code == 404:
                return None
        except OSError:
            pass
        time.sleep(10 * (t + 1))
    raise RuntimeError(f'volume {vol} could not be fetched')


def one(job):
    from lxml import etree
    sys.setrecursionlimit(20000)
    vol, want, keep = job
    p = fetch(vol, keep)
    if not p:
        return vol, 0, len(want), {'no volume': len(want)}, []
    got, why = read_volume(vol, want, etree.parse(p, etree.XMLParser(huge_tree=True)).getroot())
    if not keep:
        os.remove(p)
    for k, r in got.items():
        t, s = k.split('/', 1)
        f = os.path.join(OUT, t, file_key(s) + '.js')
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', encoding='utf-8', newline='\n').write('(window.USC_EN=window.USC_EN||{})[%s]=%s;\n' % (json.dumps(k), json.dumps(r, ensure_ascii=False, separators=(',', ':'))))
    return vol, len(got), len(want), dict(why), list(got)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', default='')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    by = load_targets()
    vols = a.vol.split(',') if a.vol else sorted(by, key=int)
    print(sum(map(len, by.values())), 'sections name a law and page, in', len(by), 'volumes', flush=True)
    keys, n, total, reasons = collections.defaultdict(list), 0, 0, collections.Counter()
    with concurrent.futures.ProcessPoolExecutor(a.jobs) as ex:
        for vol, got, want, why, ks in ex.map(one, [(v, by.get(v, []), a.keep) for v in vols]):
            n, total = n + got, total + want
            reasons.update(why)
            for k in ks:
                keys[k.split('/', 1)[0]].append(k.split('/', 1)[1])
            print(f'volume {vol}: {got} of {want} {why}', flush=True)
    for t, ks in keys.items():
        open(os.path.join(OUT, f'i{t}.js'), 'w', encoding='utf-8', newline='\n').write('(window.USC_EN_I=window.USC_EN_I||{})[%s]=%s;\n' % (json.dumps(t), json.dumps(' '.join(sorted(ks)), ensure_ascii=False)))
    print(f'{n:,} of {total:,} sections', dict(reasons))


if __name__ == '__main__':
    main()
