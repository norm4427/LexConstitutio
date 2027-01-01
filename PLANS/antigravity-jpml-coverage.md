# Antigravity Item 38: Federal Specialty Courts — JPML Source Check (`antigravity/jpml-coverage`)

## Status & Live-Network Limitation
- **Live GovInfo verification is deferred / incomplete in this environment:** `www.govinfo.gov` and `api.govinfo.gov` fail DNS resolution (`Temporary failure in name resolution`) from this sandbox.
- Per project rules (`PLANS/duet-specialty-courts.md` and `ops/skill/SKILL.md`), `jpml.uscourts.gov` (the Panel's own site) is off limits.
- **Coverage / ingest recommendation:** **Deferred pending live GovInfo verification.** No bulk texts, live counts, or site pages are imported or published on this branch.

## Prior Baseline & Verified Leads
- **Baseline (`PLANS/duet-specialty-courts.md`, Dec 22, 2026):** `jpml` has no CourtListener opinion scraper; GovInfo `USCOURTS` (`jpml`) showed `1,710` packages (`2010–2026`), including `989` in `2015`.
- **Official GovInfo reference leads to verify when `www.govinfo.gov` is reachable:**
  - `https://www.govinfo.gov/sitemap/USCOURTS_sitemap_index.xml` — canonical `USCOURTS_jpml_<year>_sitemap.xml` package list for per-year counts.
  - `https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf` — MDL 3185 order centralizing Schedule A.
  - `https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03181/pdf/USCOURTS-jpml-1_26-F-03181-0.pdf` — MDL 3181 mixed-disposition order transferring Schedule A while denying centralization for Schedule B.

## Offline Checker & Synthetic Test Suite
Added `scripts/check_jpml_coverage.py` and `tests/test_jpml_coverage.py` so the verification mechanics can be audited now and run against live GovInfo XML/MODS later without touching `jpml.uscourts.gov`:

1. **Packages vs. granules (`split_pkg_granule`, `parse_year_sitemap`, `parse_mods`):**
   - Separates package identifiers (`USCOURTS-jpml-1_26-F-03185`) from constituent granule identifiers (`USCOURTS-jpml-1_26-F-03185-0`) so a multi-document docket package is never double-counted as multiple cases, and rejects `jpml.uscourts.gov` URLs.
2. **Deduplication & year grouping (`summarize_coverage`):**
   - Deduplicates repeated package entries within a year sitemap and across year sitemaps (tracking `duplicate_package_refs` and `cross_year_duplicate_packages`), deduplicates repeated constituent granules inside a package, and groups packages, granules, orders, filings, and mixed-disposition orders by year.
   - Flags year-concentration anomalies (`concentration_flags`, e.g., the 2015 spike) alongside order-vs.-filing counts.
3. **Order vs. filing and mixed-disposition classification (`classify_granule`, `analyze_order_text`):**
   - Distinguishes Panel orders (`Transfer Order`, `Conditional Transfer Order`, `Order Denying Transfer`, `Opinion and Order`) from party/clerk filings (`Motion for Transfer`, `Notice of Tag-Along`, `Brief`, `Stipulation`).
   - Evaluates schedule-level dispositions in synthetic fixtures modeled on the MDL 3185 (single disposition: Schedule A centralized/transferred -> `granted`) and MDL 3181 (mixed disposition: Schedule A transferred, Schedule B centralization denied -> `mixed`, `has_schedule_split=True`) lead patterns.

## Missing Live Evidence Still Required Before Any Go/No-Go Call
When run from an environment with DNS/HTTPS access to `www.govinfo.gov`, inspect live `USCOURTS_sitemap_index.xml`, `USCOURTS_jpml_<year>_sitemap.xml`, `mods.xml`, and a stratified sample of official PDFs to settle:
1. **Exact distinct package vs. granule counts by year (`2010–2026`)**, confirming whether any `2010–2026` packages appear in multiple year sitemaps.
2. **2015 concentration cause (`989` packages in Dec 22 baseline):** verify whether 2015 reflects a genuine bulk upload of routine Conditional Transfer Orders / tag-along notices, party filings, or multi-docket duplicates.
3. **Judicial orders vs. filings ratio:** measure across sampled `mods.xml` constituents and official PDFs how often a JPML package contains party filings, clerk notices, or empty/non-substantive schedules rather than substantive Panel opinions/orders.
4. **Reuse & privacy review:** GovInfo JPML orders are U.S. government judicial works (public domain), whereas party-submitted filings/exhibits or sealed/redacted schedules may contain private personal details (counsel/litigant addresses, SSNs, medical/MDL claimant facts) and should be checked with `scripts/private_scan.py` / `private_numbers.py` before any future ingest.

## Verification
- `python3 -m unittest tests.test_jpml_coverage`
