# Antigravity Item 38: Federal Specialty Courts — JPML Source Check (`antigravity/jpml-coverage`)

## Status & Live-Network Limitation
- **Live GovInfo verification is deferred / incomplete in this environment:** `www.govinfo.gov` and `api.govinfo.gov` fail DNS resolution (`Temporary failure in name resolution`) from this sandbox.
- Per project rules (`PLANS/duet-specialty-courts.md` and `ops/skill/SKILL.md`), `jpml.uscourts.gov` (the Panel's own site) is off limits.
- **Coverage / ingest recommendation:** **Deferred pending live GovInfo verification.** No bulk texts, live counts, or site pages are imported or published on this branch.

## Prior Baseline & Verified Leads
- **Baseline (`PLANS/duet-specialty-courts.md`, Dec 22, 2026):** `jpml` has no CourtListener opinion scraper; GovInfo `USCOURTS` (`jpml`) has 17 year sitemaps (`2010–2026`) totaling `1,710` unique packages (`0` duplicate references), including `989` in the `2015` sitemap.
- **Why sitemap years, MODS issue years, and actual order dates must stay separate:** In the `2015` sitemap (`989` packages), `917` carry `68–92` two-digit docket-year codes (`1968–1992` legacy dockets), `17` carry `14`, and `55` carry `15`. Even inside `mods.xml`, GovInfo's metadata dates can reflect backfill publication rather than the PDF's filing date: for example, `https://www.govinfo.gov/metadata/pkg/USCOURTS-jpml-1_68-F-00010/mods.xml` has a package `dateIssued` of `2015-04-27` and constituent `68-F-00010-2` (filed October 21, 1968) is placed under `2015` in MODS metadata (with `parse_mods()` falling back to the package `dateIssued` whenever a constituent omits its own `<dateIssued>`). Accordingly, `summarize_coverage()` reports `by_sitemap_year`, `by_mods_issue_year` (explicitly labeled as MODS `dateIssued` with `package_fallback_granules` counts, never claimed as verified filing/order dates), and `docket_year_codes_by_sitemap_year` separately.
- **Official GovInfo reference leads:**
  - `https://www.govinfo.gov/sitemap/USCOURTS_sitemap_index.xml` — canonical `USCOURTS_jpml_<year>_sitemap.xml` package list for per-year counts.
  - `https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf` — MDL 3185 order centralizing Schedule A.
  - `https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03181/pdf/USCOURTS-jpml-1_26-F-03181-0.pdf` — MDL 3181 mixed-disposition order transferring Schedule A while denying centralization for Schedule B.

## Offline Checker & Synthetic Test Suite
Added `scripts/check_jpml_coverage.py` and `tests/test_jpml_coverage.py` so the verification mechanics can be audited now and run against live GovInfo XML/MODS later without touching `jpml.uscourts.gov`:

1. **Packages vs. granules (`split_pkg_granule`, `parse_year_sitemap`, `parse_mods`):**
   - Separates package identifiers (`USCOURTS-jpml-1_26-F-03185`) from constituent granule identifiers (`USCOURTS-jpml-1_26-F-03185-0`) across PDF URLs, bare IDs, and two-segment GovInfo details URLs (`.../app/details/<pkg>/<granule>` validated to match `<pkg>`, leaving package-only URLs and non-granule segments as `(pkg, None)`), so a multi-document docket package is never double-counted as multiple cases, and rejects `jpml.uscourts.gov` URLs.
   - Records `date_issued_source` (`constituent`, `package_fallback`, or `missing`) on each parsed granule so package-level `dateIssued` fallbacks are transparent.
2. **Deduplication & year separation (`summarize_coverage`):**
   - Deduplicates repeated package entries within a year sitemap and across year sitemaps (tracking `duplicate_package_refs` and `cross_year_duplicate_packages`), deduplicates repeated constituent granules inside a package, and separates `by_sitemap_year` from `by_mods_issue_year` (MODS `dateIssued` with package fallback) alongside `docket_year_codes_by_sitemap_year`.
   - Flags year-concentration anomalies (`concentration_flags`, e.g., the 2015 spike) with docket-year code breakdowns.
3. **Order vs. filing, MDL mentions, and mixed-disposition classification (`normalize_pdf_text`, `classify_granule`, `extract_mdl_mentions`, `analyze_order_text`):**
   - Collapses `pdftotext` line wraps and form feeds (`normalize_pdf_text`) before scanning so wrapped sentences across `Schedule A`/`Schedule B` are never truncated at `\n`.
   - Does not treat the Panel court caption (`UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION`) alone as proof of an order, so Panel-captioned filings such as `MOTION FOR TRANSFER` classify as `filing` (`not_order`).
   - Favors operative ruling clauses (`IT IS THEREFORE ORDERED` / `IT IS FURTHER ORDERED`, stopping before `FOR THE PANEL:` schedule tables), strips party-request phrases (`motion for transfer`, `request to centralize`), handles bare `ORDER DENYING TRANSFER` without matching `transfer` as a grant, resolves Schedule A vs. Schedule B splits independently, and leaves ambiguous orders as `unclassified`.
   - `mdl_numbers` records **mentions only** across the subtitle and order text (including cited prior/related dockets such as `2782` and `2846`, not exclusively the caption docket), while `extract_mdl_mentions()` excludes footnote superscripts attached to generic uses of `"MDL"` (such as `"Single-Manufacturer MDL 2"`).

## Missing Live Evidence Still Required Before Any Go/No-Go Call
Because `www.govinfo.gov` and `api.govinfo.gov` fail DNS resolution from this sandbox, no full granule census, privacy clearance, or ingest/publication recommendation is made yet. Before any go/no-go decision, an environment with GovInfo access should run:
1. **Full granule census & order-vs.-filing ratio:** sample `mods.xml` constituents and extracted PDFs across both `2015` (legacy `68–92` backfills) and recent years (`2024–2026`) to measure true order counts, docket sheets, party filings, and schedule-split rates, and verify PDF filing dates vs. MODS `dateIssued` fallbacks.
2. **Reuse & privacy review:** confirm whether legacy backfills or constituent filings/exhibits contain party/counsel personal data or sealed schedules using `scripts/private_scan.py` / `private_numbers.py` before any future ingest.

## Verification
- `python3 -m unittest -v tests.test_jpml_coverage tests.test_scripts`
