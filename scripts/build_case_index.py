"""Builds the lookup behind the companion's "Cases" tab (the Supreme Court dictionary, docs/app-companion.js):

  docs/data/caseindex.js         window.CASE_INDEX = {v, n: [[id, name, cit, year, vote, impact, has_summary, U.S. cite when cit is an S. Ct. one], ...]}
                                 one light row for every decision on the site (no text), loaded when the tab opens
  docs/data/casesum/<decade>.js  window.CASESUM[id] = [[label, source, text], ...]  (loaded for the decade of a chosen case)

Nothing is written here: every text is copied from a source the site already shows on the case page, truncated at a
sentence end (about 550 characters) and labelled with that source:
  The question                    Oyez (scotus.js q)                       or, if absent, Oyez's facts of the case, or the AI brief
  Summary                         Oyez (scotus.js ds)
  Holding                         supremecourt.gov (scotus.js h)
  Ruling                          Oyez's conclusion (data/raw/oyez/cases), when the case has no ds or h
  Syllabus / Headnotes            the U.S. Reports (data/headnotes, data/summaries: loc, gpo, cap; CourtListener syllabus,
                                  headnotes or summary), the 'Held:' part where there is one; only if long enough to say something
  Holding (AI-generated brief)    data/aibriefs, labelled as AI-generated, only as a last resort for the ruling
  Holding / Judgment              data/passages, the opinion's own sentences, ahead of an AI brief when nothing above has the ruling
--splice keeps every summary already on the site and adds only the missing ones (for a run without the local caches).
--patch refreshes only those last two from the files on the site.
Wikipedia leads, CourtListener "opening of the opinion" and bare order texts are not used. The vote comes from the Supreme
Court Database rows in data/stcases-*.js, or for newer cases from the opinion's lineup in data/votes.js. A case with none of these is listed with its citation and vote and says so.
Needs the local Oyez cache (data/raw/oyez/cases) for conclusions and facts; without it those two are skipped.
Run from the repo root:  python scripts/build_case_index.py
"""
import glob, html, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocr_filter as of  # noqa: E402

OUT = 'docs/data/casesum'
CAP = 550


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def load_assign(path):
    """Files of the form window.X=...;Object.assign(window.X,{...}); -> the object."""
    s = open(path, encoding='utf-8').read()
    i = s.index('Object.assign(')
    j = s.index(',', i + 14)
    return json.loads(s[j + 1:s.rindex(')')])


def ws(t):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t or ''))).strip()


def cut(t, cap=CAP):
    t = ws(t)
    if len(t) <= cap:
        return t
    head = t[:cap]
    m = [x for x in re.finditer(r'[.!?][”"’)]?(?=\s+[A-Z“"])', head)
         if not re.search(r'(?:\b[A-Z]|\b(?:v|No|Nos|Co|Corp|Inc|Rev|Stat|Sec|St|Mr|Mrs|Dr|Jr|Sr|U|S|Ct|Cir|Ed|Ann|Cas|Fed|Supp|Pa|Pet|Wall|How|Wheat|Cranch))\.$', head[:x.end()])]
    if m and m[-1].end() > cap * 0.45:
        return head[:m[-1].end()]
    return head[:head.rfind(' ')].rstrip(',;:') + ' …'


def held_part(h):
    """The 'Held:' paragraph of a syllabus, else the opening paragraphs of the headnote text."""
    h = h.replace('\r', '')
    m = re.search(r'(?:^|\n)\s*Held:?\s*(.+)', h)
    t = m.group(1) if m else ' '.join(h.split('\n')[:3])
    return re.sub(r'\s*Pp?\. ?\d+(?:[-–]\d+)?(?:, \d+(?:[-–]\d+)?)*\.?\s*(?=$|\s)', ' ', t)


WORDS = "Opinion of the Court (its own words)"


def court_words(p, ruling_only=False):
    """Question, express holding and judgment sentences copied from the opinion (scripts/build_case_passages.py)."""
    out = []
    for k, lab in (('q', 'The question'), ('h', 'Holding'), ('j', 'Judgment')):
        t = ' '.join(r[0] for r in p.get(k) or [] if r[0] != 'It is so ordered.')
        if t and not (ruling_only and k == 'q'):
            out.append([lab, WORDS, cut(t)])
    return out


def passages():
    out = {}
    for f in glob.glob('docs/data/passages/*.js'):
        out.update(load_assign(f))
    return out


def with_words(blocks, p):
    """A case with no published ruling: the Court's own words go ahead of (and instead of) an AI brief."""
    if not (p.get('h') or p.get('j')):
        return blocks
    kept = [b for b in blocks if 'AI' not in b[1]]
    return kept + court_words(p, ruling_only=any(b[0] == 'The question' for b in kept))


def patch():
    """--patch: only the Court's-words and AI-brief blocks of the files already on the site (needs no local cache)."""
    s = open('docs/data/caseindex.js', encoding='utf-8').read()
    ix = json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))
    P, ai, sums, n = passages(), {}, {}, collections.Counter()
    for f in glob.glob('docs/data/aibriefs/*.js'):
        ai.update(load_assign(f))
    for f in glob.glob(OUT + '/*.js'):
        sums[int(re.search(r'(\d+)\.js$', f).group(1))] = load_assign(f)
    for r in ix['n']:
        cid, d = r[0], sums.setdefault(r[3] // 10 * 10, {})
        old = d.get(cid) or []
        if any(b[0] in ('Summary', 'Holding', 'Ruling', 'Syllabus', 'Headnotes') and 'AI' not in b[1] and b[1] != WORDS for b in old):
            continue
        new = [b for b in old if 'AI' not in b[1] and b[1] != WORDS]
        b = ai.get(cid) or {}
        if (b.get('holding') or '').strip():
            if not new and (b.get('question') or b.get('facts') or '').strip():
                new.append(['The question' if (b.get('question') or '').strip() else 'The facts', 'AI-generated brief', cut(b.get('question') or b['facts'])])
            new.append(['Holding', 'AI-generated brief', cut(b['holding'])])
        new = with_words(new, P.get(cid) or {})
        if new != old:
            n['changed' if old else 'added'] += 1
            r[6] = 1 if new else 0
            if new:
                d[cid] = new
            else:
                d.pop(cid, None)
    write(sums, ix['n'])
    print(dict(n))


def us_cites(rows):
    """an eighth value, the U.S. cite, for cases listed by their S. Ct. cite; and a cite for those listed with none"""
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    C = {c['id']: c for c in json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))['cases']}
    for r in rows:
        c = C.get(r[0]) or {}
        del r[7:]
        r[2] = c.get('cit') or r[2]
        if re.match(r'\d+ U\.S\. \d+$', c.get('citUS') or ''):
            r.append(c['citUS'])
        if c.get('sp'):      # another case on the same page, which its citation alone does not mean
            r += [''] * (8 - len(r)) + [1]


def write(by_dec, rows):
    us_cites(rows)
    os.makedirs(OUT, exist_ok=True)
    for dec, d in sorted(by_dec.items()):
        if d:
            open(f'{OUT}/{dec}.js', 'w', encoding='utf-8').write(
                'window.CASESUM=window.CASESUM||{};Object.assign(window.CASESUM,' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ');')
    open('docs/data/caseindex.js', 'w', encoding='utf-8').write(
        'window.CASE_INDEX=' + json.dumps({'v': 1, 'decs': sorted(d for d in by_dec if by_dec[d]), 'n': rows}, ensure_ascii=False, separators=(',', ':')) + ';')


def main():
    S = load_js('docs/data/scotus.js')['cases']
    impact = load_js('docs/data/case_impact.js')['c']
    votes = {}
    for p in glob.glob('docs/data/stcases-*.js'):
        for r in load_js(p):
            if r[5] or r[6]:
                votes[r[1]] = f'{r[5]}–{r[6]}'
    fixed = json.load(open('data/vote_fixes.json', encoding='utf-8'))['cases'] if os.path.exists('data/vote_fixes.json') else {}   # corrected in votes.js
    # cases newer than the Supreme Court Database release: the lineup read from the opinion (build_votes.py, votes.js)
    if os.path.exists('docs/data/votes.js'):
        for cid, r in load_js('docs/data/votes.js')['c'].items():
            if (cid not in votes or cid in fixed) and (r[0] or r[1]):
                votes[cid] = f'{r[0]}–{r[1]}'
    notes = {}
    for d in ('headnotes', 'summaries'):
        for p in glob.glob(f'docs/data/{d}/*.js'):
            notes.update(load_assign(p))
    syl = json.load(open('data/raw/opinions_syl.json', encoding='utf-8')) if os.path.exists('data/raw/opinions_syl.json') else {}
    ai = {}
    for p in glob.glob('docs/data/aibriefs/*.js'):
        ai.update(load_assign(p))

    words = passages()

    def oyez(cid):
        p = 'data/raw/oyez/cases/' + cid.replace('/', '_') + '.json'
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

    rows, by_dec = [], collections.defaultdict(dict)
    cov = collections.Counter()
    for c in S:
        cid = c['id']
        y = int(str(c.get('y') or c.get('t') or 0)[:4] or 0)
        blocks = []
        o = None
        q = ws(c.get('q'))
        if q:
            blocks.append(['The question', 'Oyez', cut(q)])
        if c.get('ds'):
            blocks.append(['Summary', 'Oyez', cut(c['ds'])])
        if c.get('h'):
            blocks.append(['Holding', 'supremecourt.gov', cut(c['h'])])
        ruled = bool(c.get('ds') or c.get('h'))
        if not ruled:
            o = oyez(cid)
            con = ws(o.get('conclusion'))
            if len(con) > 40:
                blocks.append(['Ruling', 'Oyez', cut(con)])
                ruled = True
        if not q and not ruled:
            o = o if o is not None else oyez(cid)
            facts = ws(o.get('facts_of_the_case'))
            if len(facts) > 60:
                blocks.insert(0, ['The facts', 'Oyez', cut(facts)])
        if not ruled:
            n = notes.get(cid) or {}
            src = n.get('src')
            if src in ('loc', 'gpo', 'cl', None) and not (src == 'cl' and n.get('kind') in ('opening', 'order')) and n.get('h'):
                h_clean = of.drop_noise_lines(of.strip_counsel(n['h']))
                t = ws(held_part(h_clean))
                if len(t) >= 160 and not of.is_garbled(t):
                    lab = 'Syllabus' if src in ('loc', 'gpo') or (src == 'cl' and n.get('kind') == 'syllabus') else 'Headnotes'
                    blocks.append([lab, 'U.S. Reports' + (' (via CourtListener)' if src == 'cl' else ''), cut(t)])
                    ruled = True
        if not ruled and cid in syl:   # syllabus / reporter headnotes from the opinion text (build_opinions.py --syllabi)
            h_clean = of.drop_noise_lines(of.strip_counsel(syl[cid]['t']))
            t = ws(held_part(h_clean))
            if len(t) >= 160 and not of.is_garbled(t):
                blocks.append([syl[cid]['k'], 'U.S. Reports (via Caselaw Access Project)', cut(t)])
                ruled = True
        b = ai.get(cid) or {}
        if not ruled and (b.get('holding') or '').strip():
            if not blocks:
                for k, lab in (('question', 'The question'), ('facts', 'The facts')):
                    if (b.get(k) or '').strip():
                        blocks.append([lab, 'AI-generated brief', cut(b[k])])
                        break
            blocks.append(['Holding', 'AI-generated brief', cut(b['holding'])])
            ruled = True
        if not ruled or any('AI' in x[1] for x in blocks):
            blocks = with_words(blocks, words.get(cid) or {})
            ruled = ruled or any(x[1] == WORDS for x in blocks)
        imp = (impact.get(cid) or [0])[0]
        rows.append([cid, c['n'], c.get('cit') or '', y, votes.get(cid, ''), imp, 1 if blocks else 0])
        if blocks:
            by_dec[y // 10 * 10][cid] = blocks
        cov['ruling' if ruled else ('partial' if blocks else 'none')] += 1

    if '--splice' in sys.argv:      # without the local caches: the summaries already published stay; only cases with none get one
        old = {}
        for p in glob.glob(OUT + '/*.js'):
            old.update(load_assign(p))
        by_dec = collections.defaultdict(dict, {d: {i: b for i, b in v.items() if i not in old} for d, v in by_dec.items()})
        print(sum(map(len, by_dec.values())), 'summaries added')
        for r in rows:
            if r[0] in old:
                by_dec[r[3] // 10 * 10][r[0]] = old[r[0]]
                r[6] = 1
    os.makedirs(OUT, exist_ok=True)
    for p in glob.glob(OUT + '/*.js'):
        os.remove(p)
    write(by_dec, rows)
    tot = len(rows)
    print(f'{tot} cases: {cov["ruling"]} with a sourced ruling, {cov["partial"]} with only a question or facts, {cov["none"]} with nothing')
    sz = sum(os.path.getsize(p) for p in glob.glob(OUT + '/*.js'))
    print('caseindex.js', os.path.getsize('docs/data/caseindex.js') // 1024, 'KB; casesum', sz // 1024, 'KB in', len(by_dec), 'files')


if __name__ == '__main__':
    if '--us' in sys.argv:            # only the cites (after us_cites.py)
        t = open('docs/data/caseindex.js', encoding='utf-8').read()
        ix = json.loads(t[t.index('=') + 1:].rstrip().rstrip(';'))
        us_cites(ix['n'])
        open('docs/data/caseindex.js', 'w', encoding='utf-8').write('window.CASE_INDEX=' + json.dumps(ix, ensure_ascii=False, separators=(',', ':')) + ';')
    else:
        patch() if '--patch' in sys.argv else main()
