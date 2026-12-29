"""Puts repairs of the state constitutions in place on R2, without a rebuild on the PC (Dec 2026).

Earlier rounds: the "(c)" paragraphs taken for copyright notices and whole sections hidden inside others (771 sections in 32 states),
then the ends of long headings standing in the text, and Kansas's article XV (464 sections in 8 states). The present round: New Mexico
(109 of 260 sections cut off) and North Dakota (first lines filed as headings) from the states' own PDFs (constitution_booklets.py),
Oregon's three missing sections, and what a second copy of every constitution showed to be missing (constitution_gaps.py).
data/state-const/repair.json.gz holds what the corrected scripts build differently (--make):
{state: {"text": {section: [before, after]}, "tree": [hash of the outline before, the outline after], "src": the source line after,
"law": the same for the edition line}}; "before" is null for a new section, "after" for one that goes.

    python scripts/cons_repair.py --make      # build that file from the live copies (after changing constitution_gaps.py)
    python scripts/cons_repair.py --check     # compare with R2: how many sections are still as before, repaired, or different
    python scripts/cons_repair.py --upload    # replace those still as before (needs the R2 keys; GitHub: workflow "State constitutions repair")

A state whose outline matches neither version was rebuilt since, so it is left alone and named; so is a section. A constitution
rebuilt with today's scripts doesn't need this. After --upload, run build_state_const_cites.py --keys, build_const_search.py and
build_state_federal_clauses.py again. Test: tests/test_state_constitutions_junk.py
"""
import gzip
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from cons_rights import R2, get, read_js   # noqa: E402

DATA = os.path.join(ROOT, 'data', 'state-const', 'repair.json.gz')


def load():
    with gzip.open(DATA, 'rt', encoding='utf-8') as f:
        return json.load(f)


def rows(nodes):
    """(the list that holds it, the outline row) for every section: [key, heading, status, text file]"""
    for n in nodes:
        if isinstance(n[3], list):
            yield from rows(n[3])
        else:
            yield nodes, n


def apply(live, fixes):
    """Repairs the sections of one text file; returns (repaired, already done, different)."""
    done, was, odd = [], [], []
    for k, (old, new) in fixes.items():
        if live.get(k) == new:
            was.append(k)
        elif live.get(k) == old:
            if new is None:
                del live[k]
            else:
                live[k] = new
            done.append(k)
        else:
            odd.append(k)
    return done, was, odd


def dumps(x):
    return json.dumps(x, ensure_ascii=False, separators=(',', ':')) + ';'


def digest(tree):
    return hashlib.sha256(dumps(tree).encode()).hexdigest()[:16]


def place(old, new):
    """Gives every row of the new outline the text file it stands in: its old one, or for a new section that of the row before it."""
    held, last = {r[0]: r[3] for _, r in rows(old)}, 0
    first = next(iter(held.values()), 0)
    for i, (_, r) in enumerate(rows(new)):
        last = r[3] = held.get(r[0], last if i else first)


def live(st, now):
    """(outline file, {text file: its content}) of one constitution as it stands on R2"""
    t = st + 'cons'
    O = read_js(get(f'{R2}data/t{t}.js{now}'))
    return O, {n: read_js(get(f'{R2}text/{t}/{n}.js{now}')) for n in sorted({str(r[3]) for _, r in rows(O['tree'])})}


def states_js(now):
    s = get(f'{R2}data/states.js{now}')
    i = s.index('=') + 1
    return s[:i], json.loads(s[i:].rstrip().rstrip(';'))


def make():
    import copy
    import build_state_codes as B
    from constitution_gaps import booklet, credit, load as gaps, mend, FIXES, TAILS, CUTS, DROP
    now = f'?x={int(time.time())}'
    _, S = states_js(now)
    out = {}
    for st in sorted({*gaps(), *(k[0] for k in FIXES), *TAILS, *CUTS, *DROP, 'nm', 'nd', 'or'}):
        O, files = live(st, now)
        old = {k: v for f in files.values() for k, v in f.items()}
        if st in ('nm', 'nd'):
            tree, secs = booklet(st)
        elif st == 'or':
            secs, tree = B.or_constitution()
        else:
            tree = copy.deepcopy(O['tree'])
            secs = [(r[0], copy.deepcopy(old[r[0]])) for _, r in rows(tree)]
        mend(st + 'cons', tree, secs)
        new = dict(secs)
        new = json.loads(json.dumps(new))
        place(O['tree'], tree)
        fix = {'text': {k: [old.get(k), new.get(k)] for k in [*new, *(k for k in old if k not in new)] if old.get(k) != new.get(k)}}
        if tree != O['tree']:
            fix['tree'] = [digest(O['tree']), tree]
        src = credit(st, S[st]['src'])
        if src != S[st]['src']:
            fix['src'] = src
        if st in ('nm', 'nd'):
            fix['law'] = S[st]['law'].split('; constitution:')[0] + '; constitution: PDF saved December 29, 2026'
        out[st] = fix
        print(st, f"{len(old)} -> {len(new)} sections; {sum(1 for a, b in fix['text'].values() if a and b)} changed, {sum(1 for a, b in fix['text'].values() if not a)} new,"
              f" {sum(1 for a, b in fix['text'].values() if not b)} gone; outline {'changed' if 'tree' in fix else 'as before'}", flush=True)
    with open(DATA, 'wb') as f:
        f.write(gzip.compress(json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
    print(sum(len(f['text']) for f in out.values()), 'sections in', len(out), 'states,', os.path.getsize(DATA) >> 10, 'KB')


def main():
    if '--make' in sys.argv:
        return make()
    if not {'--check', '--upload'} & set(sys.argv):
        sys.exit(__doc__)
    s3 = None
    if '--upload' in sys.argv:
        import boto3
        s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                          aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')

    def put(key, body):
        if s3:
            s3.put_object(Bucket='statutes', Key='usc/' + key, Body=gzip.compress(body.encode(), 9, mtime=0), ContentEncoding='gzip',
                          ContentType='application/javascript; charset=utf-8')
    now, verb = f'?x={int(time.time())}', 'repaired' if s3 else 'to repair'
    total, counts, left = [0, 0, 0], {}, []
    fixes = load()
    for st, fix in fixes.items():
        t = st + 'cons'
        head = get(f'{R2}data/t{t}.js{now}')
        O = read_js(head)
        tree = fix.get('tree', [None, O['tree']])[1]
        moved = O['tree'] != tree
        if moved and digest(O['tree']) != fix['tree'][0]:
            print(f'{st}: outline rebuilt since, left alone', flush=True)
            left.append(st)
            total[2] += len(fix['text'])
            continue
        where = {r[0]: str(r[3]) for _, r in [*rows(O['tree']), *rows(tree)]}
        files, n, odd = {}, [0, 0], []
        for k, v in fix['text'].items():
            if k in where:
                files.setdefault(where[k], {})[k] = v
            else:      # a section that went, with its outline already repaired
                n[1] += 1
        for shard, part in files.items():      # the text first, so the outline never points at a missing section
            body = get(f'{R2}text/{t}/{shard}.js{now}')
            text = read_js(body)
            done, was, other = apply(text, part)
            n = [n[0] + len(done), n[1] + len(was)]
            odd += other
            if done:
                put(f'text/{t}/{shard}.js', body[:body.index(']=') + 2] + dumps(text))
        if moved:
            O['tree'] = tree
            put(f'data/t{t}.js', head[:head.index(']=') + 2] + dumps(O))
        counts[t] = [sum(1 for _ in rows(tree)), sum(1 for _, r in rows(tree) if not r[2])]
        print(f'{st}: {n[0]} {verb}, {n[1]} already right, {len(odd)} different {odd or ""}; outline {verb if moved else "right"}', flush=True)
        total = [total[0] + n[0], total[1] + n[1], total[2] + len(odd)]
    top, S = states_js(now)      # the number of sections shown for each constitution, and its source line
    n = 0
    for e, c in [(e, counts[e['t']]) for j in S.values() for e in j['titles'] if e['t'] in counts]:
        if [e['n'], e['live']] != c:
            print(f'{e["t"]}: {e["n"]} sections, {e["live"]} in force -> {c[0]}, {c[1]}')
            e['n'], e['live'] = c
            n += 1
    for st, fix in fixes.items():
        for f in ('src', 'law'):
            if st not in left and fix.get(f) and S[st].get(f) != fix[f]:
                S[st][f] = fix[f]
                n += 1
    if n:
        put('data/states.js', top + dumps(S))
    print(f'all: {total[0]} {verb}, {total[1]} already right, {total[2]} different; states.js: {n} {verb}')


if __name__ == '__main__':
    main()
