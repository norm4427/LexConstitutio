"""Offline and live-ready coverage checker for JPML (Judicial Panel on Multidistrict Litigation) on GovInfo.

Reads only GovInfo USCOURTS sitemap XML, package MODS XML, and extracted order text/metadata
(never jpml.uscourts.gov; never performs bulk downloads or site publication).

Key invariants enforced by this checker:
  - Distinguish package IDs (e.g. USCOURTS-jpml-1_26-F-03185) from granule IDs
    (e.g. USCOURTS-jpml-1_26-F-03185-0).
  - Deduplicate repeated package references across sitemaps/years and duplicate granules within a package.
  - Group distinct packages, granules, orders, filings, and mixed-disposition orders by year.
  - Flag year-concentration spikes (such as 2015 in PLANS/duet-specialty-courts.md) and missing live evidence.

Usage:
  python3 scripts/check_jpml_coverage.py --dir tests/fixtures/jpml [--json]
"""
import argparse
import collections
import json
import os
import re
import statistics
import xml.etree.ElementTree as ET

GOVINFO_BASE = 'https://www.govinfo.gov/'
SITEMAP_INDEX_URL = GOVINFO_BASE + 'sitemap/USCOURTS_sitemap_index.xml'
FORBIDDEN_HOSTS = ('jpml.uscourts.gov',)

RX_URL_DETAILS = re.compile(r'/(?:app/details|metadata/pkg)/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)(?:/|$|\?)', re.I)
RX_URL_GRANULE_PDF = re.compile(r'/pkg/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)/pdf/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+)\.pdf', re.I)
RX_GRANULE_ID = re.compile(r'^(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?-\d{3,})-(\d{1,3})(?:\.(?:pdf|xml|htm|html))?$', re.I)
RX_PKG_ONLY = re.compile(r'^(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)(?:\.(?:pdf|xml|htm|html))?$', re.I)
RX_SITEMAP_YEAR = re.compile(r'USCOURTS_([a-z0-9]+)_(\d{4})_sitemap\.xml$', re.I)
RX_MDL = re.compile(r'\bMDL\s+(?:No\.?\s*)?(\d{1,5})\b', re.I)

RX_FILING_SUBTITLE = re.compile(
    r'\b(?:motion|brief|memorandum in (?:support|opposition)|response|reply|opposition|'
    r'notice of (?:appearance|tag-along|potential tag-along|filing|service|errata|withdrawal)|'
    r'stipulation|certificate of service|proof of service|corporate disclosure|exhibits?|'
    r'complaint|petition|application)\b',
    re.I,
)
RX_ORDER_SUBTITLE = re.compile(
    r'\b(?:order|opinion|transfer|centraliz|remand|conditional transfer|cto|show cause|'
    r'stay|vacat|deny|denying|grant|granting|consolidation|panel)\b',
    re.I,
)
RX_GRANT = re.compile(
    r'\b(?:centraliz(?:e|ed|ing|ation)|transfer(?:red|ring|s)?|grant(?:ed|ing|s)?|consolidat(?:e|ed|ing))\b',
    re.I,
)
RX_DENY = re.compile(
    r'\b(?:den(?:y|ied|ies|ying)|declin(?:e|ed|es|ing)|refus(?:e|ed|es|ing)|not\s+(?:be\s+)?(?:centralized|transferred))\b',
    re.I,
)
RX_SCHEDULE_CLAUSE = re.compile(
    r'(?:Schedule\s+([A-Z0-9]+)|actions?\s+(?:listed\s+on|in)\s+Schedule\s+([A-Z0-9]+))'
    r'([^.;\n]{0,180})',
    re.I,
)


def _strip_ns(tag):
    return tag.split('}', 1)[1] if '}' in tag else tag


def _find_text(elem, *names):
    want = set(names)
    for node in elem.iter():
        if _strip_ns(node.tag) in want and node.text and node.text.strip():
            return re.sub(r'\s+', ' ', node.text.strip())
    return ''


def assert_allowed_url(url):
    low = (url or '').lower()
    for host in FORBIDDEN_HOSTS:
        if host in low:
            raise ValueError(f'Forbidden host in URL ({host}): {url}')


def split_pkg_granule(ident):
    """Split a GovInfo URL, package ID, or granule ID into (package_id, granule_id_or_None).

    Example:
      'https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03185' -> ('USCOURTS-jpml-1_26-F-03185', None)
      'USCOURTS-jpml-1_26-F-03185'      -> ('USCOURTS-jpml-1_26-F-03185', None)
      'USCOURTS-jpml-1_26-F-03185-0'    -> ('USCOURTS-jpml-1_26-F-03185', 'USCOURTS-jpml-1_26-F-03185-0')
      '.../pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf' -> ('USCOURTS-jpml-1_26-F-03185', 'USCOURTS-jpml-1_26-F-03185-0')
    """
    assert_allowed_url(ident)
    s = (ident or '').strip()
    m = RX_URL_GRANULE_PDF.search(s)
    if m:
        return m.group(1), m.group(2)
    m = RX_URL_DETAILS.search(s)
    if m:
        return m.group(1), None
    tail = s.rstrip('/').rsplit('/', 1)[-1]
    m = RX_GRANULE_ID.match(tail)
    if m:
        return m.group(1), f'{m.group(1)}-{m.group(2)}'
    m = RX_PKG_ONLY.match(tail)
    if m:
        return m.group(1), None
    return tail, None


def parse_sitemap_index(xml_text, court='jpml'):
    """Return sorted [(year, url)] for a court's USCOURTS year sitemaps."""
    root = ET.fromstring(xml_text)
    out = {}
    for elem in root.iter():
        if _strip_ns(elem.tag) != 'loc' or not elem.text:
            continue
        url = elem.text.strip()
        assert_allowed_url(url)
        m = RX_SITEMAP_YEAR.search(url)
        if m and m.group(1).lower() == court.lower():
            out[int(m.group(2))] = url
    return sorted(out.items())


def parse_year_sitemap(xml_text, court='jpml', sitemap_year=None):
    """Parse one USCOURTS_<court>_<year>_sitemap.xml into normalized package-level rows."""
    root = ET.fromstring(xml_text)
    rows = []
    prefix = f'uscourts-{court.lower()}-'
    for elem in root:
        if _strip_ns(elem.tag) != 'url':
            continue
        loc = _find_text(elem, 'loc')
        lastmod = _find_text(elem, 'lastmod')
        if not loc:
            continue
        pkg, gran = split_pkg_granule(loc)
        if not pkg.lower().startswith(prefix):
            continue
        year = sitemap_year
        if year is None and len(lastmod) >= 4 and lastmod[:4].isdigit():
            year = int(lastmod[:4])
        rows.append({
            'package_id': pkg,
            'granule_id': gran,
            'year': year,
            'lastmod': lastmod,
            'loc': loc,
        })
    return rows


def classify_granule(subtitle='', text=''):
    """Classify a granule as 'order', 'filing', or 'other' from subtitle and/or extracted text."""
    sub = (subtitle or '').strip()
    body = (text or '').strip()
    combined = f'{sub}\n{body[:3000]}'.strip()

    if sub and RX_FILING_SUBTITLE.search(sub) and not re.search(r'\b(?:order|opinion|granting|denying)\b', sub, re.I):
        return 'filing'
    if body:
        has_panel_heading = bool(re.search(
            r'UNITED STATES JUDICIAL PANEL\s+ON\s+MULTIDISTRICT LITIGATION|'
            r'\b(?:TRANSFER ORDER|CONDITIONAL TRANSFER ORDER|ORDER DENYING TRANSFER|'
            r'OPINION AND ORDER|ORDER GRANTING|ORDER OF REMAND|IT IS THEREFORE ORDERED)\b',
            body[:4000],
            re.I,
        ))
        if has_panel_heading:
            return 'order'
        if RX_FILING_SUBTITLE.search(body[:1500]) and not RX_GRANT.search(body[:2500]) and not RX_DENY.search(body[:2500]):
            return 'filing'
    if sub and RX_ORDER_SUBTITLE.search(sub):
        return 'order'
    if combined and RX_FILING_SUBTITLE.search(combined):
        return 'filing'
    return 'other'


def analyze_order_text(text, subtitle=''):
    """Analyze a JPML order/granule for doc_kind, overall disposition, and schedule-level splits."""
    body = text or ''
    doc_kind = classify_granule(subtitle=subtitle, text=body)
    mdls = sorted(set(RX_MDL.findall(f'{subtitle}\n{body}')))
    schedules = {}

    # Inspect schedule-specific clauses (e.g. "Schedule A ... centralized/transferred" and "Schedule B ... denied")
    for m in RX_SCHEDULE_CLAUSE.finditer(body):
        sched = (m.group(1) or m.group(2)).upper()
        win_start = max(0, m.start() - 80)
        win_end = min(len(body), m.end() + 40)
        clause = body[win_start:win_end]
        # Prefer the text immediately around/after Schedule X, bounded by sentence punctuation when present
        after = body[m.start():min(len(body), m.end() + 40)]
        sent_end = re.search(r'[.;\n]', after)
        local = after[:sent_end.start()] if sent_end else after
        before = body[max(0, m.start() - 80):m.start()]
        prev_break = max(before.rfind('.'), before.rfind(';'), before.rfind('\n'))
        if prev_break != -1:
            before = before[prev_break + 1:]
        scoped = f'{before} {local}'

        has_deny = bool(RX_DENY.search(scoped))
        has_grant = bool(RX_GRANT.search(scoped))
        if has_deny and not has_grant:
            schedules[sched] = 'denied'
        elif has_grant and not has_deny:
            schedules[sched] = 'granted'
        elif has_grant and has_deny:
            # Phrases like "motion to transfer Schedule B is denied" mention transfer + denied
            if re.search(r'\b(?:is|are|hereby)\s+denied\b|\bden(?:y|ies|ying)\b', scoped, re.I):
                schedules[sched] = 'denied'
            else:
                schedules[sched] = 'mixed'

    # Also support prefix-style dispositions like "transfer of the actions on Schedule A is granted" / "centralization of Schedule B is denied"
    sched_outcomes = set(schedules.values())
    has_schedule_split = len(sched_outcomes) > 1 or ('mixed' in sched_outcomes)

    if doc_kind != 'order':
        disposition = 'not_order'
    elif has_schedule_split or re.search(r'\bgranted in part\b.*\bdenied in part\b|\bdenied in part\b', body, re.I):
        disposition = 'mixed'
    elif sched_outcomes == {'granted'}:
        disposition = 'granted'
    elif sched_outcomes == {'denied'}:
        disposition = 'denied'
    else:
        g = bool(RX_GRANT.search(body) or RX_GRANT.search(subtitle))
        d = bool(RX_DENY.search(body) or RX_DENY.search(subtitle))
        if g and d and re.search(r'\bbut\b|\bhowever\b|\bexcept\b|\bden(?:y|ies|ied)\b', body, re.I):
            # Distinguish "motion to transfer ... is denied" from mixed dispositions
            if re.search(r'\bmotion\b[^.\n]{0,80}\b(?:is|are)\s+denied\b', body, re.I) and not re.search(r'\btransferred\b|\bcentralized\b', body, re.I):
                disposition = 'denied'
            else:
                disposition = 'mixed'
        elif d and not g:
            disposition = 'denied'
        elif g:
            disposition = 'granted'
        else:
            disposition = 'other'

    return {
        'doc_kind': doc_kind,
        'disposition': disposition,
        'schedules': schedules,
        'has_schedule_split': has_schedule_split,
        'mdl_numbers': mdls,
    }


def parse_mods(xml_text, fallback_package_id=None, text_by_granule=None):
    """Parse a GovInfo USCOURTS MODS XML record into package metadata + deduplicated granules."""
    root = ET.fromstring(xml_text)
    pkg_id = ''
    for elem in root.iter():
        if _strip_ns(elem.tag) == 'identifier' and elem.attrib.get('type') == 'package':
            pkg_id = (elem.text or '').strip()
            break
    if not pkg_id:
        pkg_id = fallback_package_id or ''
    pkg_id, _ = split_pkg_granule(pkg_id)

    title = ''
    case_number = ''
    date_issued = ''
    for child in root:
        tag = _strip_ns(child.tag)
        if tag == 'titleInfo' and not title:
            title = _find_text(child, 'title')
        elif tag == 'originInfo' and not date_issued:
            date_issued = _find_text(child, 'dateIssued')
        elif tag == 'extension':
            cn = _find_text(child, 'caseNumber')
            if cn:
                case_number = cn

    text_map = text_by_granule or {}
    granules = []
    seen_granules = set()
    dup_granules = 0
    for child in root:
        if _strip_ns(child.tag) != 'relatedItem' or child.attrib.get('type') != 'constituent':
            continue
        part_num = _find_text(child, 'partNumber')
        subtitle = _find_text(child, 'subTitle')
        g_date = _find_text(child, 'dateIssued') or date_issued
        pdf_url = ''
        gran_id = ''
        for node in child.iter():
            tname = _strip_ns(node.tag)
            if tname == 'url' and node.text and '.pdf' in node.text.lower():
                pdf_url = node.text.strip()
                assert_allowed_url(pdf_url)
            elif tname == 'identifier' and node.attrib.get('type') in ('granule', 'uri') and node.text:
                _, parsed_gran = split_pkg_granule(node.text.strip())
                if parsed_gran:
                    gran_id = parsed_gran
        if not gran_id and pdf_url:
            _, gran_id = split_pkg_granule(pdf_url)
        if not gran_id and pkg_id and part_num.isdigit():
            gran_id = f'{pkg_id}-{part_num}'
        if not gran_id:
            gran_id = f'{pkg_id}-part-{len(granules)}'

        if gran_id in seen_granules:
            dup_granules += 1
            continue
        seen_granules.add(gran_id)

        g_text = text_map.get(gran_id, '')
        analysis = analyze_order_text(g_text, subtitle=subtitle)
        granules.append({
            'granule_id': gran_id,
            'part_number': int(part_num) if part_num.isdigit() else None,
            'subtitle': subtitle,
            'date_issued': g_date,
            'pdf_url': pdf_url,
            'doc_kind': analysis['doc_kind'],
            'disposition': analysis['disposition'],
            'schedules': analysis['schedules'],
            'has_schedule_split': analysis['has_schedule_split'],
            'mdl_numbers': analysis['mdl_numbers'],
        })

    year = int(date_issued[:4]) if len(date_issued) >= 4 and date_issued[:4].isdigit() else None
    return {
        'package_id': pkg_id,
        'title': title,
        'case_number': case_number,
        'date_issued': date_issued,
        'year': year,
        'granules': granules,
        'duplicate_granules': dup_granules,
    }


def summarize_coverage(sitemap_rows, mods_records, live_verified=False, blockers=None):
    """Deduplicate sitemap entries, attach MODS granules, group by year, and flag concentration anomalies."""
    dedup_pkgs = {}
    dup_packages = 0
    cross_year_dups = []

    for row in sitemap_rows:
        pkg = row['package_id']
        yr = row.get('year')
        lm = row.get('lastmod') or ''
        if pkg not in dedup_pkgs:
            dedup_pkgs[pkg] = {'package_id': pkg, 'year': yr, 'lastmod': lm, 'years_seen': [yr] if yr else []}
        else:
            dup_packages += 1
            prev = dedup_pkgs[pkg]
            if yr and yr not in prev['years_seen']:
                prev['years_seen'].append(yr)
                cross_year_dups.append(pkg)
            if lm > prev['lastmod']:
                prev['lastmod'] = lm
                if yr is not None:
                    prev['year'] = yr

    mods_by_pkg = {r['package_id']: r for r in mods_records}
    for pkg, rec in mods_by_pkg.items():
        if pkg not in dedup_pkgs:
            dedup_pkgs[pkg] = {
                'package_id': pkg,
                'year': rec.get('year'),
                'lastmod': rec.get('date_issued') or '',
                'years_seen': [rec['year']] if rec.get('year') else [],
            }
        elif rec.get('year') and not dedup_pkgs[pkg]['year']:
            dedup_pkgs[pkg]['year'] = rec['year']

    by_year = collections.defaultdict(lambda: {
        'packages': 0,
        'granules': 0,
        'orders': 0,
        'filings': 0,
        'other': 0,
        'mixed_orders': 0,
        'packages_without_mods': 0,
    })

    total_granules = 0
    total_orders = 0
    total_filings = 0
    total_other = 0
    total_mixed = 0
    dup_granules = 0
    granule_ids = set()

    for pkg, info in sorted(dedup_pkgs.items()):
        rec = mods_by_pkg.get(pkg)
        yr = rec.get('year') if rec and rec.get('year') else info.get('year')
        ykey = str(yr) if yr is not None else 'unknown'
        bucket = by_year[ykey]
        bucket['packages'] += 1
        if not rec:
            bucket['packages_without_mods'] += 1
            continue
        dup_granules += rec.get('duplicate_granules', 0)
        for g in rec['granules']:
            granule_ids.add(g['granule_id'])
            bucket['granules'] += 1
            total_granules += 1
            if g['doc_kind'] == 'order':
                bucket['orders'] += 1
                total_orders += 1
                if g['disposition'] == 'mixed':
                    bucket['mixed_orders'] += 1
                    total_mixed += 1
            elif g['doc_kind'] == 'filing':
                bucket['filings'] += 1
                total_filings += 1
            else:
                bucket['other'] += 1
                total_other += 1

    # Flag concentration spikes (e.g., 2015's 989/1710 concentration noted in PLANS/duet-specialty-courts.md)
    year_counts = [v['packages'] for k, v in by_year.items() if k != 'unknown' and v['packages'] > 0]
    med = statistics.median(year_counts) if year_counts else 0
    total_pkgs = len(dedup_pkgs)
    concentration_flags = []
    for ykey, v in sorted(by_year.items()):
        if ykey == 'unknown' or total_pkgs == 0:
            continue
        share = v['packages'] / total_pkgs
        if v['packages'] >= 3 and ((share >= 0.35 and len(year_counts) >= 3) or (med > 0 and v['packages'] >= med * 3)):
            concentration_flags.append({
                'year': int(ykey),
                'packages': v['packages'],
                'share': round(share, 4),
                'granules': v['granules'],
                'orders': v['orders'],
                'filings': v['filings'],
            })

    return {
        'live_verified': bool(live_verified),
        'blockers': list(blockers or []),
        'recommendation': 'deferred_pending_live_govinfo_verification' if not live_verified else 'ready_for_review',
        'totals': {
            'distinct_packages': total_pkgs,
            'duplicate_package_refs': dup_packages,
            'cross_year_duplicate_packages': sorted(set(cross_year_dups)),
            'distinct_granules': len(granule_ids),
            'duplicate_granules': dup_granules,
            'orders': total_orders,
            'filings': total_filings,
            'other': total_other,
            'mixed_disposition_orders': total_mixed,
        },
        'by_year': dict(sorted(by_year.items())),
        'concentration_flags': concentration_flags,
    }


def load_directory(root_dir):
    """Load sitemap XMLs, MODS XMLs, and optional extracted text files from a local directory."""
    sitemap_rows = []
    for name in sorted(os.listdir(root_dir)):
        path = os.path.join(root_dir, name)
        if not os.path.isfile(path) or not name.endswith('.xml'):
            continue
        m = RX_SITEMAP_YEAR.search(name)
        if m and m.group(1).lower() == 'jpml':
            with open(path, encoding='utf-8') as f:
                sitemap_rows.extend(parse_year_sitemap(f.read(), court='jpml', sitemap_year=int(m.group(2))))

    text_by_granule = {}
    txt_dir = os.path.join(root_dir, 'txt')
    if os.path.isdir(txt_dir):
        for name in sorted(os.listdir(txt_dir)):
            if name.endswith('.txt'):
                gid = name[:-4]
                with open(os.path.join(txt_dir, name), encoding='utf-8') as f:
                    text_by_granule[gid] = f.read()

    mods_records = []
    mods_dir = os.path.join(root_dir, 'mods')
    if os.path.isdir(mods_dir):
        for name in sorted(os.listdir(mods_dir)):
            if name.endswith('.xml'):
                pkg_guess = name[:-4]
                with open(os.path.join(mods_dir, name), encoding='utf-8') as f:
                    mods_records.append(parse_mods(f.read(), fallback_package_id=pkg_guess, text_by_granule=text_by_granule))

    return sitemap_rows, mods_records


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', required=True, help='Local directory with sitemap XMLs, mods/*.xml, and optional txt/*.txt')
    ap.add_argument('--json', action='store_true', help='Print full JSON report')
    args = ap.parse_args()

    sitemap_rows, mods_records = load_directory(args.dir)
    report = summarize_coverage(
        sitemap_rows,
        mods_records,
        live_verified=False,
        blockers=['Offline run on local/synthetic fixtures; live GovInfo sitemap/MODS/PDF counts not fetched.'],
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    t = report['totals']
    print(f"JPML coverage check (live_verified={report['live_verified']}, recommendation={report['recommendation']})")
    print(f"Distinct packages: {t['distinct_packages']} (duplicate refs dropped: {t['duplicate_package_refs']})")
    print(f"Distinct granules: {t['distinct_granules']} (orders: {t['orders']}, filings: {t['filings']}, other: {t['other']}, mixed orders: {t['mixed_disposition_orders']})")
    for y, row in report['by_year'].items():
        print(f"  {y}: packages={row['packages']} granules={row['granules']} orders={row['orders']} filings={row['filings']} mixed={row['mixed_orders']}")
    if report['concentration_flags']:
        print('Concentration flags:', report['concentration_flags'])


if __name__ == '__main__':
    main()
