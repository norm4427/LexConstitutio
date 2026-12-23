"""Build docs/data/survival-circuits.js: how long published decisions of the federal courts of appeals stand before they are
overruled or abrogated (#/survival?court=ca, docs/app-survival.js). The Supreme Court version is scripts/build_survival.py.

Population: every published decision (F.2d, F.3d, F.4th) of the thirteen courts of appeals on the site (docs/data/circuit-index)
decided on or after COVER_FROM, when the site's coverage of the courts of appeals is close to complete. Unpublished decisions
(F. App'x) are not precedent and are left out. Before COVER_FROM the site holds only decisions the Supreme Court reviewed, a
sample that would say nothing about precedents in general, so they are left out too (counted in the notes). A decision listed
twice (same court and reporter cite: an opinion and its amended version) counts once.

Each decision is followed from its decision date until the first later treatment of the chosen kind, or until the end of
the data (the latest decision the circuit citator has read) if none came: a Kaplan-Meier estimate with right censoring, in
years. The treatments come from the circuit citator (site-data/ccit/*.js, scripts/build_circuit_citator.py), which reads the
later opinions of the courts of appeals on the site:
  o    overruled or abrogated, in whole or in part: a later court of appeals' citation of the case carries subsequent history
       ("..., overruled by", "abrogated on other grounds by", citator source h), or a court of the same circuit says in its own
       words that it overrules the case (source s). Supreme Court reversal or vacatur of the same case, and history notes
       that only say the case was reversed, vacated (including for rehearing en banc) or affirmed, are review of that one
       appeal, not the end of a precedent, and do not count.
  od   ... or disapproved, or superseded by statute or rule (history notes; "superseded" only when the note names a statute,
       rule, regulation, guideline or amendment, so that an amended opinion replacing a panel opinion does not count).
  odl  ... or a later majority opinion's sentence that the citator reads as possible overruling or limiting language,
       confirmed by the local AI model (source a, "Possible overruling language", "Possibly limited"): AI-checked.
Dating: the decision that did it, read from the history note itself (the first cite or year right after "overruled by" /
"abrogated by": a court of appeals cite on the site gives its date, a U.S. Reports or S. Ct. cite the site knows the
Supreme Court's decision date, a bare volume or a parenthetical year the middle of that year); failing that, the decision the citator resolved; failing
that, the date of the later opinion that reports it (an upper bound: the treatment came on or before that date).
Who did it, for each overruling: the Supreme Court; the same circuit en banc (the note says "en banc", or the deciding
decision lists six or more judges); the same circuit otherwise (a panel; panels may follow an intervening Supreme Court or en
banc decision, and the Seventh Circuit lets a panel overrule after circulating the opinion to the full court under Circuit
Rule 40(e)); another circuit (in law one circuit cannot overrule another; mostly the Eleventh Circuit and the former Fifth, or
a misread); or not named in the note.
The numbers describe patterns. They say nothing about whether any one decision is still good law.

Pure Python, no downloads. Run from the repo root after build_circuit_citator.py:
    python scripts/build_survival_circuits.py
"""
import collections, json, math, os, re, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_survival import kaplan_meier, at, at_risk  # noqa: E402

IX = 'docs/data/circuit-index'
CCIT = 'site-data/ccit'
OUT = 'docs/data/survival-circuits.js'
COVER_FROM = '2010-01-01'
MILESTONES = (1, 2, 5, 10, 15)
MIN_EVENTS_CURVE = 3
MIN_CLAUSE = 500                 # a constitutional provision gets its own row with this many decisions
PERIODS = [('2010', '2010-01-01', '2014-12-31'), ('2015', '2015-01-01', '2019-12-31'), ('2020', '2020-01-01', '2026-12-31')]
ENDPOINTS = ('o', 'od', 'odl')
KIND_IN = {'o': {'r', 'p'}, 'od': {'r', 'p', 'd', 's'}, 'odl': {'r', 'p', 'd', 's', 'l'}}
PUB = re.compile(r"^(\d{1,4}) (F\. ?(?:2d|3d|4th)) (\d{1,5})$")
FCITE = re.compile(r"\b(\d{1,4}) F\. ?(2d|3d|4th) (at )?(\d{1,5})\b")
USCITE = re.compile(r"\b(\d{3}) U\. ?S\.(?! ?C)")
SCT = re.compile(r"\b(\d{2,3}) S\. ?Ct\.(?: (\d{1,4})\b)?")
PAREN_YEAR = re.compile(r"\(([^()]{0,40}?)\b((?:19|20)\d\d)\)")
CIRC = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th) Cir\b|\b(D\.C\.|Fed\.) Cir\b")
KW = re.compile(r"\b(overrul\w*|abrogat\w*|disapprov\w*|supersed\w*)", re.I)
STATUTE = re.compile(r"\b(statute|rule|regulation|C\.F\.R|U\.S\.C|U\.S\.S\.G|Guidelines?|Fed\. ?Reg|amendment|Congress|Act)\b")
WHO = ('sc', 'enbanc', 'same', 'other', 'none')


def ckey(court, cite):
    m = PUB.match((cite or '').strip())
    return f'{court}|{int(m.group(1))}|{m.group(2).replace(" ", "")}|{int(m.group(3))}' if m else None


def judges(e):
    return len([x for x in re.split(r',|\band\b', e.get('j') or '') if x.strip()])


def dockets(e):
    """An entry's docket numbers: two entries that share one are the same appeal."""
    return set(re.findall(r'\d{2,4}-\d{2,6}', e.get('no') or ''))


def clause_name(k):
    ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth',
           'Thirteenth', 'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth']
    ROM = {'1': 'I', '2': 'II', '3': 'III', '4': 'IV', '5': 'V', '6': 'VI', '7': 'VII'}
    NAMED = {'a1s8c3': 'Commerce Clause', 'a3s2c1': 'Article III, cases and controversies', 'a6c2': 'Supremacy Clause',
             'am14s1': 'Fourteenth Amendment, § 1', 'a1s8c1': 'Taxing and Spending Clause', 'a1s9c3': 'Ex post facto (federal)'}
    if k in NAMED:
        return NAMED[k]
    m = re.match(r'^am(\d+)(?:s(\d+))?$', k)
    if m:
        return f"{ORD[int(m.group(1)) - 1] if int(m.group(1)) <= 20 else 'Amendment ' + m.group(1)} Amendment" + (f', § {m.group(2)}' if m.group(2) else '')
    m = re.match(r'^a(\d)s(\d+)(?:c(\d+))?$', k)
    if m:
        return f"Art. {ROM.get(m.group(1), m.group(1))}, § {m.group(2)}" + (f', cl. {m.group(3)}' if m.group(3) else '')
    return k


def day(s):
    try:
        return date.fromisoformat((s or '')[:10])
    except ValueError:
        return None


def years(a, b):
    return (b - a).days / 365.25


def load_index():
    """{entry id: (court, entry)} for every decision; {court|vol|rep|page: id}."""
    ents, cites = {}, {}
    for name in sorted(os.listdir(IX)):
        if not name.endswith('.js'):
            continue
        s = open(os.path.join(IX, name), encoding='utf-8').read()
        m = re.search(r'window\.CIRCUIT_IX\["([^"]+)"\]=', s)
        if not m:
            continue
        arr, _ = json.JSONDecoder().raw_decode(s[m.end():])
        court = m.group(1).rsplit('-', 1)[0]
        for e in arr:
            ents[str(e['i'])] = (court, e)
            k = ckey(court, e.get('c'))
            if k:
                cites.setdefault(k, []).append(str(e['i']))
    return ents, cites


def load_ccit():
    recs = {}
    for f in sorted(os.listdir(CCIT)):
        if not f.endswith('.js'):
            continue
        s = open(os.path.join(CCIT, f), encoding='utf-8').read()
        d, _ = json.JSONDecoder().raw_decode(s[s.index('})(') + 3:])
        d.pop('_', None)
        recs.update(d)
    return recs


def load_scotus():
    s = open('docs/data/scotus.js', encoding='utf-8').read()
    S, _ = json.JSONDecoder().raw_decode(s[s.index('=') + 1:])
    by_cite, vol_years, info = {}, collections.defaultdict(list), {}   # by_cite: (volume, page), or ('S. Ct.', volume, page)
    for c in S['cases']:
        info[c['id']] = [c.get('n') or c.get('name') or '', c.get('cit') or '', (c.get('dec') or '')[:10]]
        if not c.get('dec') or c.get('sp'):
            continue
        # decisions since 2017 mostly go by their S. Ct. cite, with the U.S. cite learned from later opinions in citUS (us_cites.py)
        for cit in {re.sub(r'\s+', ' ', x or '').strip() for x in (c.get('cit'), c.get('citUS'))}:
            m = re.match(r'^(\d+) (U\.S\.|S\. Ct\.) (\d+)$', cit)
            if m and m.group(2) == 'U.S.':
                by_cite[(int(m.group(1)), int(m.group(3)))] = c['id']
                vol_years[int(m.group(1))].append(int(c['dec'][:4]))
            elif m:
                by_cite[('S. Ct.', int(m.group(1)), int(m.group(3)))] = c['id']
    vol_year = {v: sorted(ys)[len(ys) // 2] for v, ys in vol_years.items()}
    return info, by_cite, vol_year


class Reader:
    """Reads one history note: when the treatment came and who did it."""

    def __init__(self, ents, cites_by_vol, sc_info, sc_by_cite, vol_year):
        self.ents, self.cv, self.sc, self.scc, self.vy = ents, cites_by_vol, sc_info, sc_by_cite, vol_year

    def fcite(self, vol, rep, page, court=None):
        """A court of appeals decision on the site for a pin or first-page cite: (id) or None. court: the one the note names after
        the cite, which the decision must come from (a decision the site lacks would otherwise pass for the one printed before it)."""
        rep = 'F.' + rep
        cand = [(p, i) for p, i in self.cv.get((int(vol), rep), []) if p <= int(page) <= p + 80]
        if len(cand) == 1 or (cand and max(cand)[0] > sorted(cand)[-2][0]):
            i = max(cand)[1]
            return i if court in (None, self.ents[i][0]) else None
        return None

    def segment(self, sent, cite):
        """The history note after the case's own cite: from the overruling word to the end of that citation clause."""
        i = sent.find(cite) if cite else -1
        m = KW.search(sent, i + len(cite) if i >= 0 else 0) or KW.search(sent)
        if not m:
            return ''
        seg = sent[m.start():m.start() + 320]
        return re.split(r';\s|(?<=\))\.\s', seg, maxsplit=1)[0]    # the clause ends at a semicolon or at the period after its parenthetical

    def read(self, seg, case_court, case_d, rep_d):
        """(date or None, who, by, exact: a full date rather than a year) from the note. by: ['c', id] / ['s', id] / None."""
        cands = []
        for m in FCITE.finditer(seg):
            cm = re.match(r'[^()]{0,60}\(([^()]*)\)', seg[m.end():])
            cm = cm and CIRC.search(cm.group(1))
            # a short cite ("Guerrier, 18 F.4th at 311") names no court: taken only when it lands in the case's own circuit
            i = self.fcite(m.group(1), m.group(2), m.group(4), self.circuit_of(cm) if cm else case_court if m.group(3) else None)
            if i:
                cands.append((m.start(), 'c', i))
            else:
                cands.append((m.start(), 'cy', None))
        for m in USCITE.finditer(seg):
            v = int(m.group(1))
            p = re.match(r'\s*(\d{1,4})', seg[m.end():])
            sid = self.scc.get((v, int(p.group(1)))) if p else None
            cands.append((m.start(), 's' if sid else 'sv', sid or v))
        for m in SCT.finditer(seg):
            sid = self.scc.get(('S. Ct.', int(m.group(1)), int(m.group(2)))) if m.group(2) else None
            cands.append((m.start(), 's' if sid else 'st', sid or int(m.group(1))))
        py = PAREN_YEAR.search(seg)
        cands.sort(key=lambda x: x[0])
        d = who = by = None
        exact = False
        if cands:
            pos, kind, v = cands[0]
            if kind in ('sv', 'st') and len(cands) > 1 and cands[1][1] == 's' and cands[1][0] - pos < 40:
                pos, kind, v = cands[1]      # "588 U.S. ___, 139 S. Ct. 2319": the parallel cite is the one with a page
            if kind == 'c':
                c2, e2 = self.ents[v]
                d, by, exact = day(e2.get('d')), ['c', v], True
                who = 'other' if c2 != case_court else ('enbanc' if re.search(r'\ben banc\b', seg, re.I) or judges(e2) >= 6 else 'same')
            elif kind == 's':
                d, who, by, exact = day(self.sc[v][2]), 'sc', ['s', v], True
            elif kind == 'sv':
                who, d = 'sc', (date(self.vy[v], 7, 1) if self.vy.get(v) else None)
            elif kind == 'st':
                who, d = 'sc', (date(v + 1880, 7, 1) if 90 <= v <= 160 else None)
            elif kind == 'cy':
                cm = CIRC.search(seg, pos)
                same = not cm or self.circuit_of(cm) == case_court
                who = ('enbanc' if re.search(r'\ben banc\b', seg, re.I) else 'same') if same else 'other'
        if d is None and py:
            d = date(int(py.group(2)), 7, 1)
        if who is None:
            cm = CIRC.search(py.group(1)) if py else None
            who = (('other' if self.circuit_of(cm) != case_court else ('enbanc' if re.search(r'\ben banc\b', seg, re.I) else 'same'))
                   if cm else 'none')
        if d and case_d < d <= rep_d:
            return d, who, by, exact
        if d and not exact and d <= case_d and d.year == case_d.year:
            return case_d + (min(rep_d, date(d.year, 12, 31)) - case_d) / 2, who, by, False   # later in the decision's own year
        if d and not exact and d > rep_d and d.year == rep_d.year:
            return rep_d, who, by, False   # a mid-year guess just past the report: the report bounds it
        if d:
            return None, 'none', None, False   # a date the note can't mean (before the decision, after the report): likely a cite inside a parenthetical
        return None, who, by, False

    @staticmethod
    def circuit_of(m):
        if not m:
            return None
        if m.group(1):
            return 'ca' + str(int(m.group(1)))
        return 'cadc' if m.group(2) == 'D.C.' else 'cafc'


def main():
    ents, cites = load_index()
    recs = load_ccit()
    sc_info, sc_by_cite, vol_year = load_scotus()
    cv = collections.defaultdict(list)
    for k, ids in cites.items():
        court, v, r, p = k.split('|')
        # one decision listed twice (opinion and amended opinion): the later entry, as build_circuit_citator.py resolves it
        cv[(int(v), r)].append((int(p), max(ids, key=lambda i: (ents[i][1].get('d') or '', i))))
    R = Reader(ents, cv, sc_info, sc_by_cite, vol_year)

    # the end of the data: the latest decision the citator read as a citing decision
    end_d = max(day(x[3][2]) for r in recs.values() for x in r.get('f', []) if x[3] and day(x[3][2]))

    # population: one entry per published decision (same court and cite = one decision; the one with a record wins)
    pop, pre = {}, 0
    for k, ids in cites.items():
        ids = sorted(ids, key=lambda i: (i not in recs, -(len((recs.get(i) or {}).get('f', []))), i))
        i = ids[0]
        court, e = ents[i]
        d = day(e.get('d'))
        if not d or d > end_d:
            continue
        if e['d'] < COVER_FROM:
            pre += 1
            continue
        pop[i] = (court, e, d)

    # first event of each kind: kind -> (date, who, by, reported by [id], dated by: 'n' the note's decision (full date),
    # 'y' the note's year only (dated July 1), 'b' the citator's resolved decision, 'u' the reporting opinion (an upper bound))
    first, stat = {}, collections.Counter()
    for i, (court, e, d0) in pop.items():
        # the Supreme Court reversed or vacated this very case (citator source v, its own appeal or the same appeal): a later
        # note that the Supreme Court "overruled" or "abrogated" it describes that review, not the end of a precedent
        reviewed = any(x[5] == 'v' and x[0] == 'r' for x in (recs.get(i) or {}).get('f', []))
        for x in (recs.get(i) or {}).get('f', []):
            st, part, lab, meta, sent, src, by = (x + [None] * 7)[:7]
            labl = (lab or '').lower()
            if not meta or not day(meta[2]):
                continue
            rep_id, rep_d = meta[0], day(meta[2])
            kind = None
            if src in ('h', 's') and re.match(r'(overrul|abrogat)', labl):
                kind = 'p' if (part or 'in part' in labl or 'other ground' in labl or 'in pari' in labl) else 'r'
            elif src == 'h' and labl.startswith('disapproved'):
                kind = 'd'
            elif src == 'h' and labl.startswith('supersed'):
                kind = 's'
            elif src == 'a' and st == 'o' and meta[1] == court:
                kind = 'l'         # another circuit's limiting words don't bind this one
            if not kind:
                continue
            who, dby, how = None, None, 'u'
            if src == 's':
                ce = ents.get(rep_id, (None, {}))[1]
                dt, who, dby, how = rep_d, 'enbanc' if judges(ce) >= 6 or re.search(r'\ben banc\b', sent or '', re.I) else 'same', ['c', rep_id], 'n'
            elif src == 'a':
                dt, who, dby, how = rep_d, 'same' if meta[1] == court else 'other', ['c', rep_id], 'n'
            else:
                seg = R.segment(sent or '', e.get('c'))
                if kind in ('r', 'p') and re.match(r'\w+\s+(?:in part\s+)?(?:by|on account of)\s+(?:statute|rule|regulation|the (?:\w+ )?(?:Act|amendment))', seg, re.I):
                    kind = 's'         # "abrogated by statute": a legislature, not a court
                if kind == 's' and not STATUTE.search(seg or sent or ''):
                    stat['superseded without a statute or rule (left out)'] += 1
                    continue
                got = R.read(seg, court, d0, rep_d) if seg else None
                dt = None
                if got and got[0]:
                    dt, who, dby, how = got[0], got[1], got[2], 'n' if got[3] else 'y'
                else:
                    if got:
                        who, dby = got[1], got[2]
                    if by and by[0] == 'c' and len(by) > 3 and day(by[3]) and d0 < day(by[3]) <= rep_d:
                        dt, how, dby = day(by[3]), 'b', ['c', by[1]]
                        c2 = by[2]
                        if who in (None, 'none'):
                            e2 = ents.get(by[1], (None, {}))[1]
                            who = 'other' if c2 != court else ('enbanc' if judges(e2) >= 6 else 'same')
                    elif by and by[0] == 's' and by[1] in sc_info and day(sc_info[by[1]][2]) and d0 < day(sc_info[by[1]][2]) <= rep_d:
                        dt, how, dby, who = day(sc_info[by[1]][2]), 'b', ['s', by[1]], 'sc'
                    else:
                        dt, how = rep_d, 'u'
                if kind == 's':
                    who = 'none'       # a statute or rule, not a court
            if reviewed and who == 'sc' and kind in ('r', 'p', 'd'):
                stat['Supreme Court review of the same case (left out)'] += 1
                continue
            if dby and dby[0] == 'c' and dby[1] in ents and ents[dby[1]][0] == court and dockets(e) & dockets(ents[dby[1]][1]):
                stat['done in the same appeal, e.g. a panel opinion replaced en banc (left out)'] += 1
                continue
            if dt <= d0:
                stat['event on or before the decision (left out)'] += 1
                continue
            cur = first.setdefault(i, {})
            if kind not in cur or dt < cur[kind][0]:
                cur[kind] = (dt, who or 'none', dby, rep_id, how)

    def event_for(i, ep):
        best = None
        for kind, v in first.get(i, {}).items():
            if kind in KIND_IN[ep] and (best is None or v[0] < best[1][0]):
                best = (kind, v)
        return best

    # groups
    ccount = collections.Counter(k for i, (c, e, d) in pop.items() for k in set(e.get('k') or []))
    clauses = [k for k, n in ccount.most_common() if n >= MIN_CLAUSE]
    groups = {'all': list(pop)}
    for i, (court, e, d) in pop.items():
        groups.setdefault('court:' + court, []).append(i)
        for key, a, b in PERIODS:
            if a <= e['d'] <= b:
                groups.setdefault('period:' + key, []).append(i)
        for k in set(e.get('k') or []):
            if k in clauses:
                groups.setdefault('clause:' + k, []).append(i)

    res = {}
    for g, ids in groups.items():
        res[g] = {}
        for ep in ENDPOINTS:
            rows = []
            for i in ids:
                d0 = pop[i][2]
                ev = event_for(i, ep)
                rows.append((years(d0, ev[1][0]), 1) if ev else (years(d0, end_d), 0))
            res[g][ep] = summarize(rows)

    # who did it, for each endpoint's first event, over all decisions
    who = {ep: dict.fromkeys(WHO, 0) for ep in ENDPOINTS}
    dated = {ep: {'n': 0, 'y': 0, 'b': 0, 'u': 0} for ep in ENDPOINTS}
    for i in pop:
        for ep in ENDPOINTS:
            ev = event_for(i, ep)
            if ev:
                who[ep][ev[1][1]] += 1
                dated[ep][ev[1][4]] += 1

    events, later = [], {}
    for i in sorted(first, key=lambda i: (pop[i][2], i)):
        court, e, d0 = pop[i]
        ev = {}
        for k, (dt, w, dby, rep, how) in first[i].items():
            ref = ''
            if dby and dby[0] == 'c' and dby[1] in ents:
                c2, e2 = ents[dby[1]]
                ref = 'c' + dby[1]
                later[ref] = [e2.get('n') or '', e2.get('c') or '', c2, e2.get('d') or '']
            elif dby and dby[0] == 's' and dby[1] in sc_info:
                ref = 's' + dby[1]
                later[ref] = [sc_info[dby[1]][0], sc_info[dby[1]][1], 'scotus', sc_info[dby[1]][2]]
            r2 = ''
            if rep in ents:
                c3, e3 = ents[rep]
                r2 = 'c' + rep
                later[r2] = [e3.get('n') or '', e3.get('c') or '', c3, e3.get('d') or '']
            ev[k] = [dt.isoformat(), w, ref, r2, how]
        nm = e.get('n') or ''
        events.append([i, nm if len(nm) <= 90 else nm[:88].rstrip() + '…', e.get('c') or '', e['d'], court,
                       [k for k in (e.get('k') or []) if k in clauses], ev])

    COURTS = ['ca1', 'ca2', 'ca3', 'ca4', 'ca5', 'ca6', 'ca7', 'ca8', 'ca9', 'ca10', 'ca11', 'cadc', 'cafc']
    out = {
        'gen': date.today().isoformat(),
        'end': end_d.isoformat(),
        'from': COVER_FROM,
        'ms': list(MILESTONES),
        'courts': [c for c in COURTS if 'court:' + c in groups],
        'periods': [[k, a[:4], b[:4] if b < end_d.isoformat() else end_d.isoformat()[:4]] for k, a, b in PERIODS if 'period:' + k in groups],
        'clauses': [[k, clause_name(k)] for k in clauses],
        'g': res,
        'ev': events,
        'by': later,
        'who': who,
        'dated': dated,
        'notes': {'cases': len(pop), 'pre': pre, 'records': sum(1 for i in pop if i in recs),
                  'skipped': dict(stat)},
    }
    js = 'window.SURVIVAL_CA=' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n'
    open(OUT, 'w', encoding='utf-8').write(js)
    a = res['all']
    print(f'{len(pop)} published decisions since {COVER_FROM[:4]} ({pre} earlier left out); data to {end_d}; events: overruled {a["o"]["e"]}, '
          f'+disapproved/superseded {a["od"]["e"]}, +limited {a["odl"]["e"]}; who (o) {who["o"]}; dated {dated["o"]}; {len(js) / 1000:.0f} KB')
    for k, v in stat.items():
        print(' ', k, v)


def summarize(rows):
    """One group: counts, the share with the event within each milestone, the curve (times rounded to 0.01 year), and the
    spread of how long the decisions that met the event had stood (quartiles, years to one decimal)."""
    steps = kaplan_meier(rows)
    ev = sorted(x[0] for x in rows if x[1])
    bp = lambda x: round(10000 * x)
    out = {'n': len(rows), 'e': len(ev),
           'm': [[t, bp(1 - at(steps, t)) if at_risk(rows, t) else None, at_risk(rows, t)] for t in MILESTONES]}
    if ev:
        q = lambda p: round(ev[max(0, math.ceil(p * len(ev)) - 1)], 1)
        out['q'] = [q(.25), q(.5), q(.75)]
    if len(ev) >= MIN_EVENTS_CURVE:
        out['k'] = [[round(t, 2), bp(1 - s), bp(1 - hi), bp(1 - lo)] for t, s, lo, hi, r in steps]
        out['t'] = round(max(x[0] for x in rows), 2)
    return out


if __name__ == '__main__':
    main()
