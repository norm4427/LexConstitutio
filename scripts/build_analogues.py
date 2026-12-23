"""Historical analogue finder (#/analogues): the early enactments in the site's library sorted by subject, for the
history-and-tradition tests of New York State Rifle & Pistol Ass'n v. Bruen and the cases that borrow its method.

Sources (all already on the site, all public domain):
  docs/data/library-statutes.js   the 461 acts of the First through Fifth Congresses (1789-1799), Statutes at Large vol. 1
                                  as transcribed on Wikisource
  docs/data/library-documents.js  three earlier enactments in the founding-documents shelf: the English Bill of Rights
                                  (1689), the Virginia Statute for Religious Freedom (1786) and the Northwest Ordinance (1787)
  docs/data/corner.js             Originalist's Corner passages that quote an early statute (their topic is shown on the act)
  docs/data/caseindex.js          case ids for the leading cases named in each subject note

How an act is sorted: each subject has a pattern; a section (paragraph) of the act that matches it counts as a hit, and
the act is listed under the subject when its title matches the subject's title pattern or enough sections hit (MIN).
These are keyword rules, not a reading of the law: the page says so and links every hit to its paragraph in the reader.

Excerpts: each hit shows a short excerpt cut from the paragraph at word boundaries. The build checks every excerpt
word for word against the source paragraph and stops on any miss, so nothing on the page differs from the library text.

The subject notes (what the subject is and which cases used such history) were written by Claude and are labelled AI on
the page. Duke's Repository of Historical Gun Laws is linked, never copied: the page names the Duke subject to search.

Output: docs/data/analogues.js (window.ANALOGUES, one line) and docs/data/analogues/<subject>.js (the excerpts).  Run from the repo root:  python scripts/build_analogues.py
"""
import datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(DATA, 'analogues.js')
SUBDIR = os.path.join(DATA, 'analogues')

DUKE = 'https://firearmslaw.duke.edu/repository-of-historical-gun-laws'
DUKE_SEARCH = DUKE + '/advanced-search'

# the library documents that are enactments (the rest are constitutions, letters and resolutions)
DOC_ENACTMENTS = {'engbill': 'Act of Parliament', 'vsrf': 'Virginia statute', 'northwest': 'Confederation Congress ordinance'}

R = lambda s: re.compile(s, re.I)

# id, name, group, pattern for a section, pattern for the title (or None), sections needed without a title match,
# clauses [(id, name)], Corner topics, Duke subjects, leading cases [(short name, citation as the site's case index gives it)], note (Claude, AI)
SUBJECTS = [
 dict(id='militia', name='Militia and the call to arms', group='rights',
      rx=R(r'\bmilitia\b|\bmuskets?\b|\bfirelocks?\b|\bbayonets?\b|\bcartridge|\bpowder-horn|\brifles?\b|\bknapsack'),
      title=R(r'militia'), min=1,
      clauses=[('second-amendment', 'Second Amendment'), ('militia', 'Militia Clauses'), ('organizing-militia', 'Militia Organization Clause')],
      corner=['arms', 'war'], duke=['Militia Regulations'],
      cases=[('District of Columbia v. Heller', '554 U.S. 570'), ('New York State Rifle & Pistol Ass’n v. Bruen', '142 S. Ct. 2111')],
      note='Who had to serve in the militia, what arms each man had to own and keep, and when the militia could be called out. '
           'The Militia Act of 1792 is often cited for the arms ordinary citizens were expected to own in the founding era.'),
 dict(id='arms', name='Arms, ammunition and military stores', group='rights',
      rx=R(r'\bgun-?powder\b(?! or gomee)|\bfire-?arms?\b|\bmuskets?\b|(?-i:\bcannon\b)|\bordnance\b|\bammunition\b|\bmilitary stores\b|\bsalt-?petre|\bsmall arms\b|(?<!at )(?<!at-)\barms(?! of the)(?:,| and| or)'),
      title=R(r'arms|powder|ordnance|arsenal|magazine'), min=1,
      clauses=[('second-amendment', 'Second Amendment')], corner=['arms'],
      duke=['Purchase or Sale of Weapons', 'Manufacture, Inspection, or Repair of Weapons', 'Taxation', 'Storage'],
      cases=[('New York State Rifle & Pistol Ass’n v. Bruen', '142 S. Ct. 2111'), ('United States v. Rahimi', '144 S. Ct. 1889')],
      note='Laws on buying, importing, exporting, taxing and storing arms and gunpowder. '
           'Bruen and Rahimi ask whether a modern gun law is relevantly similar to such historical regulation in why and how it burdens the right.'),
 dict(id='dangerous', name='Aliens, enemies and people treated as dangerous', group='rights',
      rx=R(r'\baliens?\b|\bnaturaliz|\bnatives?,? citizens?,? denizens?|\bdangerous to the peace\b'),
      title=R(r'alien|naturaliz|enem'), min=1,
      clauses=[('naturalization-bankruptcy', 'Naturalization Clause'), ('second-amendment', 'Second Amendment'), ('due-process-5', 'Due Process Clause (Fifth Amendment)')],
      corner=['citizenship', 'war'], duke=['Felons, Foreigners and Others Deemed Dangerous By the State'],
      cases=[('United States v. Rahimi', '144 S. Ct. 1889')],
      note='Naturalization, the Alien and Alien Enemies Acts of 1798 and other laws that singled out people the government treated as a threat. '
           'Disarmament cases after Rahimi look for founding-era laws that restrained people judged dangerous.'),
 dict(id='peace', name='Keeping the peace and sureties for good behaviour', group='rights',
      rx=R(r'\bsureties?\b[^.;]{0,40}\b(?:peace|good behaviou?r)|\bsecurity of the peace\b|\bkeep(?:ing)? the peace\b|\bbreach(?:es)? of the peace\b|\bgood behaviou?r of such\b|\bgood behaviou?r during (?:his|their) residence'),
      title=None, min=1,
      clauses=[('second-amendment', 'Second Amendment'), ('eighth-amendment', 'Eighth Amendment')], corner=['punishment', 'criminal-process'],
      duke=['Felons, Foreigners and Others Deemed Dangerous By the State'],
      cases=[('United States v. Rahimi', '144 S. Ct. 1889')],
      note='Recognizances, sureties for good behaviour and keeping the peace. '
           'Rahimi relied on the surety and going-armed laws as the historical tradition behind disarming a person found to be a credible threat.'),
 dict(id='crimes', name='Crimes and punishments', group='rights',
      rx=R(r'\bfelon(?:y|ies|ious)\b|\bpira(?:cy|cies|tes?)\b|\btreason\b|\bmurder|\brobbery\b|\bstripes\b|\bwhipp|\bpillory\b|\bsuffer death\b|\bpunished with death\b|\bbenefit of clergy\b|\bcounterfeit|\bforge(?:d|ry|ries)?\b|\bperjury\b|\bmisdemeanou?r'),
      title=R(r'crimes|punish'), min=1,
      clauses=[('eighth-amendment', 'Eighth Amendment'), ('define-punish', 'Define and Punish Clause'), ('treason', 'Treason Clause'), ('counterfeiting', 'Counterfeiting Clause'), ('attainder-ex-post-facto', 'Bills of Attainder and Ex Post Facto Laws')],
      corner=['punishment', 'criminal-process'], duke=['Sentence Enhancement for Use of Weapon'],
      cases=[('Harmelin v. Michigan', '501 U.S. 957'), ('Kennedy v. Louisiana', '554 U.S. 407')],
      note='The federal crimes and their punishments: death, whipping, the pillory, fines and forfeiture. '
           'The Crimes Act of 1790 is the usual starting point for what the first Congress thought a fit punishment.'),
 dict(id='speech', name='Speech, the press and sedition', group='rights',
      rx=R(r'\bseditious\b|\bsedition\b|\bscandalous\b|\bmalicious writings?\b|\bunlawfully combine\b|\bfreedom of (?:speech|the press)\b|\bliberty of the press\b'),
      title=R(r'sedition|libel'), min=1,
      clauses=[('free-speech', 'Free Speech Clause'), ('free-press', 'Free Press Clause'), ('assembly-petition', 'Assembly, Petition and Association')],
      corner=['speech-press'], duke=[],
      cases=[('New York Times Co. v. Sullivan', '376 U.S. 254')],
      note='The Sedition Act of 1798 and other laws touching speech and the press. '
           'In New York Times v. Sullivan the Court treated the Sedition Act as long since condemned by history.'),
 dict(id='religion', name='Religion, chaplains and conscience', group='rights',
      rx=R(r'\bchaplains?\b|\breligio|\bdivine (?:service|worship)\b|\bworship\b|\bclergy(?:man|men)\b|\bministers? of the gospel\b|\bconscientious|\bscrupl|\bquakers?\b|\bgospel\b|\bheathen'),
      title=R(r'chaplain|religio'), min=1,
      clauses=[('establishment', 'Establishment Clause'), ('free-exercise', 'Free Exercise Clause'), ('religious-test', 'No Religious Test Clause')],
      corner=['religion'], duke=[],
      cases=[('Marsh v. Chambers', '463 U.S. 783'), ('Town of Greece v. Galloway', '572 U.S. 565'), ('Kennedy v. Bremerton School District', '142 S. Ct. 2407')],
      note='Chaplains, religious freedom and accommodation of conscience. '
           'Marsh, Town of Greece and Kennedy v. Bremerton read the Establishment Clause in light of historical practice, starting with the first Congress’s paid chaplains.'),
 dict(id='search', name='Searches, seizures and warrants', group='rights',
      rx=R(r'\bsearch(?:ed|es|ing)?\b|\bseiz(?:e|ed|ure|ures|ing)\b|\bsearch[- ]warrants?\b|\bby warrant\b|\bwarrants? (?:of arrest|to (?:search|apprehend|arrest|enter))\b|\bbreak open\b|\benter (?:on board|any (?:ship|vessel|house|store|building|dwelling))\b|\bgo on board\b'),
      title=None, min=2,
      clauses=[('fourth-amendment', 'Fourth Amendment')], corner=['search'], duke=[],
      cases=[('Boyd v. United States', '116 U.S. 616'), ('Carroll v. United States', '267 U.S. 132')],
      note='Customs officers’ powers to board, search and seize, and the warrants the first Congresses required. '
           'Boyd and Carroll looked to the 1789 and 1790 collection acts to read the Fourth Amendment.'),
 dict(id='juries', name='Juries, trials and bail', group='rights',
      rx=R(r'\bjur(?:y|ies|ors?)\b|\bvenire\b|\bhabeas corpus\b|\bbail(?:able|ed)?\b|\btrials?\b|\bindictments?\b|\bpresentments?\b'),
      title=R(r'jur(?:y|ies|ors)|trial'), min=1,
      clauses=[('seventh-amendment', 'Seventh Amendment (Civil Jury)'), ('criminal-jury-venue', 'Criminal Jury and Venue Clause'), ('sixth-trial', 'Speedy and Public Trial by Jury'), ('grand-jury', 'Grand Jury Clause'), ('habeas', 'Suspension Clause (Habeas Corpus)')],
      corner=['jury', 'criminal-process', 'habeas'], duke=[],
      cases=[('SEC v. Jarkesy', '144 S. Ct. 2117'), ('Ramos v. Louisiana', '140 S. Ct. 1390')],
      note='How juries were chosen, which cases went to trial, bail and habeas corpus. '
           'Jarkesy and Ramos turned on what the jury right meant when it was adopted, and these acts show how the first Congresses used juries.'),
 dict(id='slavery', name='Slavery, the slave trade and fugitives', group='rights',
      rx=R(r'\bslaves?\b|\bslave trade\b|\bfugitives?\b|\bheld to (?:service|labou?r)\b|\bescape from (?:service|labou?r)\b|\bpersons? of colou?r\b|\bnegro|\bmulatto'),
      title=R(r'slave|fugitive'), min=1,
      clauses=[('fugitive-slave', 'Fugitive Slave Clause'), ('migration-importation', 'Migration or Importation Clause (Slave Trade)'), ('thirteenth-amendment', 'Thirteenth Amendment')],
      corner=['slavery'], duke=['Race and Slavery Based'], cases=[],
      note='The Fugitive Slave Act of 1793, the slave trade acts and laws that drew lines by race. '
           'Courts asked to rely on a historical tradition must also face the laws in it that the Reconstruction Amendments repudiated.'),
 dict(id='indians', name='Indian affairs and trade', group='rights',
      rx=R(r'\bindians?\b|\btribes?\b'), title=R(r'indian'), min=1,
      clauses=[('commerce', 'Commerce Clause'), ('treaty', 'Treaty Clause')], corner=['indians'], duke=[],
      cases=[('Haaland v. Brackeen', '599 U.S. 255')],
      note='The trade and intercourse acts, licensed trade with the tribes and treaties. '
           'Haaland v. Brackeen debated how far these first acts show Congress’s power over Indian affairs.'),
 dict(id='officers', name='Offices, appointments and removal', group='powers',
      rx=R(r'\bremov(?:e|ed|al)\b|\bappointed by the President\b|\badvice and consent\b|\bprincipal officer\b|\battorney general\b|\bsecretary (?:for|of) the department\b'),
      title=R(r'department|attorney general'), min=2,
      clauses=[('appointments', 'Appointments Clause'), ('executive-vesting', 'Executive Vesting Clause'), ('take-care', 'Take Care Clause')],
      corner=['removal-appointments', 'executive'], duke=[],
      cases=[('Myers v. United States', '272 U.S. 52'), ('Seila Law LLC v. CFPB', '140 S. Ct. 2183')],
      note='The executive departments of 1789 and the officers Congress created, appointed and allowed to be removed. '
           'Myers and Seila Law built on the Decision of 1789, the debate behind the acts setting up the departments of Foreign Affairs, War and the Treasury.'),
 dict(id='courts', name='Federal courts and jurisdiction', group='powers',
      rx=R(r'\b(?:district|circuit|supreme) courts?\b|\bjurisdiction\b|\bjudges?\b|\bjustices of the supreme court\b|\bmarshals?\b'),
      title=R(r'judicia|court|judges?\b'), min=3,
      clauses=[('judicial-vesting', 'Judicial Vesting Clause'), ('inferior-tribunals', 'Inferior Tribunals Clause'), ('original-jurisdiction', 'Original and Appellate Jurisdiction'), ('cases-controversies', 'Cases or Controversies (Justiciability)')],
      corner=['judicial-review'], duke=[], cases=[('Marbury v. Madison', '5 U.S. 137')],
      note='The Judiciary Act of 1789 and the acts that set the federal courts’ jurisdiction, sessions and officers. '
           'Courts cite these acts for what judicial power the first Congress understood Article III to allow.'),
 dict(id='elections', name='Congress, elections and the census', group='powers',
      rx=R(r'\bcensus\b|\benumerat|\bapportion(?:ed|ment)?\b[^.;]{0,30}\b(?:representatives|several states)\b|\belectors\b|\belection of (?:a )?(?:president|senators|representatives)\b|\bcompensation of the (?:members|senators)'),
      title=R(r'census|enumerat|apportion|elector|election|compensation of the members'), min=1,
      clauses=[('apportionment', 'Apportionment and the Three-Fifths Clause'), ('elections-clause', 'Elections Clause'), ('electors-appointment', 'Electors Clause')],
      corner=['elections'], duke=[], cases=[('Utah v. Evans', '536 U.S. 452')],
      note='The first census, the apportionment of Representatives and the choosing of presidential electors. '
           'Census cases look to the 1790 enumeration act for what the Constitution’s actual enumeration required.'),
 dict(id='war', name='Army, navy and war', group='powers',
      rx=R(r'\barmy\b|\bnavy\b|\bnaval\b|\bfrigates?\b|\btroops\b|\bsoldiers?\b|\bmilitary establishment\b|\bships? of war\b|\bmarine corps\b|\bletters? of marque\b|\breprisal|\bprivateers?\b|\binsurrection|\binvasions?\b'),
      title=R(r'army|navy|naval|military|troops|war\b|frigate|marine|defence|protection of the frontiers|insurrection'), min=1,
      clauses=[('war-powers', 'War Powers Clause'), ('raise-armies', 'Army Clause'), ('navy-clause', 'Navy Clause'), ('commander-in-chief', 'Commander in Chief Clause')],
      corner=['war'], duke=[], cases=[('Bas v. Tingy', '4 U.S. 37')],
      note='The army, the new navy, the Quasi-War with France and the calling out of force against insurrection. '
           'Cases on the war powers return to how the 1790s Congresses authorized limited hostilities.'),
 dict(id='taxes', name='Taxes, duties and spending', group='powers',
      rx=R(r'\bdut(?:y|ies) (?:on|upon)\b|\bduties (?:of|on) (?:impost|tonnage|imports)\b|\bduties (?:imposed|laid|payable)\b|\bper centum ad valorem\b|\btax(?:es|ed)?\b|\bexcise\b|\bimposts?\b|\btonnage\b|\bappropriat'),
      title=R(r'dut(?:y|ies)|\btax|excise|impost|tonnage|appropriat|revenue|supplies'), min=3,
      clauses=[('taxing-spending', 'Taxing and Spending Clause'), ('direct-taxes', 'Direct Tax Clause'), ('appropriations', 'Appropriations Clause'), ('export-clause', 'Export Clause')],
      corner=['taxing'], duke=['Taxation'], cases=[('Hylton v. United States', '3 U.S. 171'), ('CFPB v. Community Financial Services Ass’n', '601 U.S. 416')],
      note='Customs duties, excises (including the whiskey tax), the direct tax of 1798 and the appropriation acts. '
           'The CFPB funding case of 2024 read the Appropriations Clause through these first appropriations.'),
 dict(id='commerce', name='Trade, navigation and shipping', group='powers',
      rx=R(r'\bnavigation\b|\bcoasting\b|\bvessels?\b|\bseamen\b|\bmariners\b|\bembargo|\blight-?houses?\b|\bbeacons?\b|\bbuoys?\b|\bpilots?\b'),
      title=R(r'navigation|coasting|vessels|ships|seamen|commerce|trade|light-?house|embargo|intercourse'), min=3,
      clauses=[('commerce', 'Commerce Clause'), ('port-preference', 'Port Preference Clause'), ('import-export', 'Import-Export Clause')],
      corner=['commerce'], duke=['Transportation'], cases=[('Gibbons v. Ogden', '22 U.S. 1')],
      note='Ship registration, the coasting trade, seamen, lighthouses and embargoes. '
           'Gibbons v. Ogden relied on the coasting acts and treated navigation as part of commerce.'),
 dict(id='money', name='Money, banks and the public debt', group='powers',
      rx=R(r'\bbank of the united states\b|\bthe bank\b|\bmint\b|\bcoins?\b|\bcoinage\b|\bpublic debt\b|\bloans?\b|\bbills of credit\b|\bfunded debt\b'),
      title=R(r'bank|mint|coin|debt|loan|money|sinking fund'), min=2,
      clauses=[('coinage', 'Coinage Clause'), ('borrowing', 'Borrowing Clause'), ('necessary-proper', 'Necessary and Proper Clause'), ('debts-engagements', 'Debts and Engagements Clause')],
      corner=['money', 'necessary-proper'], duke=[], cases=[('McCulloch v. Maryland', '17 U.S. 316')],
      note='The Bank of the United States, the Mint, coinage and the funding of the Revolutionary debt. '
           'McCulloch v. Maryland leaned on the first Congress’s choice to charter a bank.'),
 dict(id='post', name='Post office and post roads', group='powers',
      rx=R(r'\bpost-?offices?\b|\bpost-?roads?\b|\bthe mails?\b|\bpostmasters?\b'),
      title=R(r'post-?office|post-?roads?'), min=2,
      clauses=[('post-office', 'Postal Clause')], corner=[], duke=[], cases=[],
      note='The post office, its routes and its officers. Early postal acts are cited for how broadly Congress read its power over post roads.'),
 dict(id='ip', name='Patents and copyrights', group='powers',
      rx=R(r'\bpatentees?\b|\bpatents? (?:may|shall) be granted\b|\bpatent rights?\b|\buseful arts\b|\binvent(?:ion|ions|or|ors)\b|\bcopy-?rights?\b|\bauthors and proprietors\b'),
      title=R(r'patent|copy-?right|useful arts|learning'), min=1,
      clauses=[('copyright-patent', 'Copyright and Patent Clause')], corner=['bankruptcy-ip'], duke=[],
      cases=[('Eldred v. Ashcroft', '537 U.S. 186')],
      note='The Patent Act of 1790 and the Copyright Act of 1790. '
           'Eldred v. Ashcroft and other cases read the Copyright and Patent Clause through what these acts protected and for how long.'),
 dict(id='territories', name='Territories, lands and new states', group='powers',
      rx=R(r'\bterritor(?:y|ies)\b|\bwestern lands\b|\blands of the united states\b|\bnew states?\b|\badmi(?:tted|ssion) (?:of|into)\b|\bseat of (?:the )?government\b|\bdistrict of columbia\b'),
      title=R(r'territor|lands|admission|admitted|seat of (?:the )?government|new state'), min=1,
      clauses=[('property-clause', 'Territory and Property Clause'), ('admissions-clause', 'Admissions (New States) Clause'), ('enclave-clause', 'Seat of Government and Enclave Clause')],
      corner=['territories'], duke=[], cases=[],
      note='Governing the territories, selling public lands, admitting Vermont, Kentucky and Tennessee and fixing the seat of government.'),
 dict(id='health', name='Public health and quarantine', group='powers',
      rx=R(r'\bquarantine|\bhealth laws?\b|\binfectious\b|\bcontagious\b|\bpestilen|\bsick (?:and|or) disabled\b'),
      title=R(r'quarantine|health|sick'), min=1,
      clauses=[('commerce', 'Commerce Clause'), ('tenth-amendment', 'Tenth Amendment')], corner=['federalism'], duke=[],
      cases=[('Gibbons v. Ogden', '22 U.S. 1')],
      note='Quarantine and the care of sick seamen. The 1796 and 1799 quarantine acts had federal officers aid the states’ health laws rather than replace them, as Gibbons v. Ogden noted.'),
]
GROUPS = [('rights', 'Rights'), ('powers', 'Government and its powers')]
MAX_HITS = 3        # excerpts kept per act and subject
WIN = 170           # excerpt length, roughly


def load_js(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


NOTE = re.compile(r'\b\d+ (?:Wheat|Peters|Pet|Cranch|Dall|How|Cond\. Rep)\.?,? \d|\bIbid\.')
SEC = re.compile(r'^\s*(?:Sec(?:t\.?|tion)?\.?|§)\s*([0-9IVXLCivxlc]+)\b')


def sec_label(p):
    m = SEC.match(p)
    return ('Sec. ' + m.group(1)) if m else ''


def excerpt(p, start, end):
    """about WIN characters of p around [start, end), cut at word boundaries, with … where text was cut"""
    a = max(0, start - WIN // 3)
    b = min(len(p), max(end, a + WIN))
    if a > 0:
        sp = p.find(' ', a)
        a = sp + 1 if 0 <= sp < start else a
    if b < len(p):
        sp = p.rfind(' ', end, b)
        b = sp if sp > end else b
    core = p[a:b].strip()
    if not core or core not in p:
        raise SystemExit(f'excerpt not found verbatim: {core[:80]!r}')
    return ('…' if a > 0 else '') + core + ('…' if b < len(p) else '')


def main():
    statutes = load_js(os.path.join(DATA, 'library-statutes.js'))
    docs = load_js(os.path.join(DATA, 'library-documents.js'))
    corner = load_js(os.path.join(DATA, 'corner.js'))
    cindex = load_js(os.path.join(DATA, 'caseindex.js'))
    topic_name = {t['id']: t['name'] for t in corner['topics']}

    # every enactment as (key, record, paragraphs); key is the statute id or doc:<id>
    acts, texts = {}, {}
    year = 1789
    for s in statutes:     # six acts have no approval date: they sort with the act before them (the list is in session order)
        year = int(s['year']) if s.get('year') else year
        acts[s['id']] = {'t': s['title'], 'c': s['cong'], 's': s['sess'], 'ch': s['chap'], 'd': s.get('date') or '', 'y': year}
        texts[s['id']] = s['paras']
    for d in docs:
        if d['id'] in DOC_ENACTMENTS:
            k = 'doc:' + d['id']
            acts[k] = {'t': d['title'], 'y': int(d['year']), 'k': DOC_ENACTMENTS[d['id']]}
            texts[k] = d['paras']

    # Corner topics that quote each act
    ct = {}
    for tid, srcs in corner['index'].items():
        for pid in srcs.get('statutes', []):
            st = corner['passages'].get(pid, {}).get('st')
            if st in acts:
                ct.setdefault(st, set()).add(tid)
    for k, v in ct.items():
        acts[k]['ct'] = sorted(v)

    by_cite = {}
    for row in cindex['n']:
        if len(row) > 8:      # the other case on a shared page
            continue
        by_cite.setdefault(row[2], (row[0], row[3]))

    out_subjects, hits = [], {}
    used = set()
    for S in SUBJECTS:
        rows = []
        for k, paras in texts.items():
            title = acts[k]['t']
            found = []
            for i, p in enumerate(paras):
                if i == 0 and p.lstrip().lower().startswith('chap') and len(p) < 400:
                    continue        # the chapter heading repeats the title
                if NOTE.search(p):
                    continue        # a later editor's note (case citations), not the act's text
                m = S['rx'].search(p)
                if m:
                    found.append((i, p, m))
            title_hit = bool(S['title'] and S['title'].search(title))
            if not (title_hit or len(found) >= S['min']):
                continue
            if not found and not title_hit:
                continue
            ex = [[i, sec_label(p), excerpt(p, m.start(), m.end())] for i, p, m in found[:MAX_HITS]]
            rows.append([k, len(found), ex])
            used.add(k)
        rows.sort(key=lambda r: (acts[r[0]]['y'], acts[r[0]].get('c', 0), acts[r[0]].get('s', 0), r[0]))
        hits[S['id']] = rows
        cases = []
        for name, cite in S['cases']:
            cid, year = by_cite.get(cite, ('', ''))
            cases.append([name, cite, year, cid])
        out_subjects.append({'id': S['id'], 'name': S['name'], 'g': S['group'], 'n': len(rows),
                             'cl': [list(c) for c in S['clauses']], 'co': [[t, topic_name.get(t, t)] for t in S['corner'] if t in topic_name],
                             'duke': S['duke'], 'cases': cases, 'note': S['note']})
        missing = [c[0] for c in cases if not c[3]]
        if missing:
            print(f"  {S['id']}: no case page for {missing}", file=sys.stderr)

    # verify again, independently of excerpt(): every excerpt, without its ellipses, is in its paragraph
    for sid, rows in hits.items():
        for k, n, ex in rows:
            for i, _, e in ex:
                core = e.strip('…')
                if core not in texts[k][i]:
                    raise SystemExit(f'{sid} {k} para {i}: excerpt not verbatim')

    acts_out = {k: v for k, v in acts.items() if k in used}
    for k in acts_out:
        acts_out[k]['sub'] = [S['id'] for S in SUBJECTS if any(r[0] == k for r in hits[S['id']])]
    # the index lists each subject's acts with their number of matching sections; the excerpts go in one small file per
    # subject (docs/data/analogues/<subject>.js, window.ANALOGUES_<subject>), loaded when that subject is opened
    data = {'v': 1, 'built': datetime.date.today().isoformat(), 'total': len(acts), 'groups': [list(g) for g in GROUPS],
            'duke': DUKE, 'dukeSearch': DUKE_SEARCH, 'subjects': out_subjects, 'acts': acts_out,
            'list': {sid: [[k, n] for k, n, _ in rows] for sid, rows in hits.items()}}
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    open(OUT, 'w', encoding='utf-8', newline='\n').write('window.ANALOGUES=' + dump(data) + ';\n')
    os.makedirs(SUBDIR, exist_ok=True)
    for f in os.listdir(SUBDIR):
        if f.endswith('.js') and f[:-3] not in hits:
            os.remove(os.path.join(SUBDIR, f))      # a subject that was dropped
    size = os.path.getsize(OUT)
    for sid, rows in hits.items():
        path = os.path.join(SUBDIR, sid + '.js')
        open(path, 'w', encoding='utf-8', newline='\n').write(f'window.ANALOGUES_{sid}=' + dump({k: ex for k, _, ex in rows}) + ';\n')
        size += os.path.getsize(path)
    print(f'analogues.js: {len(acts_out)} of {len(acts)} enactments in {len(out_subjects)} subjects, '
          f'{sum(len(r) for r in hits.values())} listings; index {os.path.getsize(OUT) // 1024} KB, all files {size // 1024} KB')
    for S in out_subjects:
        print(f"  {S['id']:12} {S['n']:4}")


if __name__ == '__main__':
    main()
