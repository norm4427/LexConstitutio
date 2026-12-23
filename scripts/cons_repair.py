"""Puts back the text the reader's state constitutions had lost (Dec 2026), in place on R2.

The first builds took every line that opens with "(c)" for a copyright notice, and wrapped lines that open with "maintained by"
for a website's footer (tocqueville_adapter.CONS_JUNK, since corrected). Some whole sections stood unseen inside the one before
them (Louisiana, Oklahoma, Wyoming, Arizona, Maryland), and most of Louisiana's longer headings stood at the end of the section
before. Georgia also showed page numbers, Arkansas and Louisiana page headings, South Dakota its index. That repair (771 sections)
is done. The present one takes the ends of long headings out of the text (Oklahoma, New Mexico, South Dakota and a few others),
rebuilds Kansas's article XV, which had been mixed up with the Ordinance and the Bill of Rights, completes six other Kansas
sections cut off at a page's end, and adds two Missouri sections.
data/state-const/repair.json.gz holds what the corrected scripts build differently:
{state: {"text": {section: [before, after]}, "add": {new section: [the section it follows, heading, status, text]},
"heads": {section: [old outline heading, new]}, "states": {section: [old status, new]}, "drop": {section that isn't one: its text},
"after": {section: the section it follows}, "src": [words in the state's source line, new words]}}. Only "text" is always there.

    python scripts/cons_repair.py --check     # compare with R2: how many sections are still as before, repaired, or different
    python scripts/cons_repair.py --upload    # replace those still as before (needs the R2 keys; GitHub: workflow "State constitutions repair")

A section that matches neither version was rebuilt since, so it is left alone and named. A constitution rebuilt with today's scripts
doesn't need this. After --upload, run build_state_const_cites.py --keys, build_const_search.py and build_state_federal_clauses.py
again. Test: tests/test_state_constitutions_junk.py
"""
import gzip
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


def outline(tree, fix):
    """Puts the new sections and headings into the outline; returns how many changed."""
    n = 0
    at = {r[0]: (home, r) for home, r in rows(tree)}
    for k, (old, new) in fix.get('heads', {}).items():
        if k in at and at[k][1][1] == old:
            at[k][1][1] = new
            n += 1
    for k, (old, new) in fix.get('states', {}).items():
        if k in at and at[k][1][2] == old:
            at[k][1][2] = new
            n += 1
    for k in fix.get('drop', {}):
        if k in at:
            home, r = at.pop(k)
            home.remove(r)
            n += 1
    for k, after in fix.get('after', {}).items():
        home, r = at[k]
        if home[home.index(r) - 1][0] != after:
            home.remove(r)
            home.insert(home.index(at[after][1]) + 1, r)
            n += 1
    for k, (after, head, st, _) in fix.get('add', {}).items():
        if k not in at:
            first = after not in at      # "before:VI-2": the article's first section
            home, r = at[after.removeprefix('before:')]
            row = [k, head, st, r[3]]
            home.insert(home.index(r) + (not first), row)
            at[k] = (home, row)
            n += 1
    return n


def apply(live, fixes):
    """Repairs the sections of one text file; returns (repaired, already done, different)."""
    done, was, odd = [], [], []
    for k, (old, new) in fixes.items():
        if live.get(k) == new:
            was.append(k)
        elif live.get(k) == old:
            live[k] = new
            done.append(k)
        else:
            odd.append(k)
    return done, was, odd


def dumps(x):
    return json.dumps(x, ensure_ascii=False, separators=(',', ':')) + ';'


def main():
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
    total, counts = [0, 0, 0], {}
    for st, fix in load().items():
        t = st + 'cons'
        head = get(f'{R2}data/t{t}.js{now}')
        O = read_js(head)
        held = {r[0]: str(r[3]) for _, r in rows(O['tree'])}
        moved = outline(O['tree'], fix)
        where = {r[0]: str(r[3]) for _, r in rows(O['tree'])}
        todo = {**fix['text'], **{k: [None, v[3]] for k, v in fix.get('add', {}).items()}}
        files, n, odd = {}, [0, 0], [k for k in todo if k not in where]
        for k, v in todo.items():
            if k in where:
                files.setdefault(where[k], {})[k] = v
        for shard, part in files.items():      # the text first, so the outline never points at a missing section
            body = get(f'{R2}text/{t}/{shard}.js{now}')
            text = read_js(body)
            done, was, other = apply(text, part)
            n = [n[0] + len(done), n[1] + len(was)]
            odd += other
            drop = [k for k, old in fix.get('drop', {}).items() if held.get(k) == shard and text.get(k) == old]
            for k in drop:
                del text[k]
            n[0] += len(drop)
            if done or drop:
                put(f'text/{t}/{shard}.js', body[:body.index(']=') + 2] + dumps(text))
        if moved:
            put(f'data/t{t}.js', head[:head.index(']=') + 2] + dumps(O))
        counts[t] = [len(where), sum(1 for _, r in rows(O['tree']) if not r[2])]
        print(f'{st}: {n[0]} {verb}, {n[1]} already right, {len(odd)} different {odd or ""}; outline: {moved} {verb}', flush=True)
        total = [total[0] + n[0], total[1] + n[1], total[2] + len(odd)]
    s = get(f'{R2}data/states.js{now}')      # the number of sections shown for each constitution
    i = s.index('=') + 1
    S = json.loads(s[i:].rstrip().rstrip(';'))
    ents = [(e, counts[e['t']]) for j in S.values() for e in j['titles'] if e['t'] in counts]
    wrong = [(e, c) for e, c in ents if [e['n'], e['live']] != c]
    for e, c in wrong:
        print(f'{e["t"]}: {e["n"]} sections, {e["live"]} in force -> {c[0]}, {c[1]}')
        e['n'], e['live'] = c
    lines = [(st, *f['src']) for st, f in load().items() if f.get('src') and f['src'][0] in S[st]['src']]
    for st, old, new in lines:
        print(f'{st}: source line {verb}')
        S[st]['src'] = S[st]['src'].replace(old, new)
    if wrong or lines:
        put('data/states.js', s[:i] + dumps(S))
    print(f'all: {total[0]} {verb}, {total[1]} already right, {total[2]} different')


if __name__ == '__main__':
    main()
