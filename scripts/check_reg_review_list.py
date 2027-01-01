#!/usr/bin/env python3
"""Offline inventory audit and primary-source reading list for Supreme Court regulation review.

Checks local repository files only (no network downloads, no R2 fetches, no edits to
data/ or docs/, and no outcome assignments):
  - docs/data/cfr/bycase/*.json (256 FNV-1a shards)
  - docs/data/op-index.js (763 local docs/data/op/*.js IDs vs 27,971 R2 IDs)
  - docs/data/scotus.js (Supreme Court case metadata)
  - docs/data/cfr/t*.json and docs/data/cfr/auth/*.json (CFR outlines and authority tables)
  - data/reg_treatment.json (hand-checked rulings, including 5 existing SC entries)

Outputs counts, deduplication checks, missing/ambiguous CFR reference diagnostics,
named-case audits (Heckler v. Campbell, Verizon v. FCC, Boeing, Sackett), and a short
prioritized reading list for primary-source review on R2.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CIRCUIT_KEY_RX = re.compile(r'^(?:ca\d+|cadc|cafc)/')
US_CIT_RX = re.compile(r'\b(\d+)\s+U\.?\s*S\.?\s+(\d+)\b')

# Local text cues in scotus.js (q / h / ds) used strictly for reading-list triage, never outcome labels.
VALIDITY_CUE_RX = re.compile(
    r'\b(?:regulation|regulations|rule|rules|C\.?F\.?R\.?)\b.{0,120}'
    r'\b(?:(?:is|are|was|were|be)\s+(?:valid|invalid|unlawful)|consistent with|'
    r'exceed\w*\s+(?:its |the )?(?:statutory )?authority|arbitrary and capricious|'
    r'permissibl\w*|deference|promulgat\w*|lawfully)\b'
    r'|\b(?:is|are)\s+(?:the\s+)?(?:[\w.\'’-]+\s+){0,10}(?:regulation|regulations|rule|rules).{0,160}(?<!makes it )\b(?:valid|invalid|unlawful|consistent with)\b'
    r'|\b(?:exceed\w*\s+(?:its |the )?(?:statutory )?authority|arbitrary and capricious|'
    r'permissibl\w*|lawfully|authority to (?:enforce|promulgate|issue|implement|require))\b.{0,120}'
    r'\b(?:regulation|regulations|rule|rules|C\.?F\.?R\.?)\b'
    r'|\b(?:promulgat\w*\s+(?:a |its )?(?:final )?rule|exempt religious objectors from the regulatory|'
    r'stay the .{0,60}(?:rule|regulation))\b',
    re.IGNORECASE,
)
STATUTORY_OR_CONST_CUE_RX = re.compile(
    r'\b(?:pre-?empt\w*|sovereign immunity|Federal Tort Claims Act|FTCA|Bivens|'
    r'private (?:right|cause|claim) of action|anti-commandeering|First Amendment|Free Speech|'
    r'Seventh Amendment|Appointments Clause|jurisdictional|exhaustion|reimburse|nondelegation)\b',
    re.IGNORECASE,
)
INTERPRETIVE_CUE_RX = re.compile(
    r'\b(?:pure omissions|not actionable under SEC Rule|anti-retaliation|daily-rate workers|'
    r'qualify as paid on a salary basis|reasonable interpretation|agency interpretation|'
    r'read the statute itself|interpret\w* the (?:Act|statute)|meaning of|entitled to benefits|'
    r'waters of the United States)\b',
    re.IGNORECASE,
)


def fnv1a_shard(case_id: str) -> str:
    """Return the 2-hex-digit FNV-1a shard name used by docs/data/cfr/bycase/*.json."""
    h = 0x811C9DC5
    for ch in case_id:
        h = ((h ^ ord(ch)) * 0x01000193) & 0xFFFFFFFF
    return f'{h % 256:02x}'


def load_js_object(path: Path) -> Any:
    """Parse the JSON object or array assigned in a window.X = ...; JS file."""
    text = path.read_text(encoding='utf-8')
    matches = list(re.finditer(r'(?:\]|\w)\s*=\s*(?=[\[{])', text))
    if not matches:
        i_obj = text.find('{')
        i_arr = text.find('[')
        idx = i_obj if i_obj >= 0 and (i_arr < 0 or i_obj < i_arr) else i_arr
    else:
        idx = matches[-1].end()
    tail = text[idx:].strip().rstrip(';')
    return json.loads(tail)


def normalize_cit(cit: str | None) -> str:
    if not cit:
        return ''
    s = re.sub(r'\s+', ' ', cit.strip())
    return re.sub(r'\bU\.\s*S\.', 'U.S.', s)


def load_cfr_outlines(cfr_dir: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Load docs/data/cfr/t*.json outlines -> {title: {part: {'label': str, 'is_range': bool, 'is_reserved': bool}}}."""
    outlines: dict[str, dict[str, dict[str, Any]]] = {}
    for p in sorted(cfr_dir.glob('t*.json')):
        m = re.fullmatch(r't(\d+[A-Za-z]?)', p.stem)
        if not m:
            continue
        title = m.group(1)
        data = json.loads(p.read_text(encoding='utf-8'))
        parts: dict[str, dict[str, Any]] = {}
        for row in data.get('parts', []):
            if not row:
                continue
            part_id = str(row[0])
            label = str(row[1]) if len(row) > 1 else ''
            parts[part_id] = {
                'label': label,
                'is_range': '-' in part_id,
                'is_reserved': 'RESERVED' in label.upper(),
            }
        outlines[title] = parts
    return outlines


def load_cfr_auth(cfr_dir: Path) -> dict[str, set[str]]:
    """Load docs/data/cfr/auth/*.json -> {title: {part_id, ...}}."""
    auth_dir = cfr_dir / 'auth'
    auth_parts: dict[str, set[str]] = {}
    if not auth_dir.is_dir():
        return auth_parts
    for p in sorted(auth_dir.glob('*.json')):
        title = p.stem
        data = json.loads(p.read_text(encoding='utf-8'))
        auth_parts[title] = {str(k) for k in data.get('p', {}).keys()}
    return auth_parts


def dedupe_case_refs(refs: list[list[Any]]) -> tuple[list[list[Any]], int]:
    """Deduplicate within-case [title, part, mentions, [sections]] rows by (title, part)."""
    merged: dict[tuple[str, str], dict[str, Any]] = {}
    dups = 0
    for row in refs:
        if len(row) < 4:
            continue
        title, part, mentions, secs = str(row[0]), str(row[1]), int(row[2] or 0), [str(s) for s in (row[3] or [])]
        key = (title, part)
        if key in merged:
            dups += 1
            merged[key]['mentions'] += mentions
            merged[key]['sections'].update(secs)
        else:
            merged[key] = {'mentions': mentions, 'sections': set(secs)}
    out = [
        [t, p, info['mentions'], sorted(info['sections'])]
        for (t, p), info in sorted(merged.items(), key=lambda item: (-item[1]['mentions'], item[0]))
    ]
    return out, dups


def load_bycase_shards(bycase_dir: Path) -> dict[str, Any]:
    """Load all docs/data/cfr/bycase/*.json shards, separate SC vs circuit, and deduplicate."""
    all_raw: dict[str, list[list[Any]]] = {}
    cross_shard_duplicates: list[dict[str, str]] = []
    shard_mismatches: list[dict[str, str]] = []
    shard_count = 0

    for p in sorted(bycase_dir.glob('*.json')):
        shard_count += 1
        shard_name = p.stem
        data = json.loads(p.read_text(encoding='utf-8'))
        for cid, refs in data.items():
            expected = fnv1a_shard(cid)
            if expected != shard_name:
                shard_mismatches.append({'case_id': cid, 'actual_shard': shard_name, 'expected_shard': expected})
            if cid in all_raw:
                cross_shard_duplicates.append({'case_id': cid, 'shard': shard_name})
                all_raw[cid] = all_raw[cid] + list(refs)
            else:
                all_raw[cid] = list(refs)

    sc_bycase: dict[str, list[list[Any]]] = {}
    circuit_keys: list[str] = []
    within_case_dup_refs = 0
    within_case_dup_cases: list[str] = []

    for cid, refs in all_raw.items():
        if CIRCUIT_KEY_RX.match(cid):
            circuit_keys.append(cid)
            continue
        deduped, dups = dedupe_case_refs(refs)
        sc_bycase[cid] = deduped
        if dups:
            within_case_dup_refs += dups
            within_case_dup_cases.append(cid)

    return {
        'shard_count': shard_count,
        'total_keys': len(all_raw),
        'circuit_count': len(circuit_keys),
        'sc_bycase': sc_bycase,
        'cross_shard_duplicates': cross_shard_duplicates,
        'shard_mismatches': shard_mismatches,
        'within_case_dup_refs': within_case_dup_refs,
        'within_case_dup_cases': within_case_dup_cases,
    }


def pick_canonical_id(cids: list[str], cases: dict[str, dict[str, Any]]) -> str:
    """Pick a deterministic canonical case ID for a consolidated Supreme Court opinion."""
    def sort_key(cid: str) -> tuple[int, int, str]:
        c = cases.get(cid, {})
        docket = (c.get('d') or '').lower()
        pdf = (c.get('pdf') or '').lower()
        docket_in_pdf = 0 if (docket and docket in pdf) else 1
        has_summary = 0 if (c.get('h') or c.get('q') or c.get('ds')) else 1
        return (docket_in_pdf, has_summary, cid)

    return sorted(cids, key=sort_key)[0]


def is_placeholder_cit(cit: str) -> bool:
    return bool(cit and '___' in cit)


def section_matches_part(section: str, part: str) -> bool:
    """Check that a raw CFR section string begins with '<part>.' and has a non-empty section suffix."""
    s = str(section).strip()
    if '.' not in s:
        return False
    prefix, rest = s.split('.', 1)
    return bool(rest) and prefix == part


def dedupe_consolidated_cases(
    sc_ids: set[str],
    sc_bycase: dict[str, list[list[Any]]],
    cases: dict[str, dict[str, Any]],
    local_ids: set[str],
    r2_ids: set[str],
) -> dict[str, Any]:
    """Identify consolidated Supreme Court IDs while keeping conflicting or incomplete cit/pdf evidence separate."""
    sorted_ids = sorted(sc_ids)
    by_cit: dict[str, list[str]] = collections.defaultdict(list)
    by_pdf: dict[str, list[str]] = collections.defaultdict(list)
    adj: dict[str, set[str]] = {cid: set() for cid in sorted_ids}

    for cid in sorted_ids:
        c = cases.get(cid, {})
        cit = normalize_cit(c.get('cit'))
        pdf = (c.get('pdf') or '').strip()
        if cit:
            by_cit[cit].append(cid)
        if pdf:
            by_pdf[pdf].append(cid)

    for bucket in list(by_cit.values()) + list(by_pdf.values()):
        if len(bucket) > 1:
            first = bucket[0]
            for other in bucket[1:]:
                adj[first].add(other)
                adj[other].add(first)

    visited: set[str] = set()
    components: list[list[str]] = []
    for cid in sorted_ids:
        if cid in visited:
            continue
        comp: list[str] = []
        stack = [cid]
        visited.add(cid)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        if len(comp) >= 2:
            components.append(sorted(comp))

    consolidated_groups: list[dict[str, Any]] = []
    consolidation_conflicts: list[dict[str, Any]] = []
    companion_info: dict[str, dict[str, Any]] = {}

    for cids in components:
        raw_cits = {normalize_cit(cases.get(cid, {}).get('cit')) for cid in cids}
        raw_pdfs = {(cases.get(cid, {}).get('pdf') or '').strip() for cid in cids}
        raw_decs = {(cases.get(cid, {}).get('dec') or '').strip() for cid in cids}

        non_empty_cits = sorted(x for x in raw_cits if x)
        non_empty_pdfs = sorted(x for x in raw_pdfs if x)
        non_empty_decs = sorted(x for x in raw_decs if x)
        has_missing_cit = '' in raw_cits
        has_missing_pdf = '' in raw_pdfs
        has_placeholder_cit = any(is_placeholder_cit(x) for x in non_empty_cits)

        consistent_consolidation = (
            len(non_empty_cits) == 1
            and not has_missing_cit
            and not has_placeholder_cit
            and len(non_empty_pdfs) == 1
            and not has_missing_pdf
            and len(non_empty_decs) <= 1
        )

        if consistent_consolidation:
            cit = non_empty_cits[0]
            pdf = non_empty_pdfs[0]
            key = f'cit:{cit}'
            local_members = [cid for cid in cids if cid in local_ids]
            r2_members = [cid for cid in cids if cid in r2_ids]
            canonical = pick_canonical_id(local_members or cids, cases)
            merged_refs_raw = [ref for cid in cids for ref in sc_bycase.get(cid, [])]
            merged_refs, _ = dedupe_case_refs(merged_refs_raw)
            group_entry = {
                'group_key': key,
                'citation': cit,
                'pdf': pdf,
                'canonical_id': canonical,
                'member_ids': cids,
                'local_members': local_members,
                'r2_members': r2_members,
                'covered_by_local': bool(local_members),
                'merged_refs': merged_refs,
            }
            consolidated_groups.append(group_entry)
            for cid in cids:
                companions = [other for other in cids if other != cid]
                if local_members and cid in r2_members:
                    status = 'covered_by_local_companion'
                elif cid == canonical:
                    status = 'canonical_with_companions'
                else:
                    status = 'r2_companion_duplicate'
                companion_info[cid] = {
                    'status': status,
                    'group_key': key,
                    'canonical_id': canonical,
                    'companions': companions,
                    'local_members': local_members,
                }
        else:
            reasons: list[str] = []
            if len(non_empty_cits) == 1 and len(non_empty_pdfs) > 1:
                reasons.append('shared_cit_different_pdf')
            if len(non_empty_cits) >= 1 and has_missing_pdf:
                reasons.append('shared_cit_missing_pdf')
            if has_placeholder_cit:
                reasons.append('shared_cit_placeholder')
            if len(non_empty_pdfs) == 1 and has_missing_cit:
                reasons.append('shared_pdf_missing_cit')
            if len(non_empty_pdfs) == 1 and len(non_empty_cits) > 1:
                reasons.append('shared_pdf_different_cit')
            if len(non_empty_pdfs) > 1 and len(non_empty_cits) > 1:
                reasons.append('mixed_cit_and_pdf_overlap')
            if len(non_empty_decs) > 1:
                reasons.append('shared_evidence_different_decision_date')
            if not reasons:
                reasons.append('unverified_consolidation_evidence')

            conflict_entry = {
                'member_ids': cids,
                'citations': non_empty_cits,
                'pdfs': non_empty_pdfs,
                'decision_dates': non_empty_decs,
                'reasons': reasons,
            }
            consolidation_conflicts.append(conflict_entry)
            for cid in cids:
                companions = [other for other in cids if other != cid]
                companion_info[cid] = {
                    'status': 'review_conflict',
                    'companions': companions,
                    'citations': non_empty_cits,
                    'pdfs': non_empty_pdfs,
                    'reasons': reasons,
                }

    return {
        'consolidated_groups': consolidated_groups,
        'consolidation_conflicts': consolidation_conflicts,
        'companion_info': companion_info,
    }


def audit_cfr_refs(
    refs: list[list[Any]],
    outlines: dict[str, dict[str, dict[str, Any]]],
    auth_parts: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    """Audit a case's CFR references against local outlines and authority tables."""
    missing_titles: list[str] = []
    missing_parts: list[str] = []
    reserved_or_range_parts: list[str] = []
    empty_section_parts: list[str] = []
    section_cap_12_parts: list[str] = []
    missing_auth_parts: list[str] = []
    section_prefix_mismatch_parts: list[str] = []
    section_prefix_mismatches: list[dict[str, str]] = []
    part_details: list[dict[str, Any]] = []

    for row in refs:
        t, p, mentions = str(row[0]), str(row[1]), int(row[2])
        secs = [str(s) for s in (row[3] or [])]
        tp = f'{t}/{p}'
        outline_title = outlines.get(t)
        part_meta = outline_title.get(p) if outline_title is not None else None
        flags: list[str] = []
        if outline_title is None:
            missing_titles.append(tp)
            flags.append('missing_title')
        elif part_meta is None:
            missing_parts.append(tp)
            flags.append('missing_part')
        else:
            if part_meta['is_range'] or part_meta['is_reserved']:
                reserved_or_range_parts.append(tp)
                flags.append('reserved_or_range_part')
        if not secs:
            empty_section_parts.append(tp)
            flags.append('empty_sections')
        mismatched_secs = [raw_sec for raw_sec in secs if not section_matches_part(raw_sec, p)]
        if mismatched_secs:
            section_prefix_mismatch_parts.append(tp)
            flags.append('section_prefix_mismatch')
            for raw_sec in mismatched_secs:
                section_prefix_mismatches.append({
                    'title_part': tp,
                    'expected_part': p,
                    'section': raw_sec,
                })
        if len(secs) >= 12:
            section_cap_12_parts.append(tp)
            flags.append('section_cap_12')
        if auth_parts is not None and p not in auth_parts.get(t, set()):
            missing_auth_parts.append(tp)
            flags.append('missing_auth_mapping')

        part_details.append({
            'title': t,
            'part': p,
            'title_part': tp,
            'part_label': part_meta['label'] if part_meta else None,
            'mentions': mentions,
            'sections': secs,
            'mismatched_sections': mismatched_secs,
            'flags': flags,
        })

    return {
        'part_details': part_details,
        'missing_titles': missing_titles,
        'missing_parts': missing_parts,
        'reserved_or_range_parts': reserved_or_range_parts,
        'empty_section_parts': empty_section_parts,
        'section_cap_12_parts': section_cap_12_parts,
        'missing_auth_parts': missing_auth_parts,
        'section_prefix_mismatch_parts': section_prefix_mismatch_parts,
        'section_prefix_mismatches': section_prefix_mismatches,
        'all_empty_sections': bool(refs) and len(empty_section_parts) == len(refs),
    }


def extract_reg_treatment_sc_crossrefs(reg_treatment_rows: list[dict[str, Any]]) -> dict[str, list[dict[str, str]]]:
    """Extract Supreme Court U.S. Reports citations noted in data/reg_treatment.json note/later fields."""
    by_cit: dict[str, list[dict[str, str]]] = collections.defaultdict(list)
    for row in reg_treatment_rows:
        txt = ' '.join(filter(None, [row.get('note', ''), row.get('later', '')])).strip()
        if not txt:
            continue
        for m in US_CIT_RX.finditer(txt):
            cit = f'{m.group(1)} U.S. {m.group(2)}'
            by_cit[cit].append({
                'entry': f"{row.get('court')}/{row.get('case')}",
                'name': row.get('name', ''),
                'cfr': f"{row.get('title')}/{row.get('part')}",
                'outcome': row.get('outcome', ''),
                'note': txt,
            })
    return dict(by_cit)


def evaluate_candidate(
    cid: str,
    refs: list[list[Any]],
    case_meta: dict[str, Any],
    outlines: dict[str, dict[str, dict[str, Any]]],
    auth_parts: dict[str, set[str]] | None = None,
    crossrefs_by_cit: dict[str, list[dict[str, str]]] | None = None,
    consolidation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Summarize offline evidence and uncertainty for one unreviewed R2 case without assigning outcomes."""
    ref_audit = audit_cfr_refs(refs, outlines, auth_parts=auth_parts)
    max_mentions = max((int(r[2]) for r in refs), default=0)
    total_mentions = sum(int(r[2]) for r in refs)
    sectioned_parts = sum(1 for r in refs if r[3])

    cit = normalize_cit(case_meta.get('cit'))
    tags = list(case_meta.get('tg') or [])
    q_text = case_meta.get('q') or ''
    h_text = case_meta.get('h') or ''
    ds_text = case_meta.get('ds') or ''
    summary_blob = ' | '.join(filter(None, [q_text, h_text, ds_text]))

    positive_cues: list[str] = []
    caution_flags: list[str] = ['offline_no_opinion_text_or_bit']
    uncertainties: list[str] = [
        'Full opinion text and majority-vs-dissent opinion bit are on R2 only; local bycase stores counts/sections without context.'
    ]

    score = 0
    if 'admin' in tags:
        positive_cues.append('scotus_admin_tag')
        score += 3
    if summary_blob and VALIDITY_CUE_RX.search(summary_blob):
        positive_cues.append('validity_or_rulemaking_authority_cue_in_summary')
        score += 5
    if not summary_blob:
        caution_flags.append('missing_scotus_summary')
        uncertainties.append('scotus.js lacks q/h/ds summary text; rely only on primary opinion text on R2.')

    crossrefs = (crossrefs_by_cit or {}).get(cit, [])
    if crossrefs:
        statutory_note = all(
            'statute itself' in cr['note'].lower() or 'instead of deferring' in cr['note'].lower()
            for cr in crossrefs
        )
        affirmed = any('affirm' in cr['note'].lower() for cr in crossrefs)
        if statutory_note:
            caution_flags.append('reg_treatment_sc_statutory_note')
            uncertainties.append('Cross-referenced in data/reg_treatment.json as deciding the statute itself rather than rule deference/validity.')
            score -= 4
        elif affirmed:
            positive_cues.append('reg_treatment_sc_affirmance_crossref')
            score += 5
        else:
            positive_cues.append('reg_treatment_sc_mention_crossref')
            score += 2

    if max_mentions >= 15:
        positive_cues.append(f'high_cfr_density(max={max_mentions})')
        score += 4
    elif max_mentions >= 8:
        positive_cues.append(f'moderate_high_cfr_density(max={max_mentions})')
        score += 3
    elif max_mentions >= 4:
        positive_cues.append(f'moderate_cfr_density(max={max_mentions})')
        score += 2
    elif max_mentions <= 1 and len(refs) <= 1:
        caution_flags.append('low_cfr_density(max=1)')
        uncertainties.append('Single CFR mention in a single part may be an incidental/footnote citation rather than the challenged rule.')
        score -= 2

    if sectioned_parts > 0:
        positive_cues.append(f'sectioned_cfr_refs({sectioned_parts})')
        score += 1

    # Caution / potential non-validity flags
    if summary_blob and STATUTORY_OR_CONST_CUE_RX.search(summary_blob):
        caution_flags.append('statutory_preemption_immunity_or_constitutional_cue')
        uncertainties.append('Summary mentions preemption, FTCA/immunity, private right of action, or constitutional issue; verify whether rule validity itself was decided.')
        score -= 3
    if summary_blob and INTERPRETIVE_CUE_RX.search(summary_blob):
        caution_flags.append('possible_statutory_or_rule_interpretation_cue')
        uncertainties.append('Summary suggests statutory or regulatory interpretation/application; distinguish mere interpretation from a rule-validity holding.')
        score -= 2

    if ref_audit['all_empty_sections']:
        caution_flags.append('all_empty_sections_part_only_or_superseded')
        uncertainties.append('All bycase entries lack current CFR section pins (bare Part cite or superseded/renumbered section not in current outline).')
        score -= 2
    elif ref_audit['empty_section_parts']:
        caution_flags.append('partial_empty_sections')
        uncertainties.append(f"Empty-section parts ({', '.join(ref_audit['empty_section_parts'])}) may be bare Part cites or old/renumbered sections.")

    if ref_audit['section_cap_12_parts']:
        caution_flags.append('section_cap_12')
        uncertainties.append(f"Section list truncated at 12 in build_cfr_links.py ({', '.join(ref_audit['section_cap_12_parts'])}).")

    if ref_audit['missing_auth_parts']:
        caution_flags.append('missing_auth_mapping')

    if ref_audit['section_prefix_mismatches']:
        caution_flags.append('section_prefix_mismatch')
        bad_desc = ', '.join(
            f"{m['title_part']}:{m['section']}" for m in ref_audit['section_prefix_mismatches']
        )
        uncertainties.append(
            f"Raw CFR section prefix mismatch ({bad_desc}); raw section value(s) retained for verification."
        )

    if ref_audit['missing_titles'] or ref_audit['missing_parts'] or ref_audit['reserved_or_range_parts']:
        caution_flags.append('missing_or_ambiguous_outline_part')
        uncertainties.append('One or more referenced CFR parts are missing, reserved, or range-grouped in local outlines.')

    if refs and refs[0][0] == '26' and refs[0][1] == '1':
        caution_flags.append('broad_tax_part_26_1')
        uncertainties.append('26 C.F.R. Part 1 (Income Taxes) spans thousands of sections and often reflects application or superseded tax rules.')

    docket_part = cid.split('/', 1)[1] if '/' in cid else cid
    if re.search(r'\d+a\d+', docket_part, re.IGNORECASE) or re.search(r'\bapplications?\s+to\s+stay\b', summary_blob, re.IGNORECASE):
        caution_flags.append('stay_or_emergency_application_exclusion')
        uncertainties.append('Emergency stay/injunction posture (a-docket or stay application) is excluded from data/reg_treatment.json per PLANS/admin-law-search.md.')
        score -= 5

    cons_status = (consolidation or {}).get('status', 'unique')
    if cons_status == 'covered_by_local_companion':
        caution_flags.append('consolidated_with_local_763')
        uncertainties.append(f"Consolidated opinion already exists locally via {consolidation.get('local_members')}.")
        score -= 6
    elif cons_status == 'r2_companion_duplicate':
        caution_flags.append('consolidated_companion_duplicate')
        uncertainties.append(f"Consolidated companion of canonical R2 ID {consolidation.get('canonical_id')}.")
        score -= 6
    elif cons_status == 'review_conflict':
        caution_flags.append('consolidation_evidence_conflict')
        uncertainties.append(
            f"Conflicting or incomplete citation/PDF evidence with {consolidation.get('companions')} "
            f"({', '.join(consolidation.get('reasons', []))}); kept separate for review."
        )

    if score >= 7:
        triage_bucket = 'priority_high'
    elif score >= 4:
        triage_bucket = 'priority_check'
    elif positive_cues and any(
        f in caution_flags for f in (
            'statutory_preemption_immunity_or_constitutional_cue',
            'possible_statutory_or_rule_interpretation_cue',
            'all_empty_sections_part_only_or_superseded',
        )
    ):
        triage_bucket = 'caution_verify_scope'
    else:
        triage_bucket = 'low_signal'

    return {
        'case_id': cid,
        'name': case_meta.get('n', ''),
        'citation': cit,
        'decision_date': case_meta.get('dec', ''),
        'tags': tags,
        'question': q_text or None,
        'holding': h_text or None,
        'deck_summary': ds_text or None,
        'max_mentions': max_mentions,
        'total_mentions': total_mentions,
        'refs': refs,
        'ref_audit': ref_audit,
        'crossrefs': crossrefs,
        'consolidation': consolidation or {'status': 'unique'},
        'positive_cues': positive_cues,
        'caution_flags': caution_flags,
        'uncertainties': uncertainties,
        'triage_score': score,
        'triage_bucket': triage_bucket,
    }


NAMED_SPOTLIGHT_CASES = (
    ('Heckler v. Campbell', '1982/81-1983'),
    ('Verizon Communications, Inc. v. Federal Communications Commission', '2001/00-511'),
    ('Boeing Company v. United States', '2002/01-1209'),
    ('Sackett v. Environmental Protection Agency', '2022/21-454'),
)


def build_review_report(root: Path = ROOT, reading_limit: int = 20) -> dict[str, Any]:
    """Run the complete offline audit and reading-list selection against root."""
    cfr_dir = root / 'docs' / 'data' / 'cfr'
    bycase_dir = cfr_dir / 'bycase'
    op_index_path = root / 'docs' / 'data' / 'op-index.js'
    scotus_path = root / 'docs' / 'data' / 'scotus.js'
    reg_treatment_path = root / 'data' / 'reg_treatment.json'

    op_index = load_js_object(op_index_path)
    local_ids = set(op_index.get('ids', []))
    r2_ids = set(op_index.get('r2', []))
    scotus = load_js_object(scotus_path)
    cases = {c['id']: c for c in scotus.get('cases', [])}
    outlines = load_cfr_outlines(cfr_dir)
    auth_parts = load_cfr_auth(cfr_dir)
    reg_treatment_rows = json.loads(reg_treatment_path.read_text(encoding='utf-8'))

    bycase_info = load_bycase_shards(bycase_dir)
    sc_bycase: dict[str, list[list[Any]]] = bycase_info['sc_bycase']
    sc_ids = set(sc_bycase.keys())

    existing_sc_rows = [r for r in reg_treatment_rows if r.get('court') == 'sc']
    existing_sc_ids = {r['case'] for r in existing_sc_rows}
    crossrefs_by_cit = extract_reg_treatment_sc_crossrefs(reg_treatment_rows)

    sc_in_scotus = sc_ids & set(cases.keys())
    sc_missing_from_scotus = sorted(sc_ids - set(cases.keys()))
    sc_in_local = sc_ids & local_ids
    sc_in_r2 = sc_ids & r2_ids
    sc_in_neither = sorted(sc_ids - local_ids - r2_ids)
    r2_unreviewed_ids = sorted(sc_in_r2 - existing_sc_ids)

    consolidation = dedupe_consolidated_cases(sc_ids, sc_bycase, cases, local_ids, r2_ids)
    companion_info = consolidation['companion_info']

    # Count distinct R2 unreviewed opinion units after deduplicating verified consolidated pairs
    distinct_r2_unreviewed = [
        cid for cid in r2_unreviewed_ids
        if companion_info.get(cid, {}).get('status', 'unique')
        in ('unique', 'canonical_with_companions', 'review_conflict')
    ]

    # Audit all R2 unreviewed cases
    evaluated_all: list[dict[str, Any]] = []
    missing_title_refs: list[dict[str, str]] = []
    missing_part_refs: list[dict[str, str]] = []
    reserved_or_range_refs: list[dict[str, str]] = []
    section_prefix_mismatches: list[dict[str, str]] = []
    empty_section_ref_count = 0
    all_empty_cases = 0
    mixed_empty_cases = 0
    section_cap_12_cases: list[str] = []
    missing_auth_ref_count = 0
    total_r2_unreviewed_refs = 0

    for cid in r2_unreviewed_ids:
        refs = sc_bycase[cid]
        total_r2_unreviewed_refs += len(refs)
        ev = evaluate_candidate(
            cid,
            refs,
            cases.get(cid, {}),
            outlines,
            auth_parts=auth_parts,
            crossrefs_by_cit=crossrefs_by_cit,
            consolidation=companion_info.get(cid),
        )
        evaluated_all.append(ev)
        ra = ev['ref_audit']
        for tp in ra['missing_titles']:
            missing_title_refs.append({'case_id': cid, 'title_part': tp})
        for tp in ra['missing_parts']:
            missing_part_refs.append({'case_id': cid, 'title_part': tp})
        for tp in ra['reserved_or_range_parts']:
            reserved_or_range_refs.append({'case_id': cid, 'title_part': tp})
        for m in ra['section_prefix_mismatches']:
            section_prefix_mismatches.append({'case_id': cid, **m})
        empty_section_ref_count += len(ra['empty_section_parts'])
        if ra['all_empty_sections']:
            all_empty_cases += 1
        elif ra['empty_section_parts']:
            mixed_empty_cases += 1
        if ra['section_cap_12_parts']:
            section_cap_12_cases.append(cid)
        missing_auth_ref_count += len(ra['missing_auth_parts'])

    by_id = {ev['case_id']: ev for ev in evaluated_all}

    # Short reading list: deduplicated distinct R2 opinions ordered by triage score, then max/total mentions
    distinct_evaluated = [by_id[cid] for cid in distinct_r2_unreviewed]
    distinct_evaluated.sort(
        key=lambda ev: (ev['triage_score'], ev['max_mentions'], ev['total_mentions'], ev['decision_date']),
        reverse=True,
    )
    reading_list = distinct_evaluated[:reading_limit]

    spotlight: list[dict[str, Any]] = []
    for label, target_cid in NAMED_SPOTLIGHT_CASES:
        if target_cid in by_id:
            spotlight.append(by_id[target_cid])
        else:
            spotlight.append({'case_id': target_cid, 'name': label, 'missing': True})

    return {
        'counts': {
            'bycase_shards': bycase_info['shard_count'],
            'bycase_total_keys': bycase_info['total_keys'],
            'bycase_circuit_keys': bycase_info['circuit_count'],
            'bycase_sc_keys': len(sc_ids),
            'sc_in_scotus': len(sc_in_scotus),
            'sc_missing_from_scotus': sc_missing_from_scotus,
            'sc_in_local_763': len(sc_in_local),
            'sc_in_r2': len(sc_in_r2),
            'sc_in_neither': sc_in_neither,
            'reg_treatment_total': len(reg_treatment_rows),
            'reg_treatment_sc_existing': len(existing_sc_rows),
            'existing_sc_in_local_763': len(existing_sc_ids & local_ids),
            'existing_sc_in_r2': len(existing_sc_ids & r2_ids),
            'r2_unreviewed_ids': len(r2_unreviewed_ids),
            'r2_unreviewed_distinct_opinions': len(distinct_r2_unreviewed),
            'r2_unreviewed_total_refs': total_r2_unreviewed_refs,
            'outline_titles': len(outlines),
        },
        'deduplication': {
            'cross_shard_duplicates': bycase_info['cross_shard_duplicates'],
            'shard_mismatches': bycase_info['shard_mismatches'],
            'within_case_dup_refs': bycase_info['within_case_dup_refs'],
            'within_case_dup_cases': bycase_info['within_case_dup_cases'],
            'consolidated_groups': consolidation['consolidated_groups'],
            'consolidation_conflicts': consolidation['consolidation_conflicts'],
        },
        'ref_diagnostics': {
            'missing_title_refs': missing_title_refs,
            'missing_part_refs': missing_part_refs,
            'reserved_or_range_refs': reserved_or_range_refs,
            'section_prefix_mismatches': section_prefix_mismatches,
            'empty_section_refs': empty_section_ref_count,
            'all_empty_section_cases': all_empty_cases,
            'mixed_empty_section_cases': mixed_empty_cases,
            'section_cap_12_cases': section_cap_12_cases,
            'missing_auth_refs': missing_auth_ref_count,
        },
        'existing_sc_entries': [
            {
                'case_id': r['case'],
                'name': r['name'],
                'citation': r['cite'],
                'cfr': f"{r['title']}/{r['part']}",
                'sections': r['sections'],
                'in_r2': r['case'] in r2_ids,
                'in_local': r['case'] in local_ids,
            }
            for r in existing_sc_rows
        ],
        'spotlight': spotlight,
        'reading_list': reading_list,
    }


def format_text_report(report: dict[str, Any]) -> str:
    c = report['counts']
    d = report['deduplication']
    rd = report['ref_diagnostics']
    lines = [
        '=== Supreme Court Regulation Review List (Offline Audit) ===',
        f"bycase shards: {c['bycase_shards']} | total keys: {c['bycase_total_keys']} "
        f"(circuit: {c['bycase_circuit_keys']}, SC: {c['bycase_sc_keys']})",
        f"SC partition: local 763={c['sc_in_local_763']}, R2={c['sc_in_r2']}, unindexed={len(c['sc_in_neither'])}",
        f"Existing reg_treatment SC entries: {c['reg_treatment_sc_existing']} "
        f"(in R2={c['existing_sc_in_r2']}, in local={c['existing_sc_in_local_763']})",
        f"Unreviewed R2 SC IDs: {c['r2_unreviewed_ids']} -> distinct R2 opinions after consolidated dedupe: {c['r2_unreviewed_distinct_opinions']}",
        f"Deduplication: cross-shard dups={len(d['cross_shard_duplicates'])}, "
        f"shard mismatches={len(d['shard_mismatches'])}, "
        f"within-case dup refs={d['within_case_dup_refs']}, "
        f"consolidated groups={len(d['consolidated_groups'])}, "
        f"consolidation conflicts={len(d['consolidation_conflicts'])}",
        f"CFR outline diagnostics ({c['r2_unreviewed_total_refs']} refs across {c['r2_unreviewed_ids']} IDs, {c['outline_titles']} outline titles): "
        f"missing titles={len(rd['missing_title_refs'])}, missing parts={len(rd['missing_part_refs'])}, "
        f"reserved/range={len(rd['reserved_or_range_refs'])}, "
        f"section prefix mismatches={len(rd['section_prefix_mismatches'])}, "
        f"empty-section refs={rd['empty_section_refs']} "
        f"(all-empty cases={rd['all_empty_section_cases']}, mixed={rd['mixed_empty_section_cases']}), "
        f"12-section cap cases={len(rd['section_cap_12_cases'])}, "
        f"missing auth refs={rd['missing_auth_refs']}",
        '',
        '--- Named Spotlight Cases ---',
    ]
    for item in report['spotlight']:
        refs_str = ', '.join(
            f"{r['title_part']}(m={r['mentions']}, secs={r['sections'][:4]})"
            for r in item.get('ref_audit', {}).get('part_details', [])[:4]
        )
        lines.append(
            f"* {item['case_id']} | {item.get('citation', '')} | {item.get('name', '')} | "
            f"bucket={item.get('triage_bucket')} score={item.get('triage_score')} | {refs_str}"
        )
        lines.append(f"  cues={item.get('positive_cues')} | cautions={item.get('caution_flags')}")

    lines.append('')
    lines.append(f"--- Short Reading List (Top {len(report['reading_list'])} Distinct R2 Opinions; No Outcomes Assigned) ---")
    for idx, item in enumerate(report['reading_list'], 1):
        refs_str = ', '.join(
            f"{r['title_part']}(m={r['mentions']}, secs={r['sections'][:3]})"
            for r in item['ref_audit']['part_details'][:3]
        )
        lines.append(
            f"{idx:2d}. [{item['triage_bucket']} score={item['triage_score']}] {item['case_id']} | "
            f"{item['citation']} | {item['name']} | {refs_str}"
        )
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Offline audit of R2 Supreme Court CFR references for reg_treatment review.')
    ap.add_argument('--root', type=Path, default=ROOT, help='Repository root path')
    ap.add_argument('--limit', type=int, default=20, help='Maximum reading list entries to output')
    ap.add_argument('--json', action='store_true', help='Output JSON report to stdout')
    args = ap.parse_args(argv)
    report = build_review_report(root=args.root, reading_limit=args.limit)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_text_report(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
