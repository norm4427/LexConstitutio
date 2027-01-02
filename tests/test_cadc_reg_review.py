"""Offline tests for D.C. Circuit (cadc) regulation review reconciliation (Item 45)."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import check_cadc_reg_review as R  # noqa: E402


def _make_index_entry(
    cid: int,
    name: str,
    date: str,
    court: str = 'cadc',
    cite: str = '100 F.4th 1',
    no: str = 'No. 24-1001',
    rv: list | None = None,
) -> dict:
    rec = {
        'i': cid,
        'n': name,
        'd': date,
        'c': cite,
        'no': no,
        'op': ['majority'],
    }
    if rv is not None:
        rec['rv'] = rv
    return {
        'court': court,
        'year': date[:4],
        'file': f'{court}-{date[:4]}.js',
        'record': rec,
    }


class TestResolveCircuitKey(unittest.TestCase):
    def test_direct_and_redirect_and_cross_court(self):
        by_id = {
            '100': [_make_index_entry(100, 'Alpha Ass\'n v. EPA', '2024-05-01')],
            '200': [_make_index_entry(200, 'Beta Coal. v. FCC', '2023-06-01')],
            '300': [_make_index_entry(300, 'United States v. Gamma', '2022-03-01', court='ca1', no='No. 21-1001')],
            '400': [_make_index_entry(400, 'Doe v. Parole Comm\'n', '2015-01-16', cite="602 F. App'x 530")],
        }
        moved = {
            '201': 'cadc/2023/200',
            '301': 'ca1/2022/300',
            '400': 'cadc/2015/400',  # cross-court same-ID migration from cafc
        }
        ddc_ids = {'500'}

        r1 = R.resolve_circuit_key('cadc/100', by_id, moved, ddc_ids)
        self.assertEqual(r1['status'], 'resolved_direct')
        self.assertEqual(r1['canonical_id'], '100')

        r2 = R.resolve_circuit_key('cadc/201', by_id, moved, ddc_ids)
        self.assertEqual(r2['status'], 'resolved_redirect')
        self.assertEqual(r2['canonical_key'], 'cadc/2023/200')

        r3 = R.resolve_circuit_key('cadc/301', by_id, moved, ddc_ids)
        self.assertEqual(r3['status'], 'cross_court')
        self.assertEqual(r3['canonical_court'], 'ca1')

        r4 = R.resolve_circuit_key('cafc/400', by_id, moved, ddc_ids)
        self.assertEqual(r4['status'], 'resolved_redirect')
        self.assertEqual(r4['canonical_key'], 'cadc/2015/400')

        r5 = R.resolve_circuit_key('cadc/500', by_id, moved, ddc_ids)
        self.assertEqual(r5['status'], 'excluded_ddc')
        self.assertEqual(r5['reason'], 'district_court_ddc')

        r6 = R.resolve_circuit_key('cadc/999', by_id, moved, ddc_ids)
        self.assertEqual(r6['status'], 'missing_target')
        self.assertEqual(r6['reason'], 'missing_from_index')

    def test_ambiguous_and_malformed_targets_fail_closed(self):
        by_id = {
            '10': [
                _make_index_entry(10, 'Dup A', '2020-01-01'),
                _make_index_entry(10, 'Dup B', '2021-01-01'),
            ],
            '20': [_make_index_entry(20, 'Direct And Moved', '2020-02-01')],
            '30': [_make_index_entry(30, 'Target Case', '2020-03-01')],
            '40': [_make_index_entry(40, 'Mismatch Year', '2021-04-01')],
            '50': [_make_index_entry(50, 'Self Redirect', '2020-05-01')],
        }
        moved = {
            '20': 'cadc/2020/30',        # also exists directly in index
            '21': 'bad-target-format',   # malformed
            '22': 'cadc/2020/23',        # chained -> 23 -> 30
            '23': 'cadc/2020/30',
            '24': 'cadc/2020/9999',      # missing target
            '25': 'cadc/2020/10',        # ambiguous target (2 index entries)
            '26': 'cadc/2019/40',        # year mismatch (2019 vs 2021)
            '50': 'cadc/2020/50',        # same-court self-redirect
        }

        cases = [
            ('cadc/10', 'ambiguous_target', 'ambiguous_index_id'),
            ('cadc/20', 'ambiguous_target', 'both_direct_and_moved'),
            ('cadc/21', 'ambiguous_target', 'malformed_redirect'),
            ('cadc/22', 'ambiguous_target', 'chained_redirect'),
            ('cadc/24', 'missing_target', 'missing_redirect_target'),
            ('cadc/25', 'ambiguous_target', 'ambiguous_redirect_target'),
            ('cadc/26', 'ambiguous_target', 'redirect_target_mismatch'),
            ('cadc/50', 'ambiguous_target', 'self_redirect'),
        ]
        for key, exp_status, exp_reason in cases:
            with self.subTest(key=key):
                res = R.resolve_circuit_key(key, by_id, moved)
                self.assertEqual(res['status'], exp_status)
                self.assertEqual(res['reason'], exp_reason)

    def test_redirect_year_requires_shard_match_and_nonempty_decision_year_match(self):
        # Direction 1: target shard year (2011) disagrees with redirect year (2010),
        # even when decision date d starts with 2010.
        r_shard_mismatch = R.resolve_circuit_key(
            'cadc/12',
            {'13': [{'court': 'cadc', 'year': '2011', 'record': {'d': '2010-09-08'}}]},
            {'12': 'cadc/2010/13'},
        )
        self.assertEqual(r_shard_mismatch['status'], 'ambiguous_target')
        self.assertEqual(r_shard_mismatch['reason'], 'redirect_target_mismatch')
        self.assertEqual(r_shard_mismatch['actual'], 'cadc/2011/13')
        self.assertEqual(r_shard_mismatch['decision_year'], '2010')

        # Direction 2: target shard year matches (2010), but nonempty decision date year (2011) conflicts.
        r_decision_mismatch = R.resolve_circuit_key(
            'cadc/12',
            {'13': [{'court': 'cadc', 'year': '2010', 'record': {'d': '2011-09-08'}}]},
            {'12': 'cadc/2010/13'},
        )
        self.assertEqual(r_decision_mismatch['status'], 'ambiguous_target')
        self.assertEqual(r_decision_mismatch['reason'], 'redirect_target_mismatch')
        self.assertEqual(r_decision_mismatch['actual'], 'cadc/2010/13')
        self.assertEqual(r_decision_mismatch['decision_year'], '2011')

        # Empty decision date still resolves when shard year matches.
        r_empty_date = R.resolve_circuit_key(
            'cadc/12',
            {'13': [{'court': 'cadc', 'year': '2010', 'record': {'d': ''}}]},
            {'12': 'cadc/2010/13'},
        )
        self.assertEqual(r_empty_date['status'], 'resolved_redirect')
        self.assertEqual(r_empty_date['canonical_key'], 'cadc/2010/13')

        # Matching shard year and decision year resolves cleanly.
        r_match = R.resolve_circuit_key(
            'cadc/12',
            {'13': [{'court': 'cadc', 'year': '2010', 'record': {'d': '2010-09-08'}}]},
            {'12': 'cadc/2010/13'},
        )
        self.assertEqual(r_match['status'], 'resolved_redirect')
        self.assertEqual(r_match['canonical_key'], 'cadc/2010/13')


class TestLoadBycaseShards(unittest.TestCase):
    def test_identical_duplicate_key_detected_and_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rows = [['40', '1', 3, ['40.1']]]
            (tdir / '00.json').write_text(json.dumps({'cadc/12': rows}), encoding='utf-8')
            (tdir / '01.json').write_text(json.dumps({'cadc/12': rows}), encoding='utf-8')

            bycase, dups = R.load_bycase_shards_with_report(tdir)
            self.assertEqual(bycase['cadc/12'], rows)
            self.assertEqual(len(dups), 1)
            self.assertEqual(dups[0]['key'], 'cadc/12')
            self.assertEqual(dups[0]['status'], 'identical')
            self.assertEqual(dups[0]['shards'], ['00.json', '01.json'])

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                bycase_warn = R.load_bycase_shards(tdir)
            self.assertEqual(bycase_warn['cadc/12'], rows)
            self.assertEqual(len(caught), 1)
            self.assertIn('identical', str(caught[0].message))
            self.assertIn('cadc/12', str(caught[0].message))

    def test_conflicting_duplicate_key_detected_reported_and_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rows_a = [['40', '1', 4, ['40.1']]]
            rows_b = [['40', '2', 5, ['40.2']]]
            (tdir / '00.json').write_text(json.dumps({'cadc/12': rows_a}), encoding='utf-8')
            (tdir / '01.json').write_text(json.dumps({'cadc/12': rows_b}), encoding='utf-8')

            bycase, dups = R.load_bycase_shards_with_report(tdir)
            self.assertEqual(len(dups), 1)
            self.assertEqual(dups[0]['key'], 'cadc/12')
            self.assertEqual(dups[0]['status'], 'conflicting')
            self.assertEqual(dups[0]['first_shard'], '00.json')
            self.assertEqual(dups[0]['duplicate_shard'], '01.json')
            self.assertEqual(dups[0]['existing_rows'], rows_a)
            self.assertEqual(dups[0]['new_rows'], rows_b)

            # Neither 40/1 nor 40/2 is silently lost.
            parts = {(r[0], r[1]) for r in bycase['cadc/12']}
            self.assertEqual(parts, {('40', '1'), ('40', '2')})

            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                bycase_warn = R.load_bycase_shards(tdir)
            self.assertEqual({(r[0], r[1]) for r in bycase_warn['cadc/12']}, {('40', '1'), ('40', '2')})
            self.assertEqual(len(caught), 1)
            self.assertIn('conflicting', str(caught[0].message))

            # Verify reconcile_cadc_bycase surfaces the duplicate counts and preserves both parts.
            by_id = {'12': [_make_index_entry(12, 'Coalition v. EPA', '2024-05-01', no='No. 23-1001')]}
            rep = R.reconcile_cadc_bycase(
                bycase=bycase,
                by_id=by_id,
                moved_map={},
                ddc_ids=set(),
                rt_rows=[],
                active_parts={'40': {'1', '2'}},
                reserved_parts={},
                auth_parts={'40': {'1', '2'}},
                prior_plan_notes={},
                bycase_duplicates=dups,
            )
            self.assertEqual(rep['counts']['bycase_duplicate_keys'], 1)
            self.assertEqual(rep['counts']['bycase_identical_duplicates'], 0)
            self.assertEqual(rep['counts']['bycase_conflicting_duplicates'], 1)
            self.assertEqual(rep['counts']['cadc_bycase_duplicate_keys'], 1)
            self.assertEqual(len(rep['bycase_duplicates']), 1)
            uncov = {(p['title'], p['part']) for p in rep['all_uncovered_candidates'][0]['uncovered_parts']}
            self.assertEqual(uncov, {('40', '1'), ('40', '2')})


class TestReconcileSynthetic(unittest.TestCase):
    def test_duplicate_refs_partial_coverage_and_postures(self):
        by_id = {
            # Canonical target of moved 1001; partially covered on 34/600, uncovered on 34/668
            '1000': [_make_index_entry(1000, 'College Ass\'n v. Secretary of Education', '2012-06-05', no='No. 11-5174')],
            # Fully covered via moved ID 2001
            '2000': [_make_index_entry(2000, 'Tobacco Co. v. FDA', '2012-08-24', no='No. 11-5332')],
            # Ambiguous duplicate in index
            '3000': [
                _make_index_entry(3000, 'Ambiguous Case', '2020-01-01'),
                _make_index_entry(3000, 'Ambiguous Case', '2020-01-02'),
            ],
            # Rule challenge vs order vs enforcement vs incidental vs SC rv
            '4000': [_make_index_entry(4000, 'Petroleum Ass\'n v. EPA', '2022-05-01', no='No. 21-1010')],
            '4001': [_make_index_entry(4001, 'Acme Corp. v. FERC', '2022-05-02', no='No. 21-1011')],
            '4002': [_make_index_entry(4002, 'Employee v. Secretary of Agriculture', '2022-05-03', no='No. 21-5012')],
            '4003': [_make_index_entry(4003, 'United States v. Defendant', '2022-05-04', no='No. 21-3013')],
            '4004': [_make_index_entry(4004, 'Summary Petitioner v. EPA', '2022-05-05', cite="800 F. App'x 10", no='No. 21-1014')],
            '4005': [_make_index_entry(4005, 'Brief Mention Ass\'n v. EPA', '2022-05-06', no='No. 21-1015')],
            '4006': [_make_index_entry(4006, 'Reversed Ass\'n v. EPA', '2022-05-07', no='No. 21-1016', rv=['2023/22-100'])],
            # Companion same-date/same-name opinions
            '5001': [_make_index_entry(5001, 'Hemp Industries Ass\'n v. DEA', '2022-06-10', cite='36 F.4th 269', no='No. 21-1020')],
            '5002': [_make_index_entry(5002, 'Hemp Industries Ass\'n v. DEA', '2022-06-10', cite='36 F.4th 278', no='No. 21-1021')],
        }
        moved = {
            '1001': 'cadc/2012/1000',
            '2001': 'cadc/2012/2000',
        }
        ddc_ids = {'6000'}
        bycase = {
            'cadc/1000': [['34', '600', 5, ['600.2']], ['34', '668', 29, ['668.13', '668.14']]],
            'cadc/1001': [['34', '600', 4, ['600.2']], ['34', '668', 25, ['668.13', '668.71']]],  # duplicate moved ref
            'cadc/2000': [['21', '1141', 10, ['1141.1']]],
            'cadc/3000': [['40', '60', 12, ['60.1']]],
            'cadc/4000': [['40', '60', 20, ['60.20', '60.21']]],
            'cadc/4001': [['18', '35', 15, ['35.35']]],
            'cadc/4002': [['29', '1614', 18, ['1614.105']]],
            'cadc/4003': [['21', '1308', 8, ['1308.11']]],
            'cadc/4004': [['40', '60', 12, ['60.1']]],
            'cadc/4005': [['40', '60', 2, ['60.1']]],
            'cadc/4006': [['40', '60', 30, ['60.1', '60.2']]],
            'cadc/5001': [['21', '1308', 9, ['1308.11']]],
            'cadc/5002': [['21', '1308', 9, ['1308.11']]],
            'cadc/6000': [['40', '60', 10, ['60.1']]],  # DDC
            'cadc/9999': [['40', '60', 10, ['60.1']]],  # missing
        }
        rt_rows = [
            # Covers 34/600 on 1000 via moved ID 1001!
            {'title': '34', 'part': '600', 'sections': ['600.2'], 'outcome': 'p', 'court': 'cadc', 'case': '1001', 'date': '2012-06-05', 'name': 'College Ass\'n'},
            # Covers 21/1141 on 2000 via moved ID 2001!
            {'title': '21', 'part': '1141', 'sections': ['1141.1'], 'outcome': 'v', 'court': 'cadc', 'case': '2001', 'date': '2012-08-24', 'name': 'Tobacco Co.'},
        ]
        active = {
            '34': {'600', '668'},
            '21': {'1141', '1308'},
            '40': {'60'},
            '18': {'35'},
            '29': {'1614'},
        }
        auth = {
            '34': {'600', '668'},
            '40': {'60'},
        }
        rep = R.reconcile_cadc_bycase(
            bycase=bycase,
            by_id=by_id,
            moved_map=moved,
            ddc_ids=ddc_ids,
            rt_rows=rt_rows,
            active_parts=active,
            reserved_parts={},
            auth_parts=auth,
            prior_plan_notes={},
            ccit_flags={k: [] for k in R.CCIT_FLAG_KEYS},
        )
        c = rep['counts']
        self.assertEqual(c['cadc_bycase_keys'], 15)
        self.assertEqual(c['duplicate_moved_merged'], 1)
        self.assertEqual(c['fully_covered_cases'], 1)
        self.assertEqual(c['partially_covered_cases'], 1)
        self.assertEqual(c['covered_pairs_excluded'], 2)

        # Partially covered case 1000 keeps 34/668 with max(29,25)=29 and union of sections
        partial = rep['partially_covered_cases'][0]
        self.assertEqual(partial['canonical_id'], '1000')
        self.assertEqual(len(partial['uncovered_parts']), 1)
        p668 = partial['uncovered_parts'][0]
        self.assertEqual((p668['title'], p668['part'], p668['mentions']), ('34', '668', 29))
        self.assertEqual(p668['sections'], ['668.13', '668.14', '668.71'])

        # Mention discrepancies recorded for merged 1000/1001
        self.assertEqual(len(rep['mention_discrepancies']), 2)

        # Flagged keys cover 3000 (ambiguous), 6000 (DDC), 9999 (missing)
        flagged = {x['source_key']: x for x in rep['flagged_keys']}
        self.assertEqual(flagged['cadc/3000']['status'], 'ambiguous_target')
        self.assertEqual(flagged['cadc/6000']['status'], 'excluded_ddc')
        self.assertEqual(flagged['cadc/9999']['status'], 'missing_target')

        # Postures
        by_cid = {x['canonical_id']: x for x in rep['all_uncovered_candidates']}
        self.assertEqual(by_cid['4000']['posture'], 'likely_rule_challenge')
        self.assertEqual(by_cid['1000']['posture'], 'likely_rule_challenge')
        self.assertEqual(by_cid['4001']['posture'], 'likely_order_or_application')
        self.assertEqual(by_cid['4002']['posture'], 'likely_order_or_application')
        self.assertEqual(by_cid['4003']['posture'], 'criminal_or_enforcement')
        self.assertEqual(by_cid['4004']['posture'], 'unpublished_order')
        self.assertEqual(by_cid['4005']['posture'], 'incidental_or_low_signal')
        self.assertTrue(by_cid['4006']['sc_review_present'])
        self.assertEqual(by_cid['5001']['companion_ids'], ['5002'])
        self.assertEqual(by_cid['5002']['companion_ids'], ['5001'])

        # Ranked clean rule candidates exclude SC-reviewed 4006 and orders/incidental
        ranked_ids = [x['canonical_id'] for x in rep['ranked_rule_candidates']]
        self.assertIn('4000', ranked_ids)
        self.assertIn('1000', ranked_ids)
        self.assertNotIn('4006', ranked_ids)
        self.assertNotIn('4001', ranked_ids)
        self.assertNotIn('2000', ranked_ids)


class TestCcitFlagsReconciliation(unittest.TestCase):
    def test_load_ccit_flags_js_and_index_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'ccit-flags.js'
            p.write_text(
                'window.CCIT_FLAGS={"r":["100","100"],"rp":["200"],"o":["100","300"],"y":["400","400"]};',
                encoding='utf-8',
            )
            loaded = R.load_ccit_flags(p)
            self.assertEqual(loaded, {'r': ['100', '100'], 'rp': ['200'], 'o': ['100', '300'], 'y': ['400', '400']})

            idx = R.index_ccit_flags(loaded)
            self.assertEqual(idx['array_counts'], {'r': 2, 'rp': 1, 'o': 2, 'y': 2})
            self.assertEqual(idx['distinct_ids'], 4)
            self.assertEqual(idx['id_to_flags']['100'], ['r', 'o'])
            self.assertEqual(idx['id_to_flags']['200'], ['rp'])
            self.assertEqual(idx['id_to_flags']['300'], ['o'])
            self.assertEqual(idx['id_to_flags']['400'], ['y'])
            self.assertEqual(
                idx['within_array_duplicates'],
                [
                    {'id': '100', 'flag': 'r', 'count': 2},
                    {'id': '400', 'flag': 'y', 'count': 2},
                ],
            )
            self.assertEqual(
                idx['cross_array_duplicates'],
                [{'id': '100', 'flags': ['r', 'o']}],
            )

    def test_all_four_arrays_duplicates_moved_ids_and_unflagged_controls(self):
        by_id = {
            # Unflagged control
            '7000': [_make_index_entry(7000, 'Clean Coalition v. EPA', '2024-01-10', no='No. 23-1000')],
            # Flagged in r, rp, o, y directly (including within-array dup on r and cross-array dup r+o)
            '7001': [_make_index_entry(7001, 'Reversed Ass\'n v. HHS', '2024-01-11', no='No. 23-1001')],
            '7002': [_make_index_entry(7002, 'Partial Ass\'n v. ATF', '2024-01-12', no='No. 23-1002')],
            '7003': [_make_index_entry(7003, 'Superseded Ass\'n v. SEC', '2024-01-13', no='No. 23-1003')],
            '7004': [_make_index_entry(7004, 'Questioned Ass\'n v. FCC', '2024-01-14', no='No. 23-1004')],
            # Moved alias in bycase (old 7015 -> canonical 7005; only 7015 in ccit-flags)
            '7005': [_make_index_entry(7005, 'Moved Bycase Ass\'n v. EPA', '2024-01-15', no='No. 23-1005')],
            # Moved alias only in circuit-moved.js (old 7016 -> canonical 7006; only 7016 in ccit-flags)
            '7006': [_make_index_entry(7006, 'Moved MapOnly Ass\'n v. EPA', '2024-01-16', no='No. 23-1006')],
            # SC rv control (no ccit flag)
            '7007': [_make_index_entry(7007, 'SC Review Only Ass\'n v. EPA', '2024-01-17', no='No. 23-1007', rv=['2025/24-1'])],
            # Both SC rv and ccit flag
            '7008': [_make_index_entry(7008, 'Both Flags Ass\'n v. EPA', '2024-01-18', no='No. 23-1008', rv=['2025/24-2'])],
        }
        moved = {
            '7015': 'cadc/2024/7005',
            '7016': 'cadc/2024/7006',
        }
        bycase = {
            'cadc/7000': [['40', '60', 20, ['60.1', '60.2']]],
            'cadc/7001': [['45', '147', 19, ['147.1', '147.2']]],
            'cadc/7002': [['27', '447', 18, ['447.11', '447.12']]],
            'cadc/7003': [['17', '242', 17, ['242.1', '242.2']]],
            'cadc/7004': [['47', '54', 16, ['54.1', '54.2']]],
            'cadc/7015': [['40', '60', 15, ['60.3', '60.4']]],
            'cadc/7006': [['40', '60', 14, ['60.5', '60.6']]],
            'cadc/7007': [['40', '60', 13, ['60.7', '60.8']]],
            'cadc/7008': [['40', '60', 12, ['60.9', '60.10']]],
        }
        ccit_flags = {
            'r': ['7001', '7001', '7008'],
            'rp': ['7002'],
            'o': ['7001', '7003'],
            'y': ['7004', '7015', '7016'],
        }
        active = {'40': {'60'}, '45': {'147'}, '27': {'447'}, '17': {'242'}, '47': {'54'}}
        rep = R.reconcile_cadc_bycase(
            bycase=bycase,
            by_id=by_id,
            moved_map=moved,
            ddc_ids=set(),
            rt_rows=[],
            active_parts=active,
            reserved_parts={},
            auth_parts=active,
            prior_plan_notes={},
            ccit_flags=ccit_flags,
        )

        c = rep['counts']
        self.assertEqual(c['clean_rule_challenge_candidates'], 1)
        self.assertEqual(c['ccit_flagged_rule_no_rv_no_prior'], 6)
        self.assertEqual(c['later_history_flagged_rule_no_prior'], 8)
        self.assertEqual(c['ccit_flagged_uncovered'], 7)
        self.assertEqual(c['sc_review_flagged_uncovered'], 2)
        self.assertEqual(c['ccit_flagged_via_moved_alias'], 2)
        self.assertEqual(c['ccit_flags_within_array_duplicates'], 1)
        self.assertEqual(c['ccit_flags_cross_array_duplicates'], 1)
        self.assertEqual(c['ccit_flags_distinct_ids'], 7)

        # Only unflagged control 7000 remains in clean ranked_rule_candidates
        self.assertEqual([x['canonical_id'] for x in rep['ranked_rule_candidates']], ['7000'])

        # Flagged candidates without rv remain visible in ccit_flagged_rule_candidates
        ccit_ids = [x['canonical_id'] for x in rep['ccit_flagged_rule_candidates']]
        self.assertEqual(set(ccit_ids), {'7001', '7002', '7003', '7004', '7005', '7006'})

        by_cid = {x['canonical_id']: x for x in rep['all_uncovered_candidates']}
        # Unflagged control
        self.assertFalse(by_cid['7000']['ccit_flag_present'])
        self.assertFalse(by_cid['7000']['sc_review_present'])
        self.assertFalse(by_cid['7000']['later_history_caution'])

        # Within-array and cross-array duplicate flags deduplicated in canonical order, rv kept separate
        self.assertEqual(by_cid['7001']['ccit_flags'], ['r', 'o'])
        self.assertFalse(by_cid['7001']['sc_review_present'])
        self.assertEqual(by_cid['7002']['ccit_flags'], ['rp'])
        self.assertEqual(by_cid['7003']['ccit_flags'], ['o'])
        self.assertEqual(by_cid['7004']['ccit_flags'], ['y'])

        # Moved IDs caught both via bycase redirect (7015->7005) and moved_map only (7016->7006)
        self.assertTrue(by_cid['7005']['ccit_flagged_via_moved_alias'])
        self.assertEqual(by_cid['7005']['ccit_moved_alias_ids_matched'], ['7015'])
        self.assertEqual(by_cid['7005']['ccit_flags'], ['y'])
        self.assertTrue(by_cid['7006']['ccit_flagged_via_moved_alias'])
        self.assertEqual(by_cid['7006']['ccit_moved_alias_ids_matched'], ['7016'])
        self.assertEqual(by_cid['7006']['ccit_flags'], ['y'])

        # SC rv control has rv without ccit_flags; 7008 keeps both separate
        self.assertTrue(by_cid['7007']['sc_review_present'])
        self.assertFalse(by_cid['7007']['ccit_flag_present'])
        self.assertTrue(by_cid['7008']['sc_review_present'])
        self.assertEqual(by_cid['7008']['ccit_flags'], ['r'])

        # Human-readable output keeps flagged candidates visible for manual review without calling them clean
        text = R.format_report(rep, limit=10)
        self.assertIn('Unflagged likely_rule_challenge candidates (no SC rv, no ccit-flags, no prior PLANS exclusion): 1', text)
        self.assertIn('Later-history ccit-flagged likely_rule_challenge candidates kept visible for manual review (6; not labeled clean, no outcome inferred):', text)
        self.assertIn('via moved alias: 7015', text)
        self.assertIn('via moved alias: 7016', text)

    def test_missing_file_missing_key_malformed_and_invalid_array_fail_explicitly(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            missing = tdir / 'missing-test.js'

            # 1. Missing file fails explicitly in load_ccit_flags, run_audit, monkeypatched default, and CLI
            with self.assertRaises(FileNotFoundError):
                R.load_ccit_flags(missing)
            with self.assertRaises(FileNotFoundError):
                R.run_audit(limit=5, ccit_flags_path=missing)
            with mock.patch.object(R, 'CCIT_FLAGS_PATH', missing):
                with self.assertRaises(FileNotFoundError):
                    R.load_ccit_flags()
                with self.assertRaises(FileNotFoundError):
                    R.run_audit(limit=5)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rc = R.main(['--ccit-flags', str(missing)])
            self.assertEqual(rc, 1)
            self.assertIn('Missing ccit-flags file', stderr.getvalue())

            # 2. Missing key fails explicitly across loader, indexer, reconciler, and run_audit
            missing_key_file = tdir / 'missing-key.js'
            missing_key_file.write_text('window.CCIT_FLAGS={"r":["100"],"rp":[],"o":[]};', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'missing required ccit-flags key.*y'):
                R.load_ccit_flags(missing_key_file)
            with self.assertRaisesRegex(ValueError, 'missing required ccit-flags key.*y'):
                R.run_audit(limit=5, ccit_flags_path=missing_key_file)
            with self.assertRaisesRegex(ValueError, 'missing required ccit-flags key.*y'):
                R.index_ccit_flags({'r': ['100'], 'rp': [], 'o': []})

            # 3. Malformed JS/JSON payload or non-object payload fails explicitly
            for name, body in [
                ('no-assign.js', 'not javascript at all'),
                ('bad-json.js', 'window.CCIT_FLAGS={"r": [};'),
                ('non-dict.js', 'window.CCIT_FLAGS=["100"];'),
            ]:
                bad_file = tdir / name
                bad_file.write_text(body, encoding='utf-8')
                with self.subTest(bad_file=name):
                    with self.assertRaises(ValueError):
                        R.load_ccit_flags(bad_file)
                    with self.assertRaises(ValueError):
                        R.run_audit(limit=5, ccit_flags_path=bad_file)

            # 4. Invalid arrays (non-list values and invalid elements) fail explicitly
            invalid_payloads = [
                ('string-value', {'r': '100', 'rp': [], 'o': [], 'y': []}),
                ('null-value', {'r': None, 'rp': [], 'o': [], 'y': []}),
                ('dict-value', {'r': {}, 'rp': [], 'o': [], 'y': []}),
                ('int-element', {'r': [100], 'rp': [], 'o': [], 'y': []}),
                ('null-element', {'r': [None], 'rp': [], 'o': [], 'y': []}),
                ('empty-element', {'r': [''], 'rp': [], 'o': [], 'y': []}),
                ('whitespace-element', {'r': [' 100 '], 'rp': [], 'o': [], 'y': []}),
                ('bool-element', {'r': [True], 'rp': [], 'o': [], 'y': []}),
            ]
            for label, payload in invalid_payloads:
                inv_file = tdir / f'{label}.js'
                inv_file.write_text('window.CCIT_FLAGS=' + json.dumps(payload) + ';', encoding='utf-8')
                with self.subTest(invalid=label):
                    with self.assertRaises(ValueError):
                        R.load_ccit_flags(inv_file)
                    with self.assertRaises(ValueError):
                        R.index_ccit_flags(payload)  # type: ignore[arg-type]
                    with self.assertRaises(ValueError):
                        R.run_audit(limit=5, ccit_flags_path=inv_file)

            # 5. Complete valid data (including empty all-four-keys fixture) succeeds cleanly
            complete_file = tdir / 'complete.js'
            complete_file.write_text('window.CCIT_FLAGS={"r":["2751425"],"rp":[],"o":[],"y":[]};', encoding='utf-8')
            loaded = R.load_ccit_flags(complete_file)
            self.assertEqual(loaded, {'r': ['2751425'], 'rp': [], 'o': [], 'y': []})
            rep_custom = R.run_audit(limit=5, ccit_flags_path=complete_file)
            self.assertTrue(rep_custom['counts']['ccit_flags_available'])
            self.assertFalse(rep_custom['counts']['unflagged_ranking_withheld'])
            self.assertNotIn('2751425', {x['canonical_id'] for x in rep_custom['ranked_rule_candidates']})

    def test_reconcile_withholds_unflagged_ranking_when_ccit_flags_is_none(self):
        by_id = {
            '7000': [_make_index_entry(7000, 'Clean Coalition v. EPA', '2024-01-10', no='No. 23-1000')],
            '7007': [_make_index_entry(7007, 'SC Review Only Ass\'n v. EPA', '2024-01-17', no='No. 23-1007', rv=['2025/24-1'])],
        }
        bycase = {
            'cadc/7000': [['40', '60', 20, ['60.1', '60.2']]],
            'cadc/7007': [['40', '60', 13, ['60.7', '60.8']]],
        }
        active = {'40': {'60'}}
        rep = R.reconcile_cadc_bycase(
            bycase=bycase,
            by_id=by_id,
            moved_map={},
            ddc_ids=set(),
            rt_rows=[],
            active_parts=active,
            reserved_parts={},
            auth_parts=active,
            prior_plan_notes={},
            ccit_flags=None,
        )
        self.assertFalse(rep['counts']['ccit_flags_available'])
        self.assertTrue(rep['counts']['unflagged_ranking_withheld'])
        self.assertFalse(rep['ccit_flags_summary']['available'])
        self.assertTrue(rep['ccit_flags_summary']['unflagged_ranking_withheld'])
        self.assertEqual(rep['counts']['clean_rule_challenge_candidates'], 0)
        self.assertEqual(rep['ranked_rule_candidates'], [])
        text = R.format_report(rep, limit=10)
        self.assertIn('ccit-flags.js history: UNAVAILABLE (unflagged ranking withheld)', text)
        self.assertIn('Unflagged ranked candidates withheld: ccit-flags.js later-history data unavailable.', text)

        # Incomplete/invalid ccit_flags passed directly to reconcile_cadc_bycase also fails explicitly
        with self.assertRaises(ValueError):
            R.reconcile_cadc_bycase(
                bycase=bycase,
                by_id=by_id,
                moved_map={},
                ddc_ids=set(),
                rt_rows=[],
                active_parts=active,
                reserved_parts={},
                auth_parts=active,
                prior_plan_notes={},
                ccit_flags={'r': []},
            )


class TestLiveRepoInventory(unittest.TestCase):
    def test_reconcile_live_repository(self):
        rep = R.run_audit(limit=20)
        c = rep['counts']
        self.assertTrue(c['ccit_flags_available'])
        self.assertFalse(c['unflagged_ranking_withheld'])
        self.assertTrue(rep['ccit_flags_summary']['available'])
        self.assertFalse(rep['ccit_flags_summary']['unflagged_ranking_withheld'])
        self.assertEqual(c['cadc_bycase_keys'], 1918)
        self.assertEqual(c['bycase_duplicate_keys'], 0)
        self.assertEqual(c['bycase_identical_duplicates'], 0)
        self.assertEqual(c['bycase_conflicting_duplicates'], 0)
        self.assertEqual(rep['bycase_duplicates'], [])
        self.assertEqual(c['resolution_statuses']['resolved_direct'], 1468)
        self.assertEqual(c['resolution_statuses']['resolved_redirect'], 57)
        self.assertEqual(c['resolution_statuses']['excluded_ddc'], 392)
        self.assertEqual(c['resolution_statuses']['cross_court'], 1)
        self.assertEqual(c['canonical_cadc_cases'], 1468)
        self.assertEqual(c['total_canonical_case_part_pairs'], 2450)
        self.assertEqual(c['covered_pairs_excluded'], 38)
        self.assertEqual(c['uncovered_pairs'], 2412)
        self.assertEqual(c['fully_covered_cases'], 17)
        self.assertEqual(c['partially_covered_cases'], 20)
        self.assertEqual(rep['reg_treatment_summary']['unresolved'], [])
        self.assertEqual(len(rep['reading_list']), 20)

        # Verify ccit-flags.js reconciliation counts and the 6 flagged candidates separated from 512
        self.assertEqual(c['ccit_flags_array_counts'], {'r': 3584, 'rp': 664, 'o': 39, 'y': 22})
        self.assertEqual(c['ccit_flags_distinct_ids'], 4309)
        self.assertEqual(c['ccit_flags_within_array_duplicates'], 0)
        self.assertEqual(c['ccit_flags_cross_array_duplicates'], 0)
        self.assertEqual(c['ccit_flagged_uncovered'], 77)
        self.assertEqual(c['clean_rule_challenge_candidates'], 506)
        self.assertEqual(c['ccit_flagged_rule_no_rv_no_prior'], 6)
        self.assertEqual(c['later_history_flagged_rule_no_prior'], 27)
        self.assertEqual(
            set(rep['ccit_flags_summary']['flagged_rule_no_rv_no_prior_ids']),
            {'2751425', '2620647', '152444', '4311267', '2658320', '4605646'},
        )
        clean_ids = {x['canonical_id'] for x in rep['ranked_rule_candidates']}
        flagged_by_id = {x['canonical_id']: x for x in rep['ccit_flagged_rule_candidates']}
        expected_flags = {
            '2751425': ['r'],
            '2620647': ['r'],
            '4311267': ['r'],
            '2658320': ['r'],
            '4605646': ['rp'],
            '152444': ['o'],
        }
        for cid, exp in expected_flags.items():
            self.assertNotIn(cid, clean_ids)
            self.assertIn(cid, flagged_by_id)
            self.assertEqual(flagged_by_id[cid]['ccit_flags'], exp)
            self.assertFalse(flagged_by_id[cid]['sc_review_present'])

        # Verify moved reg_treatment case 3066450 -> 807354 is canonicalized and surfaced cleanly
        absent = rep['reg_treatment_summary']['pairs_absent_from_bycase']
        self.assertTrue(any(x['canonical_id'] == '807354' and x['title'] == '21' and x['part'] == '1141' for x in absent))

        # Verify partially covered case 801572 preserves 34/668 while excluding covered 34/600
        by_cid = {x['canonical_id']: x for x in rep['all_uncovered_candidates']}
        apscu = by_cid['801572']
        self.assertTrue(apscu['partially_covered'])
        self.assertEqual([(p['title'], p['part']) for p in apscu['covered_parts']], [('34', '600')])
        self.assertEqual([(p['title'], p['part']) for p in apscu['uncovered_parts']], [('34', '668')])

        # Verify no covered pair appears in any uncovered candidate
        rt_rows = R.load_reg_treatment()
        by_id = R.load_circuit_indexes()
        moved = R.load_circuit_moved()
        covered = R.canonicalize_reg_treatment(rt_rows, by_id, moved)['covered_pairs']
        for cand in rep['all_uncovered_candidates']:
            for p in cand['uncovered_parts']:
                self.assertNotIn(('cadc', cand['canonical_id'], p['title'], p['part']), covered)


if __name__ == '__main__':
    unittest.main()
