"""Offline tests for scripts/check_reg_review_list.py (synthetic fixtures + local inventory)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.path.join(str(ROOT), 'scripts'))

import check_reg_review_list as R  # noqa: E402


def _write_synthetic_repo(base: Path) -> Path:
    cfr_dir = base / 'docs' / 'data' / 'cfr'
    bycase_dir = cfr_dir / 'bycase'
    auth_dir = cfr_dir / 'auth'
    data_dir = base / 'data'
    bycase_dir.mkdir(parents=True, exist_ok=True)
    auth_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    # Outlines: Title 40 with valid part 52, reserved part 99, range part 23-49
    (cfr_dir / 't40.json').write_text(json.dumps({
        'date': '2026-12-18',
        'parts': [
            ['52', 'PART 52—APPROVAL AND PROMULGATION OF IMPLEMENTATION PLANS'],
            ['99', 'PART 99—[RESERVED]'],
            ['23-49', 'PARTS 23-49 [RESERVED]'],
        ],
        'sha256': 'x',
    }), encoding='utf-8')
    (cfr_dir / 't29.json').write_text(json.dumps({
        'date': '2026-12-11',
        'parts': [['825', 'PART 825—THE FAMILY AND MEDICAL LEAVE ACT']],
        'sha256': 'y',
    }), encoding='utf-8')

    (auth_dir / '40.json').write_text(json.dumps({'ed': '2025', 'p': {'52': [['42', ['7401']]]}}), encoding='utf-8')
    (auth_dir / '29.json').write_text(json.dumps({'ed': '2025', 'p': {'825': [['29', ['2601']]]}}), encoding='utf-8')

    cases = [
        # Existing SC entry in reg_treatment.json -> must be excluded from unreviewed reading list
        {'id': '2001/00-6029', 'n': 'Ragsdale v. Wolverine', 'cit': '535 U.S. 81', 'dec': '2002-03-19', 'd': '00-6029'},
        # Local 763 SC case -> must be excluded from R2 unreviewed
        {'id': '1983/82-1005', 'n': 'Chevron v. NRDC', 'cit': '467 U.S. 837', 'dec': '1984-06-25', 'd': '82-1005'},
        # Local companion of an R2 ID sharing 551 U.S. 701 -> R2 ID must be flagged covered_by_local_companion
        {'id': '2006/05-908', 'n': 'Local Companion A', 'cit': '551 U.S. 701', 'dec': '2007-06-28', 'd': '05-908',
         'pdf': 'https://example.org/551us701.pdf'},
        {'id': '2006/05-915', 'n': 'R2 Companion B', 'cit': '551 U.S. 701', 'dec': '2007-06-28', 'd': '05-915',
         'pdf': 'https://example.org/551us701.pdf', 'tg': ['admin']},
        # Two consolidated R2 IDs sharing 598 U.S. 175 -> deduplicated to 1 canonical entry
        {'id': '2022/21-86', 'n': 'Axon v. FTC', 'cit': '598 U.S. 175', 'dec': '2023-04-14', 'd': '21-86',
         'pdf': 'https://example.org/21-86.pdf', 'tg': ['admin']},
        {'id': '2022/21-1239', 'n': 'SEC v. Cochran', 'cit': '598 U.S. 175', 'dec': '2023-04-14', 'd': '21-1239',
         'pdf': 'https://example.org/21-86.pdf', 'tg': ['admin']},
        # Strong validity cue + within-case duplicate + missing/partial refs
        {'id': '1994/93-1128', 'n': 'Validity Case', 'cit': '513 U.S. 115', 'dec': '1994-12-12', 'd': '93-1128',
         'tg': ['admin'], 'q': 'Is the regulation 40 CFR 52.21 valid and consistent with the statute?'},
        # High mention count alone, but preemption/interpretation cue + empty/reserved/missing refs
        {'id': '2025/24-999', 'n': 'Preemption Only Case', 'cit': '609 U.S. 1', 'dec': '2026-06-01', 'd': '24-999',
         'q': 'Does the federal statute preempt state-law tort claims?'},
        # Partial / missing title / missing part / 12-section cap / empty sections
        {'id': '2024/24-100', 'n': 'Partial Ref Case', 'cit': '605 U.S. 10', 'dec': '2025-05-01', 'd': '24-100'},
        # Emergency stay docket -> flagged stay_or_emergency_application_exclusion
        {'id': '2021/21a240', 'n': 'Stay Case', 'cit': '595 U.S. 87', 'dec': '2022-01-13', 'd': '21A240',
         'tg': ['admin'], 'q': 'Does HHS have authority to enforce a rule?',
         'h': 'The Court grants the applications to stay the injunctions barring the regulation.'},
    ]
    (base / 'docs' / 'data' / 'scotus.js').write_text(
        'window.SCOTUS=' + json.dumps({'cases': cases, 'generated': '2027-01-01'}) + ';',
        encoding='utf-8',
    )
    (base / 'docs' / 'data' / 'op-index.js').write_text(
        'window.OPINION_INDEX=' + json.dumps({
            'v': 2,
            'ids': ['1983/82-1005', '2006/05-908'],
            'r2': [
                '2001/00-6029', '2006/05-915', '2022/21-86', '2022/21-1239',
                '1994/93-1128', '2025/24-999', '2024/24-100', '2021/21a240',
            ],
            'base': 'https://opinions.lexconstitutio.com/scotus/op/',
        }) + ';',
        encoding='utf-8',
    )
    (data_dir / 'reg_treatment.json').write_text(json.dumps([
        {
            'title': '29', 'part': '825', 'sections': ['825.700'], 'outcome': 'p',
            'court': 'sc', 'case': '2001/00-6029', 'date': '2002-03-19',
            'name': 'Ragsdale v. Wolverine', 'cite': '535 U.S. 81',
            'quote': 'we hold that the regulation is contrary to the Act', 'note': '', 'later': '',
        },
        {
            'title': '40', 'part': '52', 'sections': ['52.21'], 'outcome': 'p',
            'court': 'cafc', 'case': '653737', 'date': '1993-09-13',
            'name': 'Lower Case', 'cite': '5 F.3d 1456',
            'quote': 'regulation is invalid', 'note': '',
            'later': 'Affirmed by the Supreme Court in Validity Case, 513 U.S. 115 (1994).',
        },
    ]), encoding='utf-8')

    # Populate bycase shards intentionally including:
    # - a cross-shard duplicate for 2022/21-86
    # - a within-case duplicate (40, 52) for 1994/93-1128
    # - circuit entries (must be ignored by SC count)
    # - missing title (35/1), missing part (40/777), reserved part (40/99), range part (40/23-49), 12-cap, empty sections
    shard_payloads = {
        R.fnv1a_shard('2001/00-6029'): {'2001/00-6029': [['29', '825', 5, ['825.700']]]},
        R.fnv1a_shard('ca5/111'): {'ca5/111': [['40', '52', 2, []]]},
        R.fnv1a_shard('1983/82-1005'): {'1983/82-1005': [['40', '52', 3, []]]},
        R.fnv1a_shard('2006/05-908'): {'2006/05-908': [['40', '52', 2, ['52.21']]]},
        R.fnv1a_shard('2006/05-915'): {'2006/05-915': [['40', '52', 2, ['52.21']]]},
        R.fnv1a_shard('2022/21-86'): {'2022/21-86': [['40', '52', 4, ['52.21']]]},
        R.fnv1a_shard('2022/21-1239'): {'2022/21-1239': [['40', '52', 4, ['52.21']]]},
        R.fnv1a_shard('1994/93-1128'): {
            '1994/93-1128': [
                ['40', '52', 3, ['52.21']],
                ['40', '52', 2, ['52.22']],  # within-case duplicate -> merges to m=5, secs=['52.21', '52.22']
            ],
        },
        R.fnv1a_shard('2025/24-999'): {
            '2025/24-999': [['40', '52', 25, []]],  # high mentions, preemption cue, empty sections
        },
        R.fnv1a_shard('2024/24-100'): {
            '2024/24-100': [
                ['35', '1', 2, []],
                ['40', '777', 1, []],
                ['40', '99', 1, []],
                ['40', '52', 3, [f'52.{i}' for i in range(1, 13)]],
            ],
        },
        R.fnv1a_shard('2021/21a240'): {
            '2021/21a240': [['40', '52', 2, ['52.21']]],
        },
    }
    # Add an intentional cross-shard duplicate / misplaced shard entry for 2022/21-86
    extra_shard = '00' if R.fnv1a_shard('2022/21-86') != '00' else '01'
    shard_payloads.setdefault(extra_shard, {})['2022/21-86'] = [['40', '52', 1, ['52.23']]]

    for shard, payload in shard_payloads.items():
        (bycase_dir / f'{shard}.json').write_text(json.dumps(payload), encoding='utf-8')
    return base


class SyntheticReviewListTests(unittest.TestCase):
    def test_duplicates_partial_refs_and_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_synthetic_repo(Path(tmp))
            rep = R.build_review_report(root=root, reading_limit=20)
            c = rep['counts']
            d = rep['deduplication']
            rd = rep['ref_diagnostics']

            # 10 SC IDs total (circuit ca5/111 ignored); 2 local, 8 R2; 1 existing SC -> 7 unreviewed R2 IDs
            self.assertEqual(c['bycase_circuit_keys'], 1)
            self.assertEqual(c['bycase_sc_keys'], 10)
            self.assertEqual(c['sc_in_local_763'], 2)
            self.assertEqual(c['sc_in_r2'], 8)
            self.assertEqual(c['reg_treatment_sc_existing'], 1)
            self.assertEqual(c['r2_unreviewed_ids'], 7)
            # 7 unreviewed R2 IDs minus 1 local-covered companion (05-915) and 1 R2 companion (21-1239) = 5 distinct
            self.assertEqual(c['r2_unreviewed_distinct_opinions'], 5)

            # Duplicate & shard mismatch checks
            self.assertEqual(len(d['cross_shard_duplicates']), 1)
            self.assertEqual(len(d['shard_mismatches']), 1)
            self.assertEqual(d['within_case_dup_refs'], 2)
            self.assertEqual(sorted(d['within_case_dup_cases']), ['1994/93-1128', '2022/21-86'])
            self.assertEqual(len(d['consolidated_groups']), 2)

            # Partial / missing / reserved / 12-cap diagnostics
            self.assertEqual(rd['missing_title_refs'], [{'case_id': '2024/24-100', 'title_part': '35/1'}])
            self.assertEqual(rd['missing_part_refs'], [{'case_id': '2024/24-100', 'title_part': '40/777'}])
            self.assertEqual(rd['reserved_or_range_refs'], [{'case_id': '2024/24-100', 'title_part': '40/99'}])
            self.assertEqual(rd['section_cap_12_cases'], ['2024/24-100'])
            self.assertEqual(rd['all_empty_section_cases'], 1)
            self.assertEqual(rd['mixed_empty_section_cases'], 1)

            # Excluded existing & consolidated companions must not appear in reading_list
            reading_ids = [item['case_id'] for item in rep['reading_list']]
            self.assertNotIn('2001/00-6029', reading_ids)
            self.assertNotIn('1983/82-1005', reading_ids)
            self.assertNotIn('2006/05-915', reading_ids)
            self.assertNotIn('2022/21-1239', reading_ids)
            self.assertIn('2022/21-86', reading_ids)

            # Validity case with merged within-case duplicate (mentions=5, secs=['52.21','52.22']) ranks #1 above 25-mention preemption case
            self.assertEqual(reading_ids[0], '1994/93-1128')
            top = rep['reading_list'][0]
            self.assertEqual(top['refs'], [['40', '52', 5, ['52.21', '52.22']]])
            self.assertIn('reg_treatment_sc_affirmance_crossref', top['positive_cues'])
            self.assertNotIn('outcome', top)

            # High-mention preemption case and stay-docket case carry caution flags
            preempt = next(x for x in rep['reading_list'] if x['case_id'] == '2025/24-999')
            self.assertIn('statutory_preemption_immunity_or_constitutional_cue', preempt['caution_flags'])
            self.assertIn('all_empty_sections_part_only_or_superseded', preempt['caution_flags'])
            stay = next(x for x in rep['reading_list'] if x['case_id'] == '2021/21a240')
            self.assertIn('stay_or_emergency_application_exclusion', stay['caution_flags'])

    def test_simon_salinas_shared_cit_different_pdf_kept_separate(self):
        cases = {
            '2020/18-1447': {
                'id': '2020/18-1447',
                'n': 'Republic of Hungary v. Simon',
                'cit': '141 S. Ct. 691',
                'dec': '2021-02-03',
                'd': '18-1447',
                'pdf': 'https://www.supremecourt.gov/opinions/20pdf/18-1447_igkn.pdf',
            },
            '2020/19-199': {
                'id': '2020/19-199',
                'n': 'Salinas v. United States Railroad Retirement Board',
                'cit': '141 S. Ct. 691',
                'dec': '2021-02-03',
                'd': '19-199',
                'pdf': 'https://www.supremecourt.gov/opinions/20pdf/19-199_o7jq.pdf',
            },
        }
        sc_ids = {'2020/18-1447', '2020/19-199'}
        sc_bycase = {
            '2020/18-1447': [['22', '51', 1, ['51.1']]],
            '2020/19-199': [['20', '260', 2, ['260.10']]],
        }
        res = R.dedupe_consolidated_cases(sc_ids, sc_bycase, cases, set(), sc_ids)
        self.assertEqual(res['consolidated_groups'], [])
        self.assertEqual(len(res['consolidation_conflicts']), 1)
        conflict = res['consolidation_conflicts'][0]
        self.assertEqual(conflict['member_ids'], ['2020/18-1447', '2020/19-199'])
        self.assertIn('shared_cit_different_pdf', conflict['reasons'])
        for cid in ('2020/18-1447', '2020/19-199'):
            self.assertEqual(res['companion_info'][cid]['status'], 'review_conflict')
            ev = R.evaluate_candidate(
                cid, sc_bycase[cid], cases[cid], {}, consolidation=res['companion_info'][cid]
            )
            self.assertIn('consolidation_evidence_conflict', ev['caution_flags'])

    def test_shared_pdf_both_missing_cit_and_placeholder_cit_not_merged(self):
        cases = {
            '2019/17-1623': {
                'id': '2019/17-1623', 'n': 'Zarda', 'cit': None, 'dec': '2020-06-15',
                'pdf': 'https://www.supremecourt.gov/opinions/preliminaryprint/590US2PP_web.pdf#page=232',
            },
            '2019/18-107': {
                'id': '2019/18-107', 'n': 'Harris Funeral Homes', 'cit': '', 'dec': '2020-06-15',
                'pdf': 'https://www.supremecourt.gov/opinions/preliminaryprint/590US2PP_web.pdf#page=232',
            },
            '2012/12-623': {
                'id': '2012/12-623', 'n': 'Placeholder A', 'cit': '570 U.S. ___', 'dec': '2013-06-24',
                'pdf': 'https://www.govinfo.gov/content/pkg/USREPORTS-570/pdf/USREPORTS-570-BackMatter-2.pdf',
            },
            '2013/12-1094': {
                'id': '2013/12-1094', 'n': 'Placeholder B', 'cit': '570 U.S. ___', 'dec': '2014-05-05',
                'pdf': 'https://www.govinfo.gov/content/pkg/USREPORTS-571/pdf/USREPORTS-571-BackMatter-3.pdf#page=185',
            },
            '1954/1': {
                'id': '1954/1', 'n': 'Missing PDF A', 'cit': '349 U.S. 901', 'dec': '1955-05-09',
                'pdf': '',
            },
            '1954/2': {
                'id': '1954/2', 'n': 'Missing PDF B', 'cit': '349 U.S. 901', 'dec': '1955-05-09',
                'pdf': 'https://www.govinfo.gov/content/pkg/USREPORTS-349/pdf/USREPORTS-349.pdf#page=1003',
            },
        }
        sc_ids = set(cases.keys())
        sc_bycase = {cid: [['40', '52', 1, ['52.21']]] for cid in sc_ids}
        res = R.dedupe_consolidated_cases(sc_ids, sc_bycase, cases, set(), sc_ids)
        self.assertEqual(res['consolidated_groups'], [])
        self.assertEqual(len(res['consolidation_conflicts']), 3)
        by_members = {tuple(cf['member_ids']): cf for cf in res['consolidation_conflicts']}
        self.assertIn('shared_pdf_missing_cit', by_members[('2019/17-1623', '2019/18-107')]['reasons'])
        self.assertIn('shared_cit_placeholder', by_members[('2012/12-623', '2013/12-1094')]['reasons'])
        self.assertIn('shared_cit_different_pdf', by_members[('2012/12-623', '2013/12-1094')]['reasons'])
        self.assertIn('shared_cit_missing_pdf', by_members[('1954/1', '1954/2')]['reasons'])
        for cid in sc_ids:
            self.assertEqual(res['companion_info'][cid]['status'], 'review_conflict')

    def test_shared_pdf_missing_or_different_citation_not_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_synthetic_repo(Path(tmp))
            scotus_path = root / 'docs' / 'data' / 'scotus.js'
            op_index_path = root / 'docs' / 'data' / 'op-index.js'
            bycase_dir = root / 'docs' / 'data' / 'cfr' / 'bycase'

            scotus = R.load_js_object(scotus_path)
            op_index = R.load_js_object(op_index_path)

            extra_cases = [
                # Shared cit, different PDFs (Simon & Salinas)
                {
                    'id': '2020/18-1447', 'n': 'Republic of Hungary v. Simon',
                    'cit': '141 S. Ct. 691', 'dec': '2021-02-03', 'd': '18-1447',
                    'pdf': 'https://www.supremecourt.gov/opinions/20pdf/18-1447_igkn.pdf',
                },
                {
                    'id': '2020/19-199', 'n': 'Salinas v. United States Railroad Retirement Board',
                    'cit': '141 S. Ct. 691', 'dec': '2021-02-03', 'd': '19-199',
                    'pdf': 'https://www.supremecourt.gov/opinions/20pdf/19-199_o7jq.pdf',
                },
                # Shared PDF, one missing citation
                {
                    'id': '2018/18-422', 'n': 'Rucho v. Common Cause',
                    'cit': '139 S. Ct. 2484', 'dec': '2019-06-27', 'd': '18-422',
                    'pdf': 'https://www.supremecourt.gov/opinions/18pdf/18-422_9ol1.pdf',
                },
                {
                    'id': '2018/18-726', 'n': 'Lamone v. Benisek',
                    'cit': None, 'dec': '2019-06-27', 'd': '18-726',
                    'pdf': 'https://www.supremecourt.gov/opinions/18pdf/18-422_9ol1.pdf',
                },
                # Shared appendix PDF, different citations and dates -> distinct rulings
                {
                    'id': 'scdb/1873-215', 'n': 'Appendix Case One',
                    'cit': '131 U.S. ccvii', 'dec': '1874-01-01', 'd': '1873-215',
                    'pdf': 'https://tile.loc.gov/usrep131appendix.pdf#page=207',
                },
                {
                    'id': 'scdb/1879-233', 'n': 'Appendix Case Two',
                    'cit': '131 U.S. clxvlii', 'dec': '1880-01-01', 'd': '1879-233',
                    'pdf': 'https://tile.loc.gov/usrep131appendix.pdf#page=207',
                },
            ]
            scotus['cases'].extend(extra_cases)
            scotus_path.write_text('window.SCOTUS=' + json.dumps(scotus) + ';', encoding='utf-8')
            op_index['r2'].extend([c['id'] for c in extra_cases])
            op_index_path.write_text('window.OPINION_INDEX=' + json.dumps(op_index) + ';', encoding='utf-8')

            for c in extra_cases:
                shard_file = bycase_dir / f"{R.fnv1a_shard(c['id'])}.json"
                payload = json.loads(shard_file.read_text(encoding='utf-8')) if shard_file.exists() else {}
                payload[c['id']] = [['40', '52', 3, ['52.21']]]
                shard_file.write_text(json.dumps(payload), encoding='utf-8')

            rep = R.build_review_report(root=root, reading_limit=30)
            # Baseline had 5 distinct R2 unreviewed; all 6 conflicting cases must stay separate -> 5 + 6 = 11
            self.assertEqual(rep['counts']['r2_unreviewed_distinct_opinions'], 11)
            self.assertEqual(len(rep['deduplication']['consolidated_groups']), 2)
            conflicts = rep['deduplication']['consolidation_conflicts']
            self.assertEqual(len(conflicts), 3)

            by_members = {tuple(cf['member_ids']): cf for cf in conflicts}
            self.assertIn('shared_cit_different_pdf', by_members[('2020/18-1447', '2020/19-199')]['reasons'])
            self.assertIn('shared_pdf_missing_cit', by_members[('2018/18-422', '2018/18-726')]['reasons'])
            self.assertIn('shared_pdf_different_cit', by_members[('scdb/1873-215', 'scdb/1879-233')]['reasons'])
            self.assertIn(
                'shared_evidence_different_decision_date',
                by_members[('scdb/1873-215', 'scdb/1879-233')]['reasons'],
            )

            reading_by_id = {item['case_id']: item for item in rep['reading_list']}
            for c in extra_cases:
                self.assertIn(c['id'], reading_by_id)
                self.assertIn('consolidation_evidence_conflict', reading_by_id[c['id']]['caution_flags'])

    def test_audit_cfr_refs_flags_section_prefix_mismatch_and_retains_raw_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _write_synthetic_repo(Path(tmp))
            cfr_dir = root / 'docs' / 'data' / 'cfr'
            outlines = R.load_cfr_outlines(cfr_dir)
            auth_parts = R.load_cfr_auth(cfr_dir)

            audit = R.audit_cfr_refs(
                [['40', '52', 2, ['52.21', '999.21', '42']]],
                outlines,
                auth_parts=auth_parts,
            )
            detail = audit['part_details'][0]
            self.assertIn('section_prefix_mismatch', detail['flags'])
            self.assertEqual(detail['sections'], ['52.21', '999.21', '42'])
            self.assertEqual(detail['mismatched_sections'], ['999.21', '42'])
            self.assertEqual(audit['section_prefix_mismatch_parts'], ['40/52'])
            self.assertEqual(
                audit['section_prefix_mismatches'],
                [
                    {'title_part': '40/52', 'expected_part': '52', 'section': '999.21'},
                    {'title_part': '40/52', 'expected_part': '52', 'section': '42'},
                ],
            )

            # End-to-end report check: flag surfaced and raw '999.21' preserved in refs and diagnostics
            shard_file = cfr_dir / 'bycase' / f"{R.fnv1a_shard('2024/24-100')}.json"
            payload = json.loads(shard_file.read_text(encoding='utf-8'))
            payload['2024/24-100'].append(['29', '825', 1, ['999.21']])
            shard_file.write_text(json.dumps(payload), encoding='utf-8')

            rep = R.build_review_report(root=root, reading_limit=20)
            self.assertEqual(
                rep['ref_diagnostics']['section_prefix_mismatches'],
                [{'case_id': '2024/24-100', 'title_part': '29/825', 'expected_part': '825', 'section': '999.21'}],
            )
            ev = next(x for x in rep['reading_list'] if x['case_id'] == '2024/24-100')
            self.assertIn('section_prefix_mismatch', ev['caution_flags'])
            bad_ref = next(r for r in ev['refs'] if r[0] == '29' and r[1] == '825')
            self.assertEqual(bad_ref[3], ['999.21'])


class LocalInventoryTests(unittest.TestCase):
    def test_repo_inventory_counts_and_named_cases(self):
        rep = R.build_review_report(root=ROOT, reading_limit=20)
        c = rep['counts']
        d = rep['deduplication']
        rd = rep['ref_diagnostics']

        self.assertEqual(c['bycase_shards'], 256)
        self.assertEqual(c['bycase_sc_keys'], 544)
        self.assertEqual(c['sc_in_scotus'], 544)
        self.assertEqual(c['sc_missing_from_scotus'], [])
        self.assertEqual(c['sc_in_local_763'], 58)
        self.assertEqual(c['sc_in_r2'], 486)
        self.assertEqual(c['sc_in_neither'], [])
        self.assertEqual(c['reg_treatment_sc_existing'], 5)
        self.assertEqual(c['existing_sc_in_r2'], 5)
        self.assertEqual(c['existing_sc_in_local_763'], 0)
        self.assertEqual(c['r2_unreviewed_ids'], 481)
        self.assertEqual(c['r2_unreviewed_distinct_opinions'], 478)

        self.assertEqual(d['cross_shard_duplicates'], [])
        self.assertEqual(d['shard_mismatches'], [])
        self.assertEqual(d['within_case_dup_refs'], 0)
        self.assertEqual(len(d['consolidated_groups']), 3)
        self.assertEqual(d['consolidation_conflicts'], [])

        self.assertEqual(rd['missing_title_refs'], [])
        self.assertEqual(rd['missing_part_refs'], [])
        self.assertEqual(rd['reserved_or_range_refs'], [])
        self.assertEqual(rd['section_prefix_mismatches'], [])
        self.assertEqual(rd['empty_section_refs'], 143)
        self.assertEqual(rd['all_empty_section_cases'], 59)
        self.assertEqual(rd['mixed_empty_section_cases'], 66)
        self.assertEqual(len(rd['section_cap_12_cases']), 2)
        self.assertEqual(rd['missing_auth_refs'], 17)

        existing_ids = {e['case_id'] for e in rep['existing_sc_entries']}
        reading_ids = {item['case_id'] for item in rep['reading_list']}
        self.assertTrue(existing_ids.isdisjoint(reading_ids))

        spotlight_by_id = {item['case_id']: item for item in rep['spotlight']}
        for cid in ('1982/81-1983', '2001/00-511', '2002/01-1209', '2022/21-454'):
            self.assertIn(cid, spotlight_by_id)
            self.assertFalse(spotlight_by_id[cid].get('missing', False))
            self.assertNotIn('outcome', spotlight_by_id[cid])


if __name__ == '__main__':
    unittest.main()
