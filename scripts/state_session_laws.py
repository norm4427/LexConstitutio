"""Session laws in the state codes' history lines: "Source: P.A. 97-1108, eff. 1-1-13." (Illinois), "Added by Acts 2023,
88th Leg., R.S., Ch. 765" (Texas), "1990 c 391 art 2 s 51" (Minnesota). The patterns for each state are data,
data/state_laws/rules.json, read the same way by docs/app-state-laws.js, so the site links a history line to the same
law the build counts.

    python scripts/state_session_laws.py            -> usc/state-laws/<st>/<n>.js and usc/state-laws/<st>/index.js
    python scripts/state_session_laws.py --check    also print a few laws per state and the share of sections parsed
    python scripts/state_session_laws.py --upload   gzip and copy to r2:statutes/usc/state-laws/ (r2_statutes_sync.py)
    python scripts/state_session_laws.py --states il,tx

A law record: {id, l: label, y: year, s: [[title key, section, verb], ...], u: an official link (the one the history
line carries when the state's source gives one: Minnesota, Texas, Virginia, and California's bill pages; otherwise the
one data/state_laws/links.json builds from the law id, for the patterns tested on real laws), nm: [state act names whose short-title section the law enacted]}. verb: e enacted
or added (the first law in a section's line, or one marked added/enacted/new), a amended, r repealed. Records go in
64 files per state by an FNV-1a hash of the law id (the same as docs/app-state-laws.js); index.js lists every law
[id, label, year, sections].

Reads what the PC has after build_state_codes.py and build_uscode.py: docs/data/usc/states.js, the outlines
docs/data/usc/t<key>.js and the text shards data/raw/uscode/shards/<key>/<n>.js (a title whose shards are missing is
skipped and counted), and docs/data/usc/state-acts.js (scripts/build_state_acts.py) for act names.
"""
import collections
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_acts import load_js, fnv  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USC = os.path.join(ROOT, 'docs', 'data', 'usc')
SHARDS = os.environ.get('LC_STATE_SHARDS') or os.path.join(ROOT, 'data', 'raw', 'uscode', 'shards')
OUTLINES = os.environ.get('LC_STATE_OUTLINES') or USC
RULES = os.path.join(ROOT, 'data', 'state_laws', 'rules.json')
LINKS = os.path.join(ROOT, 'data', 'state_laws', 'links.json')
OUT = os.path.join(ROOT, 'data', 'raw', 'uscode', 'state-laws')
NB = 64

ORD = {'First': '1', 'Second': '2', 'Third': '3', 'Fourth': '4', 'Fifth': '5', 'Sixth': '6', 'Seventh': '7', 'Eighth': '8'}
ADDED = re.compile(r'\b(?:added|enacted|en\.|new|created|adopted|add\.)\b|^as added|\(NEW\)', re.I)
REPEALED = re.compile(r'\b(?:repealed|rep\.|rp\.?|\(RP\)|\(RPR\))', re.I)
AMENDED = re.compile(r'\b(?:amended|am\.|amd\.?|\(AMD\)|A)\b', re.I)


def load_rules(path=RULES):
    """rules.json -> {state: [(compiled pattern, rule)]} (JavaScript named groups made Python's)."""
    R = json.load(open(path, encoding='utf-8'))['states']
    out = {}
    for st, rules in R.items():
        out[st] = [(re.compile(re.sub(r'\(\?<(?![=!])', '(?P<', r['re'])), r) for r in rules]
    return out


def _year(rule, g, carry):
    how = rule.get('year') or ''
    y = g.get('y') or ''
    if how == 'y' and y:
        return int(y) if len(y) == 4 else (1900 + int(y) if int(y) > 30 else 2000 + int(y))
    if how == 'yy' and g.get('yy'):
        v = int(g['yy'])
        return 1900 + v if v > 30 else 2000 + v
    if how == 'fl':
        m = re.match(r'(\d{2}|\d{4})-', g.get('n') or '')
        if m:
            v = int(m.group(1))
            return v if v > 999 else (1900 + v if v > 30 else 2000 + v)
        return int(y) if y else carry
    if how.startswith('ga:'):
        n = int(g.get('ga') or g.get('leg') or 0)
        return int(how[3:]) + 2 * n if n else carry
    return carry


MAX_YEAR = time.gmtime().tm_year + 1


def ordinals(s):
    """The templates write every number with "th": 81th -> 81st, 132th -> 132nd, 113th stays."""
    return re.sub(r'\b(\d*)([123])th\b', lambda m: m.group(0) if m.group(1).endswith('1') else
                  m.group(1) + m.group(2) + {'1': 'st', '2': 'nd', '3': 'rd'}[m.group(2)], s)


def fill(tpl, g):
    return re.sub(r'\{(\w+)\}', lambda m: g.get(m.group(1)) or '', tpl)


def parse(st, text, rules=None):
    """A history line -> [(law id, label, year, verb, start, end)] in the order printed."""
    R = (rules or RULES_C).get(st)
    if not R or not text:
        return []
    hits = []
    for rx, rule in R:
        for m in rx.finditer(text):
            hits.append((m.start(), -(m.end() - m.start()), m, rule))
    hits.sort(key=lambda h: (h[0], h[1]))
    out, end, carry, prev = [], -1, 0, 0
    for start, _, m, rule in hits:
        if start < end:
            continue
        g = {k: (v or '') for k, v in m.groupdict().items()}
        if rule.get('carry'):
            if not carry:
                continue
            g['y'] = str(carry)
        y = _year(rule, g, carry)
        if y:
            carry = y
        # values a template can use besides the groups
        Y = g.get('y') or ''
        if len(Y) == 2:
            Y = str(y)
        g.update({'Y': Y, 'y': g.get('y') or (str(y) if y else ''),
                  'kb': {'House': 'hb', 'Senate': 'sb'}.get(g.get('k', ''), ''),
                  'K': {'a': 'Act', 'c': 'ch.'}.get(g.get('k', ''), ''),
                  'c': f"c{g['n']}" if g.get('n') else f"lb{g.get('lb', '')}",
                  'cl': f"c. {g['n']}" if g.get('n') else f"LB {g.get('lb', '')}",
                  's': _session(st, g), 'xl': f"{(g.get('x') or '') + ' ' if g.get('x') else ''}Ex. Sess., " if g.get('ex') or (st == 'ca' and g.get('x')) else '', 'k': g.get('k', '').lower() if st == 'me' else g.get('k', '')})
        if st == 'me':
            g['k'] = 'psl' if 'P&' in m.group('k') else 'pl'
        law = fill(rule['id'], g).lower()
        label = fill(rule['label'], dict(g, k=m.groupdict().get('k') or '', ses=(g.get('ses') + ', ') if st == 'tx' and g.get('ses') else g.get('ses', '')))
        label = ordinals(re.sub(r'\s+,', ',', re.sub(r'\s+', ' ', label.replace('^', ''))).strip())
        if y and not 1770 <= y <= MAX_YEAR:      # a misprint in the code ("P.L.181-1006") names no real law
            end = prev = m.end()
            continue
        # the verb: words just before the citation ("Added by", "am."), or after it in Maine ("(NEW)"), else the first
        # law in the line enacted the section and later ones amended it
        before = text[prev:start]
        after = text[m.end():m.end() + 40] if rule.get('verbAfter') else ''
        after = after.split(';')[0].split('. ')[0]
        if re.search(r'repealed and (?:added|re-?enacted)', after or before[-60:], re.I):
            verb = 'e'
        elif REPEALED.search(after or before[-60:]):
            verb = 'r'
        elif ADDED.search(after or before[-60:]) or (not out and st not in LAST_ONLY):
            verb = 'e'
        else:
            verb = 'a'
        out.append((law, label, y or 0, verb, start, m.end()))
        end, prev = m.end(), m.end()
    return out


def _session(st, g):
    if st == 'tx':
        s = g.get('ses') or ''
        m = re.match(r'(\d)\w\w C\.S\.', s)
        return f'-{m.group(1)}cs' if m else ''
    if st == 'ut':
        s = g.get('ses') or ''
        m = re.match(r'(\w+) Special Session', s)
        return f'-ss{ORD.get(m.group(1), "")}' if m else ''
    if st == 'wv':
        s = g.get('ses') or ''
        m = re.match(r'(?:(\d)\^?\w\w )?Ex', s)
        return f'-es{m.group(1) or ""}' if m else ''
    if st == 'la':
        return f"-es{(g.get('x') or ' ')[0].strip()}" if g.get('ex') else ''
    if st == 'ca':
        return f"-es{g['x'][0]}" if g.get('x') else ''
    if st in ('va',):
        return f"-sp{g['sp'].lower()}" if g.get('sp') else ''
    if st == 'wa':
        sp = g.get('sp') or ''
        m = re.search(r'(\d)?\w*\s*(ex|sp)\.', sp)
        return f"-{m.group(2)}{m.group(1) or ''}" if m else ''
    if st == 'nv':
        ss = g.get('ss') or ''
        m = re.search(r'(\d+)?\w*\s*Special', ss)
        return f"-ss{m.group(1) or ''}" if m else ''
    return ''


RULES_C = load_rules() if os.path.exists(RULES) else {}
def load_links(path=LINKS, status=('ok',)):
    """links.json -> {state: [(compiled id pattern, entry)]}, only the entries whose status is in `status`."""
    if not os.path.exists(path):
        return {}
    out = {}
    for st, rows in json.load(open(path, encoding='utf-8'))['states'].items():
        rows = [(re.compile(re.sub(r'\(\?<(?![=!])', '(?P<', e['id'])), e) for e in rows if e.get('status') in status]
        if rows:
            out[st] = rows
    return out


def _lfmt(v, f):
    if not f or not v:
        return v or ''
    if f.isdigit():
        return v.zfill(int(f))
    if f == 'yy':
        return v[-2:]
    y = int(v)
    if f == 'odd':
        return str(y - (0 if y % 2 else 1))
    if f == 'odd1':
        return str(y - (0 if y % 2 else 1) + 1)
    if f == 'even':
        return str(y - y % 2)
    raise ValueError(f'unknown link format {f}')


def law_link(st, law, year, links=None):
    """The official link that links.json builds for a law id, or ''."""
    for rx, e in (LINKS_C if links is None else links).get(st, []):
        m = rx.match(law)
        if not m or (year and not e.get('from', 0) <= year <= e.get('to', 9999)):
            continue
        g = dict(m.groupdict(), year=str(year or ''))
        if not g['year'] and '{year' in e['url']:
            continue
        return re.sub(r'\{(\w+)(?::(\w+))?\}', lambda x: _lfmt(g.get(x.group(1)) or '', x.group(2)), e['url'])
    return ''


# California's history line names the bill after the law's citation: "Stats. 2019, Ch. 497, Sec. 25. (AB 991)"; the code
# build links that bill's page (build_state_codes.ca_hist), which is kept only when the bill follows this law's citation
CA_BILL = re.compile(r'(?:, Secs?\. [^()]*?)?\.? \((AB|SB|ACA|SCA|AJR|SJR) (\d+)\)')
CA_URL = re.compile(r'https://leginfo\.legislature\.ca\.gov/faces/billNavClient\.xhtml\?bill_id=(\d{4})(\d{4})0([A-Z]+)(\d+)$')


def ca_link(law, y, line, end, url):
    """The bill link for the California law whose citation ends at `end` in `line`, if `url` is that bill's page."""
    m, u = CA_BILL.match(line, end), CA_URL.match(url or '')
    if not m or not u or '-es' in law or not y:
        return ''
    s0 = y - (0 if y % 2 else 1)
    if (m.group(1), m.group(2)) != (u.group(3), u.group(4)) or int(u.group(1)) != s0 or int(u.group(2)) != s0 + 1:
        return ''
    return url


LINKS_C = load_links()
LAST_ONLY = set(json.load(open(RULES, encoding='utf-8')).get('lastOnly', [])) if os.path.exists(RULES) else set()


def bucket(law):
    return fnv(law) % NB


def line_of(sec):
    """The history line to read: the source credit as printed, or the history entries joined."""
    if sec.get('src') and not sec['src'].startswith('<a ') and 'Public.Resource.Org' not in sec['src']:
        return re.sub(r'<[^>]+>', '', sec['src']).replace('&amp;', '&')
    return '; '.join(h[0] for h in sec.get('hist') or [])


def main():
    only = None
    for a in sys.argv[1:]:
        if a.startswith('--states'):
            only = set(sys.argv[sys.argv.index(a) + 1].split(',')) if a == '--states' else set(a.split('=')[1].split(','))
    S = load_js(os.path.join(USC, 'states.js'))
    acts = []
    sp = os.path.join(USC, 'state-acts.js')
    if os.path.exists(sp):
        acts = load_js(sp)['rows']
    act_law = {}                    # (title key, short-title section) -> [law id, label] that enacted it
    act_at = collections.defaultdict(list)
    for r in acts:
        act_at[(r[2], r[3])].append(r[0])
    t0 = time.time()
    report = []
    import shutil
    for st in sorted(S):
        if only and st not in only:
            continue
        if st not in RULES_C:
            report.append((st, 0, 0, 0, 'no history lines on the site'))
            continue
        laws = {}
        nsec = nparsed = missing = 0
        for T in S[st].get('titles', []):
            key = T['t']
            op = os.path.join(OUTLINES, f't{key}.js')
            sd = os.path.join(SHARDS, key)
            if not os.path.exists(op) or not os.path.isdir(sd):
                missing += 1
                continue
            for f in sorted(os.listdir(sd), key=lambda f: int(f[:-3]) if f[:-3].isdigit() else 0):
                for k, sec in load_js(os.path.join(sd, f)).items():
                    nsec += 1
                    line = line_of(sec)
                    P = parse(st, line)
                    if not P:
                        continue
                    nparsed += 1
                    urls = [h[3] for h in sec.get('hist') or [] if len(h) > 3 and h[3]]
                    seen = set()
                    if (key, k) in act_at:
                        e = next((x for x in P if x[3] == 'e'), None)
                        if e:
                            act_law[(key, k)] = [e[0], e[1]]
                    for law, label, y, verb, a, b in P:
                        if law in seen:
                            continue
                        seen.add(law)
                        L = laws.setdefault(law, {'id': law, 'l': label, 'y': y, 's': []})
                        if y and not L['y']:
                            L['y'] = y
                        L['s'].append([key, k, verb])
                        if verb == 'e' and (key, k) in act_at:
                            for nm in act_at[(key, k)]:
                                if nm not in L.setdefault('nm', []):
                                    L['nm'].append(nm)
                        if 'u' not in L and st == 'ca':
                            u = next((ca_link(law, y, line, b, x) for x in urls if ca_link(law, y, line, b, x)), '')
                            if u:
                                L['u'] = u
                        if 'u' not in L:
                            for u in urls:
                                if re.match(r'https?://(?:www\.)?(?:revisor\.mn\.gov|capitol\.texas\.gov|legacylis\.virginia\.gov|lis\.virginia\.gov)/', u, re.I) \
                                        and (re.search(r'/' + re.escape(str(y)) + r'/', u) or st != 'mn'):
                                    if st == 'mn' and f"/{law.split('-c')[-1]}/" not in u:
                                        continue
                                    if st == 'va' and f"CHAP{int(law.split('-c')[-1]):04d}" not in u:
                                        continue
                                    if st == 'tx' and len(P) > 1:
                                        continue
                                    L['u'] = u
                                    break
        nline = sum(1 for L in laws.values() if 'u' in L)
        for law, L in laws.items():
            if 'u' not in L:
                u = law_link(st, law, L['y'])
                if u:
                    L['u'] = u
        nlink = sum(1 for L in laws.values() if 'u' in L)
        d = os.path.join(OUT, st)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)
        B = collections.defaultdict(dict)
        for law, L in laws.items():
            B[bucket(law)][law] = L
        for b, recs in B.items():
            with open(os.path.join(d, f'{b}.js'), 'w', encoding='utf-8') as f:
                f.write(f'window.USC_STATE_LAWS=window.USC_STATE_LAWS||{{}};window.USC_STATE_LAWS["{st}/{b}"]=' +
                        json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + ';')
        idx = sorted(([L['id'], L['l'], L['y'], len(L['s'])] + ([L['nm'][0]] if L.get('nm') else []) for L in laws.values()),
                     key=lambda r: (-(r[2] or 0), r[0]))
        with open(os.path.join(d, 'index.js'), 'w', encoding='utf-8') as f:
            f.write(f'window.USC_STATE_LAWS_INDEX=window.USC_STATE_LAWS_INDEX||{{}};window.USC_STATE_LAWS_INDEX["{st}"]=' +
                    json.dumps({'nb': NB, 'n': nsec, 'parsed': nparsed, 'laws': idx}, ensure_ascii=False, separators=(',', ':')) + ';')
        note = [f'{missing} titles not here'] if missing else []
        if nlink:
            note.append(f'{nlink:,} with an official link ({nline:,} from the history lines, {nlink - nline:,} from links.json)')
        report.append((st, nsec, nparsed, len(laws), ', '.join(note)))
        if '--check' in sys.argv and laws:
            top = sorted(laws.values(), key=lambda L: -len(L['s']))[:2]
            print(f'  {st}: e.g. ' + '; '.join(f"{L['l']} ({L['y']}) {len(L['s'])} sections{' · ' + L['nm'][0] if L.get('nm') else ''}" for L in top))
    # each state act name with the session law that enacted its short-title section (fields 10 and 11 of its row)
    if acts and act_law:
        done = {x[0] for x in report}
        for r in acts:
            if r[1] not in done:
                continue
            del r[10:]
            if (r[2], r[3]) in act_law:
                r.extend(act_law[(r[2], r[3])])
        with open(sp, 'w', encoding='utf-8') as f:
            f.write('window.USC_STATE_ACTS=' + json.dumps({'rows': acts}, ensure_ascii=False, separators=(',', ':')) + ';')
        print(f'{sum(1 for r in acts if len(r) > 10)} state act names linked to the law that enacted them')
    # the patterns, for docs/app-state-laws.js
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'rules.js'), 'w', encoding='utf-8') as f:
        f.write('window.USC_STATE_LAW_RULES=' + json.dumps(json.load(open(RULES, encoding='utf-8')), ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'{time.time() - t0:.0f}s')
    for st, n, p, nl, note in report:
        print(f'{st}: {p:,} of {n:,} sections read ({100 * p / n:.0f}%), {nl:,} laws{" · " + note if note else ""}' if n else f'{st}: {note}')
    if '--upload' in sys.argv:
        import r2_statutes_sync
        r2_statutes_sync.main(['state-laws'])


if __name__ == '__main__':
    main()
