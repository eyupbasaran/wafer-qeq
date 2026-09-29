"""Source-only ordinary specialization tests; selected stub grid never executes."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import generation as g

TARGET = g.HERE/'candidate-v1'
spec = importlib.util.spec_from_file_location('ordinary_math_source_checks',
    g.RESIDENT/'math_review/test_pilot_math_source.py')
math = importlib.util.module_from_spec(spec)
spec.loader.exec_module(math)


class ActualMathSourceTests(math.SourceShapeTests):
    @classmethod
    def setUpClass(cls):
        cls.source = (TARGET/'source/kernel.csl').read_text()
        if '        record_wrapper_error();\n        finish_body();\n' not in cls.source:
            raise AssertionError('Actual specialized kernel required')


class SpecializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = g.source_tree(g.PARENT/'source')
        cls.actual = g.source_tree(TARGET/'source')
        cls.kernel = cls.actual['kernel.csl']
        cls.native = cls.actual[g.NATIVE]
        cls.manifest = json.loads((TARGET/'manifest.json').read_text())

    def test_closed_exact_candidate_validation(self):
        self.assertEqual(g.validate_candidate(TARGET), self.manifest)

    def test_exact_two_file_changes_in_1010_inventory(self):
        self.assertEqual(set(self.actual), set(self.parent))
        self.assertEqual(len(self.actual), 1010)
        self.assertEqual(sorted(n for n in self.actual if self.actual[n] != self.parent[n]), g.CHANGED)

    def test_every_matrix_module_unchanged(self):
        for owner in range(1000):
            name = f'matrix/pe_{owner:04d}.csl'
            self.assertEqual(self.actual[name], self.parent[name], name)

    def test_exact_four_anchor_forward_and_reverse(self):
        self.assertEqual(g.specialize_kernel(self.parent['kernel.csl']), self.kernel)
        self.assertEqual(g.specialize_native(self.parent[g.NATIVE]), self.native)
        self.assertEqual(g.reverse_kernel(self.kernel), self.parent['kernel.csl'])
        self.assertEqual(g.reverse_native(self.native), self.parent[g.NATIVE])
        self.assertEqual(len(g.KERNEL_ANCHORS) + len(g.NATIVE_ANCHORS), 4)

    def test_fragment_and_only_accepted_inspect_annotation_preserved(self):
        self.assertEqual((TARGET/'pilot_math.csl').read_bytes(), (g.PARENT/'pilot_math.csl').read_bytes())
        self.assertEqual(self.kernel.count(b'noinline fn '), 1)
        self.assertIn(b'noinline fn pilot_inspect(', self.kernel)
        for name in ('pilot_add', 'pilot_mul', 'pilot_sum', 'pilot_dot', 'pilot_reduce'):
            self.assertNotIn(('noinline fn '+name+'(').encode(), self.kernel)

    def test_native_mode_is_constant_and_runtime_argument_guard_remains(self):
        self.assertIn(b'const h_mode: u32 = 0;', self.native)
        self.assertNotIn(b'var h_mode:', self.native)
        self.assertNotIn(b'h_mode = mode;', self.native)
        body = math.block(self.native.decode(), 'fn start_h(')
        self.assertIn('if (mode != 0 or epoch == 0 or epoch > 65535 or', body)
        old = math.block(self.parent[g.NATIVE].decode(), 'fn start_h(')
        restored = body.replace('mode != 0', 'mode > 1', 1).replace(
            '    (native_status.*)[2] = 1;', '    h_mode = mode;\n    (native_status.*)[2] = 1;', 1)
        self.assertEqual(restored, old)

    def test_wrapper_runtime_mode_argument_and_admission_unchanged(self):
        self.assertIn(b'spmv_mod.start_h(&x_tx_buf, &y_local_buf, run_config[0], run_config[1]);', self.kernel)
        for name in ('pilot_launch_h', 'local_wrapper_errors', 'start_operator', 'prepare_body'):
            self.assertEqual(math.block(self.kernel.decode(), 'fn '+name+'('),
                             math.block(self.parent['kernel.csl'].decode(), 'fn '+name+'('))

    def test_q_ready_keeps_capture_checks_body_assignments_and_returns_error(self):
        body = math.block(self.kernel.decode(), 'fn barrier_done(')
        branch = math.block(body, 'if (wrapper_phase == Q_READY)')
        self.assertIn('q_ready_result[j] = collective[j]', branch)
        self.assertIn('collective[2] != 0.0', branch)
        self.assertIn('wrapper_phase = BODY;\n        wrapper_status[2] = wrapper_phase;', branch)
        self.assertIn('record_wrapper_error();\n        finish_body();\n        return;', branch)
        self.assertNotIn('begin_carry', branch)
        self.assertNotIn('spmv_mod.begin_carry(', self.kernel.decode())

    def test_native_branches_and_reset_poison_remain_intact(self):
        self.assertEqual(self.native.count(b'if (h_mode == 1)'), 9)
        for name in ('reset_hq', 'post_processing', 'compute_done', 'gather_chunk', 'begin_carry',
                     'compute_block', 'commit_and_return', 'complete_hq'):
            self.assertEqual(math.block(self.native.decode(), 'fn '+name+'('),
                             math.block(self.parent[g.NATIVE].decode(), 'fn '+name+'('), name)
        reset = math.block(self.native.decode(), 'fn reset_hq(')
        self.assertIn('for (@range(u16, 241))', reset)
        self.assertIn('for (@range(u16, 75))', reset)

    def test_math_captures_terminal_consensus_and_callbacks_unchanged(self):
        for name in ('pilot_h_done', 'pilot_capture_u', 'pilot_capture_f', 'pilot_reduce',
                     'pilot_finish', 'pilot_barrier_done', 'pilot_start', 'native_complete',
                     'native_q_ready', 'external_completion', 'before_root_broadcast'):
            self.assertEqual(math.block(self.kernel.decode(), 'fn '+name+'('),
                             math.block(self.parent['kernel.csl'].decode(), 'fn '+name+'('), name)

    def test_other_five_support_modules_layout_and_stubs_preserved(self):
        files = self.manifest['source_audits']['unchanged_support_files']
        self.assertEqual(len(files), 5)
        self.assertNotIn(g.NATIVE, files)
        for name in list(files) + ['layout.csl', 'stub.csl', 'source-manifest.json']:
            self.assertEqual(self.actual[name], self.parent[name], name)

    def test_manifest_explicitly_narrows_capability_without_fit_claim(self):
        m = self.manifest
        self.assertEqual(m['schema'], 'resident-pcg-ordinary-only-specialization-source-v1')
        self.assertEqual(m['status'], 'PASS_SOURCE_ONLY_ORDINARY_SPECIALIZATION_NOT_COMPILED')
        self.assertEqual(m['supported_modes'], [0])
        self.assertFalse(m['mode1_supported'])
        self.assertFalse(m['all_invalid_state_behaviors_equivalent'])
        self.assertEqual(m['source_audits']['native_lineage_exception'], g.NATIVE)
        self.assertEqual(m['source_audits']['actual_source_abi']['raw_named_backing_bytes_per_pe'], 1740)
        self.assertTrue(m['stub_grid_must_never_run'])
        for name in ('compiler_invocations', 'runtime_sessions', 'network_connections'):
            self.assertEqual(m[name], 0)
        for name in ('compiled_fit_proven', 'full_grid_fit_proven', 'numerical_correctness_proven'):
            self.assertFalse(m[name])

    def test_missing_duplicate_anchors_rejected(self):
        for anchors in (g.KERNEL_ANCHORS, g.NATIVE_ANCHORS):
            with self.assertRaisesRegex(ValueError, 'Exactly one'):
                g.replacements(b'', anchors)
            with self.assertRaisesRegex(ValueError, 'Exactly one'):
                g.replacements(anchors[0][0] + anchors[0][0], anchors)

    def test_wrong_parent_or_retired_annotation_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Exact inspect-only'):
            g.specialize_kernel(self.parent['kernel.csl'] + b'\n')
        with self.assertRaisesRegex(ValueError, 'Exact inspect-only'):
            g.specialize_kernel(self.parent['kernel.csl'].replace(b'fn pilot_add(', b'noinline fn pilot_add(', 1))
        with self.assertRaisesRegex(ValueError, 'Exact dual-mode'):
            g.specialize_native(self.parent[g.NATIVE] + b'\n')

    def test_reverse_rejects_unreviewed_changes(self):
        for fn, raw in ((g.reverse_kernel, self.kernel), (g.reverse_native, self.native)):
            with self.assertRaisesRegex(ValueError, 'reversal restores'):
                fn(raw + b'\n')

    def test_no_overwrite_existing_candidate(self):
        before = (TARGET/'manifest.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'Fresh output'):
            g.generate(TARGET)
        self.assertEqual((TARGET/'manifest.json').read_bytes(), before)

    def test_fresh_generation_is_reproducible(self):
        with tempfile.TemporaryDirectory(prefix='ordinary-specialization-source-') as td:
            fresh = Path(td)/'candidate'
            self.assertEqual(g.generate(fresh), self.manifest)
            self.assertEqual(g.source_tree(fresh/'source'), self.actual)


def load_tests(loader, tests, pattern):
    tests.addTests(loader.loadTestsFromTestCase(math.ConsensusModelTests))
    return tests


if __name__ == '__main__':
    unittest.main(verbosity=2)
