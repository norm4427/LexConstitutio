"""Parties' papers (briefs, petitions, motions, letters, clerk's records) that the source of the state decisions labels as opinions, nearly all
from Texas in 2015 and 2025. They are not the court's words and carry home addresses and other private details, so they stay off the site.

    scripts/state_filings.txt            entries that were on the site: "court/year/id", settled by reading (Dec 30, 2026)
    scripts/state_filings_unlisted.txt   entries of the source the site never showed, found by rule: left out of counts and citing lists
To put one back, take its line (or id) out and rebuild its court; the source still has it.

build_state_cases.py, build_state_citator.py, build_state_cited_by.py and build_parentheticals.py skip both lists. Two things are done here:

    python scripts/state_filings.py --clean    # takes them out of the descriptions by later courts already built: site-data/described, described-cir,
                                               # older/r, points and points-cir (whose word index is made again from the rows left)
    python scripts/state_filings.py --cites DIR [--index]   # a court's own citing lists (R2 state/cite/, plain copies in DIR) for an entry listed after
                                               # its court was built; --index: the decision index too, from those lists
    python scripts/state_filings.py --files    # the opinion files to take off R2, one a line (.github/workflows/state-filings.yml)
"""
import difflib, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _read():
    out = {}
    with open(os.path.join(HERE, 'state_filings.txt'), encoding='utf-8') as f:
        shown = [x.strip() for x in f if x.strip() and x[0] != '#']
    for x in shown:
        st, _, i = x.split('/')
        out.setdefault(st, set()).add(i)
    with open(os.path.join(HERE, 'state_filings_unlisted.txt'), encoding='utf-8') as f:
        for x in f:
            if x[0] != '#' and ':' in x:
                st, ids = x.split(':')
                out.setdefault(st, set()).update(ids.split())
    return shown, out


SHOWN, FILINGS = _read()
IDS = set().union(*FILINGS.values())          # CourtListener cluster ids, one series for every court


def is_filing(st, i):
    return str(i) in FILINGS.get(st, ())


def keep(row):
    """A description [text, how many say so, [sources]] without the filings among its sources; None when no court is left"""
    text, n, src = row
    left = [s for s in src if s[-1] not in IDS]
    if len(left) == len(src):
        return row
    n -= len(src) - len(left)
    return [text, n, left] if left and n > 0 else None


def table(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'\]=', s)
    return s[:m.end()], json.loads(s[m.end():].rstrip().rstrip(';'))


def save(path, head, d):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(head + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')


def below_least():
    """Older appeals decisions that fewer courts describe than build_older_appeals.py asks for: off, with their names. -> their page addresses"""
    from build_older_appeals import LEAST
    thin = set()
    for p in sorted(glob.glob('site-data/older/r/*.js')):
        head, d = table(p)
        old = {(k, at) for k, L in d.items() for at, r in enumerate(L) if r[4] < LEAST}
        for k in {k for k, _ in old}:
            if len(d[k]) > 1:                 # the others at this cite would change their address: build the set again instead
                sys.exit(f'{k}: two decisions at one cite, run build_older_appeals.py')
            del d[k]
        if old:
            thin |= old
            save(p, head, d)
    if thin:
        for p in glob.glob('site-data/older/n/*.js'):
            head, d = table(p)
            new = [r for r in d if (r[0], r[5]) not in thin]
            if new != d:
                save(p, head, new)
        meta = 'docs/data/older-meta.js'
        s = open(meta, encoding='utf-8').read()
        with open(meta, 'w', encoding='utf-8', newline='\n') as f:
            f.write(re.sub(r'"n":(\d+)', lambda m: f'"n":{int(m[1]) - len(thin)}', s, count=1))
    print('older appeals decisions with too few descriptions left:', len(thin))
    return {f'o/{k}' for k, _ in thin}


def clean():
    os.chdir(os.path.dirname(HERE))
    left = {}                                 # older appeals decision (cite, place) -> decisions still describing it
    changed = {}                              # (folder, case, description) -> the row left, or None: the search index has the same descriptions
    for folder in ('described', 'described-cir', 'older/r'):
        n = [0, 0]
        for p in sorted(glob.glob(f'site-data/{folder}/*.js')):
            head, d = table(p)
            hit = False
            for k in list(d):
                recs = d[k] if folder == 'older/r' else [d[k]]
                for at, rec in enumerate(recs):
                    rows = rec[-1]
                    new = [keep(r) for r in rows]
                    if new == rows:
                        continue
                    hit = True
                    where = k if folder != 'older/r' else f'o/{k}{f":{at + 1}" if at else ""}'
                    for a, b in zip(rows, new):
                        if a != b:
                            changed[folder, where, a[0]] = b
                            n[b is None] += 1
                    rec[-1] = [r for r in new if r]
                    gone = sum(a[1] - (b[1] if b else 0) for a, b in zip(rows, new))
                    rec[-2] -= gone
                if folder == 'older/r':
                    left.update({(k, at): r[-2] for at, r in enumerate(recs)})
                elif not d[k][-1]:
                    del d[k]
            if hit:
                save(p, head, d)
        print(folder, n[0], 'descriptions with one source fewer,', n[1], 'removed')
    for p in glob.glob('site-data/older/n/*.js'):               # the names the older decisions are found by
        head, d = table(p)
        new = [r[:4] + [left.get((r[0], r[5]), r[4])] + r[5:] for r in d]
        if new != d:
            save(p, head, new)
    import build_points_index as P
    thin = below_least()
    for name in ('points', 'points-cir'):
        rows, n = [], [0, 0]
        for i in range(len(glob.glob(f'site-data/{name}/r-*.js'))):
            for r in table(f'site-data/{name}/r-{i}.js')[1]:
                if r[3] in thin:
                    n[1] += 1
                    continue
                folder = 'older/r' if r[3].startswith('o/') else 'described' if name == 'points' else 'described-cir'
                key = (folder, r[3], r[0])
                if key in changed or (r[5] and r[5][-1] in IDS):
                    new = changed.get(key)
                    if key not in changed:                 # worded differently in the two sets: the same case's row with that filing gone
                        near = difflib.get_close_matches(r[0], [k[2] for k in changed if k[:2] == key[:2]], 1, .5)
                        new = changed[key[:2] + (near[0],)] if near else [r[0], r[2] - 1, [None]] if r[2] > 1 else None
                    if new is None:
                        n[1] += 1
                        continue
                    n[0] += 1
                    r[2], r[5] = new[1], new[2][0]
                rows.append(r)
        print(name, n[0], 'rows changed,', n[1], 'removed')
        if sum(n):
            P.write(name, 'PC' if name == 'points-cir' else 'PT', rows)


def cites(folder, index):
    lists = {p: table(p) for p in sorted(glob.glob(os.path.join(folder, '*.js')))}
    for st in sorted({os.path.basename(p).split('-')[0] for p in lists}):
        mine = {p: t for p, t in lists.items() if os.path.basename(p).split('-')[0] == st}
        less = {}                                 # decision -> how many filings cite it
        for _, d in mine.values():
            for i in [i for i in d if is_filing(st, i)]:
                for to in d.pop(i).get('o', []):
                    less[to] = less.get(to, 0) + 1
        n = 0
        for p, (head, d) in mine.items():
            hit = False
            for i, r in list(d.items()):
                if i == '_g':
                    continue
                if i in less:
                    r['n'] = max(r.get('n', 0) - less[i], 0)
                left = [x for x in r.get('l', []) if not is_filing(st, x[0])]
                out = [x for x in r.get('o', []) if not is_filing(st, x)]
                if i in less or left != r.get('l', []) or out != r.get('o', []):
                    hit, n = True, n + 1
                    d[i] = {k: v for k, v in (('n', r.get('n')), ('l', left), ('o', out), ('on', r.get('on'))) if v}
                    if not d[i]:
                        del d[i]
            for i in [i for i in d.get('_g', {}) if is_filing(st, i)]:
                hit = True
                del d['_g'][i]
            if hit or len(d) != len(table(p)[1]):
                save(p, head, d)
        print(st, 'lists changed:', n)
        if index:
            for p in glob.glob(os.path.join(os.path.dirname(HERE), 'site-data', 'state-court-index', f'{st}-*.js')):
                head, L = table(p)
                new = [e for e in L if not is_filing(st, e['i'])]
                for e in new:
                    if e['i'] in less and e.get('cb'):
                        e['cb'] -= less[e['i']]
                        if e['cb'] <= 0:
                            del e['cb']
                save(p, head, new)


if __name__ == '__main__':
    if '--cites' in sys.argv:
        cites(sys.argv[sys.argv.index('--cites') + 1], '--index' in sys.argv)
        sys.exit()
    if '--clean' in sys.argv:
        clean()
    elif '--files' in sys.argv:
        print('\n'.join(x + '.js' for x in SHOWN))
    else:
        print(len(SHOWN), 'taken off the site,', len(IDS), 'in all')
