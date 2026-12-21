"""Build sharded per-clause and per-doctrine timelines under docs/data/timelines/.

Merges, by year, what the site already has (read-only; no network):
  - Drafting history (docs/data/clause-history.js)
  - Proposed amendments & ratification (docs/data/proposed-amendments.js)
  - Historical laws (docs/data/analogues.js, docs/data/analogue-links.js)
  - Supreme Court decisions (docs/data/constitution.js, docs/data/doctrines.js, docs/data/scotus.js)
  - Confirmed overrulings, v == 2 only (docs/data/overruled.js)
  - Doctrine test changes (docs/data/doctrine-evolution.js)
  - Federal statutes construed (docs/data/doctrine-statutes.js)
  - Circuit splits opened and closed (docs/data/splits.js, docs/data/split-links.js)
  - Scholarship counts by year (docs/data/clause-articles.js, docs/data/doctrine-lists/*.js,
    docs/data/articles.js read-only)

Outputs:
  docs/data/timelines/c/<clause-id>.js     (window.TIMELINES_D["c:<id>"] = {...})
  docs/data/timelines/d/<doctrine-id>.js   (window.TIMELINES_D["d:<id>"] = {...})

Usage:
  python scripts/build_timelines.py          # write shards
  python scripts/build_timelines.py --check  # validate without writing
"""
import collections
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'docs', 'data')
OUT = os.path.join(DATA, 'timelines')

FLOOR_KINDS = {'motion', 'debate', 'vote'}
MILESTONE_KINDS = {'plan', 'report', 'style', 'final', 'state', 'house', 'senate', 'conf'}
EV_STATUS = {
    'origin': 'Starting point',
    'replaced': 'Replaced',
    'abandoned': 'Abandoned',
    'rejected': 'Rejected',
    'foundation': 'Still the foundation',
    'narrowed': 'Narrowed',
    'current': 'Current law',
    'applied': 'Applied',
}
MON_NUM = {
    'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3,
    'april': 4, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6, 'july': 7, 'jul': 7,
    'august': 8, 'aug': 8, 'september': 9, 'sept': 9, 'sep': 9, 'october': 10,
    'oct': 10, 'november': 11, 'nov': 11, 'december': 12, 'dec': 12,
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


def short(text, limit=140):
    t = re.sub(r'\s+', ' ', (text or '')).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(' ', 1)[0].rstrip('.,;:')
    return (cut or t[:limit].rstrip()) + '…'


def parse_year(val):
    s = str(val or '').strip()
    m = re.match(r'^(\d{4})', s)
    return int(m.group(1)) if m else 0


def parse_act_date(d_str, fallback_y):
    s = str(d_str or '')
    m = re.search(r'([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})', s)
    if m:
        mo = MON_NUM.get(m.group(1).lower(), 0)
        dy = int(m.group(2))
        yr = int(m.group(3))
        if 1 <= mo <= 12 and 1 <= dy <= 31:
            return f'{yr:04d}-{mo:02d}-{dy:02d}', yr
    return '', int(fallback_y or 0)


def am_num_from_unit(unit):
    m = re.match(r'^am(\d{1,2})', unit or '')
    return m.group(1) if m else None


def draft_events(rows, clause_id, milestones_only=False, clause_label=''):
    out = []
    if not rows:
        return out
    i = 0
    while i < len(rows):
        r = rows[i]
        d = r.get('d', '')
        y = parse_year(d)
        if not y:
            i += 1
            continue
        k = r.get('k', '')
        if milestones_only:
            if k not in MILESTONE_KINDS:
                i += 1
                continue
            note = (r.get('note') or '').strip()
            body = short(note or r.get('q') or '', 120)
            m = ' · '.join(x for x in [clause_label, body] if x)
            ev = {
                'y': y,
                'd': d,
                'k': 'draft',
                't': r.get('s') or 'Drafting milestone',
                'm': m,
                'h': f'#/corner/constitution?c={clause_id}',
            }
            if note:
                ev['ai'] = 1
            out.append(ev)
            i += 1
            continue
        if k in FLOOR_KINDS:
            j = i
            while j < len(rows) and rows[j].get('k') in FLOOR_KINDS and rows[j].get('d') == d:
                j += 1
            grp = rows[i:j]
            if len(grp) == 1:
                t = grp[0].get('s') or 'Floor debate'
                note = (grp[0].get('note') or '').strip()
                ev = {
                    'y': y,
                    'd': d,
                    'k': 'draft',
                    't': t,
                    'm': short(note, 120),
                    'h': f'#/corner/constitution?c={clause_id}',
                }
                if note:
                    ev['ai'] = 1
            else:
                kinds = sorted({(x.get('s') or '').lower() for x in grp if x.get('s')})
                ev = {
                    'y': y,
                    'd': d,
                    'k': 'draft',
                    't': f'Floor debate ({len(grp)} entries)',
                    'm': ', '.join(kinds),
                    'h': f'#/corner/constitution?c={clause_id}',
                }
            out.append(ev)
            i = j
            continue
        note = (r.get('note') or '').strip()
        ev = {
            'y': y,
            'd': d,
            'k': 'draft',
            't': r.get('s') or 'Drafting step',
            'm': short(note, 120),
            'h': f'#/corner/constitution?c={clause_id}',
        }
        if note:
            ev['ai'] = 1
        out.append(ev)
        i += 1
    return out


def amendment_events(clause_id, unit, pa, include_label=''):
    out = []
    am_num = am_num_from_unit(unit)
    am = pa.get('am', {}).get(am_num) if am_num else None
    prefix = f'{include_label}: ' if include_label else ''
    if am:
        p_date = am.get('p', '')
        r_date = am.get('r', '')
        n_states = len(am.get('s') or [])
        if parse_year(p_date):
            out.append({
                'y': parse_year(p_date),
                'd': p_date,
                'k': 'amend',
                't': f'{prefix}Proposed by Congress' if not include_label else f'Amendment {am_num} proposed by Congress',
                'm': f'Sent to the states for ratification',
                'h': f'#/corner/constitution?c={clause_id}',
            })
        if parse_year(r_date):
            out.append({
                'y': parse_year(r_date),
                'd': r_date,
                'k': 'ratif',
                't': f'{prefix}Ratified' if not include_label else f'Amendment {am_num} ratified',
                'm': f'{n_states} states recorded' if n_states else 'Ratification completed',
                'h': f'#/corner/constitution?c={clause_id}',
            })
    for u in pa.get('unrat') or []:
        if clause_id in (u[3] or []):
            ud = u[0]
            uy = parse_year(ud)
            if uy:
                out.append({
                    'y': uy,
                    'd': ud,
                    'k': 'amend',
                    't': f'Unratified: {u[1]}',
                    'm': short(u[2], 120),
                    'h': f'#/corner/constitution?c={clause_id}',
                })
    return out


def law_events(subject_ids, an_subj_by_id, an_list, an_acts, compact=False):
    out = []
    seen_doc = set()
    for sid in subject_ids:
        subj = an_subj_by_id.get(sid)
        if not subj:
            continue
        by_year = collections.defaultdict(list)
        for item in an_list.get(sid) or []:
            aid = item[0]
            act = an_acts.get(aid)
            if not act:
                continue
            y = int(act.get('y') or 0)
            if not y:
                continue
            if aid.startswith('doc:'):
                if (sid, aid) in seen_doc:
                    continue
                seen_doc.add((sid, aid))
                out.append({
                    'y': y,
                    'd': f'{y:04d}',
                    'k': 'law',
                    't': short(act.get('t') or aid, 110),
                    'm': f'Founding document · {subj["name"]}',
                    'h': f'#/analogues?s={sid}',
                })
            else:
                by_year[y].append((aid, act))
        if compact and sum(len(v) for v in by_year.values()) > 6:
            yrs = sorted(by_year.keys())
            total = sum(len(v) for v in by_year.values())
            out.append({
                'y': yrs[0],
                'd': f'{yrs[0]:04d}',
                'k': 'law',
                't': f'{total} early federal laws: {subj["name"]}',
                'm': f'{yrs[0]}–{yrs[-1]} (first Congresses)' if yrs[0] != yrs[-1] else f'{yrs[0]} (first Congresses)',
                'h': f'#/analogues?s={sid}',
            })
            continue
        for y in sorted(by_year.keys()):
            items = by_year[y]
            if len(items) == 1:
                aid, act = items[0]
                dt, _ = parse_act_date(act.get('d'), y)
                cong = f'{act.get("c")}th Cong.' if act.get('c') else ''
                if act.get('c') in (1, 2, 3):
                    cong = {1: '1st Cong.', 2: '2nd Cong.', 3: '3rd Cong.'}[act['c']]
                out.append({
                    'y': y,
                    'd': dt or f'{y:04d}',
                    'k': 'law',
                    't': short(act.get('t') or aid, 110),
                    'm': ' · '.join(x for x in [cong, act.get('ch', ''), subj['name']] if x),
                    'h': f'#/analogues?s={sid}',
                })
            else:
                out.append({
                    'y': y,
                    'd': f'{y:04d}',
                    'k': 'law',
                    't': f'{len(items)} early federal laws on {subj["name"].lower()}',
                    'm': f'Enacted in {y}',
                    'h': f'#/analogues?s={sid}',
                })
    return out


def case_event(cid, sc, doc_case_meta=None, extra_note=''):
    c = sc.get(cid)
    if c:
        dec = c.get('dec', '') if re.match(r'^\d{4}-\d{2}-\d{2}$', c.get('dec', '') or '') else ''
        y = parse_year(dec) or int(c.get('y') or 0)
        if not y:
            return None
        meta_parts = [c.get('cit', '')]
        if extra_note:
            meta_parts.append(extra_note)
        ev = {
            'y': y,
            'd': dec or f'{y:04d}',
            'k': 'case',
            't': c.get('n') or cid,
            'm': ' · '.join(x for x in meta_parts if x),
            'h': f'#/case/{cid}',
        }
        sm = c.get('h') or c.get('ds') or ''
        if sm:
            ev['s'] = short(sm, 160)
        return ev
    if doc_case_meta and cid in doc_case_meta:
        name, cite, yr = doc_case_meta[cid][:3]
        y = int(yr or 0)
        if not y:
            return None
        return {
            'y': y,
            'd': f'{y:04d}',
            'k': 'case',
            't': name,
            'm': ' · '.join(x for x in [cite, extra_note] if x),
            'h': f'#/case/{cid}',
        }
    return None


def overruling_events(case_ids, ov_pairs, sc):
    out = []
    seen = set()
    cset = set(case_ids)
    for p in ov_pairs:
        if p.get('v') != 2:
            continue
        oid, oname, ocite, oyr = p['o']
        gid, gname, gcite, gyr = p['g']
        # Some overruled decisions have no case page (Baker v. Nelson, a summary dismissal): no link for them
        if not gid:
            continue
        if oid not in cset and gid not in cset:
            continue
        if (oid, gid) in seen:
            continue
        seen.add((oid, gid))
        gc = sc.get(gid) or {}
        dec = gc.get('dec', '') if re.match(r'^\d{4}-\d{2}-\d{2}$', gc.get('dec', '') or '') else ''
        y = parse_year(dec) or int(gc.get('y') or gyr or 0)
        if not y:
            continue
        part = ' in part' if p.get('p') else ''
        out.append({
            'y': y,
            'd': dec or f'{y:04d}',
            'k': 'overrul',
            't': f'{gname} overruled{part} {oname}',
            'm': ' · '.join(x for x in [gcite, 'Confirmed in opinion text'] if x),
            'h': f'#/case/{gid}',
            'r': f'#/case/{oid}' if oid else '',
            'rt': oname if oid else '',
        })
    return out


def split_events(split_ids, sp_by_id, sc):
    out = []
    seen = set()
    for sid in split_ids:
        if sid in seen:
            continue
        seen.add(sid)
        s = sp_by_id.get(sid)
        if not s:
            continue
        q = short(s.get('q') or '', 120)
        ds_dates = [x[2] for x in (s.get('ds') or []) if len(x) > 2 and re.match(r'^\d{4}', str(x[2] or ''))]
        open_d = min(ds_dates) if ds_dates else str(s.get('d') or '')
        open_y = parse_year(open_d)
        n_sides = len(s.get('sides') or [])
        n_cir = len({c for sd in (s.get('sides') or []) for c in (sd.get('c') or [])})
        if open_y:
            out.append({
                'y': open_y,
                'd': open_d,
                'k': 'split_open',
                't': f'Circuit split: {q}',
                'm': f'{n_cir} circuits across {n_sides} sides' if n_cir else 'Circuit split recognized',
                'h': f'#/split/{sid}',
                'ai': 1,   # split questions are written by a local model from the quoted passages (splits.js src)
            })
        for rcid in (s.get('sc') or []):
            rc = sc.get(rcid)
            if not rc:
                continue
            rdec = rc.get('dec', '') if re.match(r'^\d{4}-\d{2}-\d{2}$', rc.get('dec', '') or '') else ''
            ry = parse_year(rdec) or int(rc.get('y') or 0)
            if ry:
                out.append({
                    'y': ry,
                    'd': rdec or f'{ry:04d}',
                    'k': 'split_close',
                    't': f'Split resolved by {rc.get("n") or rcid}',
                    'm': q,
                    'h': f'#/split/{sid}',
                    'r': f'#/case/{rcid}',
                    'rt': rc.get('n') or rcid,
                    'ai': 1,
                })
    return out


def evolution_events(doc_id, ev_d, include_doc_name=''):
    r = ev_d.get(doc_id)
    if not r:
        return []
    out = []
    for st in r.get('steps') or []:
        y = parse_year(st.get('y'))
        if not y:
            continue
        label = EV_STATUS.get(st.get('st', ''), st.get('st', ''))
        meta_parts = [st.get('y', ''), label]
        if include_doc_name:
            meta_parts.append(include_doc_name)
        out.append({
            'y': y,
            'd': f'{y:04d}',
            'k': 'test',
            't': st.get('t') or 'Test change',
            'm': ' · '.join(x for x in meta_parts if x),
            's': short(st.get('s') or '', 150),
            'h': f'#/doctrines/{doc_id}?by=evolution&step={st.get("id", "")}',
            'ai': 1,
        })
    return out


def article_counts(art_ids, art_year):
    cnt = collections.Counter()
    total = 0
    for aid in set(art_ids):
        y = art_year.get(aid)
        if y:
            cnt[y] += 1
            total += 1
    return [[y, cnt[y]] for y in sorted(cnt.keys())], total


def sort_events(events):
    order = {
        'draft': 0, 'amend': 1, 'ratif': 2, 'law': 3,
        'statute': 4, 'case': 5, 'overrul': 6, 'test': 7,
        'split_open': 8, 'split_close': 9,
    }
    def key(e):
        d = e.get('d') or f'{e["y"]:04d}'
        dk = d if len(d) >= 10 else f'{e["y"]:04d}-99-99'
        return (e['y'], dk, order.get(e['k'], 99), e.get('t', ''))
    # deduplicate identical (k, y, t, h)
    dedup = []
    seen = set()
    for e in sorted(events, key=key):
        sig = (e['k'], e['y'], e.get('t', ''), e.get('h', ''))
        if sig in seen:
            continue
        seen.add(sig)
        # drop empty optional keys
        clean = {k: v for k, v in e.items() if v not in ('', None)}
        dedup.append(clean)
    return dedup


def write_shard(sub, item_id, payload, check=False):
    key = f'{sub}:{item_id}'
    js = f'window.TIMELINES_D=window.TIMELINES_D||{{}};window.TIMELINES_D[{json.dumps(key)}]={json.dumps(payload, ensure_ascii=False, separators=(",", ":"))};'
    if not check:
        d = os.path.join(OUT, sub)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f'{item_id}.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(js + '\n')
    return len(js.encode('utf-8'))


def main():
    check = '--check' in sys.argv
    today = datetime.date.today().isoformat()

    con = load_js('constitution.js')
    cx = load_js('clause-xwalk.js')
    ch = load_js('clause-history.js').get('c', {})
    pa = load_js('proposed-amendments.js')
    an = load_js('analogues.js')
    an_links = load_js_opt('analogue-links.js') or {'d': {}, 's': {}}
    ov_pairs = load_js('overruled.js').get('pairs', [])
    ev_d = load_js('doctrine-evolution.js').get('d', {})
    doc_st = load_js_opt('doctrine-statutes.js') or {'d': {}}
    splits = load_js('splits.js').get('s', [])
    split_links = load_js_opt('split-links.js') or {'s': {}}
    doc_data = load_js('doctrines.js')
    sc_list = load_js('scotus.js').get('cases', [])
    ca_ids = (load_js_opt('clause-articles.js') or {}).get('ids', {})
    art_list = load_js('articles.js').get('articles', [])

    sc = {c['id']: c for c in sc_list}
    sp_by_id = {s['id']: s for s in splits}
    doc_name = {d['id']: d['name'] for d in doc_data['d']}
    doc_cases_meta = doc_data.get('cases', {})
    art_year = {}
    for a in art_list:
        y = parse_year(a.get('y'))
        if 1700 <= y <= 2100:
            art_year[a['id']] = y

    an_subj_by_id = {s['id']: s for s in an.get('subjects', [])}
    an_by_clause = collections.defaultdict(list)
    for s in an.get('subjects', []):
        for cl in s.get('cl') or []:
            an_by_clause[cl[0]].append(s['id'])
    an_list = an.get('list', {})
    an_acts = an.get('acts', {})

    # Pre-index splits by clause_id and by doctrine_id
    splits_by_clause = collections.defaultdict(list)
    splits_by_doc = collections.defaultdict(list)
    u_len = {k: len(v) for k, v in cx.get('u', {}).items()}
    for sid, row in split_links.get('s', {}).items():
        cl_keys = row[0] or []
        d_keys = row[1] or []
        for ck in cl_keys:
            if ck in cx.get('c', {}):
                splits_by_clause[ck].append(sid)
            elif ck in cx.get('u', {}) and u_len.get(ck) == 1:
                splits_by_clause[cx['u'][ck][0]].append(sid)
        for dk in d_keys:
            splits_by_doc[dk].append(sid)

    # Pre-index clauses per doctrine from clause-xwalk
    clauses_by_doc = collections.defaultdict(list)
    clause_unit = {c['id']: c['unit'] for c in con['clauses']}
    clause_name = {c['id']: c['name'] for c in con['clauses']}
    for cid, row in cx.get('c', {}).items():
        for did in (row[3] or []):
            clauses_by_doc[did].append(cid)

    total_bytes = 0
    c_count = 0
    c_with_ev = 0
    c_ev_sum = 0
    d_count = 0
    d_with_ev = 0
    d_ev_sum = 0

    # 1. Clause timelines
    for c in con['clauses']:
        cid = c['id']
        unit = c['unit']
        evs = []
        evs.extend(draft_events(ch.get(cid), cid, milestones_only=False))
        evs.extend(amendment_events(cid, unit, pa))
        evs.extend(law_events(an_by_clause.get(cid, []), an_subj_by_id, an_list, an_acts, compact=True))
        c_cases = list(c.get('cases') or [])
        for kcid in c_cases:
            ce = case_event(kcid, sc)
            if ce:
                evs.append(ce)
        evs.extend(overruling_events(c_cases, ov_pairs, sc))
        # Test changes from doctrines that directly rest on this clause
        xrow = cx.get('c', {}).get(cid)
        if xrow:
            for did in (xrow[3] or []):
                if did in ev_d:
                    evs.extend(evolution_events(did, ev_d, include_doc_name=doc_name.get(did, did)))
        evs.extend(split_events(splits_by_clause.get(cid, []), sp_by_id, sc))

        evs = sort_events(evs)
        arts, art_n = article_counts(ca_ids.get(cid) or c.get('articles') or [], art_year)
        prop_dec = (pa.get('c', {}).get(cid) or {}).get('d') or []
        payload = {
            'id': cid,
            'kind': 'clause',
            'name': c['name'],
            'built': today,
            'events': evs,
            'art': arts,
            'artN': art_n,
        }
        if prop_dec:
            payload['propDec'] = prop_dec
        total_bytes += write_shard('c', cid, payload, check=check)
        c_count += 1
        if evs:
            c_with_ev += 1
            c_ev_sum += len(evs)

    # 2. Doctrine timelines
    for d in doc_data['d']:
        did = d['id']
        evs = []
        linked_clauses = clauses_by_doc.get(did, [])
        seen_am = set()
        for cid in linked_clauses[:6]:
            evs.extend(draft_events(ch.get(cid), cid, milestones_only=True, clause_label=clause_name.get(cid, '')))
            amn = am_num_from_unit(clause_unit.get(cid))
            if amn and amn not in seen_am:
                seen_am.add(amn)
                evs.extend(amendment_events(cid, clause_unit.get(cid), pa, include_label=clause_name.get(cid, cid)))
            else:
                # still pick up unratified amendments for non-amendment clauses
                for u in pa.get('unrat') or []:
                    if cid in (u[3] or []):
                        uy = parse_year(u[0])
                        if uy:
                            evs.append({
                                'y': uy, 'd': u[0], 'k': 'amend',
                                't': f'Unratified: {u[1]}',
                                'm': short(u[2], 120),
                                'h': f'#/corner/constitution?c={cid}',
                            })
        an_sids = list(an_links.get('d', {}).get(did) or [])
        if not an_sids:
            for cid in linked_clauses:
                for sid in an_by_clause.get(cid, []):
                    if sid not in an_sids:
                        an_sids.append(sid)
        evs.extend(law_events(an_sids[:4], an_subj_by_id, an_list, an_acts, compact=True))

        # Statutes construed in this doctrine
        for st in doc_st.get('d', {}).get(did) or []:
            sy = parse_year(st[2])
            if sy:
                evs.append({
                    'y': sy,
                    'd': st[2],
                    'k': 'statute',
                    't': st[1],
                    'm': 'Federal statute construed by the Court',
                    'h': f'#/statutes/{st[0]}',
                })

        # Cases: leading/Guide opinions (bit 1); if none, top 8 from d['cases']
        lead_ids = [cid for cid, src in d.get('cases', []) if src & 1]
        if not lead_ids:
            lead_ids = [cid for cid, _ in d.get('cases', [])[:8]]
        all_doc_cids = [cid for cid, _ in d.get('cases', [])]
        for cid in lead_ids:
            ce = case_event(cid, sc, doc_cases_meta)
            if ce:
                evs.append(ce)
        # Overrulings touching the doctrine's leading cases (or confirmed pairs in its full list)
        ov_cids = set(lead_ids)
        dl = load_js_opt(f'doctrine-lists/{did}.js')
        if dl:
            for cid, src in dl.get('c', []):
                if src & 1:
                    ov_cids.add(cid)
        evs.extend(overruling_events(ov_cids or all_doc_cids, ov_pairs, sc))

        evs.extend(evolution_events(did, ev_d))
        evs.extend(split_events(splits_by_doc.get(did, []), sp_by_id, sc))

        evs = sort_events(evs)
        art_ids = [x[0] for x in dl.get('a', [])] if dl and dl.get('a') else d.get('articles', [])
        arts, art_n = article_counts(art_ids, art_year)
        payload = {
            'id': did,
            'kind': 'doctrine',
            'name': d['name'],
            'built': today,
            'events': evs,
            'art': arts,
            'artN': art_n,
        }
        total_bytes += write_shard('d', did, payload, check=check)
        d_count += 1
        if evs:
            d_with_ev += 1
            d_ev_sum += len(evs)

    action = 'Checked' if check else 'Wrote'
    print(f'{action} {c_count} clause timelines ({c_with_ev} with events, {c_ev_sum} events total)')
    print(f'{action} {d_count} doctrine timelines ({d_with_ev} with events, {d_ev_sum} events total)')
    print(f'Total size: {total_bytes:,} bytes ({total_bytes / 1024 / 1024:.2f} MB)')


if __name__ == '__main__':
    main()
