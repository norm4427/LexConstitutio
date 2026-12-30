#!/usr/bin/env python3
"""Appeals decisions the site has no opinion for (nearly all from before 2010), as later courts describe them: site-data/older/.

  python scripts/build_older_appeals.py [--show "270 F.3d 203"]   (about 5 minutes; needs data/raw/paren, the artifact of parentheticals.yml)

A published decision of a federal court of appeals is in when at least LEAST later decisions describe it in a parenthetical, it has a
cite in the Federal Reporter, and no decision on the site has that cite. Its text isn't here, so a description can't be checked against it:
one is shown only when two different decisions say much the same, or when its telling words turn up in what other decisions say of the
case (a description hung on the wrong case shares none). Every description is a later court's own words, with its source.
Rerun after build_circuits.py adds years. Read by docs/app-older.js.

site-data/older/r/<0-511>.js  OLDER_R[n] = {"270-F.3d-203": [[name, court, date, CourtListener id, decisions describing it, [[description, how many, sources]...]], ...]}
site-data/older/n/<0-511>.js  OLDER_N[n] = [[cite key, name, court, year, decisions describing it, other opinion at the cite (0, 1, ...)], ...]   by a word of the name
docs/data/older-meta.js       OLDER_META = {n, words: the words too common to look up, asof}
"""
import collections, json, os, re, sys, time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_parentheticals as B  # noqa: E402

LEAST, SHOW, SHARDS, COMMON = 3, 5, 512, 1500
COURTS = {'cadc': 'D.C. Cir.', 'cafc': 'Fed. Cir.', 'ca1': '1st Cir.', 'ca2': '2d Cir.', 'ca3': '3d Cir.', **{f'ca{i}': f'{i}th Cir.' for i in range(4, 12)}}
REP = re.compile(r'(\d+) (F\.(?:2d|3d|4th)?) ?(\d+)')
_J, _G = {}, {}


def key(cite):
    m = REP.fullmatch(cite)
    return '-'.join(m.groups()) if m else ''


def words(name):
    """The words a name is looked up by; the same as words() in docs/app-older.js."""
    return {w for w in re.sub(r'[^a-z0-9]+', ' ', name.lower().replace('’', "'").replace("'s ", ' ').replace("'", '').replace('.', '')).split() if len(w) > 1}


def held():
    """The cites the site's own appeals decisions have."""
    out = set()
    for f in os.listdir('docs/data/circuit-index'):
        t = open('docs/data/circuit-index/' + f, encoding='utf-8').read()
        if ']=[' in t:
            out.update(key(r.get('c') or '') for r in json.loads(t[t.index(']=[') + 2:].rstrip().rstrip(';')))
    return out


UNIT = re.compile(r"(?:(?:day|year|month|week|hour|minute|second|count|gram|kilogram|kilo|pound|ounce|dollar|cent|factor|member|juror|defendant|plaintiff|employee|worker|"
                  r"state|time|level|point|page|case|acre|ton|vote|unit|bullet|bag|image|other|mile|inch|inche|plant|firearm)s|(?:day|month|year|hour|mile|minute)|percent|people|feet|"
                  r"million|billion|hundred|per|(?:to|or|and|through) (?:\d|a$|more|less|fewer).*)$")


def line_no(t):
    """The (number, word) pairs in which the number may be a line's, from the margin of the paper: "amendment of 24 complaint"."""
    return {m for m in re.findall(r'(?<=[A-Za-z,;”] )(\d{1,2}) ((?:to|or|and|through) \S+|[A-Za-z\[“‘]+)', re.sub(r'\b((?:sub)?(?:rule|section|chapter|title|amendment|part|form|phase|prong|step|count|level|table|article|exhibit|proposition|item|grade|schedule|class|category|type|number|age|top|only|than|least|most|over|about|approximately|nearly|under|all|every|within|between|first|last|next)s?) \d+', r'\1', t, flags=re.I)) if not UNIT.match(m[1].lower())}


def one(k):
    good, seen = [], set()
    for t, by, score in _J[k]:
        t = B.tidy(t)
        if t and (by, B.norm(t)) not in seen:
            seen.add((by, B.norm(t)))
            c = B._G['clusters'].get(by)
            good.append((t, by, B.rank(c[0]) if c else 0, score))
    odd = collections.defaultdict(set)
    for t, by, *_ in good:
        for m in line_no(t):
            odd[m].add(B.norm(t))
    good = [r for r in good if all(len(odd[m]) > max(2, len(good) * .15) for m in line_no(r[0]))]
    says = collections.defaultdict(set)              # telling word -> the decisions that use it of this case
    for t, by, *_ in good:
        for w in set(B.content(B.OPENS.sub('', t))) - _G['dull']:
            says[w].add(by)
    out = []
    for mem, best in B.group(good) if good else []:
        srcs = {}
        for r in sorted(mem, key=lambda r: (r[2], bool(B._G['cites'].get(r[1])))):       # a decision entered twice counts once
            c = B._G['clusters'].get(r[1])
            srcs[(c[0], c[1][:4], B.norm(c[3])) if c and c[3] else r[1]] = r
        srcs = {r[1]: r for r in srcs.values()}
        named = [x for x in srcs if (B._G['clusters'].get(x) or [''] * 4)[3]]
        if not named:
            continue
        if len(srcs) < 2:
            mine = set(B.content(B.OPENS.sub('', best[0]))) - _G['dull']
            both = [w for w in mine if says[w] - {best[1]}]
            if len(both) < 2 or len(both) / len(mine) < .3:
                continue
        by = best[1] if best[1] in named else max(named, key=lambda x: srcs[x][2])
        rest = sorted((x for x in named if x != by), key=lambda x: (-srcs[x][2], -int(B._G['clusters'][x][1][:4] or 0)))
        out.append([best[0], len(srcs), [B.source(x) for x in [by] + rest[:3]]])
        if len(out) == SHOW:
            break
    return k, sorted(out, key=lambda x: -x[1])


def shard(s):
    """As pageShard() in docs/app-opinion.js."""
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) % 65521
    return h % SHARDS


def main():
    show, t0 = key(sys.argv[sys.argv.index('--show') + 1]) if '--show' in sys.argv else '', time.time()
    B.load()
    site, have, cl = B.circuit_ids(), held(), B._G['clusters']
    keys = {}
    for c, v, rep, pg in B.table('cites'):
        k = key(f'{v} {rep} {pg}')
        if k and c in cl and cl[c][0] in COURTS and cl[c][2] == 'Published' and c not in site and k not in have and re.match(r'1[89]\d\d|20', cl[c][1]):
            if c not in keys or REP.fullmatch(f'{v} {rep} {pg}').group(2) != 'F.':
                keys[c] = k
    # a decision entered twice at its cite is one decision; two different ones that share a page stay apart
    at, head, when = collections.defaultdict(list), {}, {}
    for c in sorted(keys, key=lambda c: (not cl[c][3], int(c))):               # those with a name first
        mine = set(B.content(cl[c][3]))
        for o in at[keys[c]]:
            if cl[o][0] == cl[c][0] and (mine & set(B.content(cl[o][3])) or cl[o][1] == cl[c][1] or not mine and cl[o][1][:4] == cl[c][1][:4]):
                head[c] = o
                when[o].append(cl[c][1])
                break
        else:
            at[keys[c]].append(c)
            head[c], when[c] = c, [cl[c][1]]
    # an amended opinion is entered again under its own, later date: the date nearest the rest of the volume is the one it is cited by
    day = lambda d: int(d[:4]) * 365 + int(d[5:7] or 1) * 30 + int(d[8:10] or 1)  # noqa: E731
    vol = collections.defaultdict(list)
    for c, k in keys.items():
        vol[k.rsplit('-', 1)[0]].append(day(cl[c][1]))
    mid = {v: sorted(d)[len(d) // 2] for v, d in vol.items()}
    when = {c: min(d, key=lambda x: (abs(day(x) - mid[keys[c].rsplit('-', 1)[0]]), x)) for c, d in when.items()}
    B._G['link'].update({k: f'{v}/{k}' for k, v in site.items() if k in cl})
    op = {r[0]: r[1] for r in B.table('opinions')}
    by, _rows = collections.defaultdict(set), collections.defaultdict(list)
    for to, b, score, text in B.table('paren'):
        a, b = head.get(op.get(to)), op.get(b)
        if a and b and b not in B.IDS and head.get(b) != a:
            by[a].add(b)
            if B.OPENS.match(text):
                _rows[a].append((text, b, float(score or 0)))
    keep = [c for c in by if len(by[c]) >= LEAST and cl[c][3]]
    B._G['link'].update({c: 'o/' + keys[c] for c in keep})
    _J.update({c: _rows[c] for c in keep if not show or keys[c] == show})
    # words too ordinary to show that two descriptions are of the same case: in more than 1 in 60 descriptions
    n = collections.Counter(w for c in keep[::7] for t in _rows[c] for w in set(B.content(B.OPENS.sub('', t[0]))))
    _G['dull'] = {w for w, x in n.items() if x > sum(len(_rows[c]) for c in keep[::7]) / 60}
    print(f'{len(_G["dull"])} ordinary words: ' + ' '.join(sorted(_G['dull'])))
    print(f'{len(keep):,} decisions, {time.time() - t0:.0f} s', flush=True)
    with Pool() as p:
        desc = dict(p.imap_unordered(one, sorted(_J, key=lambda c: -len(_J[c])), 16))
    if show:
        for c in _J:
            print(c, cl[c], len(by[c]), *(json.dumps(x, ensure_ascii=False) for x in desc[c]), sep='\n')
        return
    rec, names = collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(list)
    for c in sorted(keep, key=lambda c: (-len(by[c]), int(c))):
        k, (court, _, _, name), date = keys[c], cl[c], when[c]
        name = B.neat([COURTS[court], 0, name, '', ''])[2]
        if not name:
            continue
        here = rec[shard(k)][k]
        here.append([name, COURTS[court], date, c, len(by[c]), desc[c]])
        for w in words(name):
            names[w].append([k, name, COURTS[court], int(date[:4]), len(by[c]), len(here) - 1])
    common = sorted(w for w, v in names.items() if len(v) > COMMON)
    byword = collections.defaultdict(dict)
    for w, v in names.items():
        if len(v) <= COMMON:
            for r in v:
                byword[shard(w)][r[0], r[5]] = r
    for sub, var, data in (('r', 'OLDER_R', {n: rec.get(n, {}) for n in range(SHARDS)}), ('n', 'OLDER_N', {n: sorted(byword.get(n, {}).values(), key=lambda r: -r[4]) for n in range(SHARDS)})):
        os.makedirs('site-data/older/' + sub, exist_ok=True)
        for n, d in data.items():
            with open(f'site-data/older/{sub}/{n}.js', 'w', encoding='utf-8', newline='\n') as f:
                f.write(f'window.{var}=window.{var}||{{}};window.{var}[{n}]=' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    total = sum(len(v) for d in rec.values() for v in d.values())
    with open('docs/data/older-meta.js', 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.OLDER_META = ' + json.dumps({'n': total, 'words': common, 'asof': time.strftime('%Y-%m-%d')}, separators=(',', ':')) + ';\n')
    print(f'{total:,} decisions, {sum(bool(v) for v in desc.values()):,} with a description; {len(common)} words too common; {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
