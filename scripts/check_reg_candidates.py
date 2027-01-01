"""Offline scanner for candidate regulation-validity rulings in local Supreme Court opinions.

Scans local docs/data/op/*.js files (763 opinions) offline using reg_treatment.passages(),
cross-checks candidates against data/reg_treatment.json (140 records), docs/data/cfr/t*.json,
docs/data/cfr/bycase/*.json, and docs/data/scotus.js, and separates Court opinions from
separate opinions, quotations, background/non-C.F.R. discussions, duplicates, and incomplete
C.F.R. references.

Never fetches from R2 or external hosts and never modifies source or generated data files.

Usage:
  python3 scripts/check_reg_candidates.py [--json]
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import build_cfr_links as L  # noqa: E402
import reg_treatment as T    # noqa: E402

DASH = str.maketrans({'–': '-', '—': '-', '‑': '-', '−': '-', '\xa0': ' '})
RX_OP_KEY = re.compile(r'window\.OPINIONS\[(".*?")\]=')
RX_CFR_MENTION = re.compile(r'C\. ?F\. ?R|CFR')
RX_NON_CFR_RULE = re.compile(
    r"\b(?:this Court's Rule|Federal Rule of (?:Civil|Criminal|Appellate) Procedure|"
    r'Rule \d+[a-z]?-\d+|rule of Stromberg|Maryland|Florida|Maximum Price Regulation)\b',
    re.I,
)
RX_PARTY_ATTRIB = re.compile(
    r'\b(?:claim of appellees|appellees claim|petitioners contend|plaintiffs argue|'
    r'respondents argue|defendants contend|district court held|court of appeals (?:held|set aside)|'
    r'in my view)\b',
    re.I,
)
RX_SENTENCE_CFR_OR_AGENCY = re.compile(
    r'(?:C\.?\s?F\.?\s?R\.?|Fed\.?\s?Reg\.?|\b(?:agency|commission|board|secretary|department|'
    r'administrator|fcc|epa|fda|fec|nlrb|sec|ftc|osha|hhs|usda|dol|irs|ferc)\b.{0,40}\b(?:rules?|regulations?)\b|'
    r'\b(?:rules?|regulations?)\b.{0,40}\b(?:promulgated|issued|adopted)\b)',
    re.I,
)
RX_QUOTED_SPAN = re.compile(r'[“"][^“”"\n]{20,}[”"]')
RX_PASSAGE_PREFILTER = re.compile(r'[Rr]ules?|[Rr]egulations?|C\. ?F\. ?R\.?|Fed\. ?Reg\.')


def _load_js_object(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    start = s.index('{')
    end = s.rstrip().rstrip(';').rindex('}') + 1
    return json.loads(s[start:end])


def load_existing_treatment(path=None):
    target = path or os.path.join(ROOT, 'data', 'reg_treatment.json')
    with open(target, encoding='utf-8') as f:
        rows = json.load(f)
    by_case = collections.defaultdict(list)
    by_case_cfr = set()
    for e in rows:
        key = (e.get('court', ''), e.get('case', ''))
        by_case[key].append(e)
        by_case_cfr.add((e.get('court', ''), e.get('case', ''), str(e.get('title', '')), str(e.get('part', ''))))
    return rows, by_case, by_case_cfr


def load_cfr_parts(cfr_dir=None):
    target = cfr_dir or os.path.join(ROOT, 'docs', 'data', 'cfr')
    parts = {}
    for p in sorted(glob.glob(os.path.join(target, 't*.json'))):
        title = os.path.basename(p)[1:-5]
        with open(p, encoding='utf-8') as f:
            data = json.load(f)
        parts[title] = {str(row[0]) for row in data.get('parts', [])}
    return parts


def load_cfr_bycase(bycase_dir=None):
    target = bycase_dir or os.path.join(ROOT, 'docs', 'data', 'cfr', 'bycase')
    out = {}
    if not os.path.isdir(target):
        return out
    for p in sorted(glob.glob(os.path.join(target, '*.json'))):
        with open(p, encoding='utf-8') as f:
            data = json.load(f)
        out.update(data)
    return out


def load_scotus_meta(scotus_path=None):
    target = scotus_path or os.path.join(ROOT, 'docs', 'data', 'scotus.js')
    if not os.path.isfile(target):
        return {}
    data = _load_js_object(target)
    return {c['id']: c for c in data.get('cases', []) if 'id' in c}


def load_local_op(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    m = RX_OP_KEY.search(s)
    if not m:
        raise ValueError(f'Missing window.OPINIONS key in {path}')
    cid = json.loads(m.group(1))
    obj = json.loads(s[s.index(']=') + 2:].rstrip().rstrip(';'))
    return cid, obj


def _para_text_and_marks(para):
    if isinstance(para, str):
        return para, []
    txt = para[0] if para and isinstance(para[0], str) else ' '.join(x for x in para if isinstance(x, str))
    marks = para[1] if len(para) > 1 and isinstance(para[1], list) else []
    return txt, marks


def extract_opinion_parts(op_obj):
    """Extract opinion sections with normalized text, Court/separate role, and U.S. Reports page markers."""
    first_pg = op_obj.get('first')
    parts = []
    for op in op_obj.get('ops', []):
        kind = op.get('k') or ''
        author = op.get('a') or ''
        bit = L.bit(kind)
        is_court = bit == 1

        chunks = []
        page_spans = []
        offset = 0
        cur_pg = first_pg if is_court else None

        for para in op.get('p', []):
            raw_txt, marks = _para_text_and_marks(para)
            clean_txt = re.sub(r'<[^>]+>', ' ', raw_txt).translate(DASH)
            if cur_pg is not None:
                page_spans.append((offset, cur_pg))
            for off, pg in marks:
                cur_pg = pg
                page_spans.append((offset + min(off, len(clean_txt)), pg))
            chunks.append(clean_txt)
            offset += len(clean_txt) + 1  # +1 for '\n'

        fn_start = offset
        for fn in op.get('fn') or []:
            if isinstance(fn, list) and len(fn) > 1 and isinstance(fn[1], list):
                page_spans.append((offset, None))
                for p in fn[1]:
                    raw_txt, marks = _para_text_and_marks(p)
                    clean_txt = re.sub(r'<[^>]+>', ' ', raw_txt).translate(DASH)
                    for off, pg in sorted(marks, key=lambda m: m[0]):
                        page_spans.append((offset + min(off, len(clean_txt)), pg))
                    chunks.append(clean_txt)
                    offset += len(clean_txt) + 1

        full_text = '\n'.join(chunks)
        parts.append({
            'kind': kind,
            'author': author,
            'bit': bit,
            'is_court_opinion': is_court,
            'text': full_text,
            'fn_start': fn_start,
            'page_spans': page_spans,
        })
    return parts


def page_at_offset(page_spans, offset):
    pg = None
    for off, val in page_spans:
        if off <= offset:
            pg = val
        else:
            break
    return pg


def is_inside_quotation(text, start, end):
    for m in RX_QUOTED_SPAN.finditer(text):
        if m.start() <= start and end <= m.end():
            return True
    return False


def scan_raw_cfr(text):
    """Extract all raw C.F.R. title/part/section mentions regardless of local t*.json."""
    out = []
    for m in L.CFR.finditer(text):
        t, p, s = m.group(1), m.group(2), m.group(3)
        sec = f'{p}.{s}' if s else None
        out.append({'title': t, 'part': p, 'section': sec})
        pos = m.end()
        while True:
            mm = L.MORE.match(text, pos)
            if not mm:
                break
            p2, s2 = mm.group(1), mm.group(2)
            out.append({'title': t, 'part': p2, 'section': f'{p2}.{s2}'})
            pos = mm.end()
    return out


def classify_passage_hit(
    cid,
    part_info,
    passage_kind,
    start,
    end,
    local_cfr_hits,
    raw_cfr_hits,
    bycase_entries,
    existing_by_case,
):
    """Classify a reg_treatment.passages() hit and explain any exclusion or incomplete-reference gap."""
    text = part_info['text']
    ctx_lo = max(0, start - 140)
    ctx_hi = min(len(text), end + 140)
    context = ' '.join(text[ctx_lo:ctx_hi].split())
    matched_span = ' '.join(text[start:end].split())
    pinpoint_page = page_at_offset(part_info['page_spans'], start)
    in_footnote = start >= part_info['fn_start']

    reasons = []
    if not part_info['is_court_opinion']:
        reasons.append('separate_opinion')
    if in_footnote:
        reasons.append('footnote_only')
    if is_inside_quotation(text, start, end):
        reasons.append('inside_quotation')
    if RX_PARTY_ATTRIB.search(text[max(0, start - 100):min(len(text), end + 40)]):
        reasons.append('party_or_lower_court_attribution')
    if RX_NON_CFR_RULE.search(text[max(0, start - 60):min(len(text), end + 60)]):
        reasons.append('non_cfr_rule_or_state_law')

    if ('sc', cid) in existing_by_case:
        reasons.append('duplicate_existing_treatment')

    raw_part_keys = {f"{r['title']}/{r['part']}" for r in raw_cfr_hits}
    bycase_part_keys = {
        f'{row[0]}/{row[1]}'
        for row in (bycase_entries or [])
        if isinstance(row, (list, tuple)) and len(row) >= 2
    }
    matched_local_parts = set(local_cfr_hits.keys()) | (raw_part_keys & bycase_part_keys)
    unmatched_cfr_parts = sorted(raw_part_keys - matched_local_parts)
    unmatched_cfr_sections = sorted({
        r['section']
        for r in raw_cfr_hits
        if r.get('section') and f"{r['title']}/{r['part']}" in unmatched_cfr_parts
    })

    has_local_cfr = bool(matched_local_parts)
    has_raw_cfr = bool(raw_cfr_hits)
    if not has_local_cfr and not has_raw_cfr:
        reasons.append('no_cfr_citation')
    elif not has_local_cfr and has_raw_cfr:
        reasons.append('cfr_part_not_in_local_outline')

    # Check if matched sentence/context mentions CFR or agency rule vs generic/statutory regulation
    has_agency_or_cfr_cue = bool(RX_SENTENCE_CFR_OR_AGENCY.search(text[max(0, start - 160):min(len(text), end + 120)]))
    if not has_agency_or_cfr_cue and 'no_cfr_citation' not in reasons and 'non_cfr_rule_or_state_law' not in reasons:
        reasons.append('sentence_lacks_cfr_or_agency_cue')

    # Check whether local/raw CFR entries pin specific sections
    matched_pinned_sections = sorted({
        sec
        for vals in local_cfr_hits.values()
        for sec in vals[1]
    } | {
        r['section']
        for r in raw_cfr_hits
        if r.get('section') and f"{r['title']}/{r['part']}" in matched_local_parts
    })
    raw_pinned_sections = sorted({
        r['section']
        for r in raw_cfr_hits
        if r.get('section')
    })
    pinned_sections = sorted(set(matched_pinned_sections) | set(raw_pinned_sections))

    incomplete_refs = []
    if (has_local_cfr and not matched_pinned_sections) or (not has_local_cfr and has_raw_cfr and not raw_pinned_sections):
        incomplete_refs.append('part_only_no_section_pin')
    if unmatched_cfr_parts:
        incomplete_refs.append('raw_cfr_absent_from_local_t_json')

    status = 'candidate_for_hand_check' if not reasons else 'excluded'
    return {
        'case': cid,
        'opinion_kind': part_info['kind'],
        'opinion_author': part_info['author'],
        'opinion_bit': part_info['bit'],
        'is_court_opinion': part_info['is_court_opinion'],
        'passage_kind': passage_kind,
        'pinpoint_page': pinpoint_page,
        'in_footnote': in_footnote,
        'matched_span': matched_span,
        'context': context,
        'local_cfr_parts': sorted(matched_local_parts),
        'pinned_cfr_sections': pinned_sections,
        'unmatched_cfr_parts': unmatched_cfr_parts,
        'unmatched_cfr_sections': unmatched_cfr_sections,
        'raw_cfr_count': len(raw_cfr_hits),
        'incomplete_reference_flags': incomplete_refs,
        'status': status,
        'exclusion_reasons': reasons,
    }


def scan_local_opinions(
    op_dir=None,
    cfr_dir=None,
    bycase_dir=None,
    treatment_path=None,
    scotus_path=None,
):
    """Scan local docs/data/op/*.js files offline and return candidate/exclusion report."""
    target_op_dir = op_dir or os.path.join(ROOT, 'docs', 'data', 'op')
    existing_rows, existing_by_case, _ = load_existing_treatment(treatment_path)
    cfr_parts = load_cfr_parts(cfr_dir)
    bycase = load_cfr_bycase(bycase_dir)
    scotus_meta = load_scotus_meta(scotus_path)

    op_files = sorted(glob.glob(os.path.join(target_op_dir, '*.js')))
    local_case_ids = set()
    files_with_cfr_text = 0
    files_in_bycase = 0

    hits = []
    distinct_cases_with_passages = set()
    court_opinion_hits = 0
    separate_opinion_hits = 0
    exclusion_counts = collections.Counter()

    for path in op_files:
        with open(path, encoding='utf-8') as f:
            raw_js = f.read()
        has_cfr_str = bool(RX_CFR_MENTION.search(raw_js))
        if has_cfr_str:
            files_with_cfr_text += 1

        cid, op_obj = load_local_op(path)
        local_case_ids.add(cid)
        bc_entries = bycase.get(cid, [])
        if bc_entries:
            files_in_bycase += 1

        if not RX_PASSAGE_PREFILTER.search(raw_js):
            continue

        meta = scotus_meta.get(cid, {})
        case_name = meta.get('n', '')
        case_cite = op_obj.get('cite') or ''
        case_date = meta.get('dec', '')

        parts = extract_opinion_parts(op_obj)
        for pinfo in parts:
            if not RX_PASSAGE_PREFILTER.search(pinfo['text']):
                continue
            got = T.passages(pinfo['text'])
            if not got:
                continue
            distinct_cases_with_passages.add(cid)
            local_cfr_hits = L.scan(pinfo['text'], cfr_parts) if cfr_parts else {}
            raw_cfr_hits = scan_raw_cfr(pinfo['text'])
            for pkind, a, b in got:
                if pinfo['is_court_opinion']:
                    court_opinion_hits += 1
                else:
                    separate_opinion_hits += 1
                rec = classify_passage_hit(
                    cid=cid,
                    part_info=pinfo,
                    passage_kind=pkind,
                    start=a,
                    end=b,
                    local_cfr_hits=local_cfr_hits,
                    raw_cfr_hits=raw_cfr_hits,
                    bycase_entries=bc_entries,
                    existing_by_case=existing_by_case,
                )
                rec['file'] = os.path.basename(path)
                rec['name'] = case_name
                rec['cite'] = case_cite
                rec['date'] = case_date
                rec['bycase_cfr'] = bc_entries
                for r in rec['exclusion_reasons']:
                    exclusion_counts[r] += 1
                hits.append(rec)

    existing_sc = [e for e in existing_rows if e.get('court') == 'sc']
    existing_sc_in_local = sorted(e['case'] for e in existing_sc if e.get('case') in local_case_ids)
    candidates = [h for h in hits if h['status'] == 'candidate_for_hand_check']
    excluded = [h for h in hits if h['status'] == 'excluded']

    return {
        'offline_only': True,
        'counts': {
            'local_op_files_scanned': len(op_files),
            'files_with_cfr_text': files_with_cfr_text,
            'files_in_cfr_bycase': files_in_bycase,
            'existing_treatment_records': len(existing_rows),
            'existing_sc_records': len(existing_sc),
            'existing_sc_in_local_ops': len(existing_sc_in_local),
            'passage_hits_total': len(hits),
            'distinct_cases_with_passages': len(distinct_cases_with_passages),
            'court_opinion_hits': court_opinion_hits,
            'separate_opinion_hits': separate_opinion_hits,
            'candidates_for_hand_check': len(candidates),
            'excluded_hits': len(excluded),
        },
        'existing_sc_in_local_ops': existing_sc_in_local,
        'exclusion_reason_counts': dict(sorted(exclusion_counts.items())),
        'candidates': candidates,
        'excluded': excluded,
        'gaps': [
            'Offline scan reads only the 763 local docs/data/op/*.js files; 27,971 R2 Supreme Court opinions (including all 5 existing sc entries in data/reg_treatment.json) and all circuit opinions are absent locally.',
            'R2 CFR section inventories (statutes/cfr/part/<title>/<part>.js) and workflow artifact admin-cites/treatment.json are unavailable offline.',
            'reg_treatment.passages() misses Supreme Court rulings phrased without literal Rule/Regulation/C.F.R. keywords in the matched clause (e.g. Red Lion 1968/2 and Chevron 1983/82-1005), which also lack current C.F.R. section coverage locally.',
        ],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--op-dir', default=None, help='Directory containing op *.js files (default: docs/data/op)')
    ap.add_argument('--cfr-dir', default=None, help='Directory containing CFR t*.json files (default: docs/data/cfr)')
    ap.add_argument('--bycase-dir', default=None, help='Directory containing CFR bycase/*.json files')
    ap.add_argument('--treatment', default=None, help='Path to data/reg_treatment.json')
    ap.add_argument('--scotus', default=None, help='Path to docs/data/scotus.js')
    ap.add_argument('--json', action='store_true', help='Output full JSON report')
    args = ap.parse_args()

    report = scan_local_opinions(
        op_dir=args.op_dir,
        cfr_dir=args.cfr_dir,
        bycase_dir=args.bycase_dir,
        treatment_path=args.treatment,
        scotus_path=args.scotus,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    c = report['counts']
    print(f"Offline reg_treatment candidate check (files_scanned={c['local_op_files_scanned']}, cfr_text={c['files_with_cfr_text']}, bycase={c['files_in_cfr_bycase']})")
    print(f"Existing reg_treatment.json: {c['existing_treatment_records']} total ({c['existing_sc_records']} sc, {c['existing_sc_in_local_ops']} in local ops)")
    print(f"reg_treatment.passages() hits: {c['passage_hits_total']} across {c['distinct_cases_with_passages']} cases (court={c['court_opinion_hits']}, separate={c['separate_opinion_hits']})")
    print(f"Candidates passing automated filters: {c['candidates_for_hand_check']}, excluded: {c['excluded_hits']}")
    print('Exclusion counts:', report['exclusion_reason_counts'])


if __name__ == '__main__':
    main()
