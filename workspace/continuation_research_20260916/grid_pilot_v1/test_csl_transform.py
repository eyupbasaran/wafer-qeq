"""Offline source-transform regressions; no compiler or simulator invocation."""
import json
import re
import unittest
from pathlib import Path

import csl_transform as ct

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'continuation_research_20260915/ordinary_specialization_v1/candidate-v1/source'


class TransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel = (BASE / 'kernel.csl').read_bytes()
        cls.native = (BASE / 'hypersparse_spmv/pe.csl').read_bytes()

    def apply(self, width=50, height=30, local_size=2, max_local_nnz=953, phase_counts=(749,749,0), **sources):
        return ct.transform_sources(sources.get('kernel', self.kernel), sources.get('native', self.native),
                                    width=width, height=height, local_size=local_size,
                                    max_local_nnz=max_local_nnz, phase_counts=phase_counts)

    def test_exact_base_identity(self):
        out = self.apply(40,25,3,1380,(496,496,4))
        self.assertEqual(out['kernel'], self.kernel)
        self.assertEqual(out['native'], self.native)
        self.assertEqual(out['audit']['kernel_changes'], [])
        self.assertEqual(out['audit']['native_changes'], [])

    def test_two_vector_extents_and_clocks(self):
        out = self.apply(); k = out['kernel'].decode(); n = out['native'].decode()
        for text in ('pilot_input_bits = @zeros([4]u32)', 'pilot_vectors = @zeros([8]u32)',
                     'pilot_h_trace = @zeros([200]u32)', 'pilot_q = @zeros([2]f32)',
                     'pilot_clock = @zeros([3]u16)', 'collective = @zeros([3]f32)',
                     'transpose_init_result = @zeros([3]f32)', 'q_column_bits = @zeros([60]u32)',
                     'const P: u32 = 1500;', 'px == 49 and py == 29', 'collective[1] != 1500.0',
                     'pilot_div(total, 3000.0)', 'transpose_tx_ptr, 3,'):
            self.assertIn(text, k)
        self.assertIn('is_less_than(aval: *[3]u16, bval: *[3]u16)', n)
        self.assertIn('fn start_h(x: *[2]f32, y: *[2]f32', n)
        self.assertIn('param output_bits: *[2]u32;', n)

    def test_complete_contiguous_capture_schema(self):
        for L in (1,2,3):
            fields, total = ct.h_schema(L)
            self.assertEqual(total, 90+5*L)
            spans = [(v['offset'], v['offset']+v['extent']) for v in fields.values()]
            self.assertEqual(spans[0][0], 0)
            self.assertTrue(all(a[1] == b[0] for a,b in zip(spans,spans[1:])))
            self.assertEqual(spans[-1][1], total)
            self.assertEqual(set(fields), set(ct.h_schema(3)[0]))
        out=self.apply()
        self.assertIn(ct.capture_block(2), out['kernel'].decode())
        self.assertEqual(out['schema']['h_record_words'],100)

    def test_reverse_every_change_and_detect_tampering(self):
        out=self.apply()
        for name, original in (('kernel',self.kernel),('native',self.native)):
            transformed=out[name].decode()
            ledger=out['audit'][name+'_changes']
            self.assertEqual(ct.reverse_changes(transformed,ledger).encode(),original)
        ledger=out['audit']['native_changes']
        bad=out['native'].decode().replace('param output_bits: *[2]u32;', 'param output_bits: *[9]u32;')
        with self.assertRaises(ValueError): ct.reverse_changes(bad,ledger)

    def test_source_mutation_is_rejected(self):
        for name, original in (('kernel',self.kernel),('native',self.native)):
            with self.assertRaises(ValueError): self.apply(**{name:original+b'\n'})

    def test_invalid_geometry_and_phase_inventory_rejected(self):
        cases=[dict(width=60,height=25),dict(width=50,height=31),dict(max_local_nnz=0),
               dict(max_local_nnz=65536),dict(phase_counts=(749,749,1)),
               dict(phase_counts=[749,749,0]),dict(width=True)]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError): self.apply(**args)

    def test_zero_traffic_third_phase_retained(self):
        k=self.apply()['kernel'].decode()
        self.assertIn('else @as(f32, 0);',k)
        self.assertIn('if (transpose_phase == 2)',k)
        self.assertIn('for (@range(u16, 3)) |phase|',k)
        self.assertIn('transpose_phase_results[3 * transpose_phase + j]',k)
        self.assertEqual(k.count('reduce_mod.allreduce(3, &collective,'), self.kernel.decode().count('reduce_mod.allreduce(3, &collective,'))

    def test_native_retained_hq_geometry_and_rejection(self):
        n=self.apply()['native'].decode()
        for text in ('const h_mode: u32 = 0;', 'if (mode != 0 or epoch == 0',
                     'param q_column_bits: *[60]u32;', 'hq_packet = @zeros([201]u32)',
                     'hq_packet[101 + row]', '(kind << 11) | (50 * @as(u32, prow_id)',
                     'low > 58 or low % 2 != 0', '@as(u32, low / 2)',
                     '(native_status.*)[16] != 2', 'hq_packet[1 + 2 * pcol_id + i]',
                     '0x3fffffff', '@as(u32, 29 - prow_id)'):
            self.assertIn(text,n)
        for stale in ('0x01ffffff', 'low > 72', 'pcol_id < 39', 'pcol_id == 39', 'hq_packet[121 + row]', 'kind << 10'):
            self.assertNotIn(stale,n)

    def test_local_dot_sum_two(self):
        k=self.apply()['kernel'].decode()
        self.assertIn('fn pilot_sum(a: [*]f32) f32 { return pilot_add(a[0], a[1]); }',k)
        m=re.search(r'fn pilot_dot\(.*?\n}',k,re.S)
        self.assertIn('return pilot_add(x, y);',m.group())
        self.assertNotIn('a[2]',m.group())
        self.assertNotIn('b[2]',m.group())

    def test_local_one_variant(self):
        out=self.apply(100,30,1,500,(1498,1498,2)); k=out['kernel'].decode(); n=out['native'].decode()
        self.assertIn('pilot_h_trace = @zeros([190]u32)',k)
        self.assertIn('pilot_input_bits = @zeros([2]u32)',k)
        self.assertIn('pilot_vectors = @zeros([4]u32)',k)
        self.assertIn('return pilot_inspect(a[0]);',k)
        self.assertIn('(kind << 12) | (100 * @as(u32, prow_id)',n)
        self.assertIn('low > 29 or low % 1 != 0',n)
        self.assertEqual(out['schema']['kind_bits'],4)

    def test_division_sqrt_scalar_diagnostics_unchanged(self):
        original=self.kernel.decode(); k=self.apply()['kernel'].decode()
        for fn in ('pilot_div','pilot_sqrt','pilot_inspect','pilot_clock_at','pilot_mark','pilot_reduce','pilot_finish'):
            pattern=r'(?m)^(?:noinline )?fn '+fn+r'\(.*?\n}'
            self.assertEqual(re.search(pattern,original,re.S).group(),re.search(pattern,k,re.S).group())
        self.assertIn('pilot_scalars = @zeros([46]u32)',k)
        self.assertIn('pilot_sums = @zeros([24]u32)',k)

    def test_source_only_status(self):
        out=self.apply()
        self.assertEqual(json.loads(json.dumps(out['manifest'])), out['manifest'])
        self.assertFalse(out['audit']['compiled'])
        self.assertFalse(out['audit']['runtime_qualified'])
        self.assertFalse(out['audit']['numerical_qualified'])
        self.assertTrue(out['audit']['layout_protocol_abi_replay_updates_required'])
        self.assertTrue(out['audit']['exact_reversal'])


if __name__ == '__main__':
    unittest.main()
