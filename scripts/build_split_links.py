"""Writes docs/data/split-links.js: the constitutional clauses and doctrines each circuit split is about.

A split's clause keys in splits.js ('k') are every provision its decisions mention anywhere in the opinion, so a Title IX
split carries the Fourth Amendment because one opinion cited it in passing. They are not used here. Instead a split is
directly tied to a clause or doctrine when its question or a side's position names it (rules below), or when the curated
data/pending_doctrines.json "splits" list assigns it. Matching is strict on purpose: no clause rather than a wrong one.

Clause rules name the provision ("Fourth Amendment", "Confrontation Clause"). "First Amendment", "Fifth Amendment" and
"Sixth Amendment" are narrowed by the words around them (speech, press, religion; self-incrimination, double jeopardy,
takings; counsel, confrontation, jury); left general they become the amendment's key (am1), which the site shows as the
whole amendment. A bare "due process" counts only when the text or the decisions' own mentions settle Fifth or Fourteenth.

Doctrines: each matched clause's main doctrine (MAIN below), plus phrase rules for narrower doctrines ("qualified
immunity", "AEDPA", "Batson"), plus the curated list. Ids are checked against doctrines.js and clause-xwalk.js.

Output, single line:
  window.SPLIT_LINKS = {v, built, src, s: {split id: [[clause slugs or keys], [doctrine ids], question, circuits on each
                        side ("3 to 2"), latest year, 1 if the Supreme Court resolved it, [U.S. Code sections "28/2254"],
                        [major statute ids]]}, acts: {statute id: [name, its lead Code section]},
                        cited: {split id: {suggested doctrine id: [cited Supreme Court case ids]}}}
U.S. Code sections: "N U.S.C. § X" in the question or sides, and a short list of sections opinions name bare ("§ 1983").
Acts: the popular-name patterns of the major federal statutes (docs/data/statutes.js, the #/statutes pages).
Splits with nothing matched are left out. The question and counts are copied so doctrine and clause pages can list the
splits without loading the 800 KB splits.js.

    python scripts/build_split_links.py           # write
    python scripts/build_split_links.py --sample  # also print every match with the phrase that made it, for checking
    python scripts/build_split_links.py --candidates  # print proposals without writing. Review question, sides and
        # evidence before copying accepted entries to data/split_citations.json. A case can lead several doctrines.
Run after build_splits.py and build_clause_xwalk.py; then node tests/split-links.cjs.
"""
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')


def load(name):
    s = open(os.path.join(DATA, name + '.js'), encoding='utf-8').read().strip().rstrip(';')
    return json.loads(s[s.index('=') + 1:])


I = re.I
# (pattern, clause slug or key). Checked in order; each that matches adds its clause.
CLAUSES = [
    (r'\bFourth Amendment\b|\bWarrant Clause\b|\bunreasonable (?:search|seizure)', 'fourth-amendment'),
    (r'\bSecond Amendment\b', 'second-amendment'),
    (r'\bEstablishment Clause\b', 'establishment'),
    (r'\bFree Exercise\b', 'free-exercise'),
    (r'\bFree Speech Clause\b|\bfreedom of speech\b', 'free-speech'),
    (r'\bConfrontation Clause\b', 'confrontation'),
    (r'\bDouble Jeopardy\b', 'double-jeopardy'),
    (r'\bSelf-Incrimination Clause\b|\bprivilege against self-incrimination\b', 'self-incrimination'),
    (r'\bTakings Clause\b|\bjust compensation\b', 'takings'),
    (r'\bEighth Amendment\b|\bcruel and unusual\b|\bExcessive Fines Clause\b', 'eighth-amendment'),
    (r'\bEqual Protection\b', 'equal-protection'),
    (r'\bEleventh Amendment\b', 'eleventh-amendment'),
    (r'\bSeventh Amendment\b', 'seventh-amendment'),
    (r'\bCommerce Clause\b', 'commerce'),
    (r'\bSpending Clause\b', 'taxing-spending'),
    (r'\bNecessary and Proper Clause\b', 'necessary-proper'),
    (r'\bAppointments Clause\b', 'appointments'),
    (r'\bSupremacy Clause\b', 'supremacy'),
    (r'\bContracts? Clause\b', 'contract-clause'),
    (r'\bFull Faith and Credit Clause\b', 'full-faith-credit'),
    (r'\bEx Post Facto\b', 'attainder-ex-post-facto'),
    (r'\bSpeech or Debate\b', 'speech-debate'),
    (r'\bSuspension Clause\b', 'habeas'),
    (r'\bArticle III standing\b|\bArticle III\W+s? case[- ]or[- ]controversy\b', 'cases-controversies'),
    (r'\bTenth Amendment\b', 'tenth-amendment'),
    (r'\bThirteenth Amendment\b', 'thirteenth-amendment'),
    (r'\bFifteenth Amendment\b', 'fifteenth-amendment'),
]
# an amendment named in general terms, narrowed by the words around it
AMEND = {
    'am1': (r'\bFirst Amendment\b', [(r'\bpress\b|\bjournalis', 'free-press'), (r'\breligio|\bworship|\bchurch', None),
                                     (r'\bassociat|\bassembl|\bpetition the', 'assembly-petition'),
                                     (r'\bspeech\b|\bspeak|\bexpress|\bretaliat|\bpublic forum|\bsolicit|\bcampaign|\bcontribution limits?\b', 'free-speech')]),
    'am5': (r'\bFifth Amendment\b', [(r'\bself-incrimina|\bcompelled\b|\bMiranda\b|\bprivilege\b', 'self-incrimination'),
                                     (r'\bdouble jeopardy\b', 'double-jeopardy'), (r'\btaking|\bjust compensation', 'takings'),
                                     (r'\bdue process\b', 'due-process-5'), (r'\bgrand jury\b', 'grand-jury')]),
    'am6': (r'\bSixth Amendment\b', [(r'\bconfront', 'confrontation'), (r'\bcounsel\b|\bineffective\b', 'counsel'),
                                     (r'\bjury\b|\bspeedy\b|\bpublic trial\b', 'sixth-trial')]),
    'am14s1': (r'\bFourteenth Amendment\b', [(r'\bequal protection\b', 'equal-protection'), (r'\bdue process\b', 'due-process-14')]),
}
# a clause's main doctrine (doctrine pages under #/doctrines)
MAIN = {
    'fourth-amendment': 'fourth-amendment', 'second-amendment': 'second-amendment', 'establishment': 'establishment',
    'free-exercise': 'free-exercise', 'free-speech': 'free-speech', 'free-press': 'press-freedom',
    'assembly-petition': 'expressive-association', 'confrontation': 'confrontation', 'double-jeopardy': 'double-jeopardy',
    'self-incrimination': 'self-incrimination', 'takings': 'takings', 'eighth-amendment': 'punishment',
    'equal-protection': 'equal-protection', 'eleventh-amendment': 'sovereign-immunity', 'commerce': 'commerce-clause',
    'taxing-spending': 'spending-taxing', 'appointments': 'appointments-removal', 'supremacy': 'preemption',
    'contract-clause': 'economic-liberty', 'full-faith-credit': 'full-faith-and-credit', 'attainder-ex-post-facto': 'ex-post-facto',
    'speech-debate': 'speech-or-debate', 'habeas': 'suspension-clause', 'cases-controversies': 'standing',
    'sixth-trial': 'trial-rights', 'counsel': 'trial-rights', 'tenth-amendment': 'anticommandeering',
}
# narrower doctrines named outright
DOCTRINES = [
    (r'\bqualified immunity\b', 'qualified-immunity'),
    (r'\bBivens\b', 'bivens'),
    (r'(?:§|section)\s*1983\b|\bMonell\b', 'section-1983'),
    (r'\bMiranda\b', 'self-incrimination'),
    (r'\bBatson\b', 'batson'),
    (r'\bBrady\b', 'brady'),
    (r'\bApprendi\b', 'apprendi'),
    (r'\bineffective assistance\b|\bStrickland\b', 'ineffective-assistance'),
    (r'\bAEDPA\b|(?:§|section)\s*22(?:44|54|55)\b|\bprocedural(?:ly)? default|\bsuccessive (?:habeas )?(?:petition|motion)|\bTeague\b', 'habeas-procedural-default'),
    (r'\bhabeas\b', 'federal-jurisdiction'),
    # standing in the Article III sense; "standing" to challenge a search (Fourth Amendment) or under a treaty is not
    (r'^(?!.*(?:\bsearch|\bseiz|\bsuppress|expectation of privacy|\btreaty\b|\bspecialty\b)).*?(?:\bArticle III standing\b|\b(?:has|have|had|lacks?|lacked|confers?|establish(?:es)?|associational|organizational|taxpayer|independently have) standing\b|\bstanding to (?:sue|bring|challenge|seek|assert|pursue|appeal|intervene)\b)', 'standing'),
    (r'\bmoot(?:ness)?\b', 'standing'),
    (r'\bYounger abstention\b|\bYounger\b doctrine', 'younger-abstention'),
    (r'\bRooker-Feldman\b', 'rooker-feldman'),
    (r'\bEx parte Young\b', 'ex-parte-young'),
    (r'\bstate sovereign immunity\b|\bsovereign immunity\b.{0,40}\bState\b|\bState\b.{0,40}\bsovereign immunity\b', 'sovereign-immunity'),
    (r'\bpersonal jurisdiction\b|\bInternational Shoe\b|\bminimum contacts\b|\bpurposeful availment\b', 'personal-jurisdiction'),
    (r'\bRFRA\b|\bRLUIPA\b|\bReligious Freedom Restoration Act\b|\bReligious Land Use\b', 'rfra'),
    (r'\bChevron\b', 'chevron'),
    (r'\bmajor questions\b', 'major-questions'),
    (r'\bnondelegation\b', 'administrative-state'),
    (r'\bpreempt', 'preemption'),
    (r'\bTerry\b|\b(?:investigat\w+|traffic|vehicle) stops?\b|\bfrisk|\breasonable suspicion\b.{0,80}\bstop\b|\bstop\b.{0,80}\breasonable suspicion\b', 'terry-stops'),
    (r'\bexclusionary rule\b|\bgood[- ]faith exception\b', 'exclusionary-exceptions'),
    (r'\bcell[- ]site\b|\bgeofence\b|\bthird-party doctrine\b|\bcell ?phone\b', 'digital-privacy'),
    (r'\bvoid for vagueness\b|\bunconstitutionally vague\b', 'vagueness'),
    (r'\bExcessive Fines\b', 'excessive-fines'),
    (r'\bpunitive damages\b.{0,120}\b(?:due process|excessive|grossly)|\b(?:due process|excessive|grossly)\b.{0,120}\bpunitive damages\b', 'punitive-damages'),
    (r'\bcampaign (?:contribution|finance|expenditure)|\bcontribution limits?\b|\bmatching funds\b', 'campaign-finance'),
    (r'\bVoting Rights Act\b', 'voting'),
    (r'\bpublic forum\b', 'public-forum'),
    (r'\bcommercial speech\b', 'commercial-speech'),
    (r'\btrue threats?\b|\bincitement\b', 'incitement'),
    (r'\bministerial exception\b', 'ministerial-exception'),
    (r'\bregulatory taking', 'regulatory-takings'),
]


# U.S. Code sections named in a split's question or sides ("28 U.S.C. § 2254(d)"), and a few sections so well known that
# opinions name them without the title ("§ 1983", "§ 2255"). Subsections are dropped: the section page is the target.
RX_USC = re.compile(r'\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?\s*(?:§§?|[Ss]ec(?:tion|s?\.)?)\s*(\d+[a-zA-Z]?(?:-\d+[a-zA-Z]?)?)')
RX_BARE = re.compile(r'(?:§|\b[Ss]ection)\s*(\d+[A-Z]?)(?=[\s(),.;:\'’]|$)')
BARE = {'1981': '42', '1982': '42', '1983': '42', '1985': '42', '1988': '42', '2241': '28', '2244': '28', '2254': '28',
        '2255': '28', '1291': '28', '1292': '28', '1331': '28', '1332': '28', '1367': '28', '1441': '28', '1446': '28',
        '1447': '28', '1915': '28', '1915A': '28', '922': '18', '924': '18', '1326': '8', '3553': '18', '3582': '18',
        '3583': '18', '2250': '18'}


def usc_secs(t):
    out = []
    for m in RX_USC.finditer(t):
        k = f'{int(m.group(1))}/{m.group(2)}'
        if k not in out:
            out.append(k)
    titled = {k.split('/')[1] for k in out}
    for m in RX_BARE.finditer(t):
        if re.search(r'(?:U\.?S\.?C\.?A?|U\.S\.S\.G\.|C\.F\.R\.|Stat\.|Rule|Act|Code)\s*$', t[max(0, m.start() - 14):m.start()]):
            continue                            # a section of another code or act, or one with its title already read
        n = m.group(1)
        if n in BARE and n not in titled:
            k = f'{BARE[n]}/{n}'
            if k not in out:
                out.append(k)
    return out


def norm(t):
    return t.replace('\u2019', "'").replace('\u00a0', ' ')


def match(x, crosswalk):
    """[clauses], [doctrines], [(what, phrase)] for one split."""
    t = norm(' '.join([x['q']] + [s['p'] for s in x['sides']]))
    cl, why = [], []

    def add(c, m):
        if c not in cl:
            cl.append(c)
            why.append((c, m.group(0)))
    for pat, slug in CLAUSES:
        m = re.search(pat, t, I)
        if m:
            add(slug, m)
    for key, (pat, sub) in AMEND.items():
        m = re.search(pat, t, I)
        if not m:
            continue
        hits = [s for p, s in sub if re.search(p, t, I)]
        slugs = [s for s in hits if s]
        if not slugs and None in hits:
            continue                            # religion under the First Amendment: the Establishment/Free Exercise rules decide
        if not slugs:
            slugs = [key]
        for s in slugs:
            add(s, m)
    # a bare "due process" names its clause only when the text or the decisions settle which
    m = re.search(r'\bdue process\b', t, I)
    if m and 'due-process-5' not in cl and 'due-process-14' not in cl:
        k = set(x.get('k', []))
        fed = re.search(r'\bFifth Amendment\b|\bfederal\b|§\s*22(?:41|55)\b|U\.S\.S\.G|Sentencing Guidelines|U\.S\.C\.|\bimmigra|\balien|\bdeport|\bremoval\b', t, I)
        st = re.search(r'\bFourteenth Amendment\b|\bstates?\b|\bstate court|\bcounty\b|\bmunicipal|\bcity\b|\bpublic universit', t, I)
        if fed and not st or not fed and not st and 'am5' in k and 'am14s1' not in k:
            add('due-process-5', m)
        elif st and not fed or not fed and not st and 'am14s1' in k and 'am5' not in k:
            add('due-process-14', m)
    # a general key is dropped when a clause under it was found
    cl = [c for c in cl if not (c in crosswalk['u'] and any(o in crosswalk['u'][c] for o in cl))]
    ds = []
    for c in cl:
        if MAIN.get(c) and MAIN[c] not in ds:
            ds.append(MAIN[c])
    for pat, d in DOCTRINES:
        m = re.search(pat, t, I)
        if m and d not in ds:
            ds.append(d)
            why.append(('d:' + d, m.group(0)))
    return cl, ds, why


def drop_parents(ds, parent):
    """A narrower doctrine says more than its parent: list Bivens, not Bivens and its parent too."""
    return [d for d in ds if not any(parent.get(o) == d for o in ds)]


def split_precedents(splits):
    """Read each relevant circuit/year once. Keep only citations of decisions listed in ds."""
    shards = defaultdict(set)
    for x in splits:
        if x['kind'] in ('constitutional', 'procedural'):
            for i, court, date, *_ in x['ds']:
                shards[f'{court}-{date[:4]}'].add(i)
    index = {}
    for key, ids in shards.items():
        path = Path(DATA, 'circuit-index', key + '.js')
        # window.CIRCUIT_IX=window.CIRCUIT_IX||{};window.CIRCUIT_IX["ca1-2020"]=[...];
        records = json.loads(path.read_text(encoding='utf-8').split('=', 2)[2].strip().rstrip(';'))
        for r in records:
            if r['i'] in ids:
                index[r['i']] = r['sc']
    return index


def citation_candidates(x, direct, index, leading):
    hits = defaultdict(set)
    for i, *_ in x['ds']:
        for case in index.get(i, ()):
            for doctrine in leading.get(case, ()):
                if doctrine not in direct:
                    hits[doctrine].add(case)
    return {d: sorted(keys) for d, keys in sorted(hits.items()) if len(keys) >= 2}


def build(sample=False, candidates=False):
    S = load('splits')['s']
    X = load('clause-xwalk')
    DOC = load('doctrines')['d']
    dids = {d['id'] for d in DOC}
    parent = {d['id']: d.get('parent') for d in DOC}
    leading = defaultdict(set)
    for d in DOC:
        for case, source in d['cases']:
            if source & 1:  # curated cases only (build_doctrines.py)
                leading[case].add(d['id'])
    index = split_precedents(S)
    reviewed = json.loads(Path(ROOT, 'data', 'split_citations.json').read_text(encoding='utf-8'))
    cited = {}
    cur = json.load(open(os.path.join(ROOT, 'data', 'pending_doctrines.json'), encoding='utf-8')).get('splits', {})
    for c in list(MAIN) + [s for _, s in CLAUSES] + [s for _, (_, sub) in AMEND.items() for _, s in sub if s]:
        assert c in X['c'], 'unknown clause ' + c
    for d in list(MAIN.values()) + [d for _, d in DOCTRINES]:
        assert d in dids, 'unknown doctrine ' + d
    # the major federal statutes (#/statutes) by popular name, each with the Code section its page leads with
    ST = [(a['id'], a['n'], re.compile(a['rx']), re.search(r'uscode/(\d+a?)/(\w+)', (a.get('link') or {}).get('url', '')))
          for a in load('statutes')['statutes'] if a.get('rx')]
    acts = {}
    out, n_c, n_d, n_u = {}, 0, 0, 0
    for x in S:
        cl, ds, why = match(x, X)
        t = norm(' '.join([x['q']] + [sd['p'] for sd in x['sides']]))
        secs = usc_secs(t)
        why += [('usc ' + k, '') for k in secs]
        hits = [(aid, an, lead, m) for aid, an, rx, lead in ST for m in [rx.search(t)] if m]
        # "Communications Act" inside "Stored Communications Act" is the longer name's match only
        hits = [h for h in hits if not any(o is not h and o[3].start() <= h[3].start() and h[3].end() <= o[3].end()
                                           and (o[3].end() - o[3].start()) > (h[3].end() - h[3].start()) for o in hits)]
        act = []
        for aid, an, lead, m in hits:
            act.append(aid)
            acts[aid] = [an, f'{lead.group(1)}/{lead.group(2)}' if lead else '']
            why.append(('act ' + aid, m.group(0)))
        for d in (cur.get(x['id']) or {}).get('d', []):
            if d in dids and d not in ds:
                ds.append(d)
                why.append(('d:' + d, 'curated (data/pending_doctrines.json)'))
        ds = drop_parents(ds, parent)
        if x['kind'] in ('constitutional', 'procedural'):
            proposals = citation_candidates(x, ds, index, leading)
            if candidates and proposals:
                print(x['q'], *(sd['p'] for sd in x['sides']), json.dumps({x['id']: proposals}), sep='\n')
            # Recheck each reviewed precedent on every rebuild. Never substitute new evidence silently.
            for d, cases in reviewed.get(x['id'], {}).items():
                if len(set(cases)) >= 2 and set(cases) <= set(proposals.get(d, [])):
                    cited.setdefault(x['id'], {})[d] = cases
                    why.append(('d:' + d, 'cites ' + ', '.join(cases)))
        if cl or ds or secs or act or x['id'] in cited:
            n_u += bool(secs or act)
            score = ' to '.join(str(len(sd['c'])) for sd in x['sides'] if sd['c'])
            out[x['id']] = [cl, ds, x['q'], score, x.get('d', ''), 1 if x['sc'] else 0, secs, act]
            n_c += bool(cl)
            n_d += bool(ds or x['id'] in cited)
            if sample:
                print(f'{x["id"]} [{x["kind"]}] {x["q"][:150]}\n    clauses {cl} doctrines {ds} usc {secs} acts {act}\n    ' + '; '.join(f'{a} <- "{b}"' for a, b in why))
    doc = {'v': 1, 'built': time.strftime('%Y-%m-%d'),
           'src': 'Question, sides and curated tags. Separate suggestions from reviewed citations to leading cases.',
           's': out, 'acts': acts, 'cited': cited}
    print(f'{len(cited)} splits with citation suggestions, {sum(not out[i][1] for i in cited)} newly tagged')
    for i, tags in reviewed.items():
        if tags != cited.get(i):
            print(f'Recheck stale citation evidence for {i}', file=sys.stderr)
    print(f'split-links: {len(out)} of {len(S)} splits linked; {n_c} to a clause, {n_d} to a doctrine, {n_u} to the U.S. Code '
          f'({sum(len(r[6]) for r in out.values())} section links, {len(acts)} Acts)')
    return doc


def main():
    if '--candidates' in sys.argv:
        build(candidates=True)
        return
    doc = build('--sample' in sys.argv)
    s = 'window.SPLIT_LINKS=' + json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + ';'
    with open(os.path.join(DATA, 'split-links.js'), 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    print(f'wrote docs/data/split-links.js ({len(s.encode("utf-8")) / 1024:.1f} KB)')


if __name__ == '__main__':
    main()
