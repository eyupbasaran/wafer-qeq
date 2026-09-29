"""Synthetic ABI/protocol tests only; no simulated or scientific execution."""
import copy
import unittest
from capture_audit import (EXTENTS, H_FIELDS, H_OFFSETS, ROOT, OWNERS, SUM_MASK,
                           SCALAR_MASK, POISON, audit_capture, clock48,
                           decode_h_slot, float_bits, SUCCESS_CLOCK_GUARD_MASK, audit_source_abi)


def clock_words(value):
    return [value & 65535, (value >> 16) & 65535, (value >> 32) & 65535]


def fixture():
    raw = {name: [[0] * width for _ in range(OWNERS)] for name,width in EXTENTS.items()}
    coarse = [100, 200, 300, 400, 800, 900, 1000, 1400, 1500]
    for owner in range(OWNERS):
        raw['pilot_input_bits'][owner] = [float_bits(1)] * 2 + [float_bits(2)] * 2
        raw['pilot_status'][owner] = [1, 0, 101, 2, 2, 2, 1, 0, SUM_MASK, SCALAR_MASK,
                                       3, 3, 1, 1, 1, SUCCESS_CLOCK_GUARD_MASK]
        raw['pilot_vectors'][owner] = [float_bits(1)] * 8
        raw['pilot_sums'][owner] = [float_bits(1)] * 24
        raw['pilot_scalars'][owner] = [float_bits(1)] * 46
        for epoch in (1, 2):
            source = 30 * (owner % 50) + owner // 50
            local = owner == source
            field = {name: [0] * width for name,width in H_FIELDS.items()}
            p = [float_bits(2 * owner + j + epoch) for j in range(2)]
            native = [float_bits(2 * source + j + epoch) for j in range(2)]
            field['run_config'] = [epoch, 0]
            field['row_input_bits'] = p
            field['x_tx_buf'] = native
            field['y_local_buf'] = field['output_bits'] = p[:]
            for i,v in ((0,epoch),(1,1),(2,1),(7,1),(8,1),(18,1),(22,8)):
                field['native_status'][i] = v
            field['body_status'] = [1,1,1,0]
            field['wrapper_status'] = [1,epoch,2,0,0,0,1,1,1,0,epoch,epoch]
            if owner == ROOT:
                field['wrapper_status'][4:6] = [1,1]
                begin,end = (320,380) if epoch == 1 else (920,980)
                field['time_words'] = clock_words(begin) + clock_words(end)
            field['precheck_result'] = list(map(float_bits,(epoch,0,0)))
            for name in ('ready_result','done_result','transpose_init_result'):
                field[name] = list(map(float_bits,(1500,1500*epoch,0)))
            field['transpose_status'] = [epoch,0,1,3,int(not local),int(not local),
                                         int(local),int(not local),2,2*int(not local),0,1]
            field['transpose_phase_results'] = list(map(float_bits,(749,749,0,749,749,0,0,0,0)))
            field['transpose_received'] = [POISON]*3 if local else [(epoch<<16)|(3<<11)|source]+native
            raw['pilot_h_trace'][owner][100*(epoch-1):100*epoch] = [v for name in H_FIELDS for v in field[name]]
    times = []
    for slot in range(24):
        if slot < 6: start = 110 + 12*slot
        elif slot < 8: start = 210 + 40*(slot-6)
        elif slot < 16: start = 410 + 40*(slot-8)
        elif slot < 18: start = 810 + 40*(slot-16)
        else: start = 1010 + 50*(slot-18)
        times.extend(clock_words(start)+clock_words(start+5))
    raw['pilot_time'][ROOT] = times + [word for marker in coarse for word in clock_words(marker)]
    return raw


class CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = fixture()

    def setUp(self):
        self.raw = copy.deepcopy(self.base)

    def fail(self, fragment):
        result = audit_capture(self.raw)
        self.assertEqual(result['status'], 'FAIL_CAPTURE_PROTOCOL_OR_TIMING')
        self.assertIn(fragment, result['error'])
        self.assertFalse(result['numerical_qualified'])

    def test_complete_protocol_never_claims_numerical_pass(self):
        result = audit_capture(self.raw, self.raw['pilot_input_bits'])
        self.assertEqual(result['status'], 'PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY')
        self.assertTrue(result['input_identity_checked'])
        self.assertFalse(result['hp_numerical_checked'])
        self.assertFalse(result['numerical_qualified'])
        self.assertEqual(result['timing']['total_cycles'], 1400)
        t = result['timing']
        self.assertEqual(t['setup_cycles']+t['update1_cycles']+t['update2_cycles']+t['terminal_cycles'],1400)
        self.assertEqual(t['math_sum_cycles'],120)
        self.assertEqual(t['legacy_h_cycles'],[60,60])

    def test_mapping_exactly_100_words(self):
        self.assertEqual(sum(H_FIELDS.values()),100)
        self.assertEqual(H_OFFSETS['q_ready_clock_status'],(99,100))
        self.assertEqual(decode_h_slot(self.raw['pilot_h_trace'][0],2)['run_config'],[2,0])

    def test_three_word_clock_decode(self):
        self.assertEqual(clock48([0x5678,0x1234,0xABCD]),0xABCD12345678)
        with self.assertRaises(ValueError): clock48([65536,0,0])

    def test_unknown_inventory_fails(self):
        self.raw['extra'] = []
        self.fail('inventory')

    def test_wrong_owner_geometry_fails(self):
        self.raw['pilot_vectors'].pop()
        self.fail('1500 rows')

    def test_bool_words_are_not_u32_evidence(self):
        self.raw['pilot_input_bits'][0][0] = True
        self.fail('integer bit words')

    def test_incomplete_success_mask_fails(self):
        for row in self.raw['pilot_status']: row[8] -= 1
        self.fail('exact commit masks')

    def test_checkpoint_terminal_is_unqualified(self):
        for row in self.raw['pilot_status']: row[6] = 2
        result = audit_capture(self.raw)
        self.assertEqual(result['status'],'UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE')
        self.assertFalse(result['complete_capture'])

    def test_error_terminal_is_unqualified(self):
        for row in self.raw['pilot_status']: row[6] = 3
        self.raw['pilot_status'][15][7] = 1
        result = audit_capture(self.raw)
        self.assertEqual(result['status'],'UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE')

    def test_legitimate_local_error_masks_may_differ(self):
        for row in self.raw['pilot_status']: row[6] = 3
        self.raw['pilot_status'][15][7] = 1
        self.raw['pilot_status'][15][9] -= 1
        self.raw['pilot_status'][15][12] = 0
        result = audit_capture(self.raw)
        self.assertEqual(result['status'],'UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE')

    def test_early_one_update_preserves_uncommitted_poison(self):
        for owner,row in enumerate(self.raw['pilot_status']):
            row[3:7] = [1,1,1,2]
            row[8] = (1 << 14)-1
            row[9] = ((1 << 10)-1) | (3 << 19)
            row[10:14] = [1,1,1,0]
            row[15] = 0x10F | (7 << 16)
            self.raw['pilot_h_trace'][owner][100:] = [POISON]*100
            self.raw['pilot_vectors'][owner][4:] = [POISON]*4
            self.raw['pilot_sums'][owner][14:] = [POISON]*10
        self.raw['pilot_time'][ROOT][156:168] = [0]*12
        result = audit_capture(self.raw)
        self.assertEqual(result['status'],'UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE')
        self.assertEqual(result['completed_updates'],1)
        self.assertFalse(result['numerical_qualified'])

    def test_missing_guard_commit_cannot_pass(self):
        for row in self.raw['pilot_status']: row[15] &= ~(1 << 19)
        self.fail('3 ADD/1 MAX controls')

    def test_terminal_must_be_common(self):
        self.raw['pilot_status'][25][6] = 2
        self.fail('common state')

    def test_duplicate_h_epoch_fails(self):
        self.raw['pilot_h_trace'][23][100] = 1
        self.fail('ordinary epoch')

    def test_corrupt_row_to_column_mapping_fails(self):
        start,_ = H_OFFSETS['x_tx_buf']
        self.raw['pilot_h_trace'][20][start] ^= 1
        self.fail('row-to-column input')

    def test_wrong_message_tag_fails(self):
        start,_ = H_OFFSETS['transpose_received']
        self.raw['pilot_h_trace'][20][start] ^= 1 << 16
        self.fail('source packet')

    def test_new_owner_tag_above_1023_uses_eleven_bits(self):
        # owner49 receives source1470; an old ten-bit kind shift is wrong.
        start,_ = H_OFFSETS['transpose_received']
        self.raw['pilot_h_trace'][49][start] = (1 << 16) | (3 << 10) | 1470
        self.fail('source packet')

    def test_empty_third_phase_is_explicit(self):
        start,_ = H_OFFSETS['transpose_phase_results']
        self.raw['pilot_h_trace'][0][start + 6] = float_bits(4)
        self.fail('transpose phase receipts')

    def test_transpose_commits_two_values_not_three(self):
        start,_ = H_OFFSETS['transpose_status']
        self.raw['pilot_h_trace'][20][start + 8] = 3
        self.fail('transpose counters')

    def test_both_b_lanes_require_positive_values(self):
        for lane in (2, 3):
            original = self.raw['pilot_input_bits'][0][lane]
            self.raw['pilot_input_bits'][0][lane] = float_bits(-2)
            self.fail('positive B')
            self.raw['pilot_input_bits'][0][lane] = original

    def test_output_alias_corruption_fails(self):
        start,_ = H_OFFSETS['output_bits']
        self.raw['pilot_h_trace'][50][start] ^= 1
        self.fail('Hp alias')

    def test_stale_q_ready_state_fails(self):
        start,_ = H_OFFSETS['q_ready_clock_status']
        self.raw['pilot_h_trace'][ROOT][start] = 1
        self.fail('ordinary q_ready_clock_status')

    def test_nonroot_clock_fails(self):
        self.raw['pilot_time'][0][0] = 1
        self.fail('nonroot timing')

    def test_clock_mask_does_not_fabricate_boundary(self):
        self.raw['pilot_time'][ROOT][144:147] = [0,0,0]
        self.fail('mask matches actual')

    def test_math_interval_outside_phase_fails(self):
        self.raw['pilot_time'][ROOT][0:3] = clock_words(99)
        self.fail('SUM containment')

    def test_math_interval_overlap_fails(self):
        self.raw['pilot_time'][ROOT][6:9] = clock_words(114)
        self.fail('must not overlap')

    def test_h_interval_not_additive_sibling(self):
        start,_ = H_OFFSETS['time_words']
        self.raw['pilot_h_trace'][ROOT][start:start+3] = clock_words(299)
        self.fail('strictly nested')

    def test_scalar_agreement_fails(self):
        self.raw['pilot_scalars'][17][0] ^= 1
        self.fail('scalar result agreement')

    def test_initial_identity_mismatch_fails(self):
        expected = copy.deepcopy(self.raw['pilot_input_bits'])
        expected[0][0] ^= 1
        result = audit_capture(self.raw,expected)
        self.assertEqual(result['status'],'FAIL_CAPTURE_PROTOCOL_OR_TIMING')
        self.assertIn('pinned chi/B',result['error'])


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pathlib import Path
        here = Path(__file__).resolve().parent
        workspace = here.parents[2]
        cls.source = (here/'full-candidate-50x30-v1/pilot_math.csl').read_text(encoding='utf8')
        cls.native = (here/'full-candidate-50x30-v1/source/hypersparse_spmv/pe.csl').read_text(encoding='utf8')

    def test_current_source_abi_and_raw_backing_only(self):
        result = audit_source_abi(self.source,self.native)
        self.assertEqual(result['raw_named_backing_bytes_per_pe'],1656)
        self.assertFalse(result['compiled_fit_checked'])

    def test_wrong_h_capture_offset_rejected(self):
        corrupted = self.source.replace('pilot_capture_u(base, 99, &q_ready_clock_status, 1)',
                                        'pilot_capture_u(base, 98, &q_ready_clock_status, 1)')
        with self.assertRaisesRegex(ValueError,'offset/type/source'):
            audit_source_abi(corrupted,self.native)

    def test_native_poison_mismatch_rejected(self):
        corrupted = self.native.replace('const HQ_POISON: u32 = 0xdeadbeef;',
                                        'const HQ_POISON: u32 = 0xdeadbeee;')
        with self.assertRaisesRegex(ValueError,'native poison'):
            audit_source_abi(self.source,corrupted)

    def test_extra_array_not_silently_budgeted(self):
        with self.assertRaisesRegex(ValueError,'declaration count'):
            audit_source_abi(self.source+'\nvar pilot_hidden = @zeros([3]u32);',self.native)


if __name__ == '__main__':
    unittest.main()
