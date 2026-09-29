"""Source-level regressions; these do not substitute for compiler/runtime tests."""
import json
import re
import unittest
from pathlib import Path
import generate_source as g


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = g.outputs()
        cls.p = cls.files['hypersparse_spmv/pe.csl']
        cls.k = cls.files['kernel.csl']
        cls.old = g.read(g.BASE / 'hypersparse_spmv/pe.csl')
        cls.scratch = g.read(g.SCRATCH / 'hypersparse_spmv/pe.csl')

    def test_deterministic_saved_source(self):
        for name, data in self.files.items():
            self.assertEqual((g.HERE / 'source-v1' / name).read_text(), data)

    def test_ordinary_computation_body_preserved(self):
        for name in ('compute_north_fn', 'compute_south_fn', 'compute_local_task',
                     'compute_done', 'zero_out_flags_and_data', 'rx_east_task', 'rx_west_task'):
            self.assertTrue(g.body(self.p, name).endswith(g.body(self.old, name)))
        for name in ('start_reduce', 'reduce_local_west', 'reduce_local_east', 'init_task', 'spmv'):
            self.assertEqual(g.function(self.p, name), g.function(self.old, name))

    def test_scratch_repair_retained(self):
        for name in ('tx_west_task', 'tx_east_task'):
            self.assertTrue(g.body(self.p, name).endswith(g.body(self.scratch, name)))
        for name in ('row_scratch_bounds', 'prepare_west_row_scratch', 'prepare_east_row_scratch'):
            self.assertEqual(g.function(self.p, name), g.function(self.scratch, name))

    def test_unique_functions_and_task_bindings(self):
        for text in (self.p, self.k):
            names = re.findall(r'^(?:fn|task) (\w+)', text, re.M)
            self.assertEqual(len(names), len(set(names)))
        old = re.findall(r'@bind_local_task\([^;]+;', self.old)
        new = re.findall(r'@bind_local_task\([^;]+;', self.p)
        self.assertEqual(new, old)
        self.assertEqual(self.k.count('@import_module( "hypersparse_spmv/pe.csl"'), 1)

    def test_removed_history_storage(self):
        for token in ('correction_north', 'correction_south', 'correction_owner',
                      'directional_history', 'owner_arrivals', 'owner_final_state',
                      'prefix_bits', 'carry_rx_bits', 'return_rx_bits', 'neumaier'):
            self.assertNotIn(token, self.p + self.k)

    def test_full_geometry_and_tags(self):
        self.assertIn('param q_column_bits: *[75]u32;', self.p)
        self.assertIn('hq_packet = @zeros([241]u32)', self.p)
        self.assertIn('hq_packet[121 + row]', self.p)
        self.assertIn('low > 72', self.p)
        self.assertIn('(kind << 10) | (40 * @as(u32, prow_id)', self.p)
        self.assertNotIn('!= 255', self.p + self.k)
        self.assertIn('pcol_id == 39', self.p)
        self.assertIn('pcol_id < 39', self.p)
        self.assertIn('max_local_nnz == 2165', self.k)

    def test_mp_idle_phases_and_counts(self):
        self.assertIn('protocol.role(transpose_phase)', self.k)
        self.assertIn('if (transpose_role == 0) { join_transpose_phase(); return; }', self.k)
        self.assertIn('expected_callbacks += 1', self.k)
        self.assertIn('transpose_status[3] != 2', self.k)
        self.assertIn('if (transpose_phase < 2)', self.k)
        self.assertIn('@as(f32, 496) else @as(f32, 4)', self.k)
        self.assertNotIn('px == py', self.k)
        self.assertNotIn('mp.send_message(py, px', self.k)

    def test_fixed_mode_agreement_and_error_latch(self):
        self.assertIn('run_config[1] != expected_mode', self.k)
        self.assertIn('run_config[0] != last_completed_epoch + 1', self.k)
        self.assertNotIn('@as(f32, cumulative_errors[0])', self.k)
        self.assertIn('spmv_mod.start_h(&x_tx_buf, &y_local_buf, run_config[0], run_config[1])', self.k)
        self.assertIn('q_ready_clock_status[0] != run_config[1]', self.k)

    def test_kahan_physical_completion_and_sum_only(self):
        tx = g.body(self.p, 'tx_east_task')
        self.assertLess(tx.index('hq_tx_armed = false'), tx.index('begin_west_receive()'))
        self.assertIn('(native_status.*)[14] != 1', g.body(self.p, 'begin_west_receive'))
        commit = g.body(self.p, 'commit_and_return')
        self.assertIn('hq_packet[1 + 3 * pcol_id + i]', commit)
        self.assertNotIn('121 +', commit)

    def test_boundary_fail_closed_replacement(self):
        with self.assertRaises(AssertionError):
            g.replace('two two', 'two', 'x')
        with self.assertRaises(AssertionError):
            g.replace('missing', 'two', 'x')


if __name__ == '__main__':
    unittest.main(verbosity=2)
