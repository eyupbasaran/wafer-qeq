"""Synthetic harness/isolation checks; never prepare or load a source matrix."""
from pathlib import Path
import argparse
import ast
import contextlib
import datetime
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

START_WALL = time.perf_counter()
START_CPU = time.process_time()
TINY_CHILD_CPU = []
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import screen as s


class Archive:
    def __init__(self, values):
        self.values = values
        self.files = list(values)
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def __getitem__(self, key): return self.values[key]


class FakeChild:
    def __init__(self, timeout=False):
        self.pid = 424242
        self._handle = 123
        self.returncode = None
        self.timeout = timeout
        self.killed = False
        self.waits = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def wait(self, timeout=None):
        self.waits.append(timeout)
        if self.timeout and not self.killed:
            raise s.subprocess.TimeoutExpired('synthetic-child', timeout)
        self.returncode = -9 if self.killed else 0
        return self.returncode
    def kill(self): self.killed = True
    def poll(self): return self.returncode


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.root = Path(self.tmp.name)
        self.out = self.root / 'output'
        self.bundle = self.root / 'bundle'
        self.bundle.mkdir()
        self.inputs = {n: np.ones(3000, dtype=np.float32) for n in ('chi', 'B', 'w')}
        self.manifest = dict(schema='resident-fp32-solver-only-v1',
            files={'h32_csr.npz': 'matrix', 'solver-inputs.npz': 'arrays'},
            scripts={'core.py': 'core', 'screen.py': 'screen'}, cases=list(s.CASES),
            maxiter=200, online_tol=5e-7, period=16, neutrality_scaled=2**-24)
        s.write_json(self.bundle / 'manifest.json', self.manifest)
        for n in ('h32_csr.npz', 'solver-inputs.npz'):
            with (self.bundle / n).open('xb') as f: f.write(b'SYNTHETIC_NO_MATRIX')
        self.fake_H = types.SimpleNamespace(shape=(3000, 3000), dtype=np.dtype('float32'),
            has_canonical_format=True, has_sorted_indices=True, nnz=1259866,
            data=np.ones(1, dtype=np.float32))
        self.args = types.SimpleNamespace(output=self.out, bundle=self.bundle / 'manifest.json',
            bundle_sha256='manifest', prior_wall=1., prior_cpu=1.,
            case_id=next(iter(s.CASES)), allowance=90., batch_output=self.root)
    def tearDown(self): self.tmp.cleanup()

    def fake_sha(self, path):
        return {'manifest.json': 'manifest', 'h32_csr.npz': 'matrix',
                'solver-inputs.npz': 'arrays'}.get(Path(path).name, 'other')

    @contextlib.contextmanager
    def loader_mocks(self):
        with patch.object(s, 'sha', side_effect=self.fake_sha), \
             patch.object(s, 'source_pins', return_value=self.manifest['scripts']), \
             patch.object(s.sparse, 'load_npz', return_value=self.fake_H), \
             patch.object(s.np, 'load', return_value=Archive(self.inputs)):
            yield

    def test_exact_bundle_allows_only_three_fp32_inputs(self):
        with self.loader_mocks():
            _, H, a = s.load_bundle(self.args.bundle, 'manifest')
        self.assertIs(H, self.fake_H)
        self.assertEqual(set(a), {'chi', 'B', 'w'})
        self.assertTrue(all(v.dtype == np.float32 for v in a.values()))

    def test_oracle_array_key_rejected(self):
        self.inputs['q_reference_h32'] = np.zeros(3000)
        with self.loader_mocks(), self.assertRaisesRegex(ValueError, 'Exact solver input keys'):
            s.load_bundle(self.args.bundle, 'manifest')

    def test_wider_solver_vector_rejected(self):
        self.inputs['chi'] = self.inputs['chi'].astype(np.float64)
        with self.loader_mocks(), self.assertRaisesRegex(ValueError, 'FP32-only vector ABI'):
            s.load_bundle(self.args.bundle, 'manifest')

    def test_extra_bundle_file_rejected(self):
        with (self.bundle / 'reference.npz').open('xb') as f: f.write(b'forbidden')
        with self.loader_mocks(), self.assertRaisesRegex(ValueError, 'Exclusive bundle inventory'):
            s.load_bundle(self.args.bundle, 'manifest')

    @contextlib.contextmanager
    def execution_mocks(self):
        with patch.object(s, 'load_bundle', return_value=(self.manifest, self.fake_H, self.inputs)), \
             patch.object(s, 'CUTOFF', datetime.datetime(2099, 1, 1, tzinfo=datetime.timezone.utc)), \
             patch.object(s, 'rss', return_value=1024), \
             patch.object(s, 'process_cpu', return_value=0.01), \
             patch.dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1'), \
             contextlib.redirect_stdout(io.StringIO()):
            yield

    @staticmethod
    def filled_state(state):
        state.update(trace={}, last_q=np.zeros(3, dtype=np.float32),
            counts={'completed_updates': 0}, steps=[], checkpoints=[], preconditioners=[])

    def test_programming_valueerror_is_not_scientific_breakdown(self):
        def fail(*args, state, **kw):
            self.filled_state(state)
            raise ValueError('programming/schema failure, not numerical curvature')
        with self.execution_mocks(), patch.object(s.core, 'iterate', side_effect=fail):
            rc = s.run_case(self.args)
        result = json.loads((self.out / 'result.json').read_bytes())
        self.assertEqual(rc, 2)
        self.assertEqual(result['status'], 'FAIL_INFRASTRUCTURE_OR_EVIDENCE')

    def test_iteration_cap_is_preserved_as_scientific_outcome(self):
        def cap(*args, state, **kw):
            self.filled_state(state)
            return state['last_q'], {'status': 'ITERATION_CAP', 'reason': ['CAP']}, state
        with self.execution_mocks(), patch.object(s.core, 'iterate', side_effect=cap):
            rc = s.run_case(self.args)
        result = json.loads((self.out / 'result.json').read_bytes())
        self.assertEqual(rc, 0)
        self.assertEqual(result['status'], 'ITERATION_CAP')

    def fake_completed_child(self, statuses, calls):
        def run(argv, **kw):
            name = argv[argv.index('--case-id')+1]
            out = Path(argv[argv.index('--output')+1])
            allowance = float(argv[argv.index('--allowance')+1])
            calls.append((name, allowance, kw))
            self.assertEqual(kw['env']['OPENBLAS_NUM_THREADS'], '1')
            self.assertEqual(kw['env']['OMP_NUM_THREADS'], '1')
            self.assertEqual(kw['env']['MKL_NUM_THREADS'], '1')
            out.mkdir()
            s.write_npz(out / 'vectors.npz', {'last_q': np.zeros(3, dtype=np.float32)})
            s.write_json(out / 'result.json', dict(case_id=name, status=statuses[len(calls)-1],
                bundle_sha256='manifest', no_reference_inputs=True, performance_result=None,
                case_cpu_seconds=0.001, vectors_sha256=s.sha(out / 'vectors.npz')))
            return FakeChild()
        return run

    def test_fixed_two_cases_continue_after_cap_without_retry(self):
        calls = []
        with self.execution_mocks(), patch.object(s.subprocess, 'Popen',
                side_effect=self.fake_completed_child(['ITERATION_CAP', 'ONLINE_CANDIDATE_RETURNED'], calls)):
            rc = s.run_batch(self.args)
        self.assertEqual(rc, 0)
        self.assertEqual([v[0] for v in calls], list(s.CASES))
        self.assertTrue(all(0 < v[1] <= 90 for v in calls))
        batch = json.loads((self.out / 'batch.json').read_bytes())
        self.assertEqual(batch['unrun_cases'], [])
        self.assertEqual(batch['old_source_remaining'], 757.0021424980223)

    def test_subprocess_timeout_stops_without_second_arm(self):
        calls = []
        child = FakeChild(timeout=True)
        def timeout(argv, **kw):
            calls.append(argv)
            return child
        with self.execution_mocks(), patch.object(s.subprocess, 'Popen', side_effect=timeout):
            rc = s.run_batch(self.args)
        self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 1)
        batch = json.loads((self.out / 'batch.json').read_bytes())
        self.assertEqual(batch['unrun_cases'], [list(s.CASES)[1]])
        self.assertEqual(batch['source_case_cpu_seconds'], 0.01)
        self.assertTrue(child.killed)
        self.assertEqual(child.waits, [90., 10])

    def test_returned_wrong_case_identity_stops_batch(self):
        calls = []
        normal = self.fake_completed_child(['ONLINE_CANDIDATE_RETURNED'], calls)
        def wrong(argv, **kw):
            r = normal(argv, **kw)
            path = Path(argv[argv.index('--output')+1]) / 'result.json'
            value = json.loads(path.read_bytes()); value['case_id'] = 'not-authorized'
            # Test-owned synthetic mutation, no preserved/source evidence is touched.
            path.write_text(json.dumps(value), encoding='utf8')
            return r
        with self.execution_mocks(), patch.object(s.subprocess, 'Popen', side_effect=wrong):
            self.assertEqual(s.run_batch(self.args), 2)
        self.assertEqual(len(calls), 1)

    def test_no_case_after_start_cutoff(self):
        with self.execution_mocks(), patch.object(s, 'CUTOFF', datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)), \
             patch.object(s.subprocess, 'Popen') as child:
            self.assertEqual(s.run_batch(self.args), 2)
        child.assert_not_called()

    def test_bundle_preflight_failure_has_receipt_and_no_child(self):
        with self.execution_mocks(), patch.object(s, 'load_bundle', side_effect=ValueError('wrong pin')), \
             patch.object(s.subprocess, 'Popen') as child:
            self.assertEqual(s.run_batch(self.args), 2)
        child.assert_not_called()
        result = json.loads((self.out / 'batch.json').read_bytes())
        self.assertEqual(result['status'], 'FAIL_BATCH_PREFLIGHT')

    def test_child_cpu_measurement_failure_stops_second_arm(self):
        calls = []
        with self.execution_mocks(), patch.object(s, 'process_cpu', side_effect=OSError('synthetic CPU read failure')), \
             patch.object(s.subprocess, 'Popen', side_effect=self.fake_completed_child(['ONLINE_CANDIDATE_RETURNED'], calls)):
            self.assertEqual(s.run_batch(self.args), 2)
        self.assertEqual(len(calls), 1)
        result = json.loads((self.out / 'batch.json').read_bytes())
        self.assertEqual(result['source_case_cpu_seconds'], 90.)

    def test_ambiguous_kill_and_reap_stop_without_unbounded_wait(self):
        child = FakeChild(timeout=True)
        def kill_failure(): raise OSError('synthetic kill error')
        with self.execution_mocks(), patch.object(child, 'kill', side_effect=kill_failure), \
             patch.object(s.subprocess, 'Popen', return_value=child) as launch, \
             patch.object(s, 'process_cpu') as cpu:
            self.assertEqual(s.run_batch(self.args), 2)
        self.assertEqual(launch.call_count, 1)
        self.assertEqual(child.waits, [90., 10])
        cpu.assert_not_called()
        result = json.loads((self.out / 'batch.json').read_bytes())
        rec = result['cases'][0]
        self.assertTrue(rec['termination_ambiguous'])
        self.assertIn('kill_error', rec)
        self.assertIn('termination_error', rec)
        self.assertEqual(result['source_case_cpu_seconds'], 90.)

    def test_final_budget_overrun_cannot_be_complete(self):
        calls = []
        with self.execution_mocks(), patch.object(s.time, 'perf_counter', side_effect=[0., 1., 2., 3., 4., 5., 6., 241.]), \
             patch.object(s.subprocess, 'Popen', side_effect=self.fake_completed_child(['ITERATION_CAP', 'ITERATION_CAP'], calls)):
            self.assertEqual(s.run_batch(self.args), 2)
        result = json.loads((self.out / 'batch.json').read_bytes())
        self.assertEqual(result['status'], 'STOPPED_FINAL_BUDGET_EXCEEDED')
        self.assertLess(result['new_remaining_wall_seconds'], 0)

    def test_real_tiny_child_cpu_after_normal_exit(self):
        with s.subprocess.Popen([sys.executable, '-B', '-c', 'sum(i*i for i in range(100000))'],
                                stdout=s.subprocess.DEVNULL, stderr=s.subprocess.DEVNULL) as child:
            self.assertEqual(child.wait(timeout=5), 0)
            value = s.process_cpu(child._handle)
            TINY_CHILD_CPU.append(value)
            self.assertTrue(np.isfinite(value) and 0 <= value < 5)

    def test_real_tiny_child_cpu_after_timeout_kill(self):
        with s.subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(2)'],
                                stdout=s.subprocess.DEVNULL, stderr=s.subprocess.DEVNULL) as child:
            with self.assertRaises(s.subprocess.TimeoutExpired): child.wait(timeout=0.05)
            child.kill()
            self.assertIsNotNone(child.wait(timeout=5))
            value = s.process_cpu(child._handle)
            TINY_CHILD_CPU.append(value)
            self.assertTrue(np.isfinite(value) and 0 <= value < 5)

    def test_prepare_extracts_only_chi_B_w_without_reference_subscript(self):
        tree = ast.parse((ROOT / 'prepare.py').read_text(encoding='utf8'))
        literals = [v.value for v in ast.walk(tree) if isinstance(v, ast.Constant) and isinstance(v.value, str)]
        self.assertIn('chi32', literals)
        self.assertIn('B_jacobi', literals)
        self.assertIn('w_jacobi', literals)
        self.assertFalse(any(v in literals for v in ('q_reference_h32', 'q_reference_h64', 'aux_reference_h32')))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, {'spsolve', 'cg', 'splu', 'iterate'})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir()
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        if os.environ.get(key) != '1': raise RuntimeError('Tests require single-thread environment')
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HarnessTests))
    with (args.output / 'tests.txt').open('x', encoding='utf8') as f: f.write(stream.getvalue())
    receipt = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests=result.testsRun,
        failures=len(result.failures), errors=len(result.errors), synthetic_only=True,
        source_preparations=0, source_trajectories=0, tiny_helper_subprocesses_launched=len(TINY_CHILD_CPU),
        tiny_child_cpu_seconds=TINY_CHILD_CPU,
        wall_seconds=time.perf_counter()-START_WALL, cpu_seconds=time.process_time()-START_CPU,
        environment={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},
        scripts={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('screen.py','prepare.py','core.py')},
        test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (args.output / 'result.json').open('x', encoding='utf8') as f: json.dump(receipt, f, indent=2)
    print(stream.getvalue()); print(json.dumps(receipt, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 2)
