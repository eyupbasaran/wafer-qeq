"""Source-only tests; no SDK import, compiler, simulator, or SSH."""
import json
from pathlib import Path
import re
import unittest

import derive

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE / 'candidate-v1'


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((CANDIDATE / 'manifest.json').read_bytes())
        cls.code = (CANDIDATE / 'source/kernel.csl').read_text()
        cls.parent = (derive.BASE / 'source/kernel.csl').read_text()
        cls.solver = derive.SOLVER.read_text()
        cls.layout = (CANDIDATE / 'source/layout.csl').read_text()

    def test_complete_inventory_and_identity(self):
        files = {p.relative_to(CANDIDATE / 'source').as_posix(): p
                 for p in (CANDIDATE / 'source').rglob('*') if p.is_file()}
        self.assertEqual(set(files), set(self.manifest['sources']))
        self.assertEqual(len(files), 1009)
        changed = []
        for name, path in files.items():
            raw = path.read_bytes()
            self.assertEqual(derive.ident(raw), self.manifest['sources'][name])
            if raw != (derive.BASE / 'source' / name).read_bytes():
                changed.append(name)
        self.assertEqual(sorted(changed), ['kernel.csl', 'layout.csl'])

    def test_no_native_specialization_or_arithmetic_delta(self):
        name = 'hypersparse_spmv/pe.csl'
        self.assertEqual((CANDIDATE / 'source' / name).read_bytes(),
                         (derive.BASE / 'source' / name).read_bytes())
        self.assertEqual(self.manifest['sources'][name]['sha256'],
                         'e7e7500831dcc311d7ad89f9e017e84cf13dcd57ca59e795e7ae30a3d47fc767')

    def test_controller_math_functions_unchanged_except_checked_add_mul(self):
        for name in self.manifest['unchanged_controller_functions']:
            self.assertEqual(derive.function(self.code, name), derive.function(self.solver, name), name)
        for name, operation in [('pilot_add', '+'), ('pilot_mul', '*')]:
            fn = derive.function(self.code, name)
            self.assertIn(f'const value: f32 = a {operation} b;', fn)
            self.assertIn('return pilot_inspect(value);', fn)
            self.assertNotIn('@load_to_dsr', fn)
        self.assertIn('noinline fn pilot_inspect(', self.code)
        # This is a source boundary, not emitted-instruction proof.
        self.assertFalse(self.manifest['runtime_qualified'])

    def test_limits_and_checkpoint_schedule_preserved(self):
        self.assertIn('const PILOT_MAX_UPDATES: u32 = 200;', self.code)
        self.assertIn('const PILOT_MAX_H: u32 = 400;', self.code)
        self.assertIn('const PILOT_ONLINE_TOL: f32 = 5.0e-7;', self.code)
        self.assertIn('const PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625;', self.code)
        callback = derive.function(self.code, 'pilot_barrier_done')
        self.assertIn('pilot_status[5] % 16', callback)
        self.assertIn('eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL', callback)
        self.assertNotIn('epoch == 3', self.code)

    def test_transport_live_checks_preserved(self):
        for name in ('join_transpose_phase', 'begin_transpose_phase', 'external_completion',
                     'prepare_body', 'bridge_validate_static', 'native_q_ready'):
            self.assertEqual(derive.function(self.code, name), derive.function(self.parent, name), name)
        self.assertIn('expected_permutation_tag(epoch_config[0])', self.code)
        self.assertIn('total_completions != current_epoch', self.code)
        self.assertIn('epoch_config[0] > 400 or', self.code)

    def test_removed_histories_not_live_validation(self):
        for name in derive.DROP:
            self.assertIsNone(re.search(r'\b' + name + r'\b', self.code), name)
        for name in ('native_status', 'wrapper_status', 'transpose_status',
                     'cumulative_errors', 'pilot_vectors', 'pilot_snapshots'):
            self.assertIn('"' + name + '"', self.code)

    def test_export_bijection(self):
        code_exports = set(re.findall(r'@export_symbol\([^,;]+,\s*"([^"]+)"\)', self.code))
        code_exports.add('start')
        layout_exports = set(re.findall(r'@export_name\("([^"]+)"', self.layout))
        self.assertEqual(code_exports, layout_exports)
        self.assertTrue(set(derive.PILOT_EXPORTS).issubset(code_exports))

    def test_one_cold_setup_one_terminal_host_return(self):
        self.assertEqual(self.code.count('sys_mod.unblock_cmd_stream()'), 1)
        self.assertEqual(self.code.count('bridge_validate_static();'), 1)
        self.assertIn('pilot_start(); return;', derive.function(self.code, 'barrier_done'))
        self.assertIn('pilot_h_done(); return;', derive.function(self.code, 'barrier_done'))
        self.assertIn('if (pilot_barrier_done()) { return; }', derive.function(self.code, 'barrier_done'))
        self.assertIn('pilot_q[j] = 0.0;', derive.function(self.code, 'pilot_start'))

    def test_root_scope_and_persistent_counts(self):
        hook = derive.function(self.code, 'before_root_broadcast')
        self.assertIn('wrapper_phase == BRIDGE_BOOT', hook)
        self.assertIn('pilot_phase == 101', hook)
        self.assertIn('root_time[3 + j] = bridge_clock[j];', hook)
        self.assertNotIn('epoch_config[0] == 2', hook)
        begin = derive.function(self.code, 'bridge_begin_epoch')
        self.assertNotIn('cumulative_errors[0] =', begin)
        self.assertNotIn('bridge_status[18] =', begin)

    def test_transform_is_deterministic(self):
        code, unchanged = derive.transform(self.parent, self.solver)
        self.assertEqual(code, self.code)
        self.assertEqual(unchanged, self.manifest['unchanged_controller_functions'])


if __name__ == '__main__':
    unittest.main()
