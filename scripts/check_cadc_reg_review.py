#!/usr/bin/env python3
"""Offline reconciliation and primary-source reading list for D.C. Circuit (cadc) CFR references.

Reconciles ``cadc/*`` keys in ``docs/data/cfr/bycase/*.json`` against:
- ``docs/data/circuit-index/*.js``
- ``docs/data/circuit-moved.js``
- ``docs/data/ddc/ids.js`` (U.S. District Court for D.C. records split out of ``cadc``)
- ``data/reg_treatment.json``
- ``docs/data/ccit-flags.js`` (later circuit/Supreme Court history flag arrays: ``r``, ``rp``, ``o``, ``y``)
- ``docs/data/cfr/t*.json`` and ``docs/data/cfr/auth/*.json``

Produces diagnostic counts (redirects, ambiguous/missing targets, duplicate refs,
partially covered cases, CFR outline/authority checks, later-history cautions),
posture classification (distinguishing likely rule challenges from agency
orders/applications and incidental references without inferring outcomes), and a
short ranked reading list for primary-source opinion review while keeping
later-history flagged candidates visible for manual review. Performs no network
requests and makes no edits to ``data/`` or ``docs/``.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys
import warnings
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BYCASE_DIR = ROOT / 'docs' / 'data' / 'cfr' / 'bycase'
CIRCUIT_INDEX_DIR = ROOT / 'docs' / 'data' / 'circuit-index'
CIRCUIT_MOVED_PATH = ROOT / 'docs' / 'data' / 'circuit-moved.js'
DDC_IDS_PATH = ROOT / 'docs' / 'data' / 'ddc' / 'ids.js'
REG_TREATMENT_PATH = ROOT / 'data' / 'reg_treatment.json'
CCIT_FLAGS_PATH = ROOT / 'docs' / 'data' / 'ccit-flags.js'
CFR_DIR = ROOT / 'docs' / 'data' / 'cfr'
CFR_AUTH_DIR = CFR_DIR / 'auth'

CCIT_FLAG_KEYS = ('r', 'rp', 'o', 'y')
CCIT_FLAG_LABELS = {
    'r': 'negative history (reversed, vacated, overruled, or abrogated)',
    'rp': 'negative history in part (or on other grounds)',
    'o': 'superseded, disapproved, or possibly limited',
    'y': 'questioned',
}

TARGET_RE = re.compile(r'^([a-z0-9]+)/(\d{4})/(\d+)$')
DOCKET_SERIES_RE = re.compile(r'\b\d{2}-(\d)\d{3}\b')
SECTION_PREFIX_RE = re.compile(r'^([0-9]+[A-Za-z]?)\.')

AGENCY_RESP_RX = re.compile(
    r'\b(?:epa|environmental protection|fcc|federal communications|ferc|fed\.?\s*energy\s*regulatory|'
    r'sec|securities\s*(?:&|and)\s*exchange|ftc|federal trade|fda|food\s*(?:&|and)\s*drug|'
    r'nlrb|national labor relations|osha|msha|mine safety|fra|federal railroad|phmsa|fmc|faa|'
    r'fec|federal election|cfpb|consumer financial|cpsc|consumer product|eeoc|nrc|nuclear regulatory|'
    r'stb|surface transportation|dhs|homeland security|uscis|doi|interior|usda|agriculture|'
    r'hhs|health\s*(?:&|and)\s*human|cms|dol|department of labor|secretary of|'
    r'dot|department of transportation|department of (?:the\s+)?(?:energy|education|commerce|treasury|justice|state|labor|defense|interior)|'
    r'irs|internal revenue|board of governors|federal reserve|fdic|occ|comptroller|'
    r'postal regulatory|usps|postal service|copyright royalty|crb|national mediation|dea|atf|'
    r'army corps|fish\s*(?:&|and)\s*wildlife|administrator|commissioner|cmsnr)\b',
    re.I,
)

GROUP_PET_RX = re.compile(
    r"\b(?:ass'?n|association|institute|coalition|council|alliance|society|federation|union|"
    r'brotherhood|center|foundation|fund|sierra club|natural resources|environmental defense|'
    r'chamber of commerce|state of|commonwealth|tribe|nation|manufacturers|dealers|builders|'
    r'contractors|committee|network|airlines|telecom|cities|counties|public citizen|earthjustice|'
    r'center for biological|american petroleum|electric energy|national lifeline|wa alliance|'
    r'refugee and immigrant|priests for life|window covering|gpa midstream)\b',
    re.I,
)

ORDER_AGENCIES_RX = re.compile(
    r'\b(?:ferc|fed\.?\s*energy\s*regulatory|nlrb|national labor relations|dea|drug enforcement)\b',
    re.I,
)

ADJUD_PARTS = {
    ('29', '1614'),  # federal sector EEO complaints
    ('29', '1630'),  # ADA / Rehabilitation Act employment rules
    ('49', '821'),   # NTSB airman certificate proceedings
    ('5', '1201'),   # MSPB practices and procedures
    ('28', '16'),    # DOJ FOIA / Privacy Act
    ('28', '2'),     # Parole Commission individual decisions
    ('7', '1'),      # USDA administrative proceedings
    ('18', '385'),   # FERC rules of practice and procedure
    ('37', '385'),   # Copyright Royalty Board proceedings
    ('8', '103'),    # DHS immigration benefits / bond appeals
}

# Exact IDs already documented as read and left out in PLANS/duet-reg-treatment.md.
PRIOR_PLAN_EXCLUDED = {
    '4242828': 'PLANS/duet-reg-treatment.md: 2016 U.S. Sugar remand without vacatur on rehearing (844 F.3d 268)',
    '7891445': 'PLANS/duet-reg-treatment.md: National Citizens Committee for Broadcasting v. FCC (later reversed, 436 U.S. 775)',
    '2675544': 'PLANS/duet-reg-treatment.md: Electric Power Supply Ass\'n v. FERC (later reversed, 577 U.S. 260)',
    '2685100': 'PLANS/duet-reg-treatment.md: Halbig v. Burwell (vacated en banc / superseded by King v. Burwell)',
    '4387647': 'PLANS/duet-reg-treatment.md: U.S. Telecom v. FCC 2017 order (rules rescinded/replaced)',
    '627316': 'PLANS/duet-reg-treatment.md: Sweet Home v. Babbitt (later reversed, 515 U.S. 687)',
    '4775369': 'PLANS/duet-reg-treatment.md: POET Biorefining v. EPA (agency guidance, left for guidance stream)',
    '4848379': 'PLANS/duet-reg-treatment.md: American Lung Ass\'n v. EPA (later reversed, West Virginia v. EPA)',
    '370383': 'PLANS/duet-reg-treatment.md: Investment Company Institute v. Board of Governors (later reversed, 450 U.S. 46)',
    '804298': 'PLANS/duet-reg-treatment.md: Rural Cellular Ass\'n v. FCC (FCC order, CFR rule not named, replaced 2011)',
    '381794': 'PLANS/duet-reg-treatment.md: Agee v. Muskie (later reversed, Haig v. Agee, 453 U.S. 280)',
    '3212977': 'PLANS/duet-reg-treatment.md: U.S. Telecom Ass\'n v. FCC (2015 Open Internet rule rescinded/replaced)',
    '4772702': 'PLANS/duet-reg-treatment.md: AT&T v. FCC (2020) (interpretation/application of regulation)',
    '4775109': 'PLANS/duet-reg-treatment.md: AT&T Corp. v. FCC (2020 public copy; interpretation/application)',
}


def _strip_js_assignment(raw: str) -> Any:
    """Parse the JSON payload from a ``window.X = ...;`` or ``window.X["k"] = [...];`` JS file."""
    matches = list(re.finditer(r'(?:\]|\w)\s*=\s*(?=[\[{])', raw))
    if not matches:
        raise ValueError('No JSON object/array assignment found in JS payload')
    return json.loads(raw[matches[-1].end():].strip().rstrip(';'))


def _merge_bycase_rows(existing_rows: list[list[Any]], new_rows: list[list[Any]]) -> list[list[Any]]:
    """Merge duplicate shard entries for one case key without losing distinct parts or sections."""
    by_part: dict[tuple[str, str], tuple[int, list[str]]] = {}
    for row in list(existing_rows) + list(new_rows):
        title, part, mentions, secs = str(row[0]), str(row[1]), int(row[2]), [str(s) for s in row[3]]
        tp = (title, part)
        if tp not in by_part:
            by_part[tp] = (mentions, list(dict.fromkeys(secs)))
        else:
            prev_m, prev_secs = by_part[tp]
            merged_secs = list(dict.fromkeys(prev_secs + secs))
            by_part[tp] = (max(prev_m, mentions), merged_secs)
    merged = [[t, p, m, secs] for (t, p), (m, secs) in by_part.items()]
    merged.sort(key=lambda r: (-r[2], r[0], r[1]))
    return merged


def load_bycase_shards(
    bycase_dir: Path = BYCASE_DIR,
    duplicates: list[dict[str, Any]] | None = None,
) -> dict[str, list[list[Any]]]:
    """Load all ``docs/data/cfr/bycase/*.json`` shards, detecting and reporting duplicate keys."""
    bycase: dict[str, list[list[Any]]] = {}
    seen_shards: dict[str, list[tuple[str, list[list[Any]]]]] = {}
    for p in sorted(bycase_dir.glob('*.json')):
        with p.open(encoding='utf-8') as f:
            data = json.load(f)
        for k, v in data.items():
            if k in bycase:
                prev_entries = seen_shards[k]
                first_shard = prev_entries[0][0]
                is_identical = all(prev_v == v for _, prev_v in prev_entries)
                status = 'identical' if is_identical else 'conflicting'
                rec = {
                    'key': k,
                    'status': status,
                    'first_shard': first_shard,
                    'duplicate_shard': p.name,
                    'shards': [s for s, _ in prev_entries] + [p.name],
                    'existing_rows': bycase[k],
                    'new_rows': v,
                }
                if duplicates is not None:
                    duplicates.append(rec)
                else:
                    warnings.warn(
                        f"Duplicate bycase key {k!r} ({status}) in {p.name}; already loaded from {first_shard}",
                        stacklevel=2,
                    )
                prev_entries.append((p.name, v))
                if not is_identical:
                    bycase[k] = _merge_bycase_rows(bycase[k], v)
            else:
                seen_shards[k] = [(p.name, v)]
                bycase[k] = v
    return bycase


def load_bycase_shards_with_report(
    bycase_dir: Path = BYCASE_DIR,
) -> tuple[dict[str, list[list[Any]]], list[dict[str, Any]]]:
    """Load all ``docs/data/cfr/bycase/*.json`` shards and return ``(bycase, duplicate_reports)``."""
    duplicates: list[dict[str, Any]] = []
    bycase = load_bycase_shards(bycase_dir=bycase_dir, duplicates=duplicates)
    return bycase, duplicates


def load_circuit_indexes(index_dir: Path = CIRCUIT_INDEX_DIR) -> dict[str, list[dict[str, Any]]]:
    """Load all ``docs/data/circuit-index/*.js`` files, preserving duplicate IDs as lists."""
    by_id: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for p in sorted(index_dir.glob('*.js')):
        stem = p.stem
        if '-' not in stem:
            continue
        court, year = stem.split('-', 1)
        with p.open(encoding='utf-8') as f:
            arr = _strip_js_assignment(f.read())
        for rec in arr:
            cid = str(rec.get('i', ''))
            if not cid:
                continue
            by_id[cid].append({
                'court': court,
                'year': year,
                'file': p.name,
                'record': rec,
            })
    return dict(by_id)


def load_circuit_moved(moved_path: Path = CIRCUIT_MOVED_PATH) -> dict[str, str]:
    """Load ``docs/data/circuit-moved.js`` as ``{old_id: 'court/year/new_id'}``."""
    with moved_path.open(encoding='utf-8') as f:
        data = _strip_js_assignment(f.read())
    return {str(k): str(v) for k, v in data.items()}


def load_ddc_ids(ddc_ids_path: Path = DDC_IDS_PATH) -> set[str]:
    """Load ``docs/data/ddc/ids.js`` as a set of string cluster IDs."""
    if not ddc_ids_path.exists():
        return set()
    with ddc_ids_path.open(encoding='utf-8') as f:
        arr = _strip_js_assignment(f.read())
    return {str(x) for x in arr}


def load_reg_treatment(rt_path: Path = REG_TREATMENT_PATH) -> list[dict[str, Any]]:
    """Load ``data/reg_treatment.json``."""
    with rt_path.open(encoding='utf-8') as f:
        return json.load(f)


def validate_ccit_flags(ccit_flags: Any, source: str = 'ccit-flags') -> dict[str, list[str]]:
    """Validate ``ccit-flags`` mapping shape, required keys (r/rp/o/y), and string ID lists."""
    if not isinstance(ccit_flags, dict):
        raise ValueError(
            f'{source}: expected mapping with keys {list(CCIT_FLAG_KEYS)}, got {type(ccit_flags).__name__}'
        )
    missing = [k for k in CCIT_FLAG_KEYS if k not in ccit_flags]
    if missing:
        raise ValueError(f"{source}: missing required ccit-flags key(s): {', '.join(missing)}")

    ordered_keys = list(CCIT_FLAG_KEYS) + sorted(k for k in ccit_flags if k not in CCIT_FLAG_KEYS)
    normalized: dict[str, list[str]] = {}
    for flag_key in ordered_keys:
        items = ccit_flags[flag_key]
        if not isinstance(items, list):
            raise ValueError(
                f'{source}: ccit-flags key {flag_key!r} must be a list of case IDs, got {type(items).__name__}'
            )
        cleaned: list[str] = []
        for idx, item in enumerate(items):
            if not isinstance(item, str) or not item.strip() or item != item.strip():
                raise ValueError(
                    f'{source}: ccit-flags key {flag_key!r} entry at index {idx} must be a non-empty case ID string, got {item!r}'
                )
            cleaned.append(item)
        normalized[flag_key] = cleaned
    return normalized


def load_ccit_flags(flags_path: Path | None = None) -> dict[str, list[str]]:
    """Load and validate ``docs/data/ccit-flags.js`` into ``{'r': [...], 'rp': [...], 'o': [...], 'y': [...]}``."""
    path = CCIT_FLAGS_PATH if flags_path is None else Path(flags_path)
    if not path.is_file():
        raise FileNotFoundError(f'Missing ccit-flags file: {path}')
    raw = path.read_text(encoding='utf-8')
    try:
        data = _strip_js_assignment(raw)
    except ValueError as exc:
        raise ValueError(f'Malformed ccit-flags payload in {path}: {exc}') from exc
    return validate_ccit_flags(data, source=str(path))


def index_ccit_flags(ccit_flags: dict[str, list[str]]) -> dict[str, Any]:
    """Index validated ``ccit-flags.js`` arrays by ID, deduplicating flags and recording duplicates."""
    raw = validate_ccit_flags(ccit_flags, source='ccit_flags')
    ordered_keys = list(CCIT_FLAG_KEYS) + sorted(k for k in raw if k not in CCIT_FLAG_KEYS)
    array_counts: dict[str, int] = {}
    id_to_flags: dict[str, list[str]] = collections.defaultdict(list)
    within_array_duplicates: list[dict[str, Any]] = []

    for flag_key in ordered_keys:
        items = raw[flag_key]
        array_counts[flag_key] = len(items)
        counts_here = collections.Counter(items)
        for cid, cnt in sorted(counts_here.items()):
            if cnt > 1:
                within_array_duplicates.append({
                    'id': cid,
                    'flag': flag_key,
                    'count': cnt,
                })
            if flag_key not in id_to_flags[cid]:
                id_to_flags[cid].append(flag_key)

    cross_array_duplicates = [
        {'id': cid, 'flags': flags}
        for cid, flags in sorted(id_to_flags.items())
        if len(flags) > 1
    ]
    return {
        'id_to_flags': dict(id_to_flags),
        'array_counts': array_counts,
        'distinct_ids': len(id_to_flags),
        'within_array_duplicates': within_array_duplicates,
        'cross_array_duplicates': cross_array_duplicates,
    }


def load_cfr_outlines(cfr_dir: Path = CFR_DIR) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[tuple[str, str], str]]:
    """Load ``docs/data/cfr/t*.json`` into active parts, reserved parts, and headings."""
    active: dict[str, set[str]] = {}
    reserved: dict[str, set[str]] = collections.defaultdict(set)
    headings: dict[tuple[str, str], str] = {}
    for p in sorted(cfr_dir.glob('t*.json')):
        title = p.stem[1:]
        with p.open(encoding='utf-8') as f:
            obj = json.load(f)
        act: set[str] = set()
        for part, heading in obj.get('parts', []):
            headings[(title, part)] = heading
            if 'reserved' in heading.lower():
                reserved[title].add(part)
            else:
                act.add(part)
        active[title] = act
    return active, dict(reserved), headings


def load_cfr_auth(auth_dir: Path = CFR_AUTH_DIR) -> dict[str, set[str]]:
    """Load ``docs/data/cfr/auth/*.json`` into ``{title: set(parts)}``."""
    out: dict[str, set[str]] = {}
    if not auth_dir.exists():
        return out
    for p in sorted(auth_dir.glob('*.json')):
        with p.open(encoding='utf-8') as f:
            obj = json.load(f)
        out[p.stem] = set(obj.get('p', {}).keys())
    return out


def normalize_case_name(name: str) -> str:
    return ' '.join((name or '').lower().split())


def section_matches_part(part: str, section: str) -> bool:
    m = SECTION_PREFIX_RE.match(section or '')
    return bool(m and m.group(1) == part and len(section) > len(part) + 1)


def resolve_circuit_key(
    source_key: str,
    by_id: dict[str, list[dict[str, Any]]],
    moved_map: dict[str, str],
    ddc_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Resolve one ``<court>/<id>`` key against circuit-index, circuit-moved, and ddc IDs.

    Fails closed on duplicate index hits, malformed redirects, self-redirects,
    chained redirects, or court/year mismatches.
    """
    ddc_ids = ddc_ids or set()
    if '/' not in source_key:
        return {
            'source_key': source_key,
            'status': 'ambiguous_target',
            'reason': 'malformed_source_key',
        }
    source_court, raw_id = source_key.split('/', 1)
    idx_hits = by_id.get(raw_id, [])
    moved_target = moved_map.get(raw_id)

    if moved_target is not None:
        m = TARGET_RE.fullmatch(moved_target)
        if not m:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'malformed_redirect',
                'redirect_raw': moved_target,
            }
        tgt_court, tgt_year, tgt_id = m.groups()

        # Same-court self-redirect is invalid; cross-court same-ID migration is valid
        # only if raw_id resolves uniquely to that target court in circuit-index.
        if tgt_court == source_court and tgt_id == raw_id:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'self_redirect',
                'redirect_raw': moved_target,
            }

        if idx_hits and not (len(idx_hits) == 1 and idx_hits[0]['court'] == tgt_court and tgt_id == raw_id and tgt_court != source_court):
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'both_direct_and_moved',
                'redirect_raw': moved_target,
                'index_hits': len(idx_hits),
            }

        if tgt_id != raw_id and tgt_id in moved_map:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'chained_redirect',
                'redirect_raw': moved_target,
                'next_redirect': moved_map[tgt_id],
            }

        tgt_hits = by_id.get(tgt_id, [])
        if not tgt_hits:
            return {
                'source_key': source_key,
                'status': 'missing_target',
                'reason': 'missing_redirect_target',
                'redirect_raw': moved_target,
            }
        if len(tgt_hits) > 1:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'ambiguous_redirect_target',
                'redirect_raw': moved_target,
                'index_hits': len(tgt_hits),
            }

        hit = tgt_hits[0]
        rec = hit['record']
        rec_year = str(rec.get('d') or '').strip()[:4]
        if hit['court'] != tgt_court or hit['year'] != tgt_year or (rec_year and rec_year != tgt_year):
            mismatch: dict[str, Any] = {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'redirect_target_mismatch',
                'redirect_raw': moved_target,
                'actual': f"{hit['court']}/{hit['year']}/{tgt_id}",
            }
            if rec_year:
                mismatch['decision_year'] = rec_year
            return mismatch

        status = 'resolved_redirect' if tgt_court == 'cadc' else 'cross_court'
        reason = 'moved_to_cadc' if tgt_court == 'cadc' else 'cross_court_redirect'
        return {
            'source_key': source_key,
            'status': status,
            'reason': reason,
            'canonical_court': tgt_court,
            'canonical_year': tgt_year,
            'canonical_id': tgt_id,
            'canonical_key': moved_target,
            'record': rec,
            'redirect_raw': moved_target,
        }

    # Not in circuit-moved.js
    if idx_hits:
        if len(idx_hits) > 1:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'ambiguous_index_id',
                'index_hits': len(idx_hits),
                'files': [h.get('file', '') for h in idx_hits],
            }
        hit = idx_hits[0]
        if hit['court'] != source_court:
            return {
                'source_key': source_key,
                'status': 'ambiguous_target',
                'reason': 'index_court_mismatch',
                'actual': f"{hit['court']}/{hit['year']}/{raw_id}",
            }
        return {
            'source_key': source_key,
            'status': 'resolved_direct',
            'reason': 'direct_index_match',
            'canonical_court': hit['court'],
            'canonical_year': hit['year'],
            'canonical_id': raw_id,
            'canonical_key': f"{hit['court']}/{hit['year']}/{raw_id}",
            'record': hit['record'],
        }

    if raw_id in ddc_ids and source_court == 'cadc':
        return {
            'source_key': source_key,
            'status': 'excluded_ddc',
            'reason': 'district_court_ddc',
        }

    return {
        'source_key': source_key,
        'status': 'missing_target',
        'reason': 'missing_from_index',
    }


def canonicalize_reg_treatment(
    rt_rows: list[dict[str, Any]],
    by_id: dict[str, list[dict[str, Any]]],
    moved_map: dict[str, str],
) -> dict[str, Any]:
    """Canonicalize ``data/reg_treatment.json`` rows so moved IDs match canonical targets."""
    covered_pairs: set[tuple[str, str, str, str]] = set()
    covered_by_case: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    redirects: list[dict[str, str]] = []
    unresolved: list[dict[str, Any]] = []

    for row in rt_rows:
        court = str(row.get('court', ''))
        raw_case = str(row.get('case', ''))
        title = str(row.get('title', ''))
        part = str(row.get('part', ''))
        outcome = str(row.get('outcome', ''))
        name = str(row.get('name', ''))

        if court == 'sc':
            canon_court, canon_cid = 'sc', raw_case
        else:
            res = resolve_circuit_key(f'{court}/{raw_case}', by_id, moved_map)
            if res['status'] in ('resolved_direct', 'resolved_redirect', 'cross_court'):
                canon_court = res['canonical_court']
                canon_cid = res['canonical_id']
                if res['status'] in ('resolved_redirect', 'cross_court'):
                    redirects.append({
                        'court': court,
                        'raw_case': raw_case,
                        'canonical_key': res['canonical_key'],
                        'title': title,
                        'part': part,
                        'name': name,
                    })
            else:
                canon_court, canon_cid = court, raw_case
                unresolved.append({
                    'court': court,
                    'raw_case': raw_case,
                    'status': res['status'],
                    'reason': res['reason'],
                    'title': title,
                    'part': part,
                    'name': name,
                })

        covered_pairs.add((canon_court, canon_cid, title, part))
        covered_by_case[(canon_court, canon_cid)].append({
            'title': title,
            'part': part,
            'outcome': outcome,
            'raw_case': raw_case,
            'name': name,
            'date': str(row.get('date', '')),
        })

    return {
        'total_entries': len(rt_rows),
        'cadc_entries': sum(1 for r in rt_rows if r.get('court') == 'cadc'),
        'covered_pairs': covered_pairs,
        'covered_by_case': dict(covered_by_case),
        'redirects': redirects,
        'unresolved': unresolved,
    }


def classify_case_posture(
    record: dict[str, Any],
    uncovered_parts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Classify a canonical D.C. Circuit candidate without inferring any validity outcome."""
    name = str(record.get('n') or '')
    nl = name.lower()
    cite = str(record.get('c') or '')
    no = str(record.get('no') or '')
    dm = DOCKET_SERIES_RE.search(no)
    dseries = dm.group(1) if dm else ''

    top = uncovered_parts[0]
    top_tp = (top['title'], top['part'])
    max_mentions = top['mentions']
    has_sections = any(bool(p['sections']) for p in uncovered_parts)

    pet = name.split(' v. ', 1)[0] if ' v. ' in name else name
    resp = name.split(' v. ', 1)[1] if ' v. ' in name else ''
    is_group = bool(GROUP_PET_RX.search(pet))
    is_agency_resp = bool(AGENCY_RESP_RX.search(resp)) or dseries == '1'

    reasons: list[str] = []
    if nl.startswith(('united states v.', 'u.s. v.', 'in re ')) or dseries == '3':
        posture = 'criminal_or_enforcement'
        reasons.append('criminal/enforcement or In re posture')
    elif 'f. app' in cite.lower():
        posture = 'unpublished_order'
        reasons.append('unpublished Federal Appendix summary disposition')
    elif max_mentions < 3 or not has_sections:
        posture = 'incidental_or_low_signal'
        if max_mentions < 3:
            reasons.append(f'low CFR mention count (max {max_mentions})')
        if not has_sections:
            reasons.append('part-only CFR reference with no specific sections')
    elif top_tp in ADJUD_PARTS and not is_group:
        posture = 'likely_order_or_application'
        reasons.append(f'part {top_tp[0]} CFR {top_tp[1]} typically reflects individual adjudication/procedure')
    elif dseries == '7' or (not is_agency_resp and dseries != '5'):
        posture = 'private_or_unclear_posture'
        reasons.append('private respondent or non-agency civil posture')
    elif ORDER_AGENCIES_RX.search(resp) and not is_group:
        posture = 'likely_order_or_application'
        reasons.append('non-association petitioner against FERC/NLRB/DEA often reflects tariff/licensing/ULP/revocation order')
    elif top_tp == ('17', '240') and any(s.startswith('240.21F') for s in top['sections']) and not is_group:
        posture = 'likely_order_or_application'
        reasons.append('individual SEC whistleblower award review (17 CFR 240.21F)')
    elif top_tp == ('29', '102') and not is_group:
        posture = 'likely_order_or_application'
        reasons.append('individual employer NLRB procedural/representation order (29 CFR 102)')
    else:
        posture = 'likely_rule_challenge'
        if dseries == '1':
            reasons.append('direct agency petition (1xxx docket)')
        elif dseries == '5':
            reasons.append('federal civil APA appeal (5xxx docket)')
        if is_group:
            reasons.append('trade/advocacy/governmental/institutional petitioner')
        if is_agency_resp and dseries != '1':
            reasons.append('federal agency/official respondent')
        reasons.append(f'{max_mentions} CFR mentions in {top_tp[0]} CFR part {top_tp[1]}')

    return {
        'posture': posture,
        'docket_series': dseries,
        'is_group_petitioner': is_group,
        'is_agency_respondent': is_agency_resp,
        'reasons': reasons,
    }


def score_candidate(
    candidate: dict[str, Any],
) -> int:
    """Deterministic priority score for ranking primary-source reading candidates."""
    top = candidate['uncovered_parts'][0]
    score = top['mentions'] * 2 + min(len(top['sections']), 12) * 2
    if candidate['is_group_petitioner']:
        score += 10
    if candidate['docket_series'] == '1':
        score += 6
    if candidate['partially_covered']:
        score += 8
    if candidate['sc_review_present']:
        score -= 25
    if candidate['prior_plan_note']:
        score -= 50
    return score


def reconcile_cadc_bycase(
    bycase: dict[str, list[list[Any]]],
    by_id: dict[str, list[dict[str, Any]]],
    moved_map: dict[str, str],
    ddc_ids: set[str],
    rt_rows: list[dict[str, Any]],
    active_parts: dict[str, set[str]],
    reserved_parts: dict[str, set[str]],
    auth_parts: dict[str, set[str]],
    prior_plan_notes: dict[str, str] | None = None,
    bycase_duplicates: list[dict[str, Any]] | None = None,
    ccit_flags: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Reconcile all ``cadc/*`` keys in ``bycase`` and produce diagnostics and ranked candidates."""
    prior_plan_notes = PRIOR_PLAN_EXCLUDED if prior_plan_notes is None else prior_plan_notes
    bycase_duplicates = list(bycase_duplicates or [])
    ccit_flags_available = ccit_flags is not None
    if ccit_flags is not None:
        ccit_index = index_ccit_flags(ccit_flags)
    else:
        ccit_index = {
            'id_to_flags': {},
            'array_counts': {k: 0 for k in CCIT_FLAG_KEYS},
            'distinct_ids': 0,
            'within_array_duplicates': [],
            'cross_array_duplicates': [],
        }
    ccit_id_to_flags = ccit_index['id_to_flags']
    ccit_ordered_keys = list(CCIT_FLAG_KEYS) + sorted(
        k for k in ccit_index['array_counts'] if k not in CCIT_FLAG_KEYS
    )
    moved_aliases_by_target: dict[str, set[str]] = collections.defaultdict(set)
    for old_id, tgt in moved_map.items():
        m = TARGET_RE.fullmatch(tgt)
        if m and m.group(1) == 'cadc':
            moved_aliases_by_target[tgt].add(str(old_id))
    rt_info = canonicalize_reg_treatment(rt_rows, by_id, moved_map)
    covered_pairs = rt_info['covered_pairs']
    covered_by_case = rt_info['covered_by_case']

    cadc_keys = sorted(k for k in bycase if k.startswith('cadc/'))
    resolution_counts: collections.Counter[str] = collections.Counter()
    resolution_reasons: collections.Counter[str] = collections.Counter()
    flagged_keys: list[dict[str, Any]] = []
    incoming_cross_court: list[dict[str, Any]] = []

    # Merge canonical cadc cases and preserve distinct (title, part) pairs.
    # canonical_cases[cid] = {'record': rec, 'canonical_key': ..., 'source_keys': [...], 'parts': {(t,p): {'mentions': int, 'sections': set, 'raw_mentions': [...]}}}
    canonical_cases: dict[str, dict[str, Any]] = {}
    mention_discrepancies: list[dict[str, Any]] = []

    def _merge_key(source_key: str, res: dict[str, Any]) -> None:
        cid = res['canonical_id']
        entry = canonical_cases.setdefault(cid, {
            'canonical_id': cid,
            'canonical_key': res['canonical_key'],
            'record': res['record'],
            'source_keys': [],
            'parts': {},
        })
        if source_key not in entry['source_keys']:
            entry['source_keys'].append(source_key)
        for row in bycase.get(source_key, []):
            title, part, mentions, secs = str(row[0]), str(row[1]), int(row[2]), list(row[3])
            tp = (title, part)
            if tp not in entry['parts']:
                entry['parts'][tp] = {
                    'mentions': mentions,
                    'sections': set(secs),
                    'per_source': [(source_key, mentions, secs)],
                }
            else:
                p = entry['parts'][tp]
                prev_m = p['mentions']
                prev_secs = set(p['sections'])
                p['mentions'] = max(prev_m, mentions)
                p['sections'].update(secs)
                p['per_source'].append((source_key, mentions, secs))
                if prev_m != mentions or prev_secs != set(secs):
                    mention_discrepancies.append({
                        'canonical_id': cid,
                        'title': title,
                        'part': part,
                        'sources': [(sk, m) for sk, m, _ in p['per_source']],
                    })

    for k in cadc_keys:
        res = resolve_circuit_key(k, by_id, moved_map, ddc_ids)
        resolution_counts[res['status']] += 1
        resolution_reasons[res['reason']] += 1
        if res['status'] in ('resolved_direct', 'resolved_redirect'):
            _merge_key(k, res)
        else:
            flagged_keys.append({
                'source_key': k,
                'status': res['status'],
                'reason': res['reason'],
                'detail': {x: res[x] for x in ('redirect_raw', 'canonical_key', 'actual', 'decision_year', 'files') if x in res},
            })

    # Check non-cadc keys in bycase that redirect into cadc via circuit-moved.js.
    for k in sorted(bycase):
        if k.startswith('cadc/') or '/' not in k:
            continue
        _, raw_id = k.split('/', 1)
        tgt = moved_map.get(raw_id)
        if tgt and tgt.startswith('cadc/'):
            res = resolve_circuit_key(k, by_id, moved_map, ddc_ids)
            incoming_cross_court.append({
                'source_key': k,
                'status': res['status'],
                'reason': res['reason'],
                'canonical_key': res.get('canonical_key'),
            })

    # Detect possible companion / duplicate opinions sharing (date, normalized_name).
    by_name_date: dict[tuple[str, str], list[str]] = collections.defaultdict(list)
    for cid, cinfo in canonical_cases.items():
        rec = cinfo['record']
        by_name_date[(str(rec.get('d') or ''), normalize_case_name(str(rec.get('n') or '')))].append(cid)
    companion_groups = {
        k: sorted(v) for k, v in by_name_date.items() if len(v) > 1 and k[0] and k[1]
    }
    companion_id_to_peers: dict[str, list[str]] = {}
    for _, cids in companion_groups.items():
        for cid in cids:
            companion_id_to_peers[cid] = [x for x in cids if x != cid]

    # Exclude covered (cadc, cid, title, part) pairs and preserve distinct uncovered parts.
    fully_covered_cases: list[dict[str, Any]] = []
    partially_covered_cases: list[dict[str, Any]] = []
    covered_pairs_excluded = 0
    total_canonical_pairs = 0
    total_uncovered_pairs = 0
    cfr_diag = collections.Counter()
    posture_counts: collections.Counter[str] = collections.Counter()
    candidates: list[dict[str, Any]] = []

    for cid, cinfo in canonical_cases.items():
        rec = cinfo['record']
        covered_here: list[dict[str, Any]] = []
        uncovered_here: list[dict[str, Any]] = []

        for (title, part), pinfo in cinfo['parts'].items():
            total_canonical_pairs += 1
            if ('cadc', cid, title, part) in covered_pairs:
                covered_pairs_excluded += 1
                covered_here.append({
                    'title': title,
                    'part': part,
                    'mentions': pinfo['mentions'],
                    'sections': sorted(pinfo['sections']),
                })
                continue

            total_uncovered_pairs += 1
            secs = sorted(pinfo['sections'])
            in_active = part in active_parts.get(title, set())
            in_reserved = part in reserved_parts.get(title, set())
            in_auth = part in auth_parts.get(title, set())
            bad_secs = [s for s in secs if not section_matches_part(part, s)]

            if not in_active:
                cfr_diag['reserved_outline_parts' if in_reserved else 'missing_outline_parts'] += 1
            if not in_auth:
                cfr_diag['missing_auth_mappings'] += 1
            if not secs:
                cfr_diag['empty_sections'] += 1
            if len(secs) >= 12:
                cfr_diag['section_cap_12_hits'] += 1
            if bad_secs:
                cfr_diag['section_prefix_mismatches'] += 1

            uncovered_here.append({
                'title': title,
                'part': part,
                'mentions': pinfo['mentions'],
                'sections': secs,
                'in_active_outline': in_active,
                'in_reserved_outline': in_reserved,
                'in_auth': in_auth,
                'section_prefix_mismatches': bad_secs,
            })

        uncovered_here.sort(key=lambda x: (-x['mentions'], -len(x['sections']), int(x['title']) if x['title'].isdigit() else 999, x['part']))

        if covered_here and not uncovered_here:
            fully_covered_cases.append({
                'canonical_id': cid,
                'canonical_key': cinfo['canonical_key'],
                'name': rec.get('n') or '',
                'date': rec.get('d') or '',
                'covered_parts': covered_here,
            })
            continue

        if covered_here and uncovered_here:
            partially_covered_cases.append({
                'canonical_id': cid,
                'canonical_key': cinfo['canonical_key'],
                'name': rec.get('n') or '',
                'date': rec.get('d') or '',
                'cite': rec.get('c') or '',
                'covered_parts': covered_here,
                'uncovered_parts': uncovered_here,
            })

        posture_info = classify_case_posture(rec, uncovered_here)
        posture_counts[posture_info['posture']] += 1

        source_alias_ids = {sk.split('/', 1)[1] for sk in cinfo['source_keys'] if '/' in sk}
        moved_aliases = sorted(
            (source_alias_ids | moved_aliases_by_target.get(cinfo['canonical_key'], set())) - {cid}
        )
        ccit_flag_matches: list[dict[str, Any]] = []
        matched_flag_set: set[str] = set()
        for check_id, kind in [(cid, 'canonical')] + [(aid, 'moved_alias') for aid in moved_aliases]:
            flags_here = ccit_id_to_flags.get(check_id, [])
            if flags_here:
                ccit_flag_matches.append({
                    'id': check_id,
                    'kind': kind,
                    'flags': list(flags_here),
                })
                matched_flag_set.update(flags_here)
        cand_ccit_flags = [k for k in ccit_ordered_keys if k in matched_flag_set]
        moved_alias_ids_matched = [m['id'] for m in ccit_flag_matches if m['kind'] == 'moved_alias']

        cand = {
            'canonical_id': cid,
            'canonical_key': cinfo['canonical_key'],
            'source_keys': cinfo['source_keys'],
            'moved_aliases': moved_aliases,
            'name': str(rec.get('n') or ''),
            'date': str(rec.get('d') or ''),
            'cite': str(rec.get('c') or ''),
            'docket': str(rec.get('no') or ''),
            'sc_review_present': bool(rec.get('rv')),
            'sc_review': rec.get('rv') or [],
            'ccit_flag_present': bool(cand_ccit_flags),
            'ccit_flags': cand_ccit_flags,
            'ccit_flag_labels': [CCIT_FLAG_LABELS.get(k, k) for k in cand_ccit_flags],
            'ccit_flag_matches': ccit_flag_matches,
            'ccit_flagged_via_moved_alias': bool(moved_alias_ids_matched),
            'ccit_moved_alias_ids_matched': moved_alias_ids_matched,
            'later_history_caution': bool(rec.get('rv')) or bool(cand_ccit_flags),
            'partially_covered': bool(covered_here),
            'covered_parts': covered_here,
            'rt_covered_parts': covered_by_case.get(('cadc', cid), []),
            'uncovered_parts': uncovered_here,
            'prior_plan_note': prior_plan_notes.get(cid, ''),
            'companion_ids': companion_id_to_peers.get(cid, []),
            'missing_auth_parts': [f"{p['title']}/{p['part']}" for p in uncovered_here if not p['in_auth']],
            'section_cap_12_parts': [f"{p['title']}/{p['part']}" for p in uncovered_here if len(p['sections']) >= 12],
            **posture_info,
        }
        cand['score'] = score_candidate(cand)
        candidates.append(cand)

    # Identify reg_treatment cadc pairs not present in bycase (e.g. 807354 on 21/1141).
    rt_pairs_absent_from_bycase: list[dict[str, Any]] = []
    for (court, cid), entries in sorted(covered_by_case.items()):
        if court != 'cadc':
            continue
        cparts = canonical_cases.get(cid, {}).get('parts', {})
        for e in entries:
            if (e['title'], e['part']) not in cparts:
                rt_pairs_absent_from_bycase.append({
                    'canonical_id': cid,
                    'raw_case': e['raw_case'],
                    'title': e['title'],
                    'part': e['part'],
                    'name': e['name'],
                    'bycase_parts': [f'{t}/{p}' for t, p in sorted(cparts)],
                })

    candidates.sort(key=lambda c: (-c['score'], -c['uncovered_parts'][0]['mentions'], c['date'], c['canonical_id']))
    if ccit_flags_available:
        clean_rule_candidates = [
            c for c in candidates
            if c['posture'] == 'likely_rule_challenge'
            and not c['sc_review_present']
            and not c['ccit_flag_present']
            and not c['prior_plan_note']
        ]
    else:
        clean_rule_candidates = []
    ccit_flagged_rule_candidates = [
        c for c in candidates
        if c['posture'] == 'likely_rule_challenge'
        and c['ccit_flag_present']
        and not c['sc_review_present']
        and not c['prior_plan_note']
    ]
    later_history_flagged_rule_candidates = [
        c for c in candidates
        if c['posture'] == 'likely_rule_challenge'
        and (c['sc_review_present'] or c['ccit_flag_present'])
        and not c['prior_plan_note']
    ]

    ccit_uncovered_by_flag: dict[str, int] = {k: 0 for k in ccit_ordered_keys}
    ccit_rule_no_rv_by_flag: dict[str, int] = {k: 0 for k in ccit_ordered_keys}
    for c in candidates:
        for fk in c['ccit_flags']:
            ccit_uncovered_by_flag[fk] = ccit_uncovered_by_flag.get(fk, 0) + 1
    for c in ccit_flagged_rule_candidates:
        for fk in c['ccit_flags']:
            ccit_rule_no_rv_by_flag[fk] = ccit_rule_no_rv_by_flag.get(fk, 0) + 1

    return {
        'counts': {
            'total_bycase_keys': len(bycase),
            'cadc_bycase_keys': len(cadc_keys),
            'bycase_duplicate_keys': len(bycase_duplicates),
            'bycase_identical_duplicates': sum(1 for d in bycase_duplicates if d.get('status') == 'identical'),
            'bycase_conflicting_duplicates': sum(1 for d in bycase_duplicates if d.get('status') == 'conflicting'),
            'cadc_bycase_duplicate_keys': sum(1 for d in bycase_duplicates if str(d.get('key', '')).startswith('cadc/')),
            'resolution_statuses': dict(resolution_counts),
            'resolution_reasons': dict(resolution_reasons),
            'canonical_cadc_cases': len(canonical_cases),
            'duplicate_moved_merged': sum(len(c['source_keys']) - 1 for c in canonical_cases.values()),
            'mention_discrepancies_on_merged': len(mention_discrepancies),
            'companion_name_date_groups': len(companion_groups),
            'total_canonical_case_part_pairs': total_canonical_pairs,
            'covered_pairs_excluded': covered_pairs_excluded,
            'uncovered_pairs': total_uncovered_pairs,
            'fully_covered_cases': len(fully_covered_cases),
            'partially_covered_cases': len(partially_covered_cases),
            'uncovered_cases_total': len(candidates),
            'posture_breakdown': dict(posture_counts),
            'ccit_flags_available': ccit_flags_available,
            'unflagged_ranking_withheld': not ccit_flags_available,
            'clean_rule_challenge_candidates': len(clean_rule_candidates),
            'ccit_flagged_rule_no_rv_no_prior': len(ccit_flagged_rule_candidates),
            'later_history_flagged_rule_no_prior': len(later_history_flagged_rule_candidates),
            'sc_review_flagged_uncovered': sum(1 for c in candidates if c['sc_review_present']),
            'ccit_flagged_uncovered': sum(1 for c in candidates if c['ccit_flag_present']),
            'ccit_flagged_uncovered_by_flag': ccit_uncovered_by_flag,
            'ccit_flagged_via_moved_alias': sum(1 for c in candidates if c['ccit_flagged_via_moved_alias']),
            'ccit_flags_distinct_ids': ccit_index['distinct_ids'],
            'ccit_flags_array_counts': ccit_index['array_counts'],
            'ccit_flags_within_array_duplicates': len(ccit_index['within_array_duplicates']),
            'ccit_flags_cross_array_duplicates': len(ccit_index['cross_array_duplicates']),
            'prior_plan_flagged_uncovered': sum(1 for c in candidates if c['prior_plan_note']),
            'cfr_diagnostics': dict(cfr_diag),
            'incoming_cross_court_redirects': len(incoming_cross_court),
            'rt_cadc_pairs_absent_from_bycase': len(rt_pairs_absent_from_bycase),
        },
        'reg_treatment_summary': {
            'total_entries': rt_info['total_entries'],
            'cadc_entries': rt_info['cadc_entries'],
            'cadc_unique_canonical_cases': sum(1 for c, _ in covered_by_case if c == 'cadc'),
            'redirects': rt_info['redirects'],
            'unresolved': rt_info['unresolved'],
            'pairs_absent_from_bycase': rt_pairs_absent_from_bycase,
        },
        'ccit_flags_summary': {
            'available': ccit_flags_available,
            'unflagged_ranking_withheld': not ccit_flags_available,
            'array_counts': ccit_index['array_counts'],
            'distinct_ids': ccit_index['distinct_ids'],
            'within_array_duplicates': ccit_index['within_array_duplicates'],
            'cross_array_duplicates': ccit_index['cross_array_duplicates'],
            'flagged_uncovered_total': sum(1 for c in candidates if c['ccit_flag_present']),
            'flagged_uncovered_by_flag': ccit_uncovered_by_flag,
            'flagged_rule_no_rv_no_prior_count': len(ccit_flagged_rule_candidates),
            'flagged_rule_no_rv_no_prior_by_flag': ccit_rule_no_rv_by_flag,
            'flagged_rule_no_rv_no_prior_ids': [c['canonical_id'] for c in ccit_flagged_rule_candidates],
            'flagged_via_moved_alias_ids': [
                {'canonical_id': c['canonical_id'], 'alias_ids': c['ccit_moved_alias_ids_matched'], 'flags': c['ccit_flags']}
                for c in candidates if c['ccit_flagged_via_moved_alias']
            ],
        },
        'bycase_duplicates': bycase_duplicates,
        'flagged_keys': flagged_keys,
        'incoming_cross_court': incoming_cross_court,
        'mention_discrepancies': mention_discrepancies,
        'companion_groups': [
            {'date': d, 'name': n, 'ids': ids} for (d, n), ids in sorted(companion_groups.items())
        ],
        'fully_covered_cases': sorted(fully_covered_cases, key=lambda x: x['date'], reverse=True),
        'partially_covered_cases': sorted(
            partially_covered_cases,
            key=lambda x: (-x['uncovered_parts'][0]['mentions'], x['date']),
        ),
        'ranked_rule_candidates': clean_rule_candidates,
        'ccit_flagged_rule_candidates': ccit_flagged_rule_candidates,
        'later_history_flagged_rule_candidates': later_history_flagged_rule_candidates,
        'all_uncovered_candidates': candidates,
    }


def run_audit(limit: int = 20, ccit_flags_path: Path | None = None) -> dict[str, Any]:
    """Run the full offline audit against the local repository files."""
    bycase, bycase_duplicates = load_bycase_shards_with_report()
    by_id = load_circuit_indexes()
    moved_map = load_circuit_moved()
    ddc_ids = load_ddc_ids()
    rt_rows = load_reg_treatment()
    ccit_flags = load_ccit_flags(CCIT_FLAGS_PATH if ccit_flags_path is None else ccit_flags_path)
    active_parts, reserved_parts, _ = load_cfr_outlines()
    auth_parts = load_cfr_auth()
    report = reconcile_cadc_bycase(
        bycase=bycase,
        by_id=by_id,
        moved_map=moved_map,
        ddc_ids=ddc_ids,
        rt_rows=rt_rows,
        active_parts=active_parts,
        reserved_parts=reserved_parts,
        auth_parts=auth_parts,
        bycase_duplicates=bycase_duplicates,
        ccit_flags=ccit_flags,
    )
    report['reading_list'] = report['ranked_rule_candidates'][:limit]
    return report


def format_report(report: dict[str, Any], limit: int = 20) -> str:
    c = report['counts']
    ccit_available = c.get('ccit_flags_available', True) and not c.get('unflagged_ranking_withheld', False)
    ccit_arr = c['ccit_flags_array_counts']
    ccit_arr_s = ', '.join(f'{k}={ccit_arr.get(k, 0)}' for k in CCIT_FLAG_KEYS)
    lines = [
        'D.C. Circuit (cadc) CFR reconciliation summary',
        f"  bycase total keys: {c['total_bycase_keys']} | cadc keys: {c['cadc_bycase_keys']} | duplicate shard keys: {c['bycase_duplicate_keys']} (identical: {c['bycase_identical_duplicates']}, conflicting: {c['bycase_conflicting_duplicates']})",
        f"  Resolution statuses: {c['resolution_statuses']}",
        f"  Resolution reasons:  {c['resolution_reasons']}",
        f"  Canonical cadc cases: {c['canonical_cadc_cases']} (merged moved duplicates: {c['duplicate_moved_merged']}, mention discrepancies: {c['mention_discrepancies_on_merged']})",
        f"  Incoming cross-court redirects into cadc: {c['incoming_cross_court_redirects']}",
        f"  Case/part pairs: {c['total_canonical_case_part_pairs']} total | {c['covered_pairs_excluded']} covered excluded | {c['uncovered_pairs']} uncovered",
        f"  Coverage split: {c['fully_covered_cases']} fully covered cases | {c['partially_covered_cases']} partially covered cases | {c['uncovered_cases_total']} cases with uncovered parts",
        f"  Postures (uncovered cases): {c['posture_breakdown']}",
    ]
    if ccit_available:
        lines.extend([
            f"  ccit-flags.js index: {c['ccit_flags_distinct_ids']} distinct IDs ({ccit_arr_s}; within-dup={c['ccit_flags_within_array_duplicates']}, cross-dup={c['ccit_flags_cross_array_duplicates']}); {c['ccit_flagged_uncovered']} uncovered cadc cases flagged (moved-alias hits: {c['ccit_flagged_via_moved_alias']})",
            f"  Unflagged likely_rule_challenge candidates (no SC rv, no ccit-flags, no prior PLANS exclusion): {c['clean_rule_challenge_candidates']}",
            f"  Later-history flagged likely_rule_challenge (excl. prior PLANS): {c['ccit_flagged_rule_no_rv_no_prior']} ccit-flags only | {c['later_history_flagged_rule_no_prior']} total with rv or ccit-flags",
            f"  CFR diagnostics (uncovered pairs): {c['cfr_diagnostics']}",
            '',
            f'Top {min(limit, len(report["ranked_rule_candidates"]))} unflagged ranked candidates for primary-source reading (no outcome inferred):',
        ])
        for idx, cand in enumerate(report['ranked_rule_candidates'][:limit], 1):
            top = cand['uncovered_parts'][0]
            secs = ', '.join(top['sections'][:4]) + (' ...' if len(top['sections']) > 4 else '')
            cov_note = ''
            if cand['partially_covered']:
                cov_s = ', '.join(f"{p['title']}/{p['part']}" for p in cand['covered_parts'])
                cov_note = f' [PARTIAL: {cov_s} already covered]'
            lines.append(
                f"{idx:2d}. {cand['canonical_key']} | {cand['date']} | {cand['cite'] or '(slip/unreported)'} | "
                f"{cand['name']} | {top['title']} CFR {top['part']} ({top['mentions']}m; secs: {secs}){cov_note}"
            )
            lines.append(f"    Reasons to check: {'; '.join(cand['reasons'])}")
    else:
        lines.extend([
            '  ccit-flags.js history: UNAVAILABLE (unflagged ranking withheld)',
            f"  Later-history flagged likely_rule_challenge (excl. prior PLANS): {c['later_history_flagged_rule_no_prior']} total with rv",
            f"  CFR diagnostics (uncovered pairs): {c['cfr_diagnostics']}",
            '',
            'Unflagged ranked candidates withheld: ccit-flags.js later-history data unavailable.',
        ])

    ccit_flagged = report.get('ccit_flagged_rule_candidates', [])
    if ccit_flagged:
        lines.append('')
        lines.append(
            f'Later-history ccit-flagged likely_rule_challenge candidates kept visible for manual review '
            f'({len(ccit_flagged)}; not labeled clean, no outcome inferred):'
        )
        for idx, cand in enumerate(ccit_flagged[:limit], 1):
            top = cand['uncovered_parts'][0]
            secs = ', '.join(top['sections'][:4]) + (' ...' if len(top['sections']) > 4 else '')
            flags_s = ', '.join(cand['ccit_flags'])
            rv_s = ', '.join(cand['sc_review']) if cand['sc_review'] else 'none'
            alias_s = f" (via moved alias: {', '.join(cand['ccit_moved_alias_ids_matched'])})" if cand['ccit_flagged_via_moved_alias'] else ''
            lines.append(
                f"{idx:2d}. {cand['canonical_key']} | {cand['date']} | {cand['cite'] or '(slip/unreported)'} | "
                f"{cand['name']} | {top['title']} CFR {top['part']} ({top['mentions']}m; secs: {secs}) "
                f"[ccit: {flags_s}{alias_s}; rv: {rv_s}]"
            )
            lines.append(f"    Caution: {'; '.join(cand['ccit_flag_labels'])} | Reasons to check: {'; '.join(cand['reasons'])}")
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Offline D.C. Circuit (cadc) regulation review reconciliation')
    ap.add_argument('--limit', type=int, default=20, help='Number of top candidates to print (default: 20)')
    ap.add_argument('--json', action='store_true', help='Print machine-readable JSON summary')
    ap.add_argument('--ccit-flags', type=Path, default=None, help='Path to ccit-flags.js (default: docs/data/ccit-flags.js)')
    args = ap.parse_args(argv)
    try:
        report = run_audit(limit=args.limit, ccit_flags_path=args.ccit_flags)
    except (FileNotFoundError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2, default=sorted))
    else:
        print(format_report(report, limit=args.limit))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
