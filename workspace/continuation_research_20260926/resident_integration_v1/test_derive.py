"""Local source-contract and abstract bridge tests; not CSL/runtime qualification."""
import json
import re
import unittest
import derive as d


class SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solver = d.SOLVER.read_text()
        cls.bridge = (d.HERE / 'bridge.csl').read_text()
        cls.cases = {}
        for arm in ('dense', 'sparse'):
            parent = (d.PARENT / arm / 'source/kernel.csl').read_text()
            transformed, unchanged = d.transform(parent, cls.solver, cls.bridge)
            cls.cases[arm] = parent, transformed, unchanged

    def test_parent_pins(self):
        self.assertEqual(d.ident(d.SOLVER.read_bytes())['sha256'], d.SOLVER_SHA)
        for arm, pin in d.PINS.items():
            self.assertEqual(d.ident((d.PARENT / arm / 'manifest.json').read_bytes())['sha256'], pin)

    def test_unchanged_neumaier_and_controller(self):
        for parent, code, names in self.cases.values():
            self.assertGreaterEqual(len(names), 15)
            for name in names:
                self.assertEqual(d.function(code, name), d.function(self.solver, name))
            self.assertEqual(d.function(code, 'complete_rows').replace('output_bits[r]',
                'output_bits[3 * epoch + r]'), d.function(parent, 'complete_rows'))

    def test_single_setup_and_terminal_return(self):
        for _, code, _ in self.cases.values():
            self.assertEqual(code.count('validate_matrix(); transport_setup();'), 1)
            self.assertEqual(code.count('sys_mod.unblock_cmd_stream()'), 1)
            self.assertIn('sys_mod.unblock_cmd_stream()', d.function(code, 'pilot_barrier_done'))
            self.assertEqual(code.count('timestamp.enable_tsc();'), 1)

    def test_bounded_reused_buffers(self):
        for _, code, _ in self.cases.values():
            self.assertNotIn('3 * epoch', code)
            self.assertIn('var input_bits = @zeros([3]u32);', code)
            self.assertIn('var output_bits = @zeros([3]u32);', code)
            stamps = re.findall(r'\bstamp\(([^)]+)\)', code)
            self.assertEqual(set(stamps) - {'index: u16'}, {'0', '1', '2', '3', '4', '5', '6'})
            for text in ('PILOT_MAX_H: u32 = 400', 'PILOT_MAX_UPDATES: u32 = 200',
                         'pilot_status[8] >= 8192', 'pilot_status[5] % 16 == 0'):
                self.assertIn(text, code)

    def test_collective_demultiplex_and_mode_agreement(self):
        for _, code, _ in self.cases.values():
            callback = d.function(code, 'barrier_done')
            self.assertLess(callback.index('pilot_barrier_done()'), callback.index('!active'))
            self.assertIn('run_config[1] = mode;', d.function(code, 'pilot_launch_h'))
            self.assertIn('collective[2] == 1000.0 * @as(f32, run_config[1])', d.function(code, 'census_ok'))
            self.assertIn('status[39] != 2 + 2 * current_epoch', d.function(code, 'pilot_h_done'))

    def test_transport_bodies_unchanged_except_input_index(self):
        for parent, code, _ in self.cases.values():
            names = re.findall(r'\bfn ((?:transport_|exchange_|copy_|scatter_|pack_|header|rx_count|validate_descriptors|expect_pair)\w*)\(', parent)
            self.assertGreater(len(names), 10)
            for name in names:
                expected = d.function(parent, name).replace('input_bits[3 * epoch + j]', 'input_bits[j]')
                expected = expected.replace('input_bits[3 * epoch + j - 3 * px]', 'input_bits[j - 3 * px]')
                self.assertEqual(d.function(code, name), expected, name)

    def test_no_prior_solution_or_new_tolerance(self):
        for _, code, _ in self.cases.values():
            self.assertNotIn('q55', code)
            self.assertNotIn('q48', code)
            self.assertIn('pilot_q[j] = 0.0;', code)
            self.assertIn('PILOT_ONLINE_TOL: f32 = 5.0e-7', code)
            self.assertIn('PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625', code)

    def test_first_native_p_is_saved_without_host_recurrence_assumption(self):
        for _, code, _ in self.cases.values():
            self.assertIn('var pilot_snapshots = @zeros([12]u32);', code)
            launch = d.function(code, 'pilot_launch_h')
            self.assertIn('mode == 0 and pilot_status[3] == 1', launch)
            self.assertIn('pilot_snapshots[9 + j] = @bitcast(u32, pilot_p[j]);', launch)
            self.assertLess(launch.index('pilot_snapshots[9 + j]'), launch.index('start_operator();'))

    def test_changed_parent_anchor_rejected(self):
        with self.assertRaises(ValueError):
            d.once('two anchors two anchors', 'two anchors', 'replacement')
        bad = self.solver.replace('pilot_status[23] = 5;', 'pilot_status[23] = 6;')
        with self.assertRaises(ValueError):
            d.controller(bad)


class AbstractBridge(unittest.TestCase):
    """Model only epoch/callback ownership. Does not emulate the transport or CSL."""
    def step(self, completed, requested, active=False, armed=False, mode=0):
        if active or armed or not 1 <= requested <= 400 or requested != completed + 1 or mode not in (0, 1):
            raise ValueError('Unsafe H entry')
        zero_based_epoch = requested - 1
        header_epoch = zero_based_epoch + 1
        collective_total = 2 + 2 * requested
        return requested, header_epoch, collective_total

    def test_all_400_epochs_and_modes(self):
        complete = 0
        for requested in range(1, 401):
            complete, tag, agreements = self.step(complete, requested, mode=requested % 2)
            self.assertEqual(tag, requested)
            self.assertEqual(agreements, 2 + 2 * requested)

    def test_stale_skipped_overflow_busy_and_bad_mode(self):
        for complete, request, kwargs in ((0, 0, {}), (0, 2, {}), (1, 1, {}),
                (400, 401, {}), (0, 1, {'active': True}), (0, 1, {'armed': True}),
                (0, 1, {'mode': 2})):
            with self.assertRaises(ValueError):
                self.step(complete, request, **kwargs)


if __name__ == '__main__':
    unittest.main()
