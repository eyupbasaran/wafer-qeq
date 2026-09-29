"""Read-only actual-source and small synthetic tests. Never emits a candidate."""
import hashlib
import importlib.util
from pathlib import Path
import re
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('checkpoint_capacity_generator_tested', HERE / 'generation.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def function(raw, name):
    text = raw.decode()
    pos = text.index('fn ' + name + '(')
    start = text.index('{', pos)
    depth = 1
    end = start + 1
    while depth:
        if text[end] == '{': depth += 1
        elif text[end] == '}': depth -= 1
        end += 1
    return text[pos:end]


class CapacitySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Small source files only. No matrix load or candidate-generation call.
        cls.parent = {name: g.pinned(g.PARENT / 'source' / name, sha) for name, sha in (
            ('kernel.csl', g.KERNEL_PARENT_SHA), (g.NATIVE, g.NATIVE_PARENT_SHA),
            ('layout.csl', g.LAYOUT_PARENT_SHA))}
        with mock.patch.object(g, 'generate', side_effect=AssertionError('No generation in tests')):
            cls.edits, cls.stub_proof, cls.proof = g.source_edits()

    def test_exact_parent_manifest_pin(self):
        raw = g.pinned(g.PARENT / 'manifest.json', g.PARENT_MANIFEST_SHA)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), g.PARENT_MANIFEST_SHA)

    def test_kernel_exact_reverse_and_no_parent_mutation(self):
        self.assertEqual(g.reverse_kernel(self.edits['kernel.csl']), self.parent['kernel.csl'])
        self.assertEqual((g.PARENT / 'source/kernel.csl').read_bytes(), self.parent['kernel.csl'])

    def test_native_exact_reverse_and_all_mode_bodies_preserved(self):
        self.assertEqual(g.reverse_native(self.edits[g.NATIVE]), self.parent[g.NATIVE])
        for name in ('reset_hq', 'gather_chunk', 'begin_carry', 'compute_block'):
            self.assertEqual(function(self.edits[g.NATIVE], name), function(self.parent[g.NATIVE], name))
        self.assertEqual(self.edits[g.NATIVE].count(b'if (h_mode == 1)'), 9)

    def test_reset_ack_is_one_for_both_modes_not_mode_plus_one(self):
        reset = function(self.edits[g.NATIVE], 'reset_hq')
        start = function(self.edits[g.NATIVE], 'start_h')
        self.assertIn('(native_status.*)[1] = 1;', reset)
        self.assertIn('(native_status.*)[1] != 1 or', start)
        self.assertNotIn('mode + 1', start)
        self.assertIn('if (mode > 1 or', start)
        self.assertIn('h_mode = mode;', start)

    def test_entire_math_fragment_preserved_including_observation_arrays(self):
        self.assertEqual(g.fragment(self.edits['kernel.csl']), g.fragment(self.parent['kernel.csl']))
        self.assertEqual(g.fragment(self.edits['kernel.csl']), (g.PARENT / 'pilot_math.csl').read_bytes())
        for name in ('pilot_start', 'pilot_h_done', 'pilot_launch_h'):
            self.assertEqual(function(self.edits['kernel.csl'], name), function(self.parent['kernel.csl'], name))

    def test_ordinary_start_and_operator_and_transpose_unchanged(self):
        for name in ('start', 'start_operator', 'prepare_body', 'native_complete', 'native_q_ready',
                     'begin_transpose_phase', 'join_transpose_phase', 'before_root_broadcast'):
            self.assertEqual(function(self.edits['kernel.csl'], name), function(self.parent['kernel.csl'], name))

    def test_probe_is_single_launch_epoch_one_mode_one_with_exact_input_bits(self):
        probe = function(self.edits['kernel.csl'], 'hq_probe')
        self.assertIn('active or pilot_armed or hq_probe_active', probe)
        self.assertIn('hq_probe_started or pilot_status[0] != 0', probe)
        self.assertIn('last_completed_epoch != 0 or total_completions != 0 or cumulative_errors[0] != 0', probe)
        self.assertEqual(probe.count('hq_probe_started = true;'), 1)
        self.assertEqual(probe.count('hq_probe_active = true;'), 1)
        self.assertIn('run_config[0] = 1;', probe)
        self.assertIn('run_config[1] = 1;', probe)
        self.assertIn('for (@range(u16, 2)) |j| { row_input_bits[j] = pilot_input_bits[j]; }', probe)
        self.assertTrue(probe.endswith('    start_operator();\n}'))
        self.assertNotIn('pilot_start()', probe)

    def test_mode_one_admitted_only_under_probe_flag(self):
        admission = function(self.edits['kernel.csl'], 'local_wrapper_errors')
        self.assertIn('if (hq_probe_active) {\n        if (run_config[0] != 1 or run_config[1] != 1)', admission)
        self.assertIn('} else {\n        if (run_config[1] != 0)', admission)
        self.assertIn('run_config[0] != last_completed_epoch + 1', admission)

    def test_stale_probe_drains_common_barriers_instead_of_one_pe_return(self):
        probe = function(self.edits['kernel.csl'], 'hq_probe')
        self.assertIn('if (stale) { record_wrapper_error(); }', probe)
        stale_to_end = probe[probe.index('if (stale)'):]
        self.assertNotIn('return;', stale_to_end)
        barrier = function(self.edits['kernel.csl'], 'barrier_done')
        self.assertIn('if (cumulative_errors[0] == 0)', barrier)
        self.assertIn('if (failed) {\n            record_wrapper_error();\n            finish_body();', barrier)

    def test_done_probe_returns_before_ordinary_callback(self):
        body = function(self.edits['kernel.csl'], 'barrier_done')
        branch = 'if (hq_probe_active) {\n            hq_probe_active = false;\n            sys_mod.unblock_cmd_stream();\n            return;\n        }'
        self.assertIn(branch, body)
        self.assertLess(body.index(branch), body.index('pilot_h_done();'))
        self.assertEqual(body.count('pilot_h_done();'), 1)
        self.assertEqual(body.count('spmv_mod.begin_carry();'), 1)

    def test_layout_real_owners_exact_including_1249(self):
        blocks = g.layout_blocks(self.edits['layout.csl'])
        self.assertEqual([i for i, b in enumerate(blocks) if b[3] == b'kernel'], list(g.SELECTED_OWNERS))
        self.assertEqual(sum(b[3] == b'stub' for b in blocks), 1492)
        self.assertEqual(g.reverse_layout(self.edits['layout.csl']), self.parent['layout.csl'])

    def test_layout_preserves_all_parameter_blocks_after_literal_restore(self):
        for before, after in zip(g.layout_blocks(self.parent['layout.csl']), g.layout_blocks(self.edits['layout.csl'])):
            self.assertEqual(before[0], after[0].replace(b'"stub.csl"', b'"kernel.csl"'))

    def test_both_entry_exports_and_pointer_abi_in_stub(self):
        helper = g.selector_helper()
        _, parent_proof = helper.make_stub(self.parent['layout.csl'], self.parent['kernel.csl'])
        ordinary = [e for e in self.stub_proof['exports'] if e['name'] != 'hq_probe']
        self.assertEqual(ordinary, parent_proof['exports'])
        self.assertEqual([e['name'] for e in self.stub_proof['exports'] if e['function']], ['start', 'hq_probe'])
        self.assertIn(b'@export_symbol(hq_probe);', self.edits['stub.csl'])
        self.assertTrue(self.stub_proof['scientific_execution_forbidden'])

    def test_structural_proof_has_no_runtime_numerical_or_full_solver_claim(self):
        self.assertTrue(self.proof['source_only'])
        for key in ('compiler_reachability_proven', 'numerical_correctness_proven',
                    'runtime_liveness_proven', 'complete_checkpoint_implemented'):
            self.assertFalse(self.proof[key])

    def test_parent_tamper_rejected(self):
        for fn, name in ((g.transform_kernel, 'kernel.csl'), (g.transform_native, g.NATIVE), (g.transform_layout, 'layout.csl')):
            with self.assertRaises(ValueError): fn(self.parent[name] + b'\n')

    def test_reverse_rejects_extra_changes_or_missing_hooks(self):
        for fn, name in ((g.reverse_kernel, 'kernel.csl'), (g.reverse_native, g.NATIVE), (g.reverse_layout, 'layout.csl')):
            with self.assertRaises(ValueError): fn(self.edits[name] + b'// tamper\n')
        with self.assertRaises(ValueError): g.reverse_kernel(self.edits['kernel.csl'].replace(b'    @export_symbol(hq_probe);\n', b''))

    def test_duplicate_or_missing_anchor_rejected(self):
        for raw in (b'abcabc', b'xyz'):
            with self.assertRaises(ValueError): g.replacements(raw, ((b'abc', b'def'),))

    def test_missing_duplicate_or_wrong_selected_owner_rejected(self):
        raw = self.edits['layout.csl']
        with self.assertRaises(ValueError): g.reverse_layout(raw.replace(b'const pcol_id: u16 = 49;', b'const pcol_id: u16 = 48;', 1))
        with self.assertRaises(ValueError): g.reverse_layout(raw.replace(b'"matrix/pe_1249.csl"', b'"matrix/pe_1248.csl"'))
        blocks = g.layout_blocks(raw)
        b = blocks[1249]
        with self.assertRaises(ValueError): g.reverse_layout(raw[:b.start()] + raw[b.end():])

    def test_output_must_be_fresh_local_child_before_parent_read(self):
        with mock.patch.object(g, 'load_parent', side_effect=AssertionError('Must reject first')):
            with self.assertRaises(ValueError): g.generate(g.PARENT)
            with self.assertRaises(ValueError): g.generate(HERE)


if __name__ == '__main__':
    unittest.main()
