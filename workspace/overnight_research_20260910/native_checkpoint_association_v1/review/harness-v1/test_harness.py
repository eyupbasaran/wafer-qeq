"""Synthetic/mock-only guards; never load a preserved scientific array."""
import time
START = time.perf_counter()
import os
for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
import argparse
import hashlib
import importlib.util
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('association_harness', ROOT/'evaluate.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.wall = 101.0
        self.cpu = 0.5
        self.now = m.CUTOFF-timedelta(seconds=1)
        self.mem = 100_000_000

    def guard(self, pw=2., pc=3.):
        return m.Guard(pw, pc, self.base/'output', wall=lambda:self.wall,
            cpu=lambda:self.cpu, now=lambda:self.now, memory=lambda:self.mem, origin=100.)

    def test_exact_prior_import_and_resident_accounting(self):
        g = self.guard()
        r = g.receipt()
        self.assertEqual(r['aggregate_wall_seconds'], 3.)
        self.assertEqual(r['aggregate_cpu_seconds'], 3.5)
        self.assertEqual(r['resident_remaining_wall_seconds'], m.RESIDENT_WALL-3.)
        self.assertEqual(r['resident_remaining_cpu_seconds'], m.RESIDENT_CPU-3.5)
        self.mem += 321
        g.check()
        self.assertEqual(g.receipt()['sampled_additional_rss_bytes'], 321)

    def test_invalid_priors_rejected_before_source_access(self):
        for v in (True, -1, 30., float('nan'), float('inf'), '1'):
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.guard(v, 0.)

    def test_cpu_wall_and_absolute_cutoff_fail_closed(self):
        for field, value in (('wall', 128.), ('cpu', 27.), ('now', m.CUTOFF)):
            g = self.guard()
            setattr(self, field, value)
            with self.subTest(field=field), self.assertRaises(TimeoutError):
                g.check()
            self.wall, self.cpu, self.now = 101., .5, m.CUTOFF-timedelta(seconds=1)

    def test_sampled_memory_and_output_limits(self):
        g = self.guard()
        self.mem = 2 << 30
        with self.assertRaises(MemoryError):
            g.check()
        self.mem = 100_000_000
        output = self.base/'output'
        output.mkdir()
        large = output/'mock.bin'
        large.touch()
        original_stat = Path.stat
        class S:
            st_size = 2 << 30
        def fake_stat(p, *a, **kw):
            if p == large:
                obj = original_stat(p, *a, **kw)
                return type('Stat', (), {'st_size':2 << 30, 'st_mode':obj.st_mode})()
            return original_stat(p, *a, **kw)
        with patch.object(Path, 'stat', fake_stat), self.assertRaises(MemoryError):
            g.check()

    def test_authentication_stops_on_first_bad_pin(self):
        a, b = self.base/'a.txt', self.base/'b.txt'
        a.write_text('synthetic a', encoding='utf8')
        b.write_text('synthetic b', encoding='utf8')
        pins = {'a':(a, m.sha(a)), 'b':(b, '0'*64)}
        g = self.guard()
        with patch.object(m, 'PINS', pins), self.assertRaisesRegex(ValueError, 'Source hash mismatch: b'):
            m.authenticate(g)

    def test_no_clobber_and_no_source_access_on_existing_output(self):
        output = self.base/'existing'
        output.mkdir()
        keep = output/'keep.txt'
        keep.write_text('preserved', encoding='utf8')
        with patch.object(m, 'Guard', return_value=self.guard()), patch.object(m, 'authenticate') as auth:
            with self.assertRaises(FileExistsError):
                m.evaluate(output, 0., 0.)
            auth.assert_not_called()
        self.assertEqual(keep.read_text(encoding='utf8'), 'preserved')
        with self.assertRaises(FileExistsError):
            m.write_json(keep, {'changed':True})

    def test_pin_failure_preserves_partial_evidence_without_loading_arrays(self):
        output = self.base/'fresh'
        with patch.object(m, 'Guard', return_value=self.guard()), \
             patch.object(m, 'authenticate', side_effect=AssertionError('synthetic pin failure')), \
             patch.object(m.sparse, 'load_npz') as load, patch.object(m.np, 'load') as npload:
            with self.assertRaisesRegex(AssertionError, 'synthetic pin failure'):
                m.evaluate(output, 0., 0.)
            load.assert_not_called()
            npload.assert_not_called()
        failure = json.loads((output/'failure.json').read_text(encoding='utf8'))
        self.assertEqual(failure['status'], 'STOPPED_IMPLEMENTATION_CUSTODY_OR_RESOURCE_FAILURE')
        self.assertEqual(failure['records'], [])
        self.assertEqual(failure['counts'], {})

    def test_predeclared_counts_steps_and_no_h64_producer(self):
        self.assertEqual(m.STEPS, [16,32,48,52,55,57,58])
        source = (ROOT/'evaluate.py').read_text(encoding='utf8')
        self.assertIn('production_H_evaluations=14, independent_audit_H_equivalents=14', source)
        self.assertNotIn('H.astype(', source)
        self.assertNotIn("['q_reference']", source)
        self.assertIn("same_bits(z['last_q'], qs[-1])", source)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output/'tests.txt').open('x', encoding='utf8') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests=result.testsRun,
        scope='Synthetic/mock only; no actual scientific source arrays loaded or evaluated',
        wall_seconds=time.perf_counter()-START, whole_process_cpu_seconds=time.process_time(),
        failures=[(str(t),e) for t,e in result.failures+result.errors],
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [Path(__file__),ROOT/'evaluate.py',ROOT/'model.py',ROOT/'EXECUTION_CONTRACT.md']})
    with (args.output/'result.json').open('x', encoding='utf8') as f:
        json.dump(receipt, f, indent=2, allow_nan=False)
    print(json.dumps(receipt))
    return 0 if result.wasSuccessful() else 2


if __name__ == '__main__':
    raise SystemExit(main())
