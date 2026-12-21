"""Named acts in the state codes on the site: "This Act may be cited as the Criminal Code of 2012" (720 ILCS 5/1-1),
"This article shall be known and may be cited as the 'Colorado Consumer Protection Act'". Each state code's own
short-title sections give the name and the unit it covers (act, chapter, article, part ...); the unit is found in the
code's outline. No session-law numbers yet: the state codes' history lines differ by state (see
PLANS/duet-statutory-research.md).

Reads what build_state_codes.py and build_uscode.py leave on the PC: docs/data/usc/states.js, the outlines
docs/data/usc/t<key>.js and the text shards data/raw/uscode/shards/<key>/<n>.js. A title whose shards are missing is
skipped (a cloud run fetches only the shards that hold short-title sections).

    python scripts/build_state_acts.py            -> docs/data/usc/state-acts.js (USC_STATE_ACTS)
    python scripts/build_state_acts.py --check    also print a few states' names
    python scripts/build_state_acts.py --upload   copy usc/data/ to the statutes mirror (r2_statutes_sync.py data)

Output rows: [name, state, key, short-title section, unit kind, unit outline path ('.0.3'), first section, last section,
sections in the unit, kind, and (added by scripts/state_session_laws.py) the session law that enacted the
short-title section and its citation] where kind is 's' (the code's short-title section) and the rows are sorted by state and
name. The app (docs/app-acts.js) loads the file for the Acts finder's state list and for searches that name a state.
"""
import collections
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USC = os.path.join(ROOT, 'docs', 'data', 'usc')
SHARDS = os.environ.get('LC_STATE_SHARDS') or os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards')
OUTLINES = os.environ.get('LC_STATE_OUTLINES') or USC
OUT = os.path.join(USC, 'state-acts.js')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_acts import load_js  # noqa: E402  (reads both "window.X=" and "window.X["k"]=" files)

# section headings that hold a short title: "Short title", "Citation", "Title of act", "Popular name", "How cited"
HEAD_RE = re.compile(r'^(?:short\s+titles?|citations?|title\s+of\s+(?:the\s+)?(?:act|chapter|article|part|code|law|subchapter)|'
                     r'popular\s+names?|name\s+of\s+(?:the\s+)?(?:act|chapter|article|code|law)|how\s+cited|citation\s+of\s+'
                     r'(?:the\s+)?(?:act|chapter|article|part|title|code|law|subchapter)|cite[ds]?\s+as|designation)\b', re.I)
UNITS = r'act|chapter|article|part|subpart|title|code|subchapter|division|subtitle|law|subarticle|subdivision|section'
CITED = re.compile(
    r'(?:\b(?:this|the\s+provisions\s+of\s+this|this\s+(?:entire|whole))\s+(?P<unit>' + UNITS + r')\b|'
    r'\b(?P<secs>(?:sections?|§§?)\s+[^.;]{1,80}?)\s+(?:of\s+this\s+(?P<unit2>' + UNITS + r'))?)'
    r'(?:\s*\([^)]{0,120}\))?(?:\s*,[^,]{0,120},)?\s+'
    r'(?:shall\s+be\s+known\s+(?:and\s+(?:may|shall)\s+be\s+cited\s+)?as|may\s+be\s+(?:cited|known|referred\s+to|designated)'
    r'(?:\s+(?:and|or)\s+(?:cited|known|referred\s+to))?\s+(?:as|by)|shall\s+be\s+(?:cited|referred\s+to|designated)\s+as|'
    r'is\s+(?:known|cited|designated)\s+as|(?:are|is)\s+to\s+be\s+known\s+as|constitutes?\s+(?:and\s+may\s+be\s+cited\s+as\s+)?)'
    r'\s+(?:the\s+)?(?P<rest>.{3,400})', re.I | re.S)
QNAME = re.compile(r'[“"‘\']\s*((?:[^”"’\']|’(?=[a-z]))[^”"’\']{1,160}?)\s*[,.]?\s*[”"’\']')
NOT_NAME = re.compile(r'^(?:this|such|said|the\s+same|act|chapter|article|part|code|law|section|title)\b\.?$', re.I)


def plain(h):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', h or '')).split())


def names_in(text):
    """'This Act may be cited as the Criminal Code of 2012.' -> [(name, unit, sections phrase)]."""
    out = []
    for m in CITED.finditer(text):
        unit = (m.group('unit') or m.group('unit2') or ('section' if m.group('secs') else '')).lower()
        rest = m.group('rest')
        found = []
        q = QNAME.match(rest) or (QNAME.search(rest[:200]) if re.match(r'^(?:[A-Z]|“|")', rest) is None else None)
        if q and q.start() < 5:
            found.append(q.group(1))
            # a second name: 'the “X Act” or the “Y Act”'
            q2 = QNAME.search(rest, q.end(), q.end() + 200)
            if q2 and re.fullmatch(r'\s*[,;]?\s*(?:or|and)\s+(?:the\s+)?', rest[q.end():q2.start()]):
                found.append(q2.group(1))
        else:
            # unquoted (Illinois): "may be cited as the Criminal Code of 2012."
            u = re.match(r'([A-Z][^.;:“”"]{2,150}?)(?:\.(?:\s|$)|;|:|$|\s+\((?!\d))', rest)
            if u:
                found.append(u.group(1))
        for nm in found:
            nm = re.sub(r'^the\s+', '', nm.strip(' ,.;'), flags=re.I).strip()
            nm = re.sub(r'\s+', ' ', nm)
            if 3 <= len(nm) <= 150 and not NOT_NAME.match(nm) and re.search(r'[A-Za-z]{3}', nm):
                out.append((nm, unit, (m.group('secs') or '').strip()))
    return out


def main():
    S = load_js(os.path.join(USC, 'states.js'))
    rows, seen = [], set()
    per = collections.Counter()
    missing = 0
    for st, J in S.items():
        for T in J.get('titles', []):
            key = T['t']
            op = os.path.join(OUTLINES, f't{key}.js')
            if not os.path.exists(op):
                missing += 1
                continue
            O = load_js(op)
            if 'tree' not in O:
                O = next(iter(O.values()))
            leaves, where = [], {}

            def walk(nodes, path, idx):
                for j, c in enumerate(nodes):
                    if isinstance(c[3], list):
                        walk(c[3], path + [c], idx + [j])
                    else:
                        where[c[0]] = (len(leaves), path, idx)
                        leaves.append(c)
            walk(O['tree'], [], [])
            # the sections to read: those headed as short titles ("Short title", "Purposes; construction; title"), or, where
            # every shard of the title is here (the PC), every section, since some codes put the name in an untitled
            # opening section
            full = '--headings-only' not in sys.argv and all(os.path.exists(os.path.join(SHARDS, key, f'{n}.js')) for n in {c[3] for c in leaves})
            want = {c[0] for c in leaves if full or any(HEAD_RE.match(x.strip()) for x in re.split(r'[;,]', c[1] or '') if x.strip())}
            shard_of = collections.defaultdict(set)
            for c in leaves:
                if c[0] in want:
                    shard_of[c[3]].add(c[0])
            for n, ks in sorted(shard_of.items()):
                sp = os.path.join(SHARDS, key, f'{n}.js')
                if not os.path.exists(sp):
                    continue
                D = load_js(sp)
                for k in sorted(ks, key=lambda k: where[k][0]):
                    sec = D.get(k)
                    if not sec or sec.get('st'):
                        continue
                    raw = ' '.join(b[2] for b in sec.get('b') or [])
                    if full and not re.search(r'\b(?:cited|known|referred to|designated)\s+(?:as|by)\b|\bconstitutes?\b', raw[:3000], re.I):
                        continue
                    text = plain(raw)
                    i, path, idx = where[k]
                    for nm, unit, secs in names_in(text):
                        # the unit the name covers: the nearest container of the kind the text names, else the
                        # section's own container (a code's short-title section opens the act or chapter it names)
                        u, hit = len(path) - 1, False
                        for d in range(len(path) - 1, -1, -1):
                            if path[d][0].lower() == unit or (unit == 'act' and path[d][0].lower() in ('act', 'chapter')):
                                u, hit = d, True
                                break
                        if unit in ('code', 'title') and not hit:
                            # "This code may be cited as the Penal Code": the whole title of the site's code
                            first, last, count, upath = leaves[0][0], leaves[-1][0], len(leaves), '*'
                        elif unit == 'section' or u < 0:
                            first = last = k
                            count, upath = 1, ''
                        else:
                            node = path[u]
                            ks2 = []
                            (lambda f: f(f, node))(lambda f, x: [f(f, y) if isinstance(y[3], list) else ks2.append(y[0]) for y in x[3]])
                            first, last, count = ks2[0], ks2[-1], len(ks2)
                            upath = '.' + '.'.join(str(j) for j in idx[:u + 1])
                        key2 = (st, nm.lower(), key, upath or k)
                        if key2 in seen:
                            continue
                        seen.add(key2)
                        rows.append([nm, st, key, k, unit, upath, first, last, count, 's'])
                        per[st] += 1
    rows.sort(key=lambda r: (r[1], r[0].lower()))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('window.USC_STATE_ACTS=' + json.dumps({'rows': rows}, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{len(rows)} state act names in {len(per)} jurisdictions ({os.path.getsize(OUT) / 1e3:.0f} KB); '
          f'{missing} titles without an outline here', flush=True)
    print('  ' + ', '.join(f'{s} {n}' for s, n in per.most_common()))
    if '--check' in sys.argv:
        for st in ('il', 'tx', 'co', 'ny', 'ca', 'fl'):
            xs = [r for r in rows if r[1] == st]
            print(st, len(xs), [r[:6] for r in xs[:3]], [r[0] for r in xs if re.search(r'consumer|criminal|civil rights|human rights', r[0], re.I)][:8])
    if '--upload' in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import r2_statutes_sync
        r2_statutes_sync.main(['data'])


if __name__ == '__main__':
    main()
