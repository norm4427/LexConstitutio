"""Offline unit tests for scripts/check_jpml_coverage.py using synthetic fixtures.

Run: python3 -m unittest tests.test_jpml_coverage
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import check_jpml_coverage as jpc  # noqa: E402


SITEMAP_INDEX_FIXTURE = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://www.govinfo.gov/sitemap/USCOURTS/USCOURTS_cofc_2025_sitemap.xml</loc></sitemap>
  <sitemap><loc>https://www.govinfo.gov/sitemap/USCOURTS/USCOURTS_jpml_2026_sitemap.xml</loc></sitemap>
  <sitemap><loc>https://www.govinfo.gov/sitemap/USCOURTS/USCOURTS_jpml_2015_sitemap.xml</loc></sitemap>
  <sitemap><loc>https://www.govinfo.gov/sitemap/USCOURTS/USCOURTS_jpml_2024_sitemap.xml</loc></sitemap>
</sitemapindex>
"""

YEAR_2015_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02600</loc><lastmod>2015-04-10T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02600</loc><lastmod>2015-04-10T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02601</loc><lastmod>2015-06-12T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02602</loc><lastmod>2015-08-01T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02603</loc><lastmod>2015-09-15T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02604</loc><lastmod>2015-11-20T10:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02605</loc><lastmod>2015-12-05T10:00:00Z</lastmod></url>
</urlset>
"""

YEAR_2024_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_24-F-03100</loc><lastmod>2024-03-01T00:00:00Z</lastmod></url>
</urlset>
"""

YEAR_2026_SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03185</loc><lastmod>2026-06-05T00:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03181/pdf/USCOURTS-jpml-1_26-F-03181-0.pdf</loc><lastmod>2026-06-08T00:00:00Z</lastmod></url>
  <url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_15-F-02605</loc><lastmod>2026-02-01T00:00:00Z</lastmod></url>
</urlset>
"""


def make_mods(pkg_id, title, case_no, date_issued, constituents):
    items = []
    for part, subtitle, pdf_url in constituents:
        items.append(
            f'<relatedItem type="constituent">'
            f'<partNumber>{part}</partNumber>'
            f'<titleInfo><subTitle>{subtitle}</subTitle></titleInfo>'
            f'<originInfo><dateIssued>{date_issued}</dateIssued></originInfo>'
            f'<location><url displayLabel="PDF">{pdf_url}</url></location>'
            f'</relatedItem>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<mods xmlns="http://www.loc.gov/mods/v3">'
        f'<identifier type="package">{pkg_id}</identifier>'
        f'<titleInfo><title>{title}</title></titleInfo>'
        f'<originInfo><dateIssued>{date_issued}</dateIssued></originInfo>'
        f'<extension><caseNumber>{case_no}</caseNumber></extension>'
        + ''.join(items)
        + '</mods>'
    )


class JpmlCoverageTest(unittest.TestCase):
    def test_split_package_and_granule_ids_and_forbidden_host(self):
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03185'),
            ('USCOURTS-jpml-1_26-F-03185', None),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03185/'),
            ('USCOURTS-jpml-1_26-F-03185', None),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03181/USCOURTS-jpml-1_26-F-03181-0'),
            ('USCOURTS-jpml-1_26-F-03181', 'USCOURTS-jpml-1_26-F-03181-0'),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03181/USCOURTS-jpml-1_26-F-03181-0?tab=summary'),
            ('USCOURTS-jpml-1_26-F-03181', 'USCOURTS-jpml-1_26-F-03181-0'),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/metadata/pkg/USCOURTS-jpml-1_26-F-03181/mods.xml'),
            ('USCOURTS-jpml-1_26-F-03181', None),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03181/context'),
            ('USCOURTS-jpml-1_26-F-03181', None),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/app/details/USCOURTS-jpml-1_26-F-03181/USCOURTS-jpml-1_26-F-99999-0'),
            ('USCOURTS-jpml-1_26-F-03181', None),
        )
        self.assertEqual(
            jpc.split_pkg_granule('https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf'),
            ('USCOURTS-jpml-1_26-F-03185', 'USCOURTS-jpml-1_26-F-03185-0'),
        )
        self.assertEqual(
            jpc.split_pkg_granule('USCOURTS-jpml-1_26-F-03181-1'),
            ('USCOURTS-jpml-1_26-F-03181', 'USCOURTS-jpml-1_26-F-03181-1'),
        )
        with self.assertRaises(ValueError):
            jpc.split_pkg_granule('https://www.jpml.uscourts.gov/sites/jpml/files/MDL-3185.pdf')

    def test_parse_sitemap_index_filters_jpml_only(self):
        years = jpc.parse_sitemap_index(SITEMAP_INDEX_FIXTURE, court='jpml')
        self.assertEqual([y for y, _ in years], [2015, 2024, 2026])

    def test_mixed_disposition_and_single_disposition_synthetic_orders(self):
        # Synthetic fixtures modeled on the two verified GovInfo lead patterns (MDL 3185 and MDL 3181).
        mdl_3185_synthetic = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'IN RE: SYNTHETIC LEAD FIXTURE LITIGATION, MDL No. 3185\n'
            'TRANSFER ORDER\n'
            'IT IS THEREFORE ORDERED that the actions listed on Schedule A are transferred and centralized '
            'in the District of Columbia.'
        )
        r_3185 = jpc.analyze_order_text(mdl_3185_synthetic, subtitle='Transfer Order')
        self.assertEqual(r_3185['doc_kind'], 'order')
        self.assertEqual(r_3185['disposition'], 'granted')
        self.assertEqual(r_3185['schedules'], {'A': 'granted'})
        self.assertFalse(r_3185['has_schedule_split'])
        self.assertEqual(r_3185['mdl_numbers'], ['3185'])

        mdl_3181_synthetic = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'IN RE: SYNTHETIC MIXED FIXTURE LITIGATION, MDL No. 3181\n'
            'ORDER TRANSFERRING SCHEDULE A AND DENYING CENTRALIZATION OF SCHEDULE B\n'
            'IT IS THEREFORE ORDERED that the actions listed on Schedule A are transferred for coordinated '
            'pretrial proceedings; IT IS FURTHER ORDERED that centralization of the actions listed on '
            'Schedule B is denied.'
        )
        r_3181 = jpc.analyze_order_text(mdl_3181_synthetic, subtitle='Transfer Order')
        self.assertEqual(r_3181['doc_kind'], 'order')
        self.assertEqual(r_3181['disposition'], 'mixed')
        self.assertEqual(r_3181['schedules'], {'A': 'granted', 'B': 'denied'})
        self.assertTrue(r_3181['has_schedule_split'])
        self.assertEqual(r_3181['mdl_numbers'], ['3181'])

        filing_synthetic = (
            'Plaintiffs respectfully submit this Motion for Transfer of Actions pursuant to 28 U.S.C. 1407 '
            'and Memorandum in Support thereof.'
        )
        r_filing = jpc.analyze_order_text(filing_synthetic, subtitle='Motion for Transfer')
        self.assertEqual(r_filing['doc_kind'], 'filing')
        self.assertEqual(r_filing['disposition'], 'not_order')

        deny_synthetic = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'ORDER DENYING TRANSFER\n'
            'IT IS THEREFORE ORDERED that the motion for centralization under Section 1407 is denied.'
        )
        r_deny = jpc.analyze_order_text(deny_synthetic, subtitle='Order Denying Transfer')
        self.assertEqual(r_deny['doc_kind'], 'order')
        self.assertEqual(r_deny['disposition'], 'denied')

    def test_wrapped_pdftotext_and_ruling_vs_request_edge_cases(self):
        # 1) Wrapped pdftotext newlines + background opposition + trailing appendix table (3185 pattern)
        wrapped_3185 = (
            'UNITED STATES JUDICIAL PANEL\n'
            'on\n'
            'MULTIDISTRICT LITIGATION\n\n'
            'IN RE: SYNTHETIC LITIGATION\n'
            'MDL No. 3185\n'
            'TRANSFER ORDER\n\n'
            'Before the Panel:* Plaintiffs move under 28 U.S.C. § 1407 to centralize\n'
            'this litigation. Defendants oppose transfer and request that the Panel\n'
            'deny centralization.\n\n'
            'IT IS THEREFORE ORDERED that the actions listed on Schedule\n'
            'A and pending outside the District of Delaware are transferred\n'
            'to the District of Delaware for coordinated pretrial proceedings.\n\n'
            'FOR THE PANEL:\n'
            'Clerk of the Panel\n'
            'SCHEDULE A\n'
            '1:26-cv-00001 Smith v. Corp.\n'
        )
        r_w3185 = jpc.analyze_order_text(wrapped_3185)
        self.assertEqual(r_w3185['doc_kind'], 'order')
        self.assertEqual(r_w3185['disposition'], 'granted')
        self.assertEqual(r_w3185['schedules'], {'A': 'granted'})
        self.assertFalse(r_w3185['has_schedule_split'])

        # 2) Wrapped pdftotext newlines in mixed 3181 pattern where Schedule B motion to transfer is denied
        wrapped_3181 = (
            'UNITED STATES JUDICIAL PANEL on MULTIDISTRICT LITIGATION\n'
            'IN RE: SYNTHETIC MIXED LITIGATION, MDL No. 3181\n'
            'TRANSFER ORDER\n'
            'IT IS THEREFORE ORDERED that the actions listed on Schedule\n'
            'A are transferred to the Northern District of California;\n'
            'IT IS FURTHER ORDERED that the motion to transfer the actions\n'
            'listed on Schedule\n'
            'B is denied.\n'
            'FOR THE PANEL:\n'
            'SCHEDULE A\n1:26-cv-00010 Doe v. Inc.\n'
            'SCHEDULE B\n1:26-cv-00020 Roe v. Inc.\n'
        )
        r_w3181 = jpc.analyze_order_text(wrapped_3181)
        self.assertEqual(r_w3181['doc_kind'], 'order')
        self.assertEqual(r_w3181['disposition'], 'mixed')
        self.assertEqual(r_w3181['schedules'], {'A': 'granted', 'B': 'denied'})
        self.assertTrue(r_w3181['has_schedule_split'])

        # 3) Bare ORDER DENYING TRANSFER must not return granted
        r_bare_deny = jpc.analyze_order_text('ORDER DENYING TRANSFER')
        self.assertEqual(r_bare_deny['doc_kind'], 'order')
        self.assertEqual(r_bare_deny['disposition'], 'denied')

        # 4) Panel heading + MOTION FOR TRANSFER must classify as filing, not order
        panel_motion = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'IN RE: SYNTHETIC LITIGATION\n'
            'MOTION FOR TRANSFER OF ACTIONS PURSUANT TO 28 U.S.C. § 1407\n'
            'Plaintiffs respectfully move for an order transferring these actions.'
        )
        r_panel_motion = jpc.analyze_order_text(panel_motion)
        self.assertEqual(r_panel_motion['doc_kind'], 'filing')
        self.assertEqual(r_panel_motion['disposition'], 'not_order')

        # 5) Ambiguous order without clear ruling remains unclassified
        ambiguous_order = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'OPINION AND ORDER\n'
            'The Panel reviewed the parties’ submissions regarding MDL No. 3181.'
        )
        r_ambig = jpc.analyze_order_text(ambiguous_order)
        self.assertEqual(r_ambig['doc_kind'], 'order')
        self.assertEqual(r_ambig['disposition'], 'unclassified')

    def test_deduplication_grouping_and_concentration_flag_with_directory_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / 'mods').mkdir()
            (tdir / 'txt').mkdir()

            (tdir / 'USCOURTS_jpml_2015_sitemap.xml').write_text(YEAR_2015_SITEMAP, encoding='utf-8')
            (tdir / 'USCOURTS_jpml_2024_sitemap.xml').write_text(YEAR_2024_SITEMAP, encoding='utf-8')
            (tdir / 'USCOURTS_jpml_2026_sitemap.xml').write_text(YEAR_2026_SITEMAP, encoding='utf-8')

            mods_3185 = make_mods(
                'USCOURTS-jpml-1_26-F-03185',
                'In re: Synthetic MDL 3185',
                'MDL No. 3185',
                '2026-06-05',
                [
                    (0, 'Transfer Order', 'https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf'),
                    (0, 'Transfer Order (dup)', 'https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-0.pdf'),
                    (1, 'Notice of Tag-Along Actions', 'https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03185/pdf/USCOURTS-jpml-1_26-F-03185-1.pdf'),
                ],
            )
            mods_3181 = make_mods(
                'USCOURTS-jpml-1_26-F-03181',
                'In re: Synthetic MDL 3181',
                'MDL No. 3181',
                '2026-06-08',
                [
                    (0, 'Transfer Order', 'https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_26-F-03181/pdf/USCOURTS-jpml-1_26-F-03181-0.pdf'),
                ],
            )
            # Legacy-style 2015 package whose MODS dateIssued is 2015-04-10 while constituent order date is 1968
            mods_2015 = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<mods xmlns="http://www.loc.gov/mods/v3">'
                '<identifier type="package">USCOURTS-jpml-1_15-F-02600</identifier>'
                '<titleInfo><title>In re: Synthetic 2015 MDL</title></titleInfo>'
                '<originInfo><dateIssued>2015-04-10</dateIssued></originInfo>'
                '<extension><caseNumber>MDL No. 2600</caseNumber></extension>'
                '<relatedItem type="constituent"><partNumber>0</partNumber>'
                '<titleInfo><subTitle>Conditional Transfer Order</subTitle></titleInfo>'
                '<originInfo><dateIssued>1968-11-22</dateIssued></originInfo>'
                '<location><url displayLabel="PDF">https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_15-F-02600/pdf/USCOURTS-jpml-1_15-F-02600-0.pdf</url></location>'
                '</relatedItem>'
                '<relatedItem type="constituent"><partNumber>1</partNumber>'
                '<titleInfo><subTitle>Motion for Transfer</subTitle></titleInfo>'
                '<originInfo><dateIssued>2015-04-10</dateIssued></originInfo>'
                '<location><url displayLabel="PDF">https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_15-F-02600/pdf/USCOURTS-jpml-1_15-F-02600-1.pdf</url></location>'
                '</relatedItem>'
                '</mods>'
            )
            (tdir / 'mods' / 'USCOURTS-jpml-1_26-F-03185.xml').write_text(mods_3185, encoding='utf-8')
            (tdir / 'mods' / 'USCOURTS-jpml-1_26-F-03181.xml').write_text(mods_3181, encoding='utf-8')
            (tdir / 'mods' / 'USCOURTS-jpml-1_15-F-02600.xml').write_text(mods_2015, encoding='utf-8')

            (tdir / 'txt' / 'USCOURTS-jpml-1_26-F-03185-0.txt').write_text(
                'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
                'TRANSFER ORDER\n'
                'IT IS THEREFORE ORDERED that Schedule A is centralized in MDL No. 3185.',
                encoding='utf-8',
            )
            (tdir / 'txt' / 'USCOURTS-jpml-1_26-F-03181-0.txt').write_text(
                'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
                'TRANSFER ORDER\n'
                'Schedule A is transferred; centralization for Schedule B is denied in MDL No. 3181.',
                encoding='utf-8',
            )

            proc = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'check_jpml_coverage.py'), '--dir', str(tdir), '--json'],
                capture_output=True,
                text=True,
                check=True,
            )
            report = json.loads(proc.stdout)
            self.assertFalse(report['live_verified'])
            self.assertEqual(report['recommendation'], 'deferred_pending_live_govinfo_verification')

            totals = report['totals']
            # 2015 had 6 unique (1_15-F-02600..02605, with 02600 duplicated in 2015 and 02605 moved to 2026 lastmod),
            # 2024 had 1, 2026 had 2 new + 02605 -> 9 distinct packages total, 2 duplicate refs dropped
            self.assertEqual(totals['distinct_packages'], 9)
            self.assertEqual(totals['duplicate_package_refs'], 2)
            self.assertEqual(totals['cross_year_duplicate_packages'], ['USCOURTS-jpml-1_15-F-02605'])
            # Granules: 2 from 3185 (dup dropped), 1 from 3181, 2 from 2600 -> 5 distinct granules
            self.assertEqual(totals['distinct_granules'], 5)
            self.assertEqual(totals['duplicate_granules'], 1)
            self.assertEqual(totals['orders'], 3)
            self.assertEqual(totals['filings'], 2)
            self.assertEqual(totals['mixed_disposition_orders'], 1)

            self.assertEqual(report['by_sitemap_year']['2015']['packages'], 5)
            self.assertEqual(report['by_sitemap_year']['2026']['packages'], 3)
            self.assertEqual(report['by_sitemap_year']['2024']['packages'], 1)
            # Sitemap years are separated from MODS issue years (constituent dateIssued with package fallback)
            self.assertNotIn('by_order_date_year', report)
            self.assertEqual(report['by_mods_issue_year']['1968']['orders'], 1)
            self.assertEqual(report['by_mods_issue_year']['1968']['package_fallback_granules'], 0)
            self.assertEqual(report['docket_year_codes_by_sitemap_year']['2015'], {'15': 5})
            self.assertTrue(any(f['sitemap_year'] == 2015 for f in report['concentration_flags']))

    def test_mdl_mentions_exclude_footnote_and_include_cited_dockets(self):
        # Regression test: 'mdl_numbers' records all MDL mentions (including cited dockets like 2782/2846),
        # while excluding footnote superscripts attached to generic phrases like 'Single-Manufacturer MDL 2'.
        sample = (
            'UNITED STATES JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'IN RE: SYNTHETIC LITIGATION, MDL No. 3185\n'
            'TRANSFER ORDER\n'
            'I. Single-Manufacturer MDL 2\n'
            'We have previously centralized single-product actions, see In re Alpha, MDL No. 2782,\n'
            'and In re Beta, MDL No. 2846, as well as Single-Manufacturer MDL\n2.\n'
            'IT IS THEREFORE ORDERED that Schedule A is transferred.'
        )
        res = jpc.analyze_order_text(sample, subtitle='Transfer Order')
        self.assertEqual(res['mdl_numbers'], ['2782', '2846', '3185'])
        self.assertNotIn('2', res['mdl_numbers'])

        # Explicit 'MDL No. 2' citation is still captured when 'No.' is present
        explicit = jpc.extract_mdl_mentions('See In re Early Docket, MDL No. 2 (J.P.M.L. 1968).')
        self.assertEqual(explicit, ['2'])

    def test_mods_issue_year_package_fallback_discrepancy(self):
        # Regression test for 68-F-00010-2 style discrepancy:
        # Constituent 68-F-00010-2 was filed October 21, 1968 in the PDF text, but GovInfo MODS
        # omits/overrides constituent dateIssued and places the package under 2015-04-27.
        mods_68 = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<mods xmlns="http://www.loc.gov/mods/v3">'
            '<identifier type="package">USCOURTS-jpml-1_68-F-00010</identifier>'
            '<titleInfo><title>In re: Legacy Synthetic MDL</title></titleInfo>'
            '<originInfo><dateIssued>2015-04-27</dateIssued></originInfo>'
            '<extension><caseNumber>MDL No. 10</caseNumber></extension>'
            '<relatedItem type="constituent"><partNumber>2</partNumber>'
            '<titleInfo><subTitle>Transfer Order</subTitle></titleInfo>'
            '<location><url displayLabel="PDF">https://www.govinfo.gov/content/pkg/USCOURTS-jpml-1_68-F-00010/pdf/USCOURTS-jpml-1_68-F-00010-2.pdf</url></location>'
            '</relatedItem>'
            '</mods>'
        )
        txt_68 = (
            'JUDICIAL PANEL ON MULTIDISTRICT LITIGATION\n'
            'Filed October 21, 1968\n'
            'TRANSFER ORDER\n'
            'IT IS THEREFORE ORDERED that the actions listed on Schedule A are transferred.'
        )
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / 'mods').mkdir()
            (tdir / 'txt').mkdir()
            (tdir / 'USCOURTS_jpml_2015_sitemap.xml').write_text(
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                '<url><loc>https://www.govinfo.gov/app/details/USCOURTS-jpml-1_68-F-00010</loc>'
                '<lastmod>2015-04-27T00:00:00Z</lastmod></url></urlset>',
                encoding='utf-8',
            )
            (tdir / 'mods' / 'USCOURTS-jpml-1_68-F-00010.xml').write_text(mods_68, encoding='utf-8')
            (tdir / 'txt' / 'USCOURTS-jpml-1_68-F-00010-2.txt').write_text(txt_68, encoding='utf-8')

            parsed = jpc.parse_mods(mods_68, text_by_granule={'USCOURTS-jpml-1_68-F-00010-2': txt_68})
            self.assertEqual(parsed['granules'][0]['granule_id'], 'USCOURTS-jpml-1_68-F-00010-2')
            self.assertEqual(parsed['granules'][0]['date_issued'], '2015-04-27')
            self.assertEqual(parsed['granules'][0]['date_issued_source'], 'package_fallback')

            proc_json = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'check_jpml_coverage.py'), '--dir', str(tdir), '--json'],
                capture_output=True,
                text=True,
                check=True,
            )
            report = json.loads(proc_json.stdout)
            self.assertNotIn('by_order_date_year', report)
            self.assertNotIn('1968', report['by_mods_issue_year'])
            self.assertEqual(report['by_mods_issue_year']['2015']['orders'], 1)
            self.assertEqual(report['by_mods_issue_year']['2015']['package_fallback_granules'], 1)
            self.assertEqual(report['totals']['granules_using_package_date_fallback'], 1)

            proc_text = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'check_jpml_coverage.py'), '--dir', str(tdir)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn('By MODS issue year', proc_text.stdout)
            self.assertNotIn('By MODS/order date year', proc_text.stdout)


if __name__ == '__main__':
    unittest.main()
