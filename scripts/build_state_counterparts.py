"""State constitutional counterparts in 1791 and 1868 (from docs/data/historic/, PR #87).

For every Bill of Rights clause (Amendments I-X) and Fourteenth Amendment Section 1 clause,
finds which of the 14 states in 1791 and 37 states in 1868 have a comparable guarantee
in the scanned text of their constitution, using keyword rules. A miss is not proof of absence: scans are imperfect,
and separate declarations of rights (Delaware 1776, Virginia after 1776) are not in every edition. Each match keeps a short excerpt
and links directly to the site's historical constitution reader (#/historic/<id>).

Outputs (small & sharded):
  - docs/data/state-counterparts.js      summary counts per clause (window.STATE_CP)
  - docs/data/state-cp/<clauseId>.js     matched states and excerpts (window.STATE_CP_C)

Run:  python scripts/build_state_counterparts.py
"""
import datetime
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST_DIR = os.path.join(ROOT, 'docs', 'data', 'historic')
OUT_INDEX = os.path.join(ROOT, 'docs', 'data', 'state-counterparts.js')
OUT_DIR = os.path.join(ROOT, 'docs', 'data', 'state-cp')
MAX_EXCERPT = 360

# (clause_id, patterns, exclusion). Patterns run on simplified text: lower case, letters and single spaces only, so
# punctuation and stray scanner marks do not break a match. Any pattern is enough. G(n) allows up to n characters between.
def G(n):
    return r'\b.{0,%d}?\b' % n


RULES = [
    ('establishment', [r'no preference' + G(40) + 'given' + G(40) + r'(?:relig|sect|creed|mode of worship|denomination)',
                       r'compelled to (?:frequent|attend|erect|support|pay)' + G(80) + r'(?:worship|ministry|religio|church)',
                       r'compelled' + G(40) + r'(?:attend|maintain|frequent)' + G(30) + r'(?:religious worship|place of worship|public worship)',
                       r'establishment of any one relig', r'subordination of any one sect', r'no subordination' + G(60) + 'sect',
                       r'no law' + G(60) + 'establishment of religion', r'obliged to pay (?:any )?tithes', r'compel any person to attend' + G(60) + 'worship', r'no form of religion shall be established'], r'school fund|school tax'),
    ('free-exercise', [r'free (?:exercise|enjoyment)' + G(40) + r'(?:religio|worship)', r'rights? of conscience', r'liberty of conscience',
                       r'(?:worship|worshipping|worshiping)' + G(30) + 'god' + G(80) + r'(?:dictates|conscience)', r'religious (?:profession|opinions?|sentiments?)' + G(40) + 'worship',
                       r'perfect toleration of religious', r'no law shall in any case' + G(60) + 'conscience'], None),
    ('free-speech', [r'(?:freely|may|to) speak' + G(25) + r'(?:write|print|publish)', r'(?:freedom|liberty) of speech', r'freedom of speaking'],
     r'(?:speech|speaking) and debates?|debates? (?:and|or) proceedings|in the legislature shall not'),
    ('free-press', [r'(?:freedom|liberty) of the press', r'free communication of (?:thoughts|ideas)', r'press shall (?:be free|not be subject)',
                    r'printing presses shall be', r'(?:speak|write)' + G(20) + 'publish'], None),
    ('assembly-petition', [r'right' + G(60) + r'(?:to|of) assembl', r'peaceabl[ey] (?:manner )?(?:to )?(?:assembl|meet)', r'(?:petition|apply to those invested|address or remonstrance)' + G(60) + r'(?:government|grievances|legislature)',
                           r'redress of (?:their )?grievances', r'right (?:of|to) petition'], r'governor|colonies'),
    ('second-amendment', [r'(?:keep|bear)(?: and bear)? arms (?:for|in) (?:the )?(?:\w+ ){0,6}defen[cs]e', r'right' + G(40) + r'(?:keep|bear)' + G(12) + 'arms', r'right to bear arms'],
     r'conscientious|scruple|commutation|equivalent|duel'),
    ('third-amendment', [r'soldiers?' + G(60) + 'quartered', r'quarter(?:ing)?' + G(30) + 'soldiers'], None),
    ('fourth-amendment', [r'(?:unreasonable|unreasonably)' + G(30) + r'(?:search|seizure)', r'general warrants?', r'secure in their persons', r'right to be secure from all', r'warrants?' + G(100) + r'(?:grievous|oppressive|probable cause|without oath)',
                          r'hold themselves' + G(60) + r'free from search'], None),
    ('grand-jury', [r'(?:presentment|indictment)' + G(25) + 'grand jury', r'(?:no|any) (?:person|freeman|man)' + G(120) + r'(?:presentment|indictment)', r'proceeded against criminally by information',
                    r'(?:answer|prosecuted|tried)' + G(60) + r'indictment'], r'(?:impeachment shall|shall nevertheless|liable to|person convicted|in all indictments)'),
    ('double-jeopardy', [r'twice (?:be )?(?:put )?(?:in|into) jeopardy', r'twice put in jeopardy', r'jeopardy of (?:life|punishment)' + G(40) + 'twice', r'jeopardy' + G(40) + 'same offen[cs]e', r'acquit\w*' + G(40) + r'(?:tried|trial)' + G(40) + r'same (?:offen[cs]e|crime)',
                         r'liable to be tried after an acquittal', r'jeopardy of life or liberty more than once'], None),
    ('self-incrimination', [r'(?:evidence|witness|testify)' + G(20) + r'against (?:him|them)sel', r'accuse' + G(25) + r'himself'], None),
    ('due-process-5', [r'due (?:process|course) of (?:the )?law', r'laws? of the land'], r'impeach|found guilty|remedy|selectmen|warned|continued until|supreme law|common law of england|shall be the'),
    ('takings', [r'(?:taken|appropriated|applied|property|required)' + G(60) + r'public (?:uses?|service|exigenc\w+)' + G(160) + r'compensation', r'property' + G(80) + r'(?:taken|applied)' + G(80) + r'(?:compensation|consent)',
                 r'compensation' + G(60) + r'property' + G(40) + 'taken', r'subservient to public uses' + G(120) + r'equivalent'], r'privilege of taking|improvements in cities'),
    ('sixth-trial', [r'speedy' + G(25) + r'trial', r'(?:trial|tried|verdict)' + G(20) + r'(?:by|of) (?:an? )?(?:impartial )?jury' + G(80) + r'(?:vicinage|county|crim|unanimous)', r'(?:criminal|capital|crime)' + G(100) + r'(?:impartial jury|trial by jury|jury of)',
                     r'convicted of any crime but by' + G(30) + r'verdict of a jury'], r'grand jury shall consist'),
    ('confrontation', [r'witnesses' + G(25) + r'face to face', r'(?:confront|meet)\w*' + G(35) + r'(?:witness|accusers)'], None),
    ('counsel', [r'(?:heard|defend|defence|appear)' + G(60) + r'counsel', r'(?:assistance|benefit|privilege) of counsel', r'(?:allowed|have|to) counsel' + G(40) + r'(?:defen|criminal|assist)', r'privileges of witnesses and counsel'], r'senate|impeachment shall|governor'),
    ('seventh-amendment', [r'trials? (?:by|of) (?:a )?jur(?:y|ies)' + G(60) + r'(?:inviolate|heretofore|sacred|for ?ever|always|remain|secured|preserved|preferable|issues)',
                           r'(?:civil|property|common law|issues of fact|suits)' + G(120) + r'(?:trial by (?:a )?jury|jury trial|right to a trial by)', r'inviolate' + G(30) + r'trial by jury', r'right of trial by jury', r'inestimable (?:privilege|right) of trial by jury'], None),
    ('eighth-amendment', [r'cruel' + G(30) + r'punishments?', r'excessive (?:bail|fines)', r'(?:fines|penalties)' + G(40) + r'proportion'], None),
    ('ninth-amendment', [r'enu\w+ of' + G(30) + r'rights' + G(60) + r'(?:deny|impair|disparage)', r'(?:deny|impair) others retained by the people'], None),
    ('tenth-amendment', [r'powers? not' + G(20) + r'delegated', r'exclusive right of governing', r'regulating the internal (?:government|police)', r'not' + G(60) + r'expressly delegated'], None),
    ('citizenship-clause', [r'(?:all )?persons' + G(40) + r'(?:born|resident)' + G(200) + r'(?:are|declared|deemed)' + G(30) + r'citizens'], r'elector|entitled to vote'),
    ('privileges-or-immunities', [r'privileges (?:or|and|nor) immunities' + G(30) + r'(?:citizen|which)', r'(?:entitled to|title to|obtain)' + G(80) + r'(?:exclusive|separate)' + G(50) + 'privileges', r'granted?' + G(60) + r'privileges (?:or|and) immunities'], r'corporation shall|bank|repeal|restore|to which he'),
    ('due-process-14', None, None),
    ('equal-protection', [r'all (?:free)?(?:men|persons)' + G(40) + r'(?:born|created|are|by nature)' + G(20) + r'(?:equal|equally)', r'all (?:free)?men' + G(50) + r'(?:have|are) equal', r'equal (?:protection|and impartial|civil and political|rights and privileges)',
                          r'equality of (?:all )?(?:persons|rights|men)', r'(?:on account of|distinction)' + G(40) + r'(?:race|color)'],
     r'elector|entitled to vote|voting|in any election|hold these truths|qualification|militia|school|religio|acceptable to him'),
]
_R = {c: (p, n) for c, p, n in RULES}
RULES = [(c, _R['due-process-5'][0] if p is None else p, _R['due-process-5'][1] if p is None else n) for c, p, n in RULES]


def load_json_assign(path):
    s = open(path, encoding='utf-8').read()
    i = s.index(']=') + 2 if ']=' in s[:160] else s.index('=') + 1
    return json.loads(s[i:].rstrip().rstrip(';'))


def excerpt(text, match_start, match_end):
    t = re.sub(r'\s+', ' ', text).strip()
    if len(t) <= MAX_EXCERPT:
        return t
    # Center excerpt around match without chopping words
    pad = max(0, (MAX_EXCERPT - (match_end - match_start)) // 2)
    a = max(0, match_start - pad)
    b = min(len(t), a + MAX_EXCERPT)
    if a > 0:
        sp = t.find(' ', a)
        if sp != -1 and sp < match_start:
            a = sp + 1
    if b < len(t):
        sp = t.rfind(' ', match_end, b)
        if sp != -1:
            b = sp
    s = t[a:b].strip()
    if a > 0:
        s = '… ' + s
    if b < len(t):
        s = s + ' …'
    return s


def simplify(text):
    """Lower case, letters and single spaces only, with each kept character's position in the original."""
    out, pos = [], []
    text = re.sub(r'(?<=[a-z])-\s+(?=[a-z])', lambda m: '\u00ad' * len(m.group()), text)   # words broken at a line end
    for i, ch in enumerate(text):
        if ch.isalpha() and ch.isascii():
            out.append(ch.lower()); pos.append(i)
        elif ch in "\u00ad^*'’\\~_":
            continue
        elif out and out[-1] != ' ':
            out.append(' '); pos.append(i)
    return ''.join(out), pos


def best_match(sections, pos_rx, neg_rx):
    best, best_score = None, -1
    for sec in sections:
        txt = re.sub(r'\s+', ' ', sec.get('text') or '').strip()
        if len(txt) < 25:
            continue
        low, pos = simplify(txt)
        ms = None
        for m in pos_rx.finditer(low):
            if not (neg_rx and neg_rx.search(low[max(0, m.start() - 90):m.end() + 60])):
                ms = m
                break
        if not ms:
            continue
        art = (sec.get('article') or '').lower()
        score = 10 + (5 if any(k in art for k in ('declaration', 'bill of rights')) or art.strip() in ('i', 'article i') else 0) + (2 if len(txt) <= 1200 else 0)
        if score > best_score:
            best_score = score
            loc = ' '.join(x for x in [(sec.get('article') or '').strip(), (sec.get('section') or '').strip()] if x)
            best = (loc[:80], excerpt(txt, pos[ms.start()], pos[ms.end() - 1] + 1))
    return best


def main():
    idx = load_json_assign(os.path.join(HIST_DIR, 'index.js'))
    snaps = {1791: [], 1868: []}
    ed_cache = {}
    for row in idx:
        for yr in (1791, 1868):
            if yr in (row.get('snapshots') or []):
                snaps[yr].append(row)
                if row['id'] not in ed_cache:
                    ed_cache[row['id']] = load_json_assign(os.path.join(HIST_DIR, f"{row['id']}.js"))

    os.makedirs(OUT_DIR, exist_ok=True)
    summary = {}
    print(f"Loaded {len(snaps[1791])} editions for 1791 and {len(snaps[1868])} editions for 1868.")

    for cid, ppat, npat in RULES:
        pos_rx = re.compile('|'.join(r'\b(?:' + p + ')' for p in ppat))
        neg_rx = re.compile(npat) if npat else None
        out_c = {'id': cid, '1791': [], '1868': []}
        for yr in (1791, 1868):
            seen = set()
            for row in sorted(snaps[yr], key=lambda x: x['name']):
                if row['state'] in seen:
                    continue
                res = best_match(ed_cache[row['id']], pos_rx, neg_rx)
                if res:
                    seen.add(row['state'])
                    loc, exc = res
                    out_c[str(yr)].append([row['state'], row['name'], row['id'], row['edition'], loc, exc])
        n91, n68 = len(out_c['1791']), len(out_c['1868'])
        summary[cid] = [n91, len(snaps[1791]), n68, len(snaps[1868])]
        for yr in (1791, 1868):   # the states with no match, for the panel to name
            hit = {r[0] for r in out_c[str(yr)]}
            out_c[f'x{yr}'] = sorted({r['name'] for r in snaps[yr] if r['state'] not in hit})
        sp = os.path.join(OUT_DIR, f'{cid}.js')
        with open(sp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(
                f'window.STATE_CP_C=window.STATE_CP_C||{{}};window.STATE_CP_C["{cid}"]='
                + json.dumps(out_c, ensure_ascii=False, separators=(',', ':'))
                + ';\n'
            )
        sample_st = out_c['1791'][0][1] if out_c['1791'] else (out_c['1868'][0][1] if out_c['1868'] else '-')
        print(f"  {cid:26s}: 1791={n91:2d}/{len(snaps[1791])}  1868={n68:2d}/{len(snaps[1868])}  (sample: {sample_st})")

    index_obj = {
        'v': 1,
        'built': datetime.date.today().isoformat(),
        'n1791': len(snaps[1791]),
        'n1868': len(snaps[1868]),
        'c': summary,
    }
    with open(OUT_INDEX, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.STATE_CP=' + json.dumps(index_obj, ensure_ascii=False, separators=(',', ':')) + ';\n')

    tot_kb = sum(os.path.getsize(os.path.join(OUT_DIR, fn)) for fn in os.listdir(OUT_DIR)) // 1024
    print(f'\nwrote {os.path.relpath(OUT_INDEX, ROOT)} ({os.path.getsize(OUT_INDEX) // 1024} KB) and {len(RULES)} shards ({tot_kb} KB total)')


if __name__ == '__main__':
    main()
