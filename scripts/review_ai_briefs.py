"""Review the live local-model AI case briefs (qwen3:8b) against the Court's opinion, one batch at a time.

About 650 briefs written by the local model went live before anyone checked them; roughly 1 in 10 may state the wrong
holding. This script prepares review batches for Claude (Sonnet subagents read each batch and write a verdict file),
then applies the verdicts to the site store:
  ok     the brief matches the opinion: kept, marked reviewed
  fix    named fields are replaced with corrected text (quotations re-checked verbatim against the full opinion and the
         outcome re-checked against the Supreme Court Database); kept, marked reviewed. A fix that fails a check is held.
  wrong  the holding or outcome is wrong in a way a field fix can't mend: marked `hold`, so publish() leaves it off the site

Usage (repo root):
  python scripts/review_ai_briefs.py --prepare 20         write the next batch file(s) of 20 unreviewed live local briefs
                                                          to data/raw/aibriefs/review/batch-NNN.md (+ .ids.json)
  python scripts/review_ai_briefs.py --apply              apply every review/batch-NNN.out.json not yet applied, publish
  python scripts/review_ai_briefs.py --status             counts
Verdict file format (written by the reviewer): {"<case id>": {"verdict": "ok|fix|wrong", "problems": "...",
"fix": {"<field>": "replacement text", ...}}}
"""
import glob, json, os, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ai_briefs as B
import brief_disposition

DIR = f'{B.RAW}/review'
HEAD, TAIL = 8000, 3000           # opinion excerpt: syllabus/headnote and opening, plus the end (disposition)
REVIEWER = 'Claude Sonnet'


def local_live(st):
    return [k for k, v in st.items() if 'local' in (v.get('model') or '') and not v.get('skip') and not (v.get('hold') and 'review' not in v)]


def prepared_ids():
    """Cases waiting in a batch whose verdicts are not applied yet (a case the reviewer skipped goes back in the queue)."""
    out = set()
    for f in glob.glob(f'{DIR}/batch-*.ids.json'):
        if not os.path.exists(f.replace('.ids.json', '.out.json.applied')):
            out.update(json.load(open(f, encoding='utf-8')))
    return out


def excerpt(t):
    t = t.replace('\f', '\n')
    if len(t) <= HEAD + TAIL + 500:
        return t
    return t[:HEAD] + '\n\n[... middle of the opinion omitted ...]\n\n' + t[-TAIL:]


def prepare(size, count=1):
    os.makedirs(DIR, exist_ok=True)
    st = B.load_store()
    S = {c['id']: c for c in B.load_js('docs/data/scotus.js')['cases']}
    S.update({c['id']: c for c in B.queue()[0]})
    disp = brief_disposition.scdb_dispositions()
    todo = [k for k in local_live(st) if k not in prepared_ids() and 'review' not in st[k]]
    n0 = len(glob.glob(f'{DIR}/batch-*.ids.json'))
    for b in range(count):
        ids = todo[b * size:(b + 1) * size]
        if not ids:
            break
        name = f'{DIR}/batch-{n0 + b + 1:03d}'
        parts = []
        for cid in ids:
            c, br = S.get(cid, {}), st[cid]
            d = disp.get(cid.split('/', 1)[1] if cid.startswith('scdb/') else cid)
            parts.append('\n'.join([
                f'=== CASE {cid} ===',
                f"Name: {c.get('n', '')}  Citation: {c.get('cit', '')}  Decided: {c.get('dec', '')}",
                f"Supreme Court Database disposition code: {brief_disposition.LABEL.get(d, 'unknown')}",
                '--- BRIEF ---',
                *[f'[{f}] {br.get(f, "")}' for f in B.FIELDS],
                '--- OPINION EXCERPT ---',
                excerpt(B.opinion_text(c) if c else ''),
            ]))
        head = f'This batch holds {len(ids)} cases: ' + ', '.join(ids) + '. Give a verdict for every one.\n\n'
        open(name + '.md', 'w', encoding='utf-8').write(head + '\n\n'.join(parts) + '\n')
        json.dump(ids, open(name + '.ids.json', 'w', encoding='utf-8'))
        print(name + '.md', len(ids), 'cases')


def apply():
    st = B.load_store()
    S = {c['id']: c for c in B.load_js('docs/data/scotus.js')['cases']}
    S.update({c['id']: c for c in B.queue()[0]})
    stats = {'ok': 0, 'fix': 0, 'wrong': 0, 'fix failed': 0, 'missing': 0}
    for out in sorted(glob.glob(f'{DIR}/batch-*.out.json')):
        if os.path.exists(out + '.applied'):
            continue
        V = json.load(open(out, encoding='utf-8'))
        ids = json.load(open(out.replace('.out.json', '.ids.json'), encoding='utf-8'))
        for cid in ids:
            v = V.get(cid)
            if not v or v.get('verdict') not in ('ok', 'fix', 'wrong'):
                stats['missing'] += 1
                print('no verdict', cid)
                continue
            br = st[cid]
            rv = {'by': REVIEWER, 'date': date.today().isoformat(), 'verdict': v['verdict'], 'problems': v.get('problems', '')}
            if v['verdict'] == 'fix':
                new = dict(br)
                new.update({f: t for f, t in (v.get('fix') or {}).items() if f in B.FIELDS and isinstance(t, str)})
                bad = B.check_quotes(new, B.opinion_text(S[cid]))
                status, detail = brief_disposition.check(cid, new)
                if bad or status == 'contradiction':
                    rv['verdict'] = 'fix failed'
                    rv['problems'] += f" | fix failed: {bad or detail}"
                    br['hold'] = 'review: fix failed a check'
                    print('FIX FAILED', cid, bad or detail)
                else:
                    rv['old'] = {f: br.get(f, '') for f in (v.get('fix') or {}) if f in B.FIELDS}
                    br.update({f: new[f] for f in B.FIELDS if f in new})
            elif v['verdict'] == 'wrong':
                br['hold'] = 'review: wrong holding or outcome'
            br['review'] = rv
            stats[rv['verdict']] += 1
        open(out + '.applied', 'w').write(date.today().isoformat())
    B.save_store(st)
    print(stats)
    B.publish()


def status():
    st = B.load_store()
    L = local_live(st)
    from collections import Counter
    print(len(L), 'local briefs;', len(prepared_ids()), 'prepared;',
          Counter(st[k].get('review', {}).get('verdict', 'unreviewed') for k in L),
          sum(1 for k in L if st[k].get('hold')), 'held off the site')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--prepare' in a:
        i = a.index('--prepare')
        prepare(int(a[i + 1]), int(a[a.index('--batches') + 1]) if '--batches' in a else 1)
    elif '--apply' in a:
        apply()
    elif '--status' in a:
        status()
    else:
        print(__doc__)
