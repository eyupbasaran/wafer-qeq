"""Independent local source-boundary tests. No compiler, simulator or network."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'continuation_research_20260928/sdk_resident_candidate_v1'
BASE = ROOT / 'continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1'
SOLVER = ROOT / 'continuation_research_20260926/resident_integration_v1/candidate-v2/dense/source/kernel.csl'
SPEC = importlib.util.spec_from_file_location('reviewed_sdk_derive', FOLDER / 'derive.py')
DERIVE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DERIVE)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def body(code, name):
    start = code.index('fn ' + name + '(')
    pos = code.index('{', start) + 1
    depth = 1
    while depth:
        depth += (code[pos] == '{') - (code[pos] == '}')
        pos += 1
    return code[start:pos]


class SourceReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate = FOLDER / 'candidate-v1'
        cls.manifest = json.loads((cls.candidate / 'manifest.json').read_bytes())
        cls.base_manifest = json.loads((BASE / 'manifest.json').read_bytes())
        cls.kernel = (cls.candidate / 'source/kernel.csl').read_text()
        cls.base_kernel = (BASE / 'source/kernel.csl').read_text()
        cls.solver = SOLVER.read_text()

    def test_every_manifest_source_and_two_file_delta(self):
        expected = self.manifest['sources']
        actual = {p.relative_to(self.candidate / 'source').as_posix(): ident(p.read_bytes())
                  for p in (self.candidate / 'source').rglob('*') if p.is_file()}
        self.assertEqual(actual, expected)
        self.assertEqual(set(expected), set(self.base_manifest['sources']))
        changed = {n for n in expected if expected[n] != self.base_manifest['sources'][n]}
        self.assertEqual(changed, {'kernel.csl', 'layout.csl'})

    def test_exact_in_memory_derivation(self):
        code, names = DERIVE.transform(self.base_kernel, self.solver)
        self.assertEqual(code, self.kernel)
        self.assertEqual(names, self.manifest['unchanged_controller_functions'])

    def test_only_declared_controller_functions_changed(self):
        allowed = {'pilot_add', 'pilot_mul', 'pilot_launch_h', 'pilot_h_done', 'pilot_start'}
        names = set(re.findall(r'\bfn (pilot_\w+)\(', self.solver))
        names.discard('pilot_before_root_broadcast')
        changed = {n for n in names if body(self.solver, n) != body(self.kernel, n)}
        self.assertEqual(changed, allowed)
        for n in ('pilot_barrier_done', 'pilot_finish', 'pilot_begin_checkpoint',
                  'pilot_begin_precondition', 'pilot_project', 'pilot_div', 'pilot_sqrt'):
            self.assertEqual(body(self.kernel, n), body(self.solver, n))

    def test_changed_scalar_implementation_is_explicitly_unqualified(self):
        self.assertEqual(self.manifest['arithmetic_implementation_changed'], ['pilot_add', 'pilot_mul'])
        self.assertIn('changed scalar arithmetic qualification', self.manifest['requires'])
        self.assertFalse(self.manifest['runtime_qualified'])
        self.assertIn('const value: f32 = a + b;', body(self.kernel, 'pilot_add'))
        self.assertIn('const value: f32 = a * b;', body(self.kernel, 'pilot_mul'))

    def test_only_terminal_consensus_returns_host(self):
        self.assertEqual(self.kernel.count('sys_mod.unblock_cmd_stream()'), 1)
        self.assertIn('sys_mod.unblock_cmd_stream()', body(self.kernel, 'pilot_barrier_done'))
        self.assertIn('if (s == 101)', body(self.kernel, 'pilot_barrier_done'))
        self.assertIn('pilot_finish(1)', body(self.kernel, 'pilot_barrier_done'))
        self.assertIn('pilot_finish(2)', body(self.kernel, 'pilot_barrier_done'))
        self.assertIn('pilot_finish(3)', body(self.kernel, 'pilot_barrier_done'))

    def test_cold_start_no_q_checkpoint_input(self):
        start = body(self.kernel, 'pilot_start')
        self.assertIn('pilot_q[j] = 0.0; pilot_p[j] = 0.0;', start)
        self.assertEqual(self.manifest['initial_q'], 'zero')
        self.assertNotRegex(self.kernel, r'\b(?:q48|q55|q_reference)\b')
        self.assertIn('PILOT_MAX_UPDATES: u32 = 200', self.kernel)
        self.assertIn('PILOT_MAX_H: u32 = 400', self.kernel)
        self.assertIn('PILOT_ONLINE_TOL: f32 = 5.0e-7', self.kernel)
        self.assertIn('PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625', self.kernel)

    def test_dynamic_epochs_fit_native_and_packet_domains(self):
        proto = (self.candidate / 'source/protocol.csl').read_text()
        native = (self.candidate / 'source/hypersparse_spmv/pe.csl').read_text()
        self.assertIn('epoch > 0 and epoch <= 65535', body(proto, 'make_tag'))
        self.assertIn('epoch > 65535', body(native, 'start_h'))
        self.assertIn('run_config[0] != last_completed_epoch + 1', body(self.kernel, 'start_operator'))
        self.assertIn('total_completions != last_completed_epoch', body(self.kernel, 'start_operator'))
        self.assertIn('run_config[0] = pilot_status[3]; run_config[1] = 0;', body(self.kernel, 'pilot_launch_h'))

    def test_live_transpose_and_resets_retained(self):
        for name in ('external_completion', 'begin_transpose_phase', 'join_transpose_phase',
                     'prepare_body', 'bridge_validate_static', 'native_q_ready'):
            self.assertEqual(body(self.kernel, name), body(self.base_kernel, name))
        self.assertIn('cumulative_errors[0] != 0', body(self.kernel, 'pilot_h_done'))
        self.assertIn('pilot_error()', body(self.kernel, 'pilot_h_done'))

    def test_solver_collective_hook_routes_before_operator(self):
        self.assertTrue(body(self.kernel, 'barrier_done').split('{', 1)[1].lstrip().startswith(
            'if (pilot_barrier_done()) { return; }'))
        self.assertIn('if (pilot_armed)', body(self.kernel, 'before_root_broadcast'))
        self.assertIn('if (pilot_phase == 101)', body(self.kernel, 'before_root_broadcast'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
