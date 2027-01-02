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

RX_URL_DETAILS = re.compile(
    r'/(?:app/details|metadata/pkg)/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)(?:/([^/?#]+))?(?:/|$|\?|#)',
    re.I,
)
RX_URL_GRANULE_PDF = re.compile(r'/pkg/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)/pdf/(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+)\.pdf', re.I)
RX_GRANULE_ID = re.compile(r'^(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?-\d{3,})-(\d{1,3})(?:\.(?:pdf|xml|htm|html))?$', re.I)
RX_PKG_ONLY = re.compile(r'^(USCOURTS-[a-z0-9]+-[A-Za-z0-9_.-]+?)(?:\.(?:pdf|xml|htm|html))?$', re.I)
RX_SITEMAP_YEAR = re.compile(r'USCOURTS_([a-z0-9]+)_(\d{4})_sitemap\.xml$', re.I)
RX_MDL_EXPLICIT = re.compile(
    r'\bMDL\s+(?:Docket\s+)?(?:No\.?|#)\s*(\d{1,5})\b',
    re.I,
)
RX_MDL_BARE = re.compile(
    r'(?:(?P<prev>[A-Za-z0-9-]+)\s+)?\bMDL\s+(?P<num>\d{1,5})\b',
    re.I,
)
RX_MDL_GENERIC_PREV = re.compile(
    r'^(?:a|an|the|this|that|these|those|each|every|such|any|another|prior|earlier|'
    r'existing|separate|new|proposed|pending|related|single-manufacturer|multi-defendant|'
    r'industry-wide|[a-z]+-[a-z]+)$',
    re.I,
)

RX_FILING_SUBTITLE = re.compile(
    r'\b(?:motion|brief|memorandum in (?:support|opposition)|response|reply|opposition|'
    r'notice of (?:appearance|tag-along|potential tag-along|filing|service|errata|withdrawal)|'
    r'stipulation|certificate of service|proof of service|corporate disclosure|exhibits?|'
    r'complaint|petition|application)\b',
    re.I,
)
RX_ORDER_SUBTITLE = re.compile(
    r'\b(?:transfer order|conditional transfer order|order denying|order granting|'
    r'order of remand|opinion and order|show cause order|cto\b|order)\b',
    re.I,
)
RX_PANEL_CAPTION = re.compile(
    r'UNITED STATES JUDICIAL PANEL\s+ON\s+MULTIDISTRICT LITIGATION',
    re.I,
)
RX_OPERATIVE_MARKER = re.compile(
    r'(?:IT IS (?:THEREFORE |FURTHER )?ORDERED\b|WE THEREFORE (?:GRANT|DENY|TRANSFER|CENTRALIZE|CONSOLIDATE|REMAND|ORDER)\b|'
    r'ACCORDINGLY,\s*WE\b)',
    re.I,
)
RX_ORDER_TITLE = re.compile(
    r'(?:^|\s)(?:TRANSFER ORDER|CONDITIONAL TRANSFER ORDER|ORDER DENYING (?:TRANSFER|CENTRALIZATION|CONSOLIDATION|REMAND)|'
    r'OPINION AND ORDER|ORDER GRANTING\b[^.;\n]{0,80}|ORDER OF REMAND|ORDER TRANSFERRING\b[^.;\n]{0,120})(?=\s|$)'
)
RX_GRANT_RULING = re.compile(
    r'\b(?:(?:is|are|be)\s+(?:hereby\s+)?(?:transferred|centralized|consolidated|remanded|granted)|'
    r'(?:we|the\s+panel)\s+(?:hereby\s+)?(?:transfer|centralize|consolidate|remand|grant)|'
    r'(?<!an\s)(?<!the\s)(?<!vacate\s)order\s+(?:transferring|centralizing|consolidating|granting)|'
    r'(?<!vacate\s)conditional\s+transfer\s+order)\b',
    re.I,
)
RX_DENY_RULING = re.compile(
    r'\b(?:(?:is|are|be)\s+(?:hereby\s+)?denied|'
    r'(?:we|the\s+panel)\s+(?:hereby\s+)?den(?:y|ies)|'
    r'order\s+denying(?:\s+(?:transfer|centralization|consolidation|remand|motion))?|'
    r'denying\s+(?:centralization|transfer|consolidation|remand))\b',
    re.I,
)
RX_REQUEST_ONLY = re.compile(
    r'\b(?:motion|motions|request|requests|requested|move|moves|moving|seek|seeks|seeking|oppose|opposes|opposed)\s+'
    r'(?:for|to)\s+(?:an?\s+order\s+(?:transferring|centralizing|consolidating|remanding|granting|denying)|'
    r'transfer|centraliz(?:e|ation)|consolidat(?:e|ion)|remand)\b',
    re.I,
)
RX_SCHEDULE_REF = re.compile(
    r'\b(?:actions?\s+(?:listed\s+(?:on|in)|on|in)\s+)?Schedule\s+([A-Z0-9]+)\b',
    re.I,
)
RX_DOCKET_YEAR = re.compile(r'USCOURTS-jpml-\d+_(\d{2})-[A-Z]-', re.I)


def normalize_pdf_text(text):
    """Collapse pdftotext line wraps and form feeds into single spaces."""
    return re.sub(r'\s+', ' ', (text or '')).strip()


def extract_docket_year_code(package_id):
    """Return the 2-digit docket-year code from a JPML package ID (e.g. '68' or '26'), or None."""
    m = RX_DOCKET_YEAR.search(package_id or '')
    return m.group(1) if m else None


def extract_mdl_mentions(text):
    """Extract MDL docket numbers mentioned anywhere in text (mentions only, not exclusively caption docket).

    Includes explicit citations (e.g. 'MDL No. 2782', 'MDL No. 2846') as well as bare
    multi-digit references ('MDL 3185'), while excluding footnote superscripts attached to
    generic uses of 'MDL' (such as 'Single-Manufacturer MDL 2').
    """
    norm = normalize_pdf_text(text)
    found = set(RX_MDL_EXPLICIT.findall(norm))
    for m in RX_MDL_BARE.finditer(norm):
        prev = m.group('prev') or ''
        num = m.group('num')
        if len(num) == 1:
            continue
        if prev and RX_MDL_GENERIC_PREV.match(prev) and len(num) <= 2:
            continue
        found.add(num)
    return sorted(found)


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
      'https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03181/USCOURTS-jpml-1_26-F-03181-0' -> ('USCOURTS-jpml-1_26-F-03181', 'USCOURTS-jpml-1_26-F-03181-0')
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
        pkg = m.group(1)
        seg2 = m.group(2)
        if seg2:
            gm = RX_GRANULE_ID.match(seg2)
            if gm and gm.group(1).lower() == pkg.lower():
                return pkg, f'{gm.group(1)}-{gm.group(2)}'
        return pkg, None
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
            'sitemap_year': year,
            'year': year,
            'docket_year_code': extract_docket_year_code(pkg),
            'lastmod': lastmod,
            'loc': loc,
        })
    return rows


def classify_granule(subtitle='', text=''):
    """Classify a granule as 'order', 'filing', or 'other' from subtitle and/or extracted text.

    A Panel court caption alone does not establish an order because party motions and briefs
    also carry the Panel's header. Requires an explicit order title/operative ruling or an
    order-specific subtitle.
    """
    sub = normalize_pdf_text(subtitle)
    norm = normalize_pdf_text(text)

    # Subtitle-level filing check (unless subtitle itself starts as an order, e.g. "Order Denying Motion...")
    if sub:
        sub_is_order_head = bool(re.match(r'^(?:conditional\s+transfer\s+|transfer\s+|opinion\s+and\s+)?order\b', sub, re.I))
        if RX_FILING_SUBTITLE.search(sub) and not sub_is_order_head:
            return 'filing'

    if norm:
        head = norm[:4000]
        # Strip Panel caption when scanning the opening heading for filing indicators
        head_no_caption = RX_PANEL_CAPTION.sub(' ', head, count=1).strip()
        has_operative = bool(RX_OPERATIVE_MARKER.search(norm))
        has_order_title = bool(RX_ORDER_TITLE.search(head_no_caption[:1200]))
        has_filing_head = bool(RX_FILING_SUBTITLE.search(head_no_caption[:600]))

        if has_operative:
            return 'order'
        if has_filing_head and not has_order_title:
            return 'filing'
        if has_order_title:
            return 'order'

    if sub and RX_ORDER_SUBTITLE.search(sub):
        return 'order'
    if sub and RX_FILING_SUBTITLE.search(sub):
        return 'filing'
    return 'other'


def _operative_segments(norm_text):
    """Extract operative ruling segments from normalized order text, stopping before appendix tables."""
    cutoff = len(norm_text)
    for pat in (
        r'\bFOR THE PANEL\b:?',
        r'\bIT IS (?:SO |HEREBY )?ORDERED\b.*\bClerk of the Panel\b',
        r'\bSCHEDULE\s+[A-Z0-9]+\s+\d+:\d{2}-[a-z]{2}-\d+',
    ):
        m_sig = re.search(pat, norm_text, re.I)
        if m_sig:
            cutoff = min(cutoff, m_sig.start())
    core = norm_text[:cutoff].strip()

    markers = list(RX_OPERATIVE_MARKER.finditer(core))
    if not markers:
        return [], core

    segments = []
    for idx, m in enumerate(markers):
        end = markers[idx + 1].start() if idx + 1 < len(markers) else len(core)
        chunk = core[m.start():end].strip()
        # Split compound operative clauses on semicolons or ", and/but/while" into sub-clauses
        for part in re.split(r';\s*|,\s+(?=(?:and|but|while|whereas)\b)|\s+(?=\b(?:but|while|whereas)\b)', chunk, flags=re.I):
            part = part.strip()
            if part:
                segments.append(part)
    return segments, core


def _eval_ruling_span(span):
    """Evaluate a single ruling span for grant vs. deny ruling verbs (ignoring mere party requests)."""
    cleaned = RX_REQUEST_ONLY.sub(' ', span)
    cleaned = re.sub(
        r'\b(?:motion|request|petition|application)s?\s+(?:for|to)\s+[^.;]{0,100}?\b(?=(?:is|are|be)\s+(?:hereby\s+)?denied\b)',
        'motion ',
        cleaned,
        flags=re.I,
    )
    has_grant = bool(RX_GRANT_RULING.search(cleaned))
    has_deny = bool(RX_DENY_RULING.search(cleaned))
    return has_grant, has_deny


def analyze_order_text(text, subtitle=''):
    """Analyze a JPML order/granule for doc_kind, disposition, and schedule-level splits.

    Collapses wrapped PDF newlines, favors operative clauses over background recitals,
    distinguishes party requests from judicial rulings, and leaves ambiguous orders
    as 'unclassified'. Note: 'mdl_numbers' records mentions only (all MDL dockets
    mentioned in the text, including cited dockets, excluding generic-noun footnotes).
    """
    norm = normalize_pdf_text(text)
    sub = normalize_pdf_text(subtitle)
    doc_kind = classify_granule(subtitle=sub, text=norm)
    mdls = extract_mdl_mentions(f'{sub} {norm}')
    schedules = {}

    if doc_kind != 'order':
        return {
            'doc_kind': doc_kind,
            'disposition': 'not_order',
            'schedules': schedules,
            'has_schedule_split': False,
            'mdl_numbers': mdls,
        }

    op_segments, core = _operative_segments(norm)
    # Favor operative segments when present; otherwise inspect only explicit order title/core
    ruling_sources = op_segments if op_segments else [core]

    for seg in ruling_sources:
        refs = list(RX_SCHEDULE_REF.finditer(seg))
        if not refs:
            continue
        if len(refs) == 1:
            sched = refs[0].group(1).upper()
            has_g, has_d = _eval_ruling_span(seg)
            if has_d and not has_g:
                schedules[sched] = 'denied'
            elif has_g and not has_d:
                schedules[sched] = 'granted'
            elif has_g and has_d:
                if re.search(r'\b(?:is|are|be)\s+(?:hereby\s+)?denied\b|\bden(?:y|ies|ying)\b', seg, re.I):
                    schedules[sched] = 'denied'
                else:
                    schedules[sched] = 'mixed'
        else:
            # Multiple schedules inside one sub-clause (e.g., "Schedule A and Schedule B are transferred"
            # or "Schedule A is transferred and centralization of Schedule B is denied")
            for i, rm in enumerate(refs):
                sched = rm.group(1).upper()
                end = refs[i + 1].start() if i + 1 < len(refs) else len(seg)
                forward = seg[rm.start():end]
                has_g, has_d = _eval_ruling_span(forward)
                if not has_g and not has_d:
                    # Shared predicate before or after the list of schedules
                    has_g, has_d = _eval_ruling_span(seg)
                if has_d and not has_g:
                    schedules[sched] = 'denied'
                elif has_g and not has_d:
                    schedules[sched] = 'granted'
                elif has_g and has_d:
                    if re.search(r'\b(?:is|are|be)\s+(?:hereby\s+)?denied\b|\bden(?:y|ies|ying)\b', forward, re.I):
                        schedules[sched] = 'denied'
                    else:
                        schedules[sched] = 'mixed'

    sched_outcomes = set(schedules.values())
    has_schedule_split = len(sched_outcomes) > 1 or ('mixed' in sched_outcomes)

    if has_schedule_split or re.search(r'\bgranted in part\b[^.]{0,60}\bdenied in part\b|\bdenied in part\b', core, re.I):
        disposition = 'mixed'
    elif sched_outcomes == {'granted'}:
        disposition = 'granted'
    elif sched_outcomes == {'denied'}:
        disposition = 'denied'
    else:
        seg_grants = False
        seg_denies = False
        for seg in ruling_sources:
            g, d = _eval_ruling_span(seg)
            seg_grants = seg_grants or g
            seg_denies = seg_denies or d

        if not op_segments and not seg_grants and not seg_denies:
            heading = f'{sub} {core[:400]}'.strip()
            g, d = _eval_ruling_span(heading)
            seg_grants, seg_denies = g, d

        if seg_grants and seg_denies:
            disposition = 'mixed'
        elif seg_denies and not seg_grants:
            disposition = 'denied'
        elif seg_grants and not seg_denies:
            disposition = 'granted'
        else:
            disposition = 'unclassified'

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
        raw_g_date = _find_text(child, 'dateIssued')
        g_date = raw_g_date or date_issued
        date_source = 'constituent' if raw_g_date else ('package_fallback' if date_issued else 'missing')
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
            'date_issued_source': date_source,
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
    """Deduplicate sitemap entries, attach MODS granules, report sitemap years separately from MODS issue years, and flag concentration anomalies.

    Note: by_mods_issue_year groups by MODS <dateIssued> (falling back to the package's MODS
    <dateIssued> when a constituent omits its own or inherits the package backfill date, e.g.,
    USCOURTS-jpml-1_68-F-00010-2 filed Oct. 21, 1968 but listed under MODS issue year 2015).
    It does NOT represent verified filing/order dates from the PDF text.
    """
    dedup_pkgs = {}
    dup_packages = 0
    cross_year_dups = []

    for row in sitemap_rows:
        pkg = row['package_id']
        yr = row.get('sitemap_year') if row.get('sitemap_year') is not None else row.get('year')
        lm = row.get('lastmod') or ''
        if pkg not in dedup_pkgs:
            dedup_pkgs[pkg] = {
                'package_id': pkg,
                'sitemap_year': yr,
                'lastmod': lm,
                'years_seen': [yr] if yr else [],
                'docket_year_code': row.get('docket_year_code') or extract_docket_year_code(pkg),
            }
        else:
            dup_packages += 1
            prev = dedup_pkgs[pkg]
            if yr and yr not in prev['years_seen']:
                prev['years_seen'].append(yr)
                cross_year_dups.append(pkg)
            if lm > prev['lastmod']:
                prev['lastmod'] = lm
                if yr is not None:
                    prev['sitemap_year'] = yr

    mods_by_pkg = {r['package_id']: r for r in mods_records}
    for pkg, rec in mods_by_pkg.items():
        if pkg not in dedup_pkgs:
            dedup_pkgs[pkg] = {
                'package_id': pkg,
                'sitemap_year': None,
                'lastmod': rec.get('date_issued') or '',
                'years_seen': [],
                'docket_year_code': extract_docket_year_code(pkg),
            }

    def _empty_bucket():
        return {
            'packages': 0,
            'granules': 0,
            'orders': 0,
            'filings': 0,
            'other': 0,
            'mixed_orders': 0,
            'unclassified_orders': 0,
            'packages_without_mods': 0,
        }

    by_sitemap_year = collections.defaultdict(_empty_bucket)
    by_mods_issue_year = collections.defaultdict(
        lambda: {'packages': 0, 'granules': 0, 'orders': 0, 'filings': 0, 'other': 0, 'package_fallback_granules': 0}
    )
    docket_codes_by_sitemap_year = collections.defaultdict(collections.Counter)

    total_granules = 0
    total_orders = 0
    total_filings = 0
    total_other = 0
    total_mixed = 0
    total_unclassified = 0
    total_pkg_date_fallbacks = 0
    dup_granules = 0
    granule_ids = set()

    for pkg, info in sorted(dedup_pkgs.items()):
        rec = mods_by_pkg.get(pkg)
        s_yr = info.get('sitemap_year')
        s_key = str(s_yr) if s_yr is not None else 'unknown'
        s_bucket = by_sitemap_year[s_key]
        s_bucket['packages'] += 1

        dcode = info.get('docket_year_code') or extract_docket_year_code(pkg) or 'unknown'
        docket_codes_by_sitemap_year[s_key][dcode] += 1

        # Package-level MODS dateIssued year (separate from sitemap year)
        m_yr = rec.get('year') if rec else None
        m_key = str(m_yr) if m_yr is not None else 'unknown'
        by_mods_issue_year[m_key]['packages'] += 1

        if not rec:
            s_bucket['packages_without_mods'] += 1
            continue
        dup_granules += rec.get('duplicate_granules', 0)
        for g in rec['granules']:
            granule_ids.add(g['granule_id'])
            s_bucket['granules'] += 1
            total_granules += 1

            g_date = g.get('date_issued') or ''
            used_fallback = (g.get('date_issued_source') == 'package_fallback') or (
                not g_date and m_key != 'unknown'
            )
            g_ykey = g_date[:4] if len(g_date) >= 4 and g_date[:4].isdigit() else m_key
            by_mods_issue_year[g_ykey]['granules'] += 1
            if used_fallback:
                by_mods_issue_year[g_ykey]['package_fallback_granules'] += 1
                total_pkg_date_fallbacks += 1

            if g['doc_kind'] == 'order':
                s_bucket['orders'] += 1
                total_orders += 1
                by_mods_issue_year[g_ykey]['orders'] += 1
                if g['disposition'] == 'mixed':
                    s_bucket['mixed_orders'] += 1
                    total_mixed += 1
                elif g['disposition'] == 'unclassified':
                    s_bucket['unclassified_orders'] += 1
                    total_unclassified += 1
            elif g['doc_kind'] == 'filing':
                s_bucket['filings'] += 1
                total_filings += 1
                by_mods_issue_year[g_ykey]['filings'] += 1
            else:
                s_bucket['other'] += 1
                total_other += 1
                by_mods_issue_year[g_ykey]['other'] += 1

    # Flag concentration spikes across sitemap years (e.g., 2015's 989/1710 concentration)
    year_counts = [v['packages'] for k, v in by_sitemap_year.items() if k != 'unknown' and v['packages'] > 0]
    med = statistics.median(year_counts) if year_counts else 0
    total_pkgs = len(dedup_pkgs)
    concentration_flags = []
    for ykey, v in sorted(by_sitemap_year.items()):
        if ykey == 'unknown' or total_pkgs == 0:
            continue
        share = v['packages'] / total_pkgs
        if v['packages'] >= 3 and ((share >= 0.35 and len(year_counts) >= 3) or (med > 0 and v['packages'] >= med * 3)):
            concentration_flags.append({
                'sitemap_year': int(ykey),
                'year': int(ykey),
                'packages': v['packages'],
                'share': round(share, 4),
                'granules': v['granules'],
                'orders': v['orders'],
                'filings': v['filings'],
                'docket_year_codes': dict(sorted(docket_codes_by_sitemap_year[ykey].items())),
            })

    sorted_sitemap = dict(sorted(by_sitemap_year.items()))
    sorted_mods_issue = dict(sorted(by_mods_issue_year.items()))
    sorted_docket_codes = {k: dict(sorted(v.items())) for k, v in sorted(docket_codes_by_sitemap_year.items())}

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
            'unclassified_orders': total_unclassified,
            'granules_using_package_date_fallback': total_pkg_date_fallbacks,
        },
        'by_sitemap_year': sorted_sitemap,
        'by_mods_issue_year': sorted_mods_issue,
        'docket_year_codes_by_sitemap_year': sorted_docket_codes,
        'by_year': sorted_sitemap,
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
    print(f"Distinct granules: {t['distinct_granules']} (orders: {t['orders']}, filings: {t['filings']}, other: {t['other']}, mixed orders: {t['mixed_disposition_orders']}, unclassified orders: {t['unclassified_orders']}, package-date fallbacks: {t['granules_using_package_date_fallback']})")
    print('By sitemap year:')
    for y, row in report['by_sitemap_year'].items():
        print(f"  {y}: packages={row['packages']} granules={row['granules']} orders={row['orders']} filings={row['filings']} mixed={row['mixed_orders']}")
    print('By MODS issue year (granule dateIssued with package fallback):')
    for y, row in report['by_mods_issue_year'].items():
        print(f"  {y}: packages={row['packages']} granules={row['granules']} orders={row['orders']} filings={row['filings']} pkg_fallback={row['package_fallback_granules']}")
    if report['concentration_flags']:
        print('Concentration flags:', report['concentration_flags'])


if __name__ == '__main__':
    main()
