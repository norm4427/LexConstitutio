"""Build a first-draft machine-suggested subject crosswalk across the site's subject systems.

Read-only across existing site data (no network, no changes to docs/):
  1. SCDB issues         docs/data/issues.js         (278 specific issues + 14 areas, with case IDs)
  2. Research doctrines  docs/data/doctrines.js      (125 doctrines, with case/article lists + explicit links)
                         docs/data/doctrine-lists/*.js (full case/article lists)
  3. Learning doctrines  docs/data/doctrines.js (adv) & docs/data/doctrine-learn.js
  4. Guide topics        docs/data/guide.js          (20 topics, with case/article lists)
  5. Corner topics       docs/data/corner.js         (37 Originalist's Corner topics)
  6. Case tags           docs/data/case-tags.js      (72 local-model case tags, with case IDs)
  7. Article topics      site-data/articles/articles.js (37 topics, article `tp` arrays, read-only)
  8. State issues        docs/data/state-issues.js   (7 50-state legal issues)
  9. Rights questions    docs/data/rights.js         (21 plain-language questions, with case IDs)

Outputs:
  data/subject_crosswalk_draft.json   structured draft map (every pair has reason, score, confidence)
  PLANS/subject-crosswalk.md          summary + full review list of low-confidence & unmatched items

Usage:
  python scripts/build_subject_crosswalk.py
  python scripts/build_subject_crosswalk.py --check
"""
import collections
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT_JSON = os.path.join(ROOT, 'data', 'subject_crosswalk_draft.json')
OUT_MD = os.path.join(ROOT, 'PLANS', 'subject-crosswalk.md')

STOP = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'bill', 'by', 'can', 'change', 'clause', 'clauses',
    'constitutional', 'constitution', 'court', 'courts', 'credit', 'do', 'does', 'federal', 'for', 'from',
    'general', 'get', 'have', 'how', 'i', 'if', 'in', 'into', 'is', 'it', 'its', 'law', 'laws',
    'may', 'me', 'miscellaneous', 'my', 'national', 'not', 'note', 'of', 'on', 'or', 'other', 'power', 'powers', 'question',
    'questions', 'right', 'rights', 'rule', 'rules', 'say', 'shall', 'state', 'states',
    'supreme', 'that', 'the', 'their', 'them', 'they', 'this', 'to', 'under', 'vs',
    'what', 'when', 'where', 'whether', 'who', 'with', 'without', 'you', 'your',
}
# words that name different things in different systems: never enough on their own for a name match
WEAK_SINGLE = {'personal', 'removal', 'remov', 'basi', 'basis', 'jurisdict', 'jurisdiction', 'review', 'judicial', 'judici',
               'merit', 'merits', 'process', 'standard', 'government', 'govern'}
GENERIC_ONLY = {'amendment', 'act', 'case', 'doctrine', 'issue', 'order', 'party', 'public', 'section', 'statute'}

# Transparent keyword hints for state issues (which have no Supreme Court case lists on the site)
STATE_ISSUE_HINTS = {
    'aid-in-dying': ['right-to-die', 'substantive-due-process'],
    'anti-slapp': ['free-speech', 'petition-right', 'defamation', 'trial-rights'],
    'assault-weapons': ['second-amendment', 'sensitive-places'],
    'death-penalty': ['death-penalty', 'punishment', 'juvenile-sentencing'],
    'red-flag': ['second-amendment', 'procedural-due-process'],
    'rfra': ['rfra', 'free-exercise', 'establishment'],
    'permitless-carry': ['second-amendment', 'sensitive-places'],
}


def load_js(rel):
    p = os.path.join(DATA, rel)
    s = open(p, encoding='utf-8').read().strip()
    m = re.match(r'^window\.\w+\s*=\s*', s)
    if not m:
        raise ValueError(f'Unexpected JS header in {rel}')
    return json.loads(s[m.end():].rstrip(';'))


def load_js_opt(rel):
    p = os.path.join(DATA, rel)
    return load_js(rel) if os.path.exists(p) else None


def norm_stem(tok):
    if len(tok) > 6 and tok.endswith('ation'):
        return tok[:-5] + 'e'
    if len(tok) > 5 and tok.endswith('tion'):
        return tok[:-3]
    if len(tok) > 5 and tok.endswith('ies'):
        return tok[:-3] + 'y'
    if len(tok) > 4 and tok.endswith('ing'):
        return tok[:-3]
    if len(tok) > 4 and tok.endswith('es'):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith('s') and not tok.endswith('ss'):
        return tok[:-1]
    return tok


def tokens(text):
    words = re.findall(r'[a-z0-9]+', (text or '').lower())
    out = set()
    for w in words:
        if len(w) <= 1 or w in STOP:
            continue
        st = norm_stem(w)
        if st and st not in STOP and len(st) > 1:
            out.add(st)
    return out


def overlap_stats(a_set, b_set):
    if not a_set or not b_set:
        return 0, 0.0, 0.0, 0.0
    ov = len(a_set & b_set)
    if not ov:
        return 0, 0.0, 0.0, 0.0
    prec_a = ov / len(a_set)
    prec_b = ov / len(b_set)
    jac = ov / len(a_set | b_set)
    return ov, prec_a, prec_b, jac


def main():
    check = '--check' in sys.argv
    today = datetime.date.today().isoformat()

    issues_raw = load_js('issues.js')
    doc_raw = load_js('doctrines.js')
    dl_raw = load_js('doctrine-learn.js')
    guide_raw = load_js('guide.js')
    corner_raw = load_js('corner.js')
    ctags_raw = load_js('case-tags.js')
    arts_raw = load_js('../../site-data/articles/articles.js')
    sissues_raw = load_js('state-issues.js')
    rights_raw = load_js('rights.js')

    # --- 1. Build normalized entity catalogs ---
    doctrines = {}
    doc_cases = {}
    doc_arts = {}
    doc_tokens = {}
    doc_parents = {}
    for d in doc_raw['d']:
        did = d['id']
        doctrines[did] = d['name']
        doc_parents[did] = d.get('parent') or ''
        dl = load_js_opt(f'doctrine-lists/{did}.js')
        if dl:
            doc_cases[did] = {c[0] for c in dl.get('c', [])}
            doc_arts[did] = {a[0] for a in dl.get('a', [])}
        else:
            doc_cases[did] = {c[0] for c in d.get('cases', [])}
            doc_arts[did] = set(d.get('articles', []))
        doc_tokens[did] = tokens(d['name'] + ' ' + d.get('blurb', '')[:120] + ' ' + did.replace('-', ' '))

    # SCDB issues (specific 278 + cases)
    scdb_cases = collections.defaultdict(set)
    for cid, arr in issues_raw.get('c', {}).items():
        if len(arr) >= 2 and arr[1] is not None:
            scdb_cases[str(arr[1])].add(cid)
    scdb_items = {}
    for iid, name in issues_raw.get('i', {}).items():
        scdb_items[str(iid)] = name
    scdb_areas = {str(k): v for k, v in issues_raw.get('a', {}).items()}

    # Learning advanced sections & explicit links
    adv_items = {}
    explicit_adv = collections.defaultdict(set)
    for d in doc_raw['d']:
        for a in d.get('adv', []):
            aid, title = a[0], a[1]
            adv_items[aid] = re.sub(r'^[A-Z]\d?\.\s*', '', title)
            explicit_adv[aid].add(d['id'])
    for aid, dids in (dl_raw.get('a') or {}).items():
        for did in dids:
            if did in doctrines:
                explicit_adv[aid].add(did)

    # Guide topics & explicit links
    guide_items = {}
    guide_cases = {}
    guide_arts = {}
    explicit_guide = collections.defaultdict(set)
    for t in guide_raw.get('topics', []):
        gid = t['id']
        guide_items[gid] = t.get('title') or t.get('name') or gid
        guide_cases[gid] = {c['id'] for c in (t.get('cases') or []) if isinstance(c, dict) and c.get('id')}
        guide_arts[gid] = set(t.get('articles') or [])
    for d in doc_raw['d']:
        for g in d.get('guide', []):
            explicit_guide[g[0]].add(d['id'])
    for gid, dids in (dl_raw.get('g') or {}).items():
        for did in dids:
            if did in doctrines:
                explicit_guide[gid].add(did)

    # Corner topics & explicit links
    corner_items = {t['id']: t['name'] for t in corner_raw.get('topics', [])}
    corner_desc = {t['id']: t.get('desc', '') for t in corner_raw.get('topics', [])}
    explicit_corner = collections.defaultdict(set)
    for d in doc_raw['d']:
        for cid in d.get('corner', []):
            explicit_corner[cid].add(d['id'])

    # Case tags (from local model)
    ctag_cases = collections.defaultdict(set)
    for cid, vals in ctags_raw.items():
        for item in (vals if isinstance(vals, list) else []):
            tag = item[0] if isinstance(item, list) and item else (item if isinstance(item, str) else None)
            if tag:
                ctag_cases[tag].add(cid)

    # Article topics (from articles.js `topics` + `tp` arrays)
    art_topic_items = {t['id']: t['name'] for t in arts_raw.get('topics', [])}
    art_topic_desc = {t['id']: t.get('desc', '') for t in arts_raw.get('topics', [])}
    art_topic_arts = collections.defaultdict(set)
    for a in arts_raw.get('articles', []):
        aid = a.get('id')
        for tid in (a.get('tp') or []):
            if aid:
                art_topic_arts[tid].add(aid)

    # State issues
    state_items = {k: v['n'] for k, v in (sissues_raw.get('issues') or {}).items()}
    state_desc = {k: (v.get('q', '') + ' ' + v.get('d', '')) for k, v in (sissues_raw.get('issues') or {}).items()}

    # Rights questions
    rights_items = {}
    rights_cases = {}
    rights_group = {}
    for g in rights_raw.get('groups', []):
        for q in g.get('qs', []):
            sl = q['slug']
            rights_items[sl] = q['q']
            rights_group[sl] = g['g']
            rights_cases[sl] = {c['id'] for c in (q.get('cases') or []) if c.get('id')}

    # --- 2. Build pairs ---
    pairs = []
    seen = set()

    def add_pair(sys_a, id_a, name_a, sys_b, id_b, name_b, conf, score, kind, reason):
        key = (sys_a, id_a, sys_b, id_b)
        if key in seen:
            return
        seen.add(key)
        pairs.append({
            'a': {'system': sys_a, 'id': id_a, 'name': name_a},
            'b': {'system': sys_b, 'id': id_b, 'name': name_b},
            'confidence': conf,
            'score': round(float(score), 3),
            'kind': kind,
            'reason': reason,
        })

    # 2a. Explicit curated links: learning_adv, guide_topic, corner_topic -> doctrine
    for aid, dids in sorted(explicit_adv.items()):
        if aid not in adv_items:
            continue
        for did in sorted(dids):
            if did in doctrines:
                add_pair('learning_adv', aid, adv_items[aid], 'doctrine', did, doctrines[did],
                         'high', 1.0, 'explicit_link', 'Listed in doctrines.js / doctrine-learn.js')

    for gid, dids in sorted(explicit_guide.items()):
        if gid not in guide_items:
            continue
        for did in sorted(dids):
            if did in doctrines:
                add_pair('guide_topic', gid, guide_items[gid], 'doctrine', did, doctrines[did],
                         'high', 1.0, 'explicit_link', 'Listed in doctrines.js / doctrine-learn.js')

    for cid, dids in sorted(explicit_corner.items()):
        if cid not in corner_items:
            continue
        for did in sorted(dids):
            if did in doctrines:
                add_pair('corner_topic', cid, corner_items[cid], 'doctrine', did, doctrines[did],
                         'high', 1.0, 'explicit_link', 'Listed in doctrines.js corner links')

    # Unlinked guide topics / corner topics -> doctrine via case/article overlap + token similarity
    def match_by_tokens(sys_a, id_a, name_a, text_a, max_hits=2):
        # SCDB issue names carry cross-references ("Note: ... may also locate in ...", "(cf. loyalty oath)") that name
        # other issues: match on the issue's own words only
        text_a = re.sub(r'\s*Note:.*$', '', text_a or '', flags=re.S)
        text_a = re.sub(r'\(cf\.[^)]*\)', '', text_a)
        ta = tokens(text_a)
        if not ta:
            return 0
        cands = []
        for did, dt in doc_tokens.items():
            # give higher weight to exact name token matches
            name_toks = tokens(doctrines[did] + ' ' + did.replace('-', ' '))
            ov_name = ta & name_toks
            ov_all = ta & dt
            if not ov_all:
                continue
            meaningful = (ov_name or ov_all) - GENERIC_ONLY
            if not meaningful:
                continue
            score = (len(ov_name) * 2.0 + len(ov_all)) / (len(ta) + len(name_toks) * 0.5 + 1.0)
            cands.append((score, len(ov_name), len(ov_all), did, sorted(ov_name or ov_all)))
        cands.sort(reverse=True)
        added = 0
        for score, ov_n, ov_a, did, shared in cands[:max_hits]:
            if score < 0.28 and ov_n < 1:
                continue
            if sys_a == 'scdb_issue' and did == 'judicial-review' and re.search(r'administrative|non-final', text_a):
                continue   # review of agency action or of non-final orders, not judicial review of legislation
            if sys_a == 'scdb_issue' and len(shared) < 2:
                continue   # SCDB's long issue labels share one word with almost anything ("except", "procedure", "person")
            if len(shared) == 1 and shared[0] in WEAK_SINGLE:
                continue   # one ambiguous word ("personal" tax deductions are not Personal jurisdiction)
            # shared words alone are weak evidence ("judicial review" of an agency action is not Judicial review &
            # supremacy): every name match goes on the review list
            conf = 'low'
            add_pair(sys_a, id_a, name_a, 'doctrine', did, doctrines[did],
                     conf, min(0.95, score), 'name_match',
                     f'Shared terms: {", ".join(shared[:5])}')
            added += 1
        return added

    for cid, name in sorted(corner_items.items()):
        if explicit_corner.get(cid):
            continue
        match_by_tokens('corner_topic', cid, name, name + ' ' + corner_desc.get(cid, ''), max_hits=2)

    for gid, name in sorted(guide_items.items()):
        if explicit_guide.get(gid):
            continue
        match_by_tokens('guide_topic', gid, name, name, max_hits=2)

    for aid, name in sorted(adv_items.items()):
        if explicit_adv.get(aid):
            continue
        match_by_tokens('learning_adv', aid, name, name, max_hits=2)

    # 2b. SCDB issues -> doctrines (case overlap + name match)
    for iid, name in sorted(scdb_items.items()):
        cs = scdb_cases.get(iid, set())
        area_name = scdb_areas.get(iid[:2].rstrip('0') if len(iid) >= 5 else iid[:1], '')
        if not cs:
            match_by_tokens('scdb_issue', iid, name, name, max_hits=1)
            continue
        cands = []
        itoks = tokens(name)
        for did, dcs in doc_cases.items():
            ov, pa, pb, jac = overlap_stats(cs, dcs)
            if ov < 2:
                continue
            # Prefer major doctrines when overlap ties
            tok_bonus = 0.08 * len(itoks & tokens(doctrines[did] + ' ' + did.replace('-', ' ')))
            rank = 0.55 * pa + 0.30 * jac + 0.15 * min(1.0, ov / 20.0) + tok_bonus
            # Skip very minor child doctrines if tiny overlap
            cands.append((rank, ov, pa, pb, jac, did))
        cands.sort(reverse=True)
        for rank, ov, pa, pb, jac, did in cands[:2]:
            if ov >= 5 and pa >= 0.45 and jac >= 0.04:
                conf = 'high'
            elif ov >= 3 and pa >= 0.25:
                conf = 'medium'
            elif ov >= 2 and pa >= 0.15:
                conf = 'low'
            else:
                continue
            add_pair('scdb_issue', iid, name, 'doctrine', did, doctrines[did],
                     conf, min(0.99, rank), 'case_overlap',
                     f'{ov}/{len(cs)} SCDB cases overlap ({pa:.0%}; Jaccard {jac:.2f})')
        # If no overlap candidate crossed threshold, try a name match flagged low
        if not any(p['a']['system'] == 'scdb_issue' and p['a']['id'] == iid for p in pairs):
            match_by_tokens('scdb_issue', iid, name, name, max_hits=1)

    # 2c. Case tags (72) -> doctrines (case overlap + name match)
    for tag, cs in sorted(ctag_cases.items()):
        cands = []
        ttoks = tokens(tag)
        for did, dcs in doc_cases.items():
            ov, pa, pb, jac = overlap_stats(cs, dcs)
            if ov < 2:
                continue
            tok_bonus = 0.12 * len(ttoks & tokens(doctrines[did] + ' ' + did.replace('-', ' ')))
            rank = 0.55 * pa + 0.25 * jac + 0.20 * min(1.0, ov / 25.0) + tok_bonus
            cands.append((rank, ov, pa, jac, did))
        cands.sort(reverse=True)
        added = 0
        for rank, ov, pa, jac, did in cands[:2]:
            if ov >= 8 and pa >= 0.45:
                conf = 'high'
            elif ov >= 3 and pa >= 0.25:
                conf = 'medium'
            elif ov >= 2 and pa >= 0.10:
                conf = 'low'
            else:
                continue
            add_pair('case_tag', tag, tag, 'doctrine', did, doctrines[did],
                     conf, min(0.99, rank), 'case_overlap',
                     f'{ov}/{len(cs)} tagged cases overlap ({pa:.0%}; Jaccard {jac:.2f})')
            added += 1
        if not added:
            match_by_tokens('case_tag', tag, tag, tag, max_hits=1)

    # 2d. Article topics (37) -> doctrines (article overlap + name match)
    for tid, name in sorted(art_topic_items.items()):
        a_set = art_topic_arts.get(tid, set())
        ttoks = tokens(name + ' ' + art_topic_desc.get(tid, ''))
        cands = []
        if a_set:
            for did, d_arts in doc_arts.items():
                ov, pa, pb, jac = overlap_stats(a_set, d_arts)
                if ov < 5:
                    continue
                nt_ov = len(tokens(name) & tokens(doctrines[did] + ' ' + did.replace('-', ' ')))
                rank = 0.45 * pb + 0.30 * pa + 0.25 * jac + 0.12 * nt_ov
                cands.append((rank, ov, pa, pb, jac, nt_ov, did))
            cands.sort(reverse=True)
        added = 0
        for rank, ov, pa, pb, jac, nt_ov, did in cands[:3]:
            if (pb >= 0.50 and ov >= 25) or (nt_ov >= 1 and ov >= 40 and pb >= 0.35):
                conf = 'high'
            elif (pb >= 0.28 and ov >= 15) or (pa >= 0.25 and ov >= 20):
                conf = 'medium'
            elif ov >= 10:
                conf = 'low'
            else:
                continue
            add_pair('article_topic', tid, name, 'doctrine', did, doctrines[did],
                     conf, min(0.99, rank), 'article_overlap',
                     f'{ov} shared articles ({pa:.0%} of topic, {pb:.0%} of doctrine; Jaccard {jac:.2f})')
            added += 1
        if not added:
            match_by_tokens('article_topic', tid, name, name + ' ' + art_topic_desc.get(tid, ''), max_hits=2)

    # 2e. Rights questions (21) -> doctrines (curated case overlap!)
    for slug, qtext in sorted(rights_items.items()):
        cs = rights_cases.get(slug, set())
        cands = []
        for did, dcs in doc_cases.items():
            ov, pa, pb, jac = overlap_stats(cs, dcs)
            if not ov:
                continue
            # Prefer specific (smaller) doctrines when multiple share the same cases
            specificity = 1.0 / (1.0 + len(dcs) / 100.0)
            rank = 0.70 * pa + 0.30 * specificity
            cands.append((rank, ov, pa, len(dcs), did))
        cands.sort(reverse=True)
        for rank, ov, pa, dlen, did in cands[:3]:
            if ov >= 2 and pa >= 0.66:
                conf = 'high'
            elif ov >= 1 and pa >= 0.50:
                conf = 'medium'
            else:
                conf = 'low'
            add_pair('rights_question', slug, qtext, 'doctrine', did, doctrines[did],
                     conf, min(0.99, rank), 'case_overlap',
                     f'{ov}/{len(cs)} curated cases overlap ({pa:.0%}; doctrine has {dlen} cases)')

    # 2f. State issues (7) -> doctrines (transparent keyword hints + text match)
    for sid, name in sorted(state_items.items()):
        hints = STATE_ISSUE_HINTS.get(sid, [])
        for i, did in enumerate(hints):
            if did in doctrines:
                exact = (sid == did) or (sid == 'death-penalty' and did == 'death-penalty') or (sid == 'rfra' and did == 'rfra')
                conf = 'high' if exact else ('medium' if i == 0 else 'low')
                add_pair('state_issue', sid, name, 'doctrine', did, doctrines[did],
                         conf, 0.90 if exact else (0.65 if i == 0 else 0.40), 'rule_hint',
                         f'Keyword rule for state issue "{name}" (no SCDB case list; verify by hand)')
        if not hints:
            match_by_tokens('state_issue', sid, name, name + ' ' + state_desc.get(sid, ''), max_hits=2)

    # 2g. Direct cross-links: guide_topic <-> corner_topic (via shared doctrines!)
    doc_to_corner = collections.defaultdict(set)
    doc_to_guide = collections.defaultdict(set)
    for p in pairs:
        if p['b']['system'] == 'doctrine' and p['confidence'] == 'high':
            if p['a']['system'] == 'corner_topic':
                doc_to_corner[p['b']['id']].add(p['a']['id'])
            elif p['a']['system'] == 'guide_topic':
                doc_to_guide[p['b']['id']].add(p['a']['id'])
    for did, gids in sorted(doc_to_guide.items()):
        for gid in sorted(gids):
            for cid in sorted(doc_to_corner.get(did, set())):
                add_pair('guide_topic', gid, guide_items[gid], 'corner_topic', cid, corner_items[cid],
                         'medium', 0.72, 'shared_doctrine',
                         f'Both linked to doctrine "{doctrines[did]}"')

    # --- 3. Find unmatched items per system ---
    matched = collections.defaultdict(set)
    for p in pairs:
        matched[p['a']['system']].add(p['a']['id'])
        matched[p['b']['system']].add(p['b']['id'])

    catalogs = {
        'doctrine': doctrines,
        'scdb_issue': scdb_items,
        'learning_adv': adv_items,
        'guide_topic': guide_items,
        'corner_topic': corner_items,
        'case_tag': {k: k for k in ctag_cases.keys()},
        'article_topic': art_topic_items,
        'state_issue': state_items,
        'rights_question': rights_items,
    }
    unmatched = {}
    for sys_name, items in catalogs.items():
        um = [{'id': k, 'name': v} for k, v in sorted(items.items()) if k not in matched[sys_name]]
        if um:
            unmatched[sys_name] = um

    conf_counts = collections.Counter(p['confidence'] for p in pairs)
    pair_type_counts = collections.Counter(f"{p['a']['system']} -> {p['b']['system']}" for p in pairs)

    output = {
        'version': 1,
        'built': today,
        'note': 'First-draft machine-suggested crosswalk across the site\'s subject systems. Owner review required before showing links on the site.',
        'systems': {k: {'count': len(v), 'matched': len(v) - len(unmatched.get(k, []))} for k, v in catalogs.items()},
        'summary': {
            'total_pairs': len(pairs),
            'by_confidence': dict(conf_counts),
            'by_system_pair': dict(pair_type_counts.most_common()),
        },
        'pairs': pairs,
        'unmatched': unmatched,
    }

    low_pairs = [p for p in pairs if p['confidence'] == 'low']
    low_pairs.sort(key=lambda p: (p['a']['system'], p['a']['name'].lower(), -p['score']))

    md = [
        '# Subject Crosswalk — First Draft for Owner Review',
        '',
        f'Generated **{today}** by `scripts/build_subject_crosswalk.py` (read-only across the site\'s data files; nothing is shown on the site yet).',
        'Structured output: `data/subject_crosswalk_draft.json`.',
        '',
        '## Systems covered',
        '',
        '| System | Items | Matched | Unmatched |',
        '|---|---:|---:|---:|',
    ]
    for sys_name, items in catalogs.items():
        u = len(unmatched.get(sys_name, []))
        md.append(f'| `{sys_name}` | {len(items)} | {len(items) - u} | {u} |')

    md.extend([
        '',
        '## Pair summary',
        '',
        f'- **Total suggested pairs:** {len(pairs)}',
        f'- **High confidence:** {conf_counts.get("high", 0)} (explicit links in `doctrines.js` / `doctrine-learn.js`, or strong case/article overlap)',
        f'- **Medium confidence:** {conf_counts.get("medium", 0)} (moderate case/article overlap, shared doctrine, or keyword rule)',
        f'- **Low confidence (review below):** {conf_counts.get("low", 0)}',
        '',
        '| System pair | Count |',
        '|---|---:|',
    ])
    for sp, n in pair_type_counts.most_common():
        md.append(f'| `{sp}` | {n} |')

    md.extend([
        '',
        '## Method',
        '',
        '1. **Explicit links (`high`, score `1.00`):** curated mappings already present in `docs/data/doctrines.js` (`guide`, `adv`, `corner`) and `docs/data/doctrine-learn.js`.',
        '2. **Case overlap (`scdb_issue`, `case_tag`, `rights_question` → `doctrine`):** compares shared Supreme Court case IDs using precision against the source item and Jaccard overlap against the doctrine\'s full case list (`docs/data/doctrine-lists/*.js`).',
        '3. **Article overlap (`article_topic` → `doctrine`):** compares shared article IDs from `site-data/articles/articles.js` (`tp` tags, read-only) against each doctrine\'s full article list.',
        '4. **Token / name matching:** fallback for unlinked items or items without case/article overlap; uses stemmed content words from names/descriptions.',
        '5. **Rule hints (`state_issue` → `doctrine`):** transparent keyword mappings for the seven 50-state legal issues (none carry a Supreme Court Database case list).',
        '6. **Transitive `guide_topic` → `corner_topic`:** added when both already have a high-confidence link to the same doctrine.',
        '',
        f'## Low-confidence pairs to review ({len(low_pairs)})',
        '',
        'Every `low`-confidence pair in `data/subject_crosswalk_draft.json`, sorted by system and item name.',
        '',
        '| Source | Target | Score | Reason |',
        '|---|---|---:|---|',
    ])
    for p in low_pairs:
        a = f'`{p["a"]["system"]}`: {p["a"]["name"]} (`{p["a"]["id"]}`)'
        b = f'`{p["b"]["system"]}`: {p["b"]["name"]} (`{p["b"]["id"]}`)'
        r = p['reason'].replace('|', '/')
        md.append(f'| {a} | {b} | {p["score"]:.2f} | {r} |')

    if unmatched:
        md.extend(['', '## Unmatched items', ''])
        for sys_name, um in sorted(unmatched.items()):
            md.append(f'### `{sys_name}` ({len(um)})')
            md.append('')
            for it in um:
                md.append(f'- `{it["id"]}` — {it["name"]}')
            md.append('')

    md.extend([
        '## Next step',
        '',
        'Review the low-confidence list above (approve, edit target, or drop). Once approved, a follow-up item can compile the reviewed JSON into a compact site data file and add "Also see" links across the subject pages.',
        '',
    ])

    if not check:
        os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
        os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
        with open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
            f.write('\n')
        with open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(md))

    action = 'Checked' if check else 'Wrote'
    print(f'{action} {len(pairs)} pairs (high={conf_counts["high"]}, medium={conf_counts["medium"]}, low={conf_counts["low"]})')
    for sys_name, items in catalogs.items():
        u = len(unmatched.get(sys_name, []))
        print(f'  {sys_name:16s}: {len(items):3d} items, {len(items)-u:3d} matched, {u:3d} unmatched')
    if not check:
        print(f'  JSON: {os.path.getsize(OUT_JSON):,} B')
        print(f'  MD:   {os.path.getsize(OUT_MD):,} B')


if __name__ == '__main__':
    main()
