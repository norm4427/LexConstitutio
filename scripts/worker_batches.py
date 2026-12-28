"""Batches of case text for checking workers (ops/agents.md), with errors planted in them so that each worker can be scored.

  python scripts/worker_batches.py summaries|questions|rulings|backgrounds|terms DIR [--cases 150] [--plants 5]
      writes DIR/1.txt, 2.txt ... and DIR/planted.json (which cases carry a planted error: never show it to a worker, never apply a
      "fix" for one of them)
  python scripts/worker_batches.py --score DIR     for each DIR/<n>.jsonl a worker wrote: findings, planted errors caught and missed

summaries: scotus.js "ds"; questions: scotus.js "q"; rulings, backgrounds: those paragraphs of the
flashcards; terms: the "Every case, term by term" cards that repeat the start of Oyez's account. Each case comes with the official
holding when there is one and the sentences in which the Court says what it holds (scripts/case_lookup.py).
"""
import glob, html, json, os, random, re, sys

from case_lookup import holding, load

SWAPS = [(' did not ', ' did '), (' does not ', ' does '), (' violated ', ' did not violate '), (' violates ', ' does not violate '),
         ('unconstitutional', 'constitutional'), ('reversed', 'affirmed'), ('First Amendment', 'Fourth Amendment'),
         ('Fourteenth Amendment', 'Tenth Amendment'), ('Fourth Amendment', 'Sixth Amendment'), ('upheld', 'struck down')]


def texts(kind):
    plain = lambda t: html.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', t or ''))).strip()
    C = {c['id']: c for c in load('scotus.js')['cases']}
    if kind == 'terms':
        out = {}
        for p in glob.glob('docs/data/fc-court-*.js'):
            for c in load(os.path.basename(p))['cards']:
                if c['k'] == 'held' and not C[c['c']].get('ds'):
                    out[c['c']] = plain(re.split(r'<span class="fc-|<p class="fc-src', c['b'])[0])
        return C, out
    if kind in ('rulings', 'backgrounds'):
        out = {}
        for c in load('flashcards.js')['cards']:
            m = c['k'] == 'held' and re.search(rf'<h4>{kind[:-1].capitalize()}</h4><p>(.*?)(?:<span class="fc-vote">|</p>)', c['b'], re.S)
            if m:
                out[c['c']] = plain(m.group(1))
        return C, out
    k = {'summaries': 'ds', 'questions': 'q'}[kind]
    return C, {i: plain(c[k]) for i, c in C.items() if c.get(k) and (c.get('ds') or c.get('h'))}


def plant(ids, T, n):
    """another case's text, five words cut from the middle, or one word turned round"""
    done, long = [], [i for i in ids if len(T[i]) > 120]
    for i in random.sample(long, min(len(long), 6 * n)):
        t, how = T[i], len(done) % 3
        if len(done) == n:
            break
        if how == 0:
            new = T[random.choice([x for x in long if x != i])]
        elif how == 1:
            w = t.split()
            new = ' '.join(w[:len(w) // 2 - 3] + w[len(w) // 2 + 2:])
        else:
            new = next((t.replace(a, b, 1) for a, b in SWAPS if a in t), t)
        if new != t:
            T[i] = new
            done.append(i)
    return done


def write(kind, out, size, plants):
    os.makedirs(out, exist_ok=True)
    random.seed()
    C, T = texts(kind)
    ids, planted = list(T), {}
    random.shuffle(ids)
    for n, k in enumerate(range(0, len(ids), size), 1):
        part = ids[k:k + size]
        planted[n] = plant(part, T, plants)
        with open(f'{out}/{n}.txt', 'w', encoding='utf-8') as f:
            for i in part:
                f.write(f"## {i} {C[i]['n']} ({C[i].get('y')})\n{kind[:-1].upper() if kind != 'summaries' else 'SUMMARY'}: {T[i]}\n")
                if C[i].get('h'):
                    f.write(f"HOLDING: {C[i]['h']}\n")
                if kind != 'summaries' and C[i].get('ds'):
                    f.write(f"SUMMARY: {C[i]['ds']}\n")
                f.write(''.join(f'court: {s[:380]}\n' for s in holding(i, 2 if kind == 'questions' else 6)) + '\n')
    json.dump(planted, open(f'{out}/planted.json', 'w'))
    print(len(ids), 'cases in', len(planted), 'batches')


def score(out):
    for n, planted in json.load(open(f'{out}/planted.json')).items():
        p = f'{out}/{n}.jsonl'
        if os.path.exists(p):
            got = {json.loads(x)['id'] for x in open(p, encoding='utf-8') if x.strip()}
            print(f'{n}: {len(got - set(planted))} findings to check; planted errors caught {len(got & set(planted))} of {len(planted)}', 'missed', sorted(set(planted) - got))


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    if a[:1] == ['--score']:
        score(a[1])
    elif len(a) > 1 and a[0] in ('summaries', 'questions', 'rulings', 'backgrounds', 'terms'):
        write(a[0], a[1], opt('--cases', 150), opt('--plants', 5))
    else:
        sys.exit(__doc__)
