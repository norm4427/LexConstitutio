"""State constitutional counterparts in 1791 and 1868 (from docs/data/historic/, PR #87).

For every Bill of Rights clause (Amendments I-X) and Fourteenth Amendment Section 1 clause,
identifies which of the 14 states in 1791 and 37 states in 1868 had a comparable guarantee
in their state constitution, using strict keyword rules. Each match keeps a short excerpt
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

# (clause_id, positive_regex, negative_regex_optional)
# Deliberately strict so matched provisions are genuine constitutional guarantees.
RULES = [
    ('establishment', r'no\s+(?:man|person)\s+(?:shall|ought\s+to)\s+be\s+compelled\s+to\s+(?:attend|support|erect|pay\s+tithes)|no\s+preference\s+shall\s+(?:ever\s+)?be\s+given|established\s+(?:religion|church)|no\s+religious\s+sect|subordination\s+of\s+one\s+sect|not\s+be\s+compelled\s+to\s+frequent', None),
    ('free-exercise', r'free\s+(?:exercise|enjoyment)\s+of\s+(?:religion|religious)|rights?\s+of\s+conscience|worship\s+(?:almighty\s+)?god\s+according\s+to\s+the\s+dictates|religious\s+profession\s+and\s+worship', None),
    ('free-speech', r'freely\s+speak,?\s*write,?\s*(?:and\s+)?publish|freedom\s+of\s+speech|liberty\s+of\s+speech', None),
    ('free-press', r'(?:freedom|liberty)\s+of\s+the\s+press|free\s+communication\s+of\s+thoughts', None),
    ('assembly-petition', r'peaceably\s+(?:to\s+)?assemble|right\s+to\s+assemble|apply\s+to\s+those\s+invested\s+with\s+the\s+powers\s+of\s+government|redress\s+of\s+grievances', None),
    ('second-amendment', r'(?:keep\s+and\s+)?bear\s+arms|right\s+to\s+bear\s+arms|defense\s+of\s+himself\s+and\s+the\s+state', None),
    ('third-amendment', r'soldier\s+shall\b.{0,80}\bquartered|quartering\s+of\s+soldiers|quartered\s+in\s+any\s+house', None),
    ('fourth-amendment', r'unreasonable\s+search(?:es)?\s+and\s+seizures?|general\s+warrants?\b|secure\s+in\s+their\s+persons,?\s*houses', None),
    ('grand-jury', r'presentment\s+or\s+indictment\s+of\s+a\s+grand\s+jury|grand\s+jury.{0,60}(?:capital|infamous|felony)|information\s+for\s+any\s+criminal\s+offence', r'abolish.{0,20}grand\s+jury'),
    ('double-jeopardy', r'twice\s+(?:be\s+)?put\s+in\s+jeopardy|put\s+twice\s+in\s+jeopardy|twice\s+in\s+jeopardy\s+of\s+life', None),
    ('self-incrimination', r'compelled\s+to\s+(?:give\s+evidence|testify|be\s+a\s+witness)\s+against\s+himself|accuse\s+himself|furnish\s+evidence\s+against\s+himself', None),
    ('due-process-5', r'due\s+(?:process|course)\s+of\s+law|law\s+of\s+the\s+land', r'impeach'),
    ('takings', r'(?:private\s+)?property\s+(?:shall\s+not|cannot|not|ought\s+not\s+to)\s+be\s+taken.{0,70}compensation|taken\s+for\s+public\s+use.{0,70}compensation|applied\s+to\s+public\s+uses?\s+without.{0,50}(?:consent|compensation)|subservient\s+to\s+public\s+uses', None),
    ('sixth-trial', r'speedy\s+(?:and\s+)?public\s+trial|impartial\s+jury|trial\s+by\s+an\s+impartial\s+jury', None),
    ('confrontation', r'meet\s+the\s+witnesses\s+face\s+to\s+face|confronted\s+with\s+the\s+witnesses|witnesses\s+against\s+him\s+face\s+to\s+face', None),
    ('counsel', r'heard\s+by\s+himself\s+(?:and|or)\s+(?:his\s+)?counsel|assistance\s+of\s+counsel|appear\s+and\s+defend\s+in\s+person\s+and\s+with\s+counsel', None),
    ('seventh-amendment', r'trial\s+by\s+jury\s+(?:in\s+all\s+civil|shall\s+remain\s+inviolate|heretofore\s+used|ought\s+to\s+be\s+held\s+sacred|is\s+preferable)|in\s+controversies\s+respecting\s+property', r'criminal\s+prosecutions'),
    ('eighth-amendment', r'cruel\s+(?:or|and|nor)\s+unusual\s+punishments?|excessive\s+bail\s+shall\s+not\s+be\s+required|excessive\s+fines\s+imposed', None),
    ('ninth-amendment', r'enumeration\s+of\s+(?:certain\s+)?rights\s+shall\s+not\s+be\s+construed\s+to\s+(?:deny|impair)|retained\s+by\s+the\s+people', None),
    ('tenth-amendment', r'all\s+powers\s+not\s+herein\s+delegated|powers\s+not\s+delegated.{0,60}reserved\s+to\s+the\s+people|sole\s+and\s+exclusive\s+right\s+of\s+governing\s+themselves', None),
    ('citizenship-clause', r'citizens?\s+of\s+the\s+united\s+states|citizens?\s+of\s+this\s+state\b.{0,80}(?:born|naturalized|race|color|resident)|all\s+persons\s+(?:born|resident).{0,60}citizens', None),
    ('privileges-or-immunities', r'(?:exclusive|separate)\s+(?:or\s+separate\s+)?(?:emoluments\s+or\s+)?privileges|privileges\s+or\s+immunities\s+of\s+citizens|equal\s+privileges\s+and\s+immunities', None),
    ('due-process-14', r'due\s+(?:process|course)\s+of\s+law|law\s+of\s+the\s+land', r'impeach'),
    ('equal-protection', r'all\s+(?:men|persons)\s+are\s+(?:born\s+)?(?:equally\s+free|created\s+equal|equal\s+before\s+the\s+law)|equal\s+(?:civil\s+and\s+political\s+)?rights|no\s+distinction.{0,40}(?:race|color)', None),
]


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


def best_match(sections, pos_rx, neg_rx):
    best = None
    best_score = -1
    for sec in sections:
        txt = sec.get('text') or ''
        if len(txt) < 25:
            continue
        if neg_rx and neg_rx.search(txt):
            continue
        m = pos_rx.search(txt)
        if not m:
            continue
        # Prefer Declaration / Bill of Rights articles and concise provisions
        art = (sec.get('article') or '').lower()
        score = 10
        if any(k in art for k in ('declaration', 'bill of rights', 'article i', 'article 1')):
            score += 5
        if len(txt) <= 1200:
            score += 2
        if score > best_score:
            best_score = score
            loc = ' '.join(x for x in [sec.get('article', '').strip(), sec.get('section', '').strip()] if x)
            best = (loc[:80], excerpt(txt, m.start(), m.end()))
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
        pos_rx = re.compile(ppat, re.I)
        neg_rx = re.compile(npat, re.I) if npat else None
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
