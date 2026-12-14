#!/usr/bin/env python3
"""Build docs/data/key-passages.js: the pages and passages of each Supreme Court decision that later decisions quote or
pin-cite most often, read from the citator snippets (docs/data/citator/<year>.js, built by scripts/build_citator.py).

window.KEY_PASSAGES = {caseId: {g: [[page, citing decisions], ...], q: [[quotation, citing decisions, page or 0, [citing ids]], ...]}}

A quotation counts for a case when it ends within 160 characters before that case's U.S. Reports cite in a later
opinion and no "(quoting" comes between. When the opinion text is on hand (docs/data/op, or --op-dir with more
opinion files of the same form), the quotation must appear in it and its page is read from the page markers there;
without the text, a quotation needs two citing decisions. The words are the Court's own (public domain), not editorial
headnotes. Run:  python scripts/build_key_passages.py [--op-dir DIR]
"""
import argparse, glob, json, os, re, unicodedata
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
DATA = os.path.join(ROOT, 'data')


def load_js(path):
    s = open(path, encoding='utf-8').read()
    out, dec = {}, json.JSONDecoder()
    for m in re.finditer(r'Object\.assign\(window\.(\w+),', s):
        obj, _ = dec.raw_decode(s[m.end():])
        out.setdefault(m.group(1), {}).update(obj)
    if not out:
        for m in re.finditer(r'window\.(\w+)(?:\["([^"]+)"\])?=(?!window)', s):
            obj, _ = dec.raw_decode(s[m.end():])
            if m.group(2):
                out.setdefault(m.group(1), {})[m.group(2)] = obj
            else:
                out[m.group(1)] = obj
    return out


def squash(s):
    """Letters and digits, lowercased, single spaces, with a map back to positions in s."""
    out, mp, sp = [], [], True
    for i, c in enumerate(s):
        if unicodedata.category(c)[0] in 'LN':
            out.append(c.lower()); mp.append(i); sp = False
        elif not sp:
            out.append(' '); mp.append(i); sp = True
    if out and out[-1] == ' ':
        out.pop(); mp.pop()
    return ''.join(out), mp


QUOTE = re.compile(r'[“"]([^“”"]{25,600}?)[”"]')
CITE = re.compile(r'(\d{1,3})\s+U\.\s?S\.,?\s+(?:(\d{1,4})(?:,\s*(\d{1,4}))?|at\s+(\d{1,4}))')


def clean_quote(q):
    q = re.sub(r"\s+", ' ', q).strip().strip(',;: ')
    q = re.sub(r"[`'‘’]\s*$", '', q).strip()
    return q


def opinion_index(dirs):
    files = {}
    for d in dirs:
        for f in glob.glob(os.path.join(d, '*.js')):
            files.setdefault(os.path.basename(f)[:-3].replace('_', '/', 1), f)
    return files


def opinion_segments(path, cid):
    d = (load_js(path).get('OPINIONS') or {}).get(cid)
    if not d:
        return None
    segs, page = [], str(d.get('first') or '')
    for o in d.get('ops', []):
        for p in o.get('p', []):
            sq, mp = squash(p[0] or '')
            segs.append((sq, mp, p[1] or [], page, o.get('k')))
            for mk in p[1] or []:
                page = str(mk[1])
    return segs


def locate(segs, q):
    """Page of the quotation in the opinion text (majority or any opinion), or None when it is not there."""
    sq = squash(q)[0]
    # an alteration or ellipsis inside the quotation: match its longest plain piece
    pieces = [squash(x)[0] for x in re.split(r'\[[^\]]{0,30}\]|\.\s?\.\s?\.|…', q)]
    probe = max(pieces, key=len) if pieces else sq
    if len(probe.split()) < 5:
        return None
    for s, mp, marks, page0, kind in segs:
        i = s.find(probe)
        if i >= 0:
            raw, pg = mp[i], page0
            for pos, p in marks:
                if pos <= raw:
                    pg = str(p)
            return pg or '0', kind
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--op-dir', action='append', default=[], help='more opinion files (same form as docs/data/op)')
    ap.add_argument('--top', type=int, default=5)
    a = ap.parse_args()
    ci = load_js(os.path.join(DATA, 'caseindex.js'))['CASE_INDEX']['n']
    vol_of, by_cite = {}, {}
    for r in ci:
        m = re.match(r'^(\d+) U\.S\. (\d+)$', r[2] or '')
        if m:
            vol_of[r[0]] = (int(m.group(1)), int(m.group(2)))
            by_cite[(int(m.group(1)), int(m.group(2)))] = r[0]
    starts = defaultdict(list)
    for v, p in by_cite:
        starts[v].append(p)
    for v in starts:
        starts[v].sort()

    def case_at(v, pg):
        best = None
        for p in starts.get(v, []):
            if p <= pg:
                best = p
            else:
                break
        return by_cite.get((v, best)) if best is not None else None

    pages = defaultdict(lambda: defaultdict(set))   # case -> page -> citing ids
    quotes = defaultdict(dict)                         # case -> squashed key -> [text, set(citing), pin]

    def scan(text, citing, only=None):
        """Count the pin cites and quotations of U.S. Reports cases in one later opinion's text (or a citator snippet)."""
        for m in CITE.finditer(text):
            v = int(m.group(1))
            if m.group(2):
                cid = by_cite.get((v, int(m.group(2))))
                pin = int(m.group(3)) if m.group(3) else None
            else:
                pin = int(m.group(4))
                cid = case_at(v, pin)
            if not cid or cid == citing or (only and cid != only):
                continue
            first = vol_of[cid][1]
            if pin and pin >= first:
                pages[cid][pin].add(citing)
            head = text[max(0, m.start() - 700):m.start()]
            qs = list(QUOTE.finditer(head))
            if not qs:
                continue
            qm = qs[-1]
            between = head[qm.end():]
            if len(between) > 160 or re.search(r'\(quoting|\(citing|quoted in|U\.\s?S\.', between):
                continue
            q = clean_quote(qm.group(1))
            if re.search(r'\d\s+U\.\s?S\.|\bv\.\s', q):   # the passage quotes yet another case
                continue
            key = ' '.join(squash(q)[0].split()[:10])
            if len(key.split()) < 6:
                continue
            slot = quotes[cid].setdefault(key, [q, set(), pin])
            if len(q) > len(slot[0]):
                slot[0] = q
            slot[1].add(citing)
            if pin and not slot[2]:
                slot[2] = pin

    # 1) citator snippets (every decision, a few sentences each)
    for f in sorted(glob.glob(os.path.join(DATA, 'citator', '*.js'))):
        C = load_js(f).get('CITATOR') or {}
        for cid, rec in C.items():
            if cid not in vol_of:
                continue
            for row in rec.get('l', []):
                if len(row) > 4 and row[4]:
                    scan(row[4], row[0], only=cid)
    # 2) full opinion texts on hand (data/op and --op-dir): every U.S. cite in them
    ops = opinion_index([os.path.join(DATA, 'op')] + a.op_dir)
    for citing, f in ops.items():
        d = (load_js(f).get('OPINIONS') or {}).get(citing)
        if not d:
            continue
        for o in d.get('ops', []):
            if o.get('k') not in (None, 'majority', 'plurality', 'per curiam', 'percuriam'):
                continue
            scan(' '.join(p[0] or '' for p in o.get('p', [])), citing)
    out, verified, dropped = {}, 0, 0
    for cid in set(pages) | set(quotes):
        g = sorted(((p, len(s)) for p, s in pages[cid].items() if len(s) >= 2), key=lambda x: (-x[1], x[0]))[:a.top]
        segs = opinion_segments(ops[cid], cid) if cid in ops else None
        qrows = []
        for key, (q, cit, pin) in quotes.get(cid, {}).items():
            pg = None
            if segs is not None:
                hit = locate(segs, q)
                if not hit:
                    dropped += 1
                    continue
                verified += 1
                pg = int(hit[0]) if str(hit[0]).isdigit() else 0
            elif len(cit) < 2:
                continue
            qrows.append([q, len(cit), pg if pg is not None else (pin or 0), sorted(cit)[-3:]])
        qrows.sort(key=lambda r: (-r[1], r[2]))
        qrows = qrows[:a.top]
        if g or qrows:
            out[cid] = {'g': g, 'q': qrows}
    path = os.path.join(DATA, 'key-passages.js')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('window.KEY_PASSAGES=' + json.dumps(out, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';\n')
    nq = sum(len(v['q']) for v in out.values())
    print(f'{len(out)} cases, {nq} passages ({verified} checked against opinion text, {dropped} not found there and dropped), {os.path.getsize(path) // 1024} KB')


if __name__ == '__main__':
    main()
