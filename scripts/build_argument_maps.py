"""Build docs/data/argument-maps.js: the Argument map view on doctrine pages (#/doctrines/<id>?by=arguments), which
lays out the competing answers to one question the Court decided, each side's arguments sorted by kind (text,
history, structure, precedent, facts, consequences) and which argument answers which. Picks, claims and summaries live
in argument_maps.py (written by Claude; the page labels every one AI).

Every quotation is checked word for word with the same code as the evolution view (build_doctrine_evolution.check):
against the opinion text the site serves (docs/data/op/ in the repo, or the R2 mirror), in the opinion the pick names,
with the Court's PDF for the cases listed in doctrine_evolution.PDF. On top of that check, this build requires the
Justice named in a pick to be the author of the opinion that holds the words: a shard heads a dissent "Justice Stevens,
with whom Justice Souter, Justice Ginsburg, and Justice Breyer join", and the plain check would accept Breyer there.
'judgment:Name' (concurring in the judgment) is checked as a concurrence by that Justice.
It also checks that every "answers" link points to an argument on another side of the same map, that each map's
"later" step exists in docs/data/doctrine-evolution.js, and that the ARGMAPS list in docs/app-doctrines.js matches the
data. Anything that fails stops the build; pending quotations (opinion text not readable) stop it too unless
--allow-pending is given, in which case they are left out and counted.

Run:  python scripts/build_argument_maps.py [--allow-pending] [--probe]
      then sh scripts/stamp.sh and python scripts/fix_text.py
"""
import datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import argument_maps as AM
import build_doctrine_evolution as BE

ROOT, DATA = BE.ROOT, BE.DATA
OUT = os.path.join(DATA, 'argument-maps.js')
ALLOW_PENDING, PROBE = '--allow-pending' in sys.argv, '--probe' in sys.argv
KINDS = [k for k, _ in AM.KINDS]
problems = BE.problems   # shared with the quotation check, so its findings land in the same list


def first_author(o):
    """'Justice Stevens, with whom ... join' -> 'stevens'; 'Chief Justice Rehnquist' -> 'rehnquist'."""
    return BE.plain((o.get('a') or '').split(',')[0])


def author_ok(cid, text, want_k, want_a):
    """True when an opinion of the named kind whose (first-named) author is want_a holds the words. Cases whose
    scan runs every opinion together, cases checked against the Court's PDF, and opinions of the Court pass."""
    if not want_k or want_k in ('plurality', 'own') or cid in getattr(BE.DE, 'PDF', {}): return True
    d = BE.opinion(cid)
    if not d or len(d['ops']) == 1: return True
    for o in d['ops']:
        if not BE.who_ok(o, want_k, want_a) or BE.plain(want_a) not in first_author(o): continue
        joined = '\n'.join(p[0] for p in o['p'] if isinstance(p, list) and p and isinstance(p[0], str))
        if BE.find(joined, text): return True
    return False


def check(where, q):
    cid, text, who = q
    judgment = who.startswith('judgment:')
    if judgment: who = 'concurrence:' + who.split(':', 1)[1]
    want_k, want_a = (who.split(':') + ['', ''])[:2] if who else ('', '')
    n = len(problems)
    row = BE.check(where, (cid, text, who))
    if not row: return None
    if not author_ok(cid, text, want_k, want_a):
        problems.append(f'{where}: {BE.S[cid]["n"]}: the words are not in an opinion written by {want_a}: {text[:60]}…')
        return None
    if judgment: row[1] = 'judgment'
    del problems[n:]
    return row


def main():
    ev = BE.load('doctrine-evolution')['d']
    doctrines = {d['id'] for d in BE.load('doctrines')['d']}
    cases, docs, n_args = {}, {}, 0
    for did, maps in AM.M.items():
        if did not in doctrines: problems.append(f'{did}: no such doctrine in doctrines.js')
        out = []
        for m in maps:
            where = f'{did}/{m["id"]}'
            if m['c'] not in BE.S: problems.append(f'{where}: no case {m["c"]}'); continue
            ids = {}
            for s in m['sides']:
                if not s['args']: problems.append(f'{where}/{s["id"]}: a side with no arguments')
                for a in s['args']:
                    if a['id'] in ids: problems.append(f'{where}: argument id {a["id"]} used twice')
                    ids[a['id']] = s['id']
                    if a['k'] not in KINDS: problems.append(f'{where}/{a["id"]}: unknown kind {a["k"]}')
            sides = []
            for s in m['sides']:
                args = []
                for a in s['args']:
                    for t in a['ans']:
                        if t not in ids: problems.append(f'{where}/{a["id"]}: answers unknown argument {t}')
                        elif ids[t] == s['id']: problems.append(f'{where}/{a["id"]}: answers an argument on its own side ({t})')
                    qs = [r for r in (check(f'{where}/{a["id"]}', q) for q in a['q']) if r]
                    if not a['q']: problems.append(f'{where}/{a["id"]}: no quotation')
                    args.append({'id': a['id'], 'k': a['k'], 't': a['t'], 'q': qs, 'ans': a['ans']})
                    n_args += 1
                sides.append({'id': s['id'], 't': s['t'], 'who': s['who'], 's': s['s'], 'args': args})
            later = None
            if m['later']:
                step, txt = m['later']
                st = next((x for x in (ev.get(did) or {}).get('steps', []) if x['id'] == step), None)
                if not st: problems.append(f'{where}: later step {step} is not in doctrine-evolution.js for {did}')
                later = [step, st['t'] if st else '', txt]
            out.append({'id': m['id'], 't': m['t'], 'c': m['c'], 's': m['s'], 'held': m['held'], 'sides': sides, 'later': later})
            used = {m['c']} | {q[0] for s in sides for a in s['args'] for q in a['q']}
            for cid in used:
                c = BE.S[cid]
                cases[cid] = [c['n'], c.get('cit') or '', c.get('y') or 0, BE.holding(cid), cid in BE.LOCAL or cid in BE.R2]
        docs[did] = out

    # the app shows the tab only for doctrines in its ARGMAPS list; keep the two in step
    m = re.search(r'const ARGMAPS = new Set\(\[([^\]]*)\]\)', open(BE.APP, encoding='utf-8').read())
    app_ids = set(re.findall(r"'([a-z0-9-]+)'", m.group(1))) if m else set()
    if app_ids != set(docs): problems.append(f'docs/app-doctrines.js ARGMAPS lists {sorted(app_ids)}, data has {sorted(docs)}')

    print('checked:', ', '.join(f'{n} against {k}' for k, n in BE.checked.items() if n), f'({n_args} arguments)')
    if BE.pending:
        print(f'{len(BE.pending)} quotation(s) pending (opinion text not readable here):')
        for p in BE.pending: print(' -', p)
    if problems:
        print(f'{len(problems)} problem(s); nothing written:')
        for p in problems: print(' -', p)
        sys.exit(1)
    if BE.pending and not ALLOW_PENDING:
        print('pending quotations: nothing written (run where the opinion text is reachable, or pass --allow-pending)'); sys.exit(1)
    if PROBE: print('probe: nothing written'); sys.exit(0)
    doc = {'generated': datetime.date.today().isoformat(), 'pending': len(BE.pending),
           'src': 'Opinion text: Caselaw Access Project (Harvard Law School Library) and supremecourt.gov; holdings: supremecourt.gov or Oyez',
           'kinds': AM.KINDS, 'cases': cases, 'd': docs}
    open(OUT, 'w', encoding='utf-8').write('window.ARGUMENT_MAPS=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';')
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT):,} bytes): {len(docs)} doctrines, '
          f'{sum(len(v) for v in docs.values())} maps, {sum(BE.checked.values())} quotations')


if __name__ == '__main__':
    main()
