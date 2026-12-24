"""Put decisions that CourtListener files under the wrong court of appeals where they belong, in every published data file.

Two kinds, both found by reporter cite, docket number and judges (Dec 2026):
  1. Decisions of the federal district court in Washington filed as D.C. Circuit (reported in F. Supp., F.R.D. or B.R. under a
     civil or criminal docket number). They leave the courts of appeals index, lists and counts and go to
     docs/data/ddc/<year>.js, so links to them (#/circuit/cadc/<year>/<id>) still open, under their own court's name.
  2. The hand-checked list data/circuit_fixes.json: "move" {id: [from, to]} (court-year), "same" {id: [from, to, id]} (the right
     court already has the decision: that entry gets the reporter cite and this copy goes), "drop" {id: what it is},
     "cite" {id: right cite, or "" when the cite is another decision's}.
  3. Decisions listed twice (a slip copy and the reporter's): data/circuit_doubles.json from find_circuit_doubles.py, joined
     like "same". The kept entry takes what only the other had (cite, link to the court's copy, judges, review, sound), and its
     name as "an" when the two names share no party.
  4. data/circuit_right_cites.json, from circuit_right_cites.py: the reporter cite of decisions shown with another or none.
build_circuits.py --index applies the same rules to new bulk data (district(), relocate()).

    python scripts/fix_circuit_courts.py          then build_circuit_judges.py --counts, build_circuit_cites.py,
                                                  build_doctrine_appeals.py, build_search_v2.py and
                                                  build_defined_words.py --circuits-write
Opinion files of moved decisions are copied on R2 by the "Opinion text repair" workflow (moves=true). Safe to run again.
"""
import collections, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXES = json.load(open(os.path.join(ROOT, 'data', 'circuit_fixes.json'), encoding='utf-8'))
MOVE, SAME, DROP, CITE = (FIXES[k] for k in ('move', 'same', 'drop', 'cite'))
_f = os.path.join(ROOT, 'data', 'circuit_doubles.json')
_r = os.path.join(ROOT, 'data', 'circuit_right_cites.json')         # circuit_right_cites.py: the cite a decision is cited by
CITE = {**(json.load(open(_r, encoding='utf-8')) if os.path.exists(_r) else {}), **CITE}
SAME = {**(json.load(open(_f, encoding='utf-8'))['same'] if os.path.exists(_f) else {}), **SAME}
SAME = {i: [m[0]] + SAME.get(m[2], m)[1:] for i, m in SAME.items()}      # a kept copy that was itself joined to another
BB = {'cadc': 'D.C. Cir.', 'cafc': 'Fed. Cir.', 'ca1': '1st Cir.', 'ca2': '2d Cir.', 'ca3': '3d Cir.', **{f'ca{n}': f'{n}th Cir.' for n in range(4, 12)}}
RANK = {'r': 4, 'o': 3, 'y': 2, 'g': 1, '': 0}
TRIAL = re.compile(r'\bF\. ?Supp|\bF\.R\.D\.|\bB\.R\.')


def district(court, cite, docket):
    """A trial court decision filed as D.C. Circuit. Courts of appeals decisions now and then carry a B.R. cite too: those have an
    appeals docket number (12-5061) and no trial one (12-cv-61, "Civil Action No. 12-61")"""
    if court != 'cadc' or not TRIAL.search(cite or '') or cite.startswith('602 F. Supp. 3d'):
        return False
    return not cite.count('B.R.') or bool(re.search(r'\bCiv|\bCrim|-cv-|-cr-', docket or '')) or not re.search(r'\b\d\d-[1357]\d{3}\b', docket or '')


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def edit(pattern, fn, start=None):
    """fn(data) -> True when it changed something; data is the file's JSON value after `start` (default: the first '=')"""
    n = 0
    for f in sorted(glob.glob(pattern)):
        s = open(f, encoding='utf-8', newline='').read()
        i = (s.index(start) + len(start)) if start else s.index('=') + 1
        o, j = json.JSONDecoder().raw_decode(s, i)
        if fn(o, f):
            open(f, 'w', encoding='utf-8', newline='').write(s[:i] + dumps(o) + s[j:])
            n += 1
    return n


BARE = re.compile(r'(?:^| v\. )(?:PLC|LLC|L\.L\.C\.|LP|L\.P\.|Inc\.?|Corp\.?|Co\.?|Ltd\.?)(?: v\. |$)')      # "Carpenters Fund v. PLC": the reporter copy lost the name


def join(keep, e, cite):
    """what only the second copy of a decision has goes into the kept entry"""
    from find_circuit_doubles import same_name
    better = cite and not keep.get('c')
    if not same_name(keep['n'], e['n']):
        keep['an'] = keep['n'] if better else e['n']
    if better and not BARE.search(e['n']) or BARE.search(keep['n']) and not BARE.search(e['n']):
        keep['n'] = e['n']
        if keep.get('an') == e['n']:
            del keep['an']
    keep['c'] = cite if better or cite and 'App. D.C.' in keep['c'] and 'App. D.C.' not in cite else keep.get('c') or ''
    nos = [set(re.findall(r'\d{2,4}-\d{2,6}', x.get('no') or '')) for x in (keep, e)]
    if nos[1] > nos[0]:
        keep['no'] = e['no']
    elif nos[0] and not {x.removeprefix('20') for x in nos[1]} & {x.removeprefix('20') for x in nos[0]}:      # decided together under two numbers
        keep['no'] = ', '.join([keep['no']] + sorted(nos[1]))[:60]
    keep['sc'] = ((keep.get('sc') or []) + [x for x in e.get('sc') or [] if x not in (keep.get('sc') or [])])[:12]
    for f in ('cn', 'k', 'rv', 'au', 'ai', 'pi', 'a', 'x', 'u', 'f', 'j'):
        if e.get(f) and not keep.get(f):
            keep[f] = e[f]


def fix_index():
    """-> entries by file, the ids that left, the misfiled trial court entries, and the joined pairs"""
    I, trial = {}, collections.defaultdict(list)
    for f in glob.glob('docs/data/circuit-index/*.js'):
        s = open(f, encoding='utf-8').read()
        I[os.path.basename(f)[:-3]] = json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';'))
    before = {k: dumps(v) for k, v in I.items()}
    at = {str(e['i']): (k, e) for k, L in I.items() for e in L}
    gone, joined = set(), []
    for i, (k, e) in at.items():
        if i in CITE:
            e['c'] = CITE[i]
        if i in DROP:
            gone.add(i)
        elif district(k.split('-')[0], e.get('c'), e.get('no')):
            gone.add(i)
            trial[k.split('-')[1]].append(e)
        elif i in MOVE and k == MOVE[i][0]:
            gone.add(i)
            I.setdefault(MOVE[i][1], []).append(dict(e))
        elif i in SAME:
            gone.add(i)
            keep = at[SAME[i][2]][1]
            joined.append((i, k, SAME[i][2], set(e.get('sc') or []) & set(keep.get('sc') or [])))
            join(keep, e, CITE.get(i, e.get('c', '')).replace('602 F. Supp. 3d', '602 F.3d'))
    for k, L in I.items():
        moved_in = {i for i, m in MOVE.items() if m[1] == k}
        L[:] = [e for e in L if str(e['i']) not in gone or str(e['i']) in moved_in]
        L.sort(key=lambda e: (e['d'], str(e['i'])), reverse=True)
        if dumps(L) != before.get(k):
            open(f'docs/data/circuit-index/{k}.js', 'w', encoding='utf-8', newline='').write(
                f'window.CIRCUIT_IX=window.CIRCUIT_IX||{{}};window.CIRCUIT_IX["{k}"]={dumps(L)};')
    os.makedirs('docs/data/ddc', exist_ok=True)
    for y, L in sorted(trial.items()):
        f = f'docs/data/ddc/{y}.js'
        have = []
        if os.path.exists(f):
            s = open(f, encoding='utf-8').read()
            have = json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';'))
        L = {str(e['i']): e for e in have + L}.values()
        L = sorted(L, key=lambda e: (e['d'], str(e['i'])), reverse=True)
        open(f, 'w', encoding='utf-8', newline='').write(f'window.DDC_IX=window.DDC_IX||{{}};window.DDC_IX["{y}"]={dumps(L)};')
    # ids no longer in the index under any name; a trial court id from an earlier run counts too
    for f in glob.glob('docs/data/ddc/[0-9]*.js'):
        s = open(f, encoding='utf-8').read()
        gone |= {str(e['i']) for e in json.loads(s[s.index(']=[') + 2:].rstrip().rstrip(';'))}
    return I, gone | set(DROP), [e for L in trial.values() for e in L], joined


def recount(I):
    s = open('docs/data/circuits.js', encoding='utf-8').read()
    C = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    new = {}
    for k in sorted(I):
        court, y = k.split('-')
        L, c = I[k], new.setdefault(court, {'n': 0, 'nc': 0, 'nr': 0, 'no': 0, 'y': {}})
        if not L:
            continue
        c['n'] += len(L)
        c['nc'] += sum(1 for e in L if e.get('cn'))
        c['nr'] += sum(1 for e in L if e.get('rv'))
        c['no'] += len(L) if int(y) < 2010 else 0
        c['y'][y] = len(L)
    for c in new.values():
        c['y'] = dict(sorted(c['y'].items(), reverse=True))
    print('decisions', C['total'], '->', sum(c['n'] for c in new.values()))
    print('D.C. Circuit', C['courts']['cadc']['n'], '->', new['cadc']['n'])
    C.update(courts=new, total=sum(c['n'] for c in new.values()), con=sum(c['nc'] for c in new.values()),
             rev=sum(c['nr'] for c in new.values()), old=sum(c['no'] for c in new.values()))
    open('docs/data/circuits.js', 'w', encoding='utf-8', newline='').write('window.CIRCUITS=' + dumps(C) + ';')


def main():
    os.chdir(ROOT)
    I, gone, fresh, joined = fix_index()
    recount(I)
    info = {str(e['i']): (k, e) for k, L in I.items() for e in L}
    to = {i: (m[1], i) for i, m in MOVE.items()}
    to.update({i: (m[1], m[2]) for i, m in SAME.items()})
    out = {i for i in gone if i not in to}
    cites = {i: info[i][1].get('c') or '' for i in list(CITE) + [m[2] for m in SAME.values()] if i in info}

    def sc_cites(o, f):
        ch = False
        for c, L in list(o.items()):
            new, seen = [], set()
            for k, i in L:
                if str(i) in out:
                    continue
                if str(i) in to:
                    k, i = to[str(i)]
                    i = int(i)
                if i not in seen:
                    seen.add(i)
                    new.append([k, i])
            if new != L:
                o[c], ch = new, True
            if not new:
                del o[c]
        return ch
    print('circuit-sc-cites', edit('docs/data/circuit-sc-cites.js', sc_cites))

    unlisted = collections.defaultdict(list)     # trial court decisions taken out just now, by the cases they cite
    for e in fresh:
        for c in e.get('sc') or []:
            unlisted[c].append((str(e['i']), str(int(e['d'][:4]) // 10 * 10), 'cadc', ''))
    for i, k, kept, both in joined:              # a decision counted twice: both copies cited the case
        for c in both:
            unlisted[c].append((i, str(int(k.split('-')[1]) // 10 * 10), k.split('-')[0], kept))

    def csc(o, f):
        """the courts of appeals decisions citing a Supreme Court case: rows, and the counts by court, decade and treatment"""
        ch = False
        for c, r in list(o.items()):
            have, rows = {str(x[2]) for x in r['l']}, []
            listed = set(have)

            def less(x):
                r['n'] -= 1
                g, dec = r['g'][x[0]], str(x[1] // 10 * 10)
                g[dec] -= 1
                if not g[dec]:
                    del g[dec]
                if not g:
                    del r['g'][x[0]]
                r['t'][x[4]] -= 1
                if not r['t'][x[4]]:
                    del r['t'][x[4]]
            for x in r['l']:
                i = str(x[2])
                if i in out or i in to and to[i][1] != i and to[i][1] in have:
                    less(x)
                    ch = True
                    continue
                if i in to:
                    have.add(to[i][1])
                if i in to and x[0] + '-' + str(x[1]) != to[i][0]:
                    less(x)
                    court, y = to[i][0].split('-')
                    x[0], x[1], x[2] = court, int(y), int(to[i][1])
                    dec = str(x[1] // 10 * 10)
                    r['n'] += 1
                    r['g'].setdefault(court, {})
                    r['g'][court][dec] = r['g'][court].get(dec, 0) + 1
                    r['t'][x[4]] = r['t'].get(x[4], 0) + 1
                    ch = True
                elif i in to and str(to[i][1]) != i:
                    x[2], x[6], ch = int(to[i][1]), info[to[i][1]][1]['n'], True
                if str(x[2]) in cites and x[7] != cites[str(x[2])]:
                    x[7], ch = cites[str(x[2])], True
                rows.append(x)
            r['l'] = rows
            for i, dec, court, kept in unlisted.get(c, []):      # counted but past the end of the list (the index names an opinion's first 12 cases)
                g = r['g'].get(court, {})
                if not (i in listed and (not kept or kept in listed)) and r['n'] > len(rows) and g.get(dec, 0) > sum(1 for x in rows if x[0] == court and str(x[1] // 10 * 10) == dec) \
                        and r['t'].get('c', 0) > sum(1 for x in rows if x[4] == 'c'):
                    less([court, int(dec), i, 1, 'c'])
                    ch = True
            if r['n'] <= 0 or not rows:
                del o[c]
        return ch
    print('csc files', edit('site-data/csc/*.js', csc, 'Object.assign(window.CSC,'))

    # the good-law records: site-data/ccit/<court-year>.js, by the cited decision
    take = {}

    def ccit(o, f):
        """drops the citing decisions that are not courts of appeals decisions, renames the moved ones; lifts out moved records"""
        ch, tab, key = False, o['_'], os.path.basename(f)[:-3]
        for c, r in list(o.items()):
            if c == '_':
                continue
            L, seen = [], set()
            for x in r['l']:
                if x[0] in out:
                    r['n'] -= 1
                    r['ng'] -= int(len(x) > 2 and x[2] != 'g')
                    ch = True
                    continue
                if x[0] in to and to[x[0]][1] != x[0]:
                    x[0], ch = to[x[0]][1], True
                if x[0] in seen:
                    r['n'] -= 1
                    ch = True
                    continue
                seen.add(x[0])
                L.append(x)
            r['l'] = L
            F = [x for x in r['f'] if not (x[3] and x[3][0] in out)]
            if len(F) != len(r['f']):
                r['f'], ch = F, True
                r['s'] = max((x[0] for x in F), key=lambda s: RANK[s], default='')
                r['p'] = int(r['s'] == 'r' and all(x[1] for x in F if x[0] == 'r'))
            for x in r['f']:
                for m, at in ((x[3], 0), (x[6], 1)):
                    if m and len(m) > at + 1 and m[at] in to:
                        court, i = to[m[at]]
                        m[at], m[at + 1], ch = i, court.split('-')[0], True
            if not r['n'] and not r['f']:
                del o[c]
                ch = True
            elif c in to and key != to[c][0] or c in SAME:
                take[to[c][1]] = (to[c][0], r, {x[0]: tab.get(x[0]) for x in r['l']})
                del o[c]
                ch = True
        for i in list(tab):
            if i in out:
                del tab[i]
                ch = True
            elif i in to:
                k, j = to[i]
                v = tab.pop(i)
                if i != j or v[0] != k.split('-')[0]:
                    ch = True
                tab[j] = [k.split('-')[0], v[1], info[j][1]['n'] if j != i else v[2], info[j][1].get('c') or '']
            elif i in cites and tab[i][3] != cites[i]:
                tab[i][3], ch = cites[i], True
        if ch:
            used = {x[0] for c, r in o.items() if c != '_' for x in r['l']}
            o['_'] = {i: v for i, v in tab.items() if i in used}
        return ch
    START = 'Object.assign(window.CCIT,d);})('
    print('ccit files', edit('site-data/ccit/*.js', ccit, START))
    for i, (k, r, names) in take.items():
        f = f'site-data/ccit/{k}.js'

        def put(o, _):
            have = o.get(i)
            if have:
                ids = {x[0] for x in have['l']}
                more = [x for x in r['l'] if x[0] not in ids and x[0] != i]
                have['l'] = sorted(have['l'] + more, key=lambda x: (len(x) < 3, -x[1]))[:15]
                have['n'] = max(have['n'] + len(more), r['n'])
                have['ng'] = max(have['ng'], r['ng'])
                if RANK[r['s']] > RANK[have['s']]:
                    have.update(s=r['s'], p=r['p'], f=r['f'])
            else:
                o[i] = r
            for j, v in names.items():
                j2 = to[j][1] if j in to else j
                if j2 in {x[0] for x in o[i]['l']} and j2 not in o['_'] and v:
                    o['_'][j2] = v if j2 == j else [info[j2][0].split('-')[0], v[1], info[j2][1]['n'], info[j2][1].get('c') or '']
            return True
        if not edit(f, put, START):
            sys.exit('no file for ' + k)
    print('good-law records moved', len(take))

    def flags(o, f):
        was = dumps(o)
        for L in o.values():
            L[:] = sorted({to[i][1] if i in to else i for i in L} - out)
        return dumps(o) != was
    edit('docs/data/ccit-flags.js', flags)

    # later courts' descriptions: links to a moved decision, and the court named with a described one
    def path(i):
        return to[i][0].replace('-', '/') + '/' + to[i][1]
    old = {frm.replace('-', '/') + '/' + i: path(i) for i, frm in [(i, m[0]) for i, m in list(MOVE.items()) + list(SAME.items())]}
    trial = {f'cadc/{os.path.basename(f)[:-3]}/{e["i"]}' for f in glob.glob('docs/data/ddc/[0-9]*.js')
             for e in json.loads(open(f, encoding='utf-8').read().split(']=', 1)[1].rstrip().rstrip(';'))}
    n = 0
    for f in glob.glob('site-data/described/*.js') + glob.glob('site-data/described-cir/*.js') + glob.glob('site-data/points/r-*.js') + glob.glob('site-data/points-cir/r-*.js'):
        s = open(f, encoding='utf-8', newline='').read()
        t = re.sub(r'"((?:ca\d+|cadc|cafc)/\d{4}/\d+)"', lambda m: '"' + old.get(m[1], m[1]) + '"', s)
        if t != s:
            open(f, 'w', encoding='utf-8', newline='').write(t)
            n += 1

    def label(o, f):
        ch = False
        for r in o:
            p, y = r[3], r[3].split('/')[1]
            want = f'(D.D.C. {y})' if p in trial else f'({BB[p.split("/")[0]]} {y})' if p in old.values() else None
            if want and not r[1].endswith(want):
                r[1], ch = re.sub(r'\((?:[^()]*Cir\.|D\.D\.C\.) \d{4}\)$', lambda m: want, r[1]), True
        return ch
    print('description files', n, '+', edit('site-data/points-cir/r-*.js', label, ']='))
    from build_parentheticals import shard      # a decision's descriptions sit in the file its id hashes to
    stray = {}

    def lift(o, f):
        k, ch = int(os.path.basename(f)[:-3]), False
        for i in list(o):
            if i in old.values() and shard(i) != k:
                stray[i] = o.pop(i)
                ch = True
        return ch
    edit('site-data/described-cir/*.js', lift, ']=')
    for i, r in stray.items():
        def drop_in(o, f):
            o[i] = [o[i][0] + r[0], o[i][1] + r[1]] if i in o else r
            return True
        edit(f'site-data/described-cir/{shard(i)}.js', drop_in, ']=')
    print('described decisions moved', len(stray))

    # circuit splits: a trial court that noted a split is named as one; a moved decision counts for its own court
    def splits(o, f):
        ch = False
        for x in o['s']:
            for d in x['ds']:
                i = str(d[0])
                if d[1] == 'cadc' and i in out:
                    d[1], ch = 'dcd', True
                elif i in to:
                    court = to[i][0].split('-')[0]
                    if 0 <= d[5] < len(x['sides']):
                        c = x['sides'][d[5]]['c']
                        c[:] = list(dict.fromkeys(court if y == d[1] else y for y in c))
                    d[0], d[1], ch = int(to[i][1]), court, True
        return ch
    print('splits', edit('docs/data/splits.js', splits))

    def signals(o, f):
        ch = False
        for x in o['s'].values():
            for t in x.get('t') or []:
                if str(t[1]) in to and to[str(t[1])][1] != str(t[1]):
                    t[1], ch = type(t[1])(to[str(t[1])][1]), True
        return ch
    edit('docs/data/split-signals.js', signals)

    def states(o, f):
        s = dumps(o)
        row = r'\["ca[^"]*",(\d+),"[^"]*","(?:[^"\\]|\\.)*","(?:[^"\\]|\\.)*"\]'

        def group(g):                   # the decisions listed for one state
            L, seen = [], set()
            for m in re.finditer(row, g[0]):
                i = to[m[1]][1] if m[1] in to else m[1]
                if i in out or i in seen:
                    continue
                seen.add(i)
                e = info.get(i)
                L.append(dumps([e[0].split('-')[0], int(i), e[1]['d'], e[1]['n'], e[1].get('c') or '']) if m[1] in to and e else m[0])
            return '[' + ','.join(L) + ']'
        t = re.sub(r'\[' + row + '(?:,' + row + r')*\]', group, s)
        if t == s:
            return False
        o.clear()
        o.update(json.loads(t))
        return True
    print('state surveys', edit('docs/data/state-issues.js', states))
    for f in ['cert-score', 'reg-treatment', 'doctrine-rules'] + [os.path.basename(x)[:-3] for x in glob.glob('docs/data/certwatch*.js')]:
        f = f'docs/data/{f}.js'                  # a decision named by its court and id, both copies filed under the same court and year
        s = open(f, encoding='utf-8', newline='').read()
        t = re.sub(r'("(?:ca\d+|cadc|cafc)(?:[/-]\d{4}/|","?))(\d{5,8})(?=")|("(?:ca\d+|cadc|cafc)",)(\d{5,8})(?=,)',
                   lambda m: (m[1] or m[3]) + (SAME[m[2] or m[4]][2] if (m[2] or m[4]) in SAME and SAME[m[2] or m[4]][0] == SAME[m[2] or m[4]][1] else m[2] or m[4]), s)
        if t != s:
            print(os.path.basename(f), 'links renewed')
            open(f, 'w', encoding='utf-8', newline='').write(t)

    def once(o, f):                              # the watchlist scored both copies
        n = 0
        for L in [v for v in o.values() if isinstance(v, list) and v and isinstance(v[0], list) and len(v[0]) > 3 and str(v[0][0]).startswith('ca')]:
            seen = set()
            keep = [r for r in L if not (r[1] in seen or seen.add(r[1]))]
            n += len(L) - len(keep)
            L[:] = keep
        return n > 0
    edit('docs/data/cert-score.js', once)
    open('docs/data/ddc/ids.js', 'w', encoding='utf-8', newline='').write('window.DDC_IDS=' + dumps(sorted(int(x.split('/')[2]) for x in trial)) + ';\n')
    moved = {i: path(i) for i in to}
    open('docs/data/circuit-moved.js', 'w', encoding='utf-8', newline='').write('window.CIRCUIT_MOVED=' + dumps(dict(sorted(moved.items()))) + ';\n')
    print(len(out), 'taken out,', len(MOVE), 'moved,', len(SAME), 'joined to the same decision')


if __name__ == '__main__':
    main()
