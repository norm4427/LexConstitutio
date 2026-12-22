"""Map current state constitution provisions to federal counterpart clauses (clause-xwalk.js).

Item 32 (today's text; separate from item 25's 1791 & 1868 counterparts).
Starts with Illinois (1970 Constitution, as amended through the 2022 Workers' Rights amendment),
read from data/state-const/il-1970/con*.txt (official LRB text, public domain).

Uses keyword rules + hand-verified mappings. Every federal slug & key is checked against
docs/data/clause-xwalk.js, and every Illinois section key is checked against
data/state-const/reader-keys.json.

Output:
  docs/data/state-federal-clauses.js   (single-line window.STATE_FED_CLAUSES = {...};)

Usage:
  python scripts/build_state_federal_clauses.py
  python scripts/build_state_federal_clauses.py --check
"""
import collections
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
IL_DIR = os.path.join(ROOT, 'data', 'state-const', 'il-1970')
READER_KEYS = os.path.join(ROOT, 'data', 'state-const', 'reader-keys.json')
OUT_JS = os.path.join(DATA, 'state-federal-clauses.js')

ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV']

# Checked Illinois (1970) -> federal clause slugs (each verified against clause-xwalk.js). The pairs and the notes were
# written by an AI model (Antigravity, Dec 21) and reviewed by another (Claude, Dec 22): the page labels them as such.
# Tuple: (il_key, [federal_slugs], brief comparative note)
IL_HAND_CHECKED = [
    ('I-2', ['due-process-14', 'equal-protection'], 'Combines due process and equal protection in one clause.'),
    ('I-3', ['free-exercise', 'establishment'], 'Protects free exercise and bars compelled attendance or support; prohibits preference for any religion.'),
    ('I-4', ['free-speech', 'free-press'], 'States an affirmative right to speak, write and publish freely, with truth as a defense in libel.'),
    ('I-5', ['assembly-petition'], 'Covers assembly, petitioning for redress, and applying to those invested with government powers.'),
    ('I-6', ['fourth-amendment'], 'Adds explicit protections against invasions of privacy and eavesdropping devices.'),
    ('I-7', ['grand-jury'], 'Allows prosecution by information with a prompt preliminary hearing in place of grand jury indictment.'),
    ('I-8', ['sixth-trial', 'confrontation', 'counsel'], 'Adds explicit protections for face-to-face confrontation and speedy public trial by impartial jury of the county.'),
    ('I-9', ['eighth-amendment', 'habeas'], 'Guarantees bail for most offenses (with listed exceptions) and bars suspending habeas corpus except in rebellion or invasion.'),
    ('I-10', ['self-incrimination', 'double-jeopardy'], 'Bars compelled self-incrimination and placing any person twice in jeopardy for the same offense.'),
    ('I-11', ['eighth-amendment'], 'Requires penalties proportionate to the seriousness of the offense and oriented toward restoring the offender to useful citizenship.'),
    ('I-13', ['seventh-amendment'], 'Preserves the right of trial by jury as heretofore enjoyed.'),
    ('I-15', ['takings'], 'Requires just compensation when private property is taken or damaged for public use, determined by a jury.'),
    ('I-16', ['attainder-ex-post-facto', 'contract-clause'], 'Bars ex post facto laws, contract impairments, and irrevocable grants of special privileges or immunities.'),
    ('I-18', ['equal-protection'], 'Expressly bars denying or abridging equal protection on account of sex.'),
    ('I-21', ['third-amendment'], 'Bars quartering soldiers in peacetime without owner consent, or in war except as provided by law.'),
    ('I-22', ['second-amendment'], 'Qualifies the individual right to keep and bear arms as "Subject only to the police power."'),
    ('I-24', ['ninth-amendment'], 'Retains unenumerated rights of individual citizens.'),
    ('II-1', ['legislative-vesting', 'executive-vesting', 'judicial-vesting'], 'Expressly states separation of powers: legislative, executive and judicial branches are separate.'),
    ('III-1', ['twenty-sixth-amendment'], 'Sets voting qualifications at U.S. citizenship, age 18 or older, and 30 days residence.'),
    ('III-8', ['fifteenth-amendment', 'nineteenth-amendment'], 'Prohibits racial and sex discrimination in voting.'),
    ('IV-1', ['legislative-vesting'], 'Vests legislative power in the General Assembly (Senate and House of Representatives).'),
    ('IV-9', ['presentment'], 'Sets the Governor\'s veto procedure, including amendatory and item/reduction vetoes.'),
    ('IV-12', ['speech-debate'], 'Protects legislators from questioning elsewhere for speech or debate in either house.'),
    ('IV-14', ['impeachment'], 'Gives the House sole power to impeach and the Senate sole power to try impeachments.'),
    ('V-8', ['executive-vesting', 'take-care'], 'Grants supreme executive power and charges the Governor with faithful execution of the laws.'),
    ('V-9', ['appointments'], 'Sets gubernatorial appointment power with Senate advice and consent.'),
    ('V-12', ['pardon'], 'Grants the Governor power to grant reprieves, commutations and pardons for all offenses.'),
    ('VI-1', ['judicial-vesting'], 'Vests judicial power in a Supreme Court, an Appellate Court and Circuit Courts.'),
    ('VIII-2', ['appropriations'], 'Requires appropriations by law before public funds are expended.'),
    ('XII-1', ['militia'], 'Defines state militia membership.'),
    ('XII-4', ['commander-in-chief'], 'Names the Governor commander-in-chief of the state\'s organized militia.'),
    ('XIV-1', ['article-v'], 'Provides for calling a state constitutional convention.'),
    ('XIV-2', ['article-v'], 'Provides for constitutional amendments proposed by the General Assembly.'),
]

# Where the matching words are not at the start of the section, quote from here instead
IL_QUOTE_FROM = {
    'VIII-2': '(b)',   # (a) is the budget; (b) is the appropriations requirement
}

# General keyword rules (for cross-checking and catching any unmapped future state provisions)
KEYWORD_RULES = [
    ('due-process-14', re.compile(r'\bdue process of law\b', re.I)),
    ('equal-protection', re.compile(r'\bequal protection of the laws?\b', re.I)),
    ('free-exercise', re.compile(r'\bfree exercise and enjoyment of religious\b|\bfree exercise of religion\b', re.I)),
    ('establishment', re.compile(r'\bpreference shall be given by law to any religious\b|\bestablishment of religion\b', re.I)),
    ('free-speech', re.compile(r'\bfreely speak\b|\bfreedom of speech\b', re.I)),
    ('free-press', re.compile(r'\bwrite and publish freely\b|\bfreedom of the press\b', re.I)),
    ('assembly-petition', re.compile(r'\bassemble in a peaceable manner\b|\bpetition for redress\b', re.I)),
    ('fourth-amendment', re.compile(r'\bunreasonable searches\b|\bsearch(?:es)? and seizures?\b', re.I)),
    ('grand-jury', re.compile(r'\bindictment of a grand jury\b|\bgrand jury\b', re.I)),
    ('self-incrimination', re.compile(r'\bcompelled in any criminal case to give evidence against himself\b|\bself-incrimination\b', re.I)),
    ('double-jeopardy', re.compile(r'\btwice put in jeopardy\b|\bdouble jeopardy\b', re.I)),
    # the Suspension Clause, not a court's jurisdiction over habeas cases (IL Art. VI, § 4)
    ('habeas', re.compile(r'\bhabeas corpus shall not be suspended\b|\bprivilege of the writ of habeas corpus\b', re.I)),
    ('takings', re.compile(r'\btaken (?:or damaged )?for public use without just compensation\b|\beminent domain\b', re.I)),
    ('contract-clause', re.compile(r'\bimpairing the obligation of contracts\b', re.I)),
    ('attainder-ex-post-facto', re.compile(r'\bex post facto law\b|\bbill of attainder\b', re.I)),
    ('third-amendment', re.compile(r'\bquarter(?:ed)? in (?:a|any) house without the consent\b', re.I)),
    ('second-amendment', re.compile(r'\bright .*?to keep and bear arms\b', re.I)),
    ('ninth-amendment', re.compile(r'\bdeny or disparage others retained\b', re.I)),
    ('speech-debate', re.compile(r'\bspeech or debate in either house\b', re.I)),
    ('impeachment', re.compile(r'\bsole power of impeachment\b|\bpower to try all impeachments\b', re.I)),
    ('pardon', re.compile(r'\bgrant reprieves, commutations,? and pardons\b', re.I)),
    ('commander-in-chief', re.compile(r'\bcommander-in-chief of the\b', re.I)),
]


def load_js(rel):
    s = open(os.path.join(DATA, rel), encoding='utf-8').read().strip()
    m = re.match(r'^window\.\w+\s*=\s*', s)
    return json.loads(s[m.end():].rstrip(';'))


def parse_il_sections():
    """Parse data/state-const/il-1970/con1.txt..con14.txt into { 'I-2': (title, text) }."""
    secs = {}
    for art in range(1, 15):
        p = os.path.join(IL_DIR, f'con{art}.txt')
        if not os.path.exists(p):
            continue
        raw = open(p, encoding='utf-8').read()
        raw = re.sub(r'\s+', ' ', raw).strip()
        starts = list(re.finditer(r'SECTION\s+(\d+(?:\.\d+)?)\.\s+', raw))
        for i, m in enumerate(starts):
            snum = m.group(1)
            body_start = m.end()
            body_end = starts[i + 1].start() if i + 1 < len(starts) else len(raw)
            chunk = raw[body_start:body_end].strip()
            # Drop trailing "(Source: ...)"
            chunk = re.sub(r'\s*\(Source:[^)]*\)\s*$', '', chunk).strip()
            # Split ALL-CAPS title from body text
            tm = re.match(r'^([A-Z][A-Z0-9 ,.\'\-()/&]+?)(?=\s+(?:\([a-z0-9]+\)|[A-Z][a-z]))\s*(.*)$', chunk)
            if tm:
                title = tm.group(1).strip().title()
                # Fix common title-case quirks
                for bad, good in [("'" + 'S', "'s"), (' Of ', ' of '), (' And ', ' and '), (' To ', ' to '),
                                  (' For ', ' for '), (' In ', ' in '), (' On ', ' on '), (' By ', ' by '),
                                  (' Or ', ' or '), (' The ', ' the '), (' As ', ' as '), (' At ', ' at '),
                                  (' From ', ' from '), (' After ', ' after '), (' Against ', ' against ')]:
                    title = title.replace(bad, good)
                body = tm.group(2).strip()
            else:
                title = f'Section {snum}'
                body = chunk
            key = f'{ROMAN[art]}-{snum}'
            secs[key] = (title, body)
    return secs


def excerpt(text, limit=320):
    t = re.sub(r'\s+', ' ', (text or '')).strip()
    if len(t) <= limit:
        return t
    # Prefer ending on a sentence boundary within limit
    sent = re.search(r'^(.{80,' + str(limit) + r'}[.!?])(?:\s|$)', t)
    if sent:
        return sent.group(1)
    cut = t[:limit].rsplit(' ', 1)[0].rstrip(',;:')
    return (cut or t[:limit].rstrip()) + '…'


def main():
    check = '--check' in sys.argv
    today = datetime.date.today().isoformat()

    cx = load_js('clause-xwalk.js')['c']
    rkeys = set(json.load(open(READER_KEYS, encoding='utf-8')).get('il', []))
    il_secs = parse_il_sections()

    clauses = collections.defaultdict(list)
    used_pairs = set()
    sample_checked = 0

    # 1. Hand-checked Illinois mappings (validated against reader-keys.json + clause-xwalk.js)
    for k, fed_slugs, note in IL_HAND_CHECKED:
        if k not in il_secs:
            raise ValueError(f'IL section {k} missing from parsed official text')
        if k not in rkeys:
            raise ValueError(f'IL section {k} missing from data/state-const/reader-keys.json')
        title, body = il_secs[k]
        art, snum = k.split('-', 1)
        loc = f'Art. {art}, § {snum}'
        start = body.find(IL_QUOTE_FROM[k]) if k in IL_QUOTE_FROM else 0
        if start < 0:
            raise ValueError(f'IL section {k}: quote start {IL_QUOTE_FROM[k]!r} not in the text')
        q = excerpt(body[start:], 340)
        for slug in fed_slugs:
            if slug not in cx:
                raise ValueError(f'Federal slug {slug} not in clause-xwalk.js')
            if (slug, k) in used_pairs:
                continue
            used_pairs.add((slug, k))
            clauses[slug].append({
                'st': 'il',
                'k': k,
                'fk': cx[slug][0],
                'loc': loc,
                't': title,
                'q': q,
                'm': 'checked',
                'n': note,
            })
            sample_checked += 1

    # 2. Keyword rule check across all IL sections for any unmapped matches
    rule_added = 0
    for k, (title, body) in sorted(il_secs.items()):
        if k not in rkeys:
            continue
        art, snum = k.split('-', 1)
        loc = f'Art. {art}, § {snum}'
        for slug, pat in KEYWORD_RULES:
            if slug not in cx:
                continue
            if (slug, k) in used_pairs:
                continue
            if pat.search(title + ' ' + body):
                used_pairs.add((slug, k))
                clauses[slug].append({
                    'st': 'il',
                    'k': k,
                    'fk': cx[slug][0],
                    'loc': loc,
                    't': title,
                    'q': excerpt(body, 340),
                    'm': 'rule',
                })
                rule_added += 1

    # Sort entries inside each clause by state then article/section
    def sec_sort(e):
        art, snum = e['k'].split('-', 1)
        ai = ROMAN.index(art) if art in ROMAN else 99
        return (e['st'], ai, float(snum) if re.match(r'^\d+(?:\.\d+)?$', snum) else 999.0)

    out_clauses = {slug: sorted(rows, key=sec_sort) for slug, rows in sorted(clauses.items())}
    payload = {
        'v': 1,
        'built': today,
        'states': {
            'il': {
                'name': 'Illinois',
                'title': 'Illinois Constitution of 1970 (as amended)',
                'code': 'ilcons',
                'source': 'https://www.ilga.gov/legislation/constitution',
                'credit': 'Legislative Reference Bureau, Illinois General Assembly',
                'nSections': len(il_secs),
            }
        },
        'clauses': out_clauses,
    }

    js = 'window.STATE_FED_CLAUSES=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';'
    if not check:
        with open(OUT_JS, 'w', encoding='utf-8', newline='\n') as f:
            f.write(js + '\n')

    action = 'Checked' if check else 'Wrote'
    print(f'{action} {len(out_clauses)} federal clauses mapped to {sample_checked + rule_added} IL provisions '
          f'({sample_checked} checked, {rule_added} keyword-only), {len(js.encode("utf-8")):,} B')
    if rule_added:
        print('Keyword-only additions:')
        for slug, rows in out_clauses.items():
            for r in rows:
                if r['m'] == 'rule':
                    print(f'  {slug:24s} <- {r["k"]:8s} {r["t"]}')


if __name__ == '__main__':
    main()
