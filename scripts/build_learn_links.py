"""Links the Learning section to the case pages (docs/data/learn-links.js).

Reads the course outlines (syllabi.js), the Guide (guide.js), the advanced doctrine sections (advanced.js), the case
flashcards (flashcards.js) and the Guide cards (guide-cards.js), all already in docs/data, and writes:

  c   case id -> where the case is studied:
        o  [[course id, week number], ...]   course outline weeks that assign it
        g  [Guide topic id, ...]               Guide topics that list it
        s  [[part id, section id], ...]        advanced doctrine sections that list it as a key case
        f  [[deck id, cards], ...]             flashcard decks with cards on it
        q  [Guide card id, ...]                Guide cards that name it in their text
  q   Guide card id -> [case id, ...]          cases a Guide card names (shown under the answer)
  T   labels for the ids above (course, week, Guide topic, doctrine section, deck titles; a Guide card's topic)
  d   "part/section" -> {italic name: case id} case names in the advanced doctrine text, linked where they appear

Text matching is strict: a case is found in a Guide card only by its full name as the site lists it, never by a short
form ("Marbury") and never when two different cases share the name. A card's own topic list breaks a tie only when
exactly one of the same-named cases belongs to that topic. Run with --check to print every Guide card match for review.

Usage:  python scripts/build_learn_links.py [--check]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'docs' / 'data'


def load(name):
    s = (DATA / f'{name}.js').read_text(encoding='utf-8')
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def plain(html):
    s = re.sub(r'<[^>]+>', ' ', html)
    s = s.replace('&amp;', '&').replace('&#39;', "'").replace('&quot;', '"').replace('\u2019', "'")
    return re.sub(r'\s+', ' ', s)


def norm(n):
    return re.sub(r'\s+', ' ', n.replace('\u2019', "'")).strip()


SHORT = re.compile(r"[A-Z][\w.'&-]*(?:,? (?:of|the|for|and|&|ex rel\.|[A-Z][\w.'&-]*))* v\. [A-Z][\w.'&-]*(?: (?:of|the|for|and|&|[A-Z][\w.'&-]*))*")


ABBR = {'epa': ['environmental', 'protection', 'agency'], 'nrdc': ['natural', 'resources', 'defense', 'council'],
        'nlrb': ['national', 'labor', 'relations', 'board'], 'fcc': ['federal', 'communications', 'commission'],
        'nfib': ['national', 'federation', 'of', 'independent', 'business'], 'co.': ['company'], 'ass\'n': ['association']}
DROP = {'the', 'inc.', 'inc', 'u.', 's.', 'a.'}


def words(x):
    out = []
    for w in re.findall(r"[\w.'&-]+", x.lower()):
        if w not in DROP:
            out.extend(ABBR.get(w, [w]))
    while out[:2] in (['city', 'of'], ['town', 'of'], ['village', 'of']):
        out = out[2:]
    return out


LEAD = {'in', 'under', 'after', 'before', 'since', 'like', 'see', 'and', 'but', 'while', 'when', 'unlike', 'following', 'per'}
GENERIC = {'new', 'united', 'states', 'state', 'city', 'county', 'north', 'south', 'east', 'west', 'board', 'department',
           'people', 'commonwealth', 'town', 'school', 'district', 'american', 'national', 'federal', 'first'}


def short_match(t, pool, sname):
    """The one case in pool whose full name t abbreviates. After lead-in words ("In", "Under"), t's first party must open
    or close the full name's first party, word for word, and t's second party must open the full one: all of it, or at
    least two words, or one distinctive word (the text may run on into the next words, so shorter openings are tried)."""
    if ' v. ' not in t:
        return None
    a, b = t.split(' v. ', 1)
    a, b = words(a), words(b)
    while a and a[0] in LEAD:
        a = a[1:]
    if not a or not b:
        return None
    found = set()
    for cid in pool:
        n = sname.get(cid, '')
        if ' v. ' not in n:
            continue
        na, nb = n.split(' v. ', 1)
        na, nb = words(na), words(nb)
        if not (na[:len(a)] == a or na[-len(a):] == a):
            continue
        for k in range(min(len(b), len(nb)), 0, -1):
            if nb[:k] == b[:k] and (k == len(nb) or k >= 2 or b[0] not in GENERIC):
                found.add(cid)
                break
    return next(iter(found)) if len(found) == 1 else None


def main():
    check = '--check' in sys.argv
    Y, G, A, F, GC, S = load('syllabi'), load('guide'), load('advanced'), load('flashcards'), load('guide-cards'), load('scotus')
    known = {c['id'] for c in S['cases']}
    sname = {c['id']: c['n'] for c in S['cases']}
    out = {}

    def at(cid):
        return out.setdefault(cid, {})

    names = {}   # name -> set of case ids, from every structured Learning case list

    def name(n, cid):
        if n:
            names.setdefault(norm(n), set()).add(cid)

    for c in Y['courses']:
        for i, w in enumerate(c['weeks']):
            for cid in w.get('c', []):
                if cid in known:
                    at(cid).setdefault('o', []).append([c['id'], i + 1])
                    name(sname.get(cid), cid)
    topic_cases = {}
    for t in G['topics']:
        for x in t.get('cases', []):
            cid = x.get('id')
            if cid in known:
                at(cid).setdefault('g', []).append(t['id'])
                topic_cases.setdefault(t['id'], set()).add(cid)
                name(x.get('n'), cid)
    for p in A['parts']:
        for s in p['sections']:
            for x in s.get('cases', []):
                cid = x.get('id')
                if cid in known:
                    at(cid).setdefault('s', []).append([p['id'], s['id']])
                    name(x.get('n'), cid)
    deck_order = [d['id'] for d in F['decks']]
    per = {}
    for card in F['cards']:
        cid = card.get('c')
        if cid not in known:
            continue
        for d in card.get('d', []):
            per.setdefault(cid, {}).setdefault(d, 0)
            per[cid][d] += 1
    for cid, m in per.items():
        at(cid)['f'] = [[d, m[d]] for d in deck_order if d in m]
    for cid, x in F['cases'].items():
        if cid in known:
            name(x.get('n'), cid)

    # one case per name only; also drop names too short or generic to be read as a case on their own
    def is_case(n):
        return ' v. ' in n or n.startswith(('In re ', 'Ex parte ')) or n.endswith(' Cases')
    safe = {n: next(iter(ids)) for n, ids in names.items() if len(ids) == 1 and is_case(n)}
    ambiguous = {n: ids for n, ids in names.items() if len(ids) > 1}

    # Guide cards: full names only, longest first, each span used once
    pats = sorted((n for n in names if is_case(n)), key=len, reverse=True)
    rx = {n: re.compile(r'(?<![\w.])' + re.escape(n) + r'(?![\w])') for n in pats}
    learn_ids = set(out)
    # last resort: the exact name of a case no other Supreme Court case shares ("Hurtado v. California")
    allnames = {}
    for c in S['cases']:
        allnames.setdefault(norm(c['n']).lower(), []).append(c['id'])

    def exact(t):
        w = t.split(' ')
        if w[0] in ('In', 'Under', 'After', 'Before', 'Since', 'Like', 'See'):
            w = w[1:]
        for k in range(len(w), 2, -1):   # the match may run into the next words ("Apodaca v. Oregon and")
            ids = allnames.get(' '.join(w[:k]).lower())
            if ids:
                return ids[0] if len(ids) == 1 else None
        return None

    qmap, log = {}, []
    for card in GC['cards']:
        text = plain(card.get('f', '') + ' ' + card.get('b', ''))
        taken, hits = [], []
        for n in pats:
            for m in rx[n].finditer(text):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                ids = names[n]
                if len(ids) > 1:
                    own = ids & topic_cases.get(card['t'], set())
                    if len(own) != 1:
                        log.append(f'  skip (same name, {len(ids)} cases): {n} in {card["id"]}')
                        continue
                    ids = own
                taken.append((m.start(), m.end()))
                cid = next(iter(ids))
                if cid not in hits:
                    hits.append(cid)
        # short forms ("Kelo v. City of New London"): the one case the card's Guide topic lists, else the one case in Learning
        for m in SHORT.finditer(text):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            cid = short_match(m.group(0), topic_cases.get(card['t'], set()), sname) or short_match(m.group(0), learn_ids, sname) or exact(m.group(0))
            if cid:
                taken.append((m.start(), m.end()))
                if check:
                    log.append(f'  short form: "{m.group(0)}" -> {sname[cid]}')
                if cid not in hits:
                    hits.append(cid)
        if hits:
            qmap[card['id']] = hits
            for cid in hits:
                at(cid).setdefault('q', []).append(card['id'])
            if check:
                log.append(f'{card["id"]}: ' + '; '.join(sname[c] for c in hits))

    # case names set in italics in the advanced doctrine text: the section's own key cases first, then the same rules
    dmap = {}
    for p in A['parts']:
        for sec in p['sections']:
            own = {x['id'] for x in sec.get('cases', []) if x.get('id') in known}
            found = {}
            for raw in sorted(set(re.findall(r'<(?:em|i)>([^<]{5,120})</(?:em|i)>', sec['html']))):
                t = plain(raw).strip()
                if ' v. ' not in t and not t.startswith(('In re ', 'Ex parte ')):
                    continue
                cid = None
                ids = names.get(norm(t))
                if ids:
                    o = ids & own
                    cid = next(iter(o)) if len(o) == 1 else (next(iter(ids)) if len(ids) == 1 else None)
                cid = cid or short_match(t, own, sname) or short_match(t, learn_ids, sname) or exact(t)
                if cid:
                    found[raw] = cid
                    if check:
                        log.append(f'  doctrine {p["id"]}/{sec["id"]}: "{t}" -> {sname[cid]}')
                elif check:
                    log.append(f'  doctrine {p["id"]}/{sec["id"]}: no match for "{t}"')
            if found:
                dmap[f'{p["id"]}/{sec["id"]}'] = found

    # labels, so case pages need not load the outlines, the Guide or the doctrine to name them
    T = {}
    for c in Y['courses']:
        T['o:' + c['id']] = c['title'].split(':')[0]
        for i, w in enumerate(c['weeks']):
            T[f'w:{c["id"]}/{i + 1}'] = w['t']
    for t in G['topics']:
        T['g:' + t['id']] = t['title']
    for p in A['parts']:
        for sec in p['sections']:
            T[f's:{p["id"]}/{sec["id"]}'] = sec['title']
    for d in F['decks']:
        T['f:' + d['id']] = d['title']
    for card in GC['cards']:
        if card['id'] in qmap:
            T['q:' + card['id']] = card['t']   # a Guide card's topic
            for cid in qmap[card['id']]:
                T['n:' + cid] = sname[cid]       # and the names of the cases it names
    doc = {'c': out, 'q': qmap, 'd': dmap, 'T': T}
    (DATA / 'learn-links.js').write_text('window.LEARN_LINKS=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ';', encoding='utf-8')
    k = lambda key: sum(1 for v in out.values() if key in v)
    print(f'{len(out)} cases studied in Learning: {k("o")} in course outlines, {k("g")} in Guide topics, {k("s")} in doctrine sections, '
          f'{k("f")} with flashcards, {k("q")} named in Guide cards ({len(qmap)} of {len(GC["cards"])} cards), '
          f'{sum(len(v) for v in dmap.values())} case names linked in {len(dmap)} doctrine sections. '
          f'{len(ambiguous)} names shared by more than one case left unlinked.')
    if check:
        print('\n'.join(log))
        for n, ids in sorted(ambiguous.items()):
            print(f'  same name: {n}: {", ".join(sorted(ids))}')


if __name__ == '__main__':
    main()
