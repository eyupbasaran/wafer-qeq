"""Independent local golden/driver and two-control orchestration tests; no processes."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


d = load('independent_replay_driver', ROOT / 'simulator_driver.py')
r = load('independent_replay_runner', ROOT / 'remote_runner.py')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def golden(mode):
    result = {name: np.empty((1, 2, n), np.uint32) for name, n in
              [('status', 8), ('header_history', 4), ('rows_history', 96),
               ('value_history', 96), ('transition_history', 64)]}
    lens = [11, 12, 9, 7]
    offs = [0, 3, 1, 2]
    for x in [0, 1]:
        result['status'][0, x, :] = [1, 1, mode, x, 4, 16, 0, 0]
        result['header_history'][0, x, :] = lens
        for c in range(4):
            # Explicit source allocation, then copy exactly the transmitted slice.
            source_rows = np.arange(23, -1, -1, dtype=np.uint32)
            source_values = np.arange(24, dtype=np.uint32) + np.uint32(0x3f800000 + 4096*(c+1))
            rr = np.full(24, 65535, np.uint32)
            vv = np.full(24, 0xdeadbeef, np.uint32)
            if x:
                rr[:] = source_rows
                vv[:] = source_values
            else:
                rr[:lens[c]] = source_rows[offs[c]:offs[c]+lens[c]]
                vv[:lens[c]] = source_values[offs[c]:offs[c]+lens[c]]
            result['rows_history'][0, x, 24*c:24*c+24] = rr
            result['value_history'][0, x, 24*c:24*c+24] = vv
            for st in range(4):
                result['transition_history'][0, x, 16*c+4*st:16*c+4*st+4] = [
                    st, [c % 2, 1-c % 2][x], 65535 if not x and st == 0 else lens[c],
                    offs[c] if x else 0]
    return result


def fake_sdk(mode, behaviour, calls):
    raw = golden(mode)
    cfg = np.array([[[1, mode], [1, mode]]], dtype=np.uint32)
    class Runtime:
        def __init__(self, build, **kwargs):
            assert kwargs == {'suppress_simfab_trace': True}
            calls.append('new')
        def load(self): calls.append('load')
        def run(self): calls.append('run')
        def get_id(self, name): return name
        def launch(self, name, **kwargs):
            assert kwargs == {'nonblock': False}
            calls.append(name)
        def stop(self):
            calls.append('stop')
            if behaviour == 'stop_error': raise RuntimeError('injected SDK stop failure')
        def memcpy_h2d(self, symbol, wire, x, y, w, h, n, **kwargs):
            assert (symbol, x, y, w, h, n) == ('run_config', 0, 0, 2, 1, 2)
            assert kwargs == dict(streaming=False, data_type=32, order='F', nonblock=False)
            np.testing.assert_array_equal(wire, [1, 1, mode, mode])
            calls.append('h2d')
        def memcpy_d2h(self, wire, symbol, x, y, w, h, n, **kwargs):
            assert (x, y, w, h) == (0, 0, 2, 1)
            assert kwargs == dict(streaming=False, data_type=32, order='F', nonblock=False)
            assert np.all(wire == np.uint32(0xa5a5a5a5))
            calls.append('d2h:' + symbol)
            a = cfg if symbol == 'run_config' else raw[symbol]
            # Explicit COL_MAJOR wire indexing, independent of reshape/ravel.
            if behaviour == 'no_output' and symbol != 'run_config': return
            for word in range(n):
                for owner in range(2): wire[2*word+owner] = a[0, owner, word]
            if behaviour == 'bad_prepare' and symbol == 'run_config': wire[0] = 2
            if behaviour == 'partial' and symbol == 'rows_history':
                wire[1:] = np.uint32(0xa5a5a5a5)
                raise RuntimeError('injected D2H failure')
    class DT: MEMCPY_32BIT = 32
    class Order: COL_MAJOR = 'F'
    return lambda: (Runtime, DT, Order)


class DriverTests(unittest.TestCase):
    def test_all536_golden_words_and_each_word_negative(self):
        for mode in [0, 1]:
            raw = golden(mode)
            self.assertEqual(sum(a.size for a in raw.values()), 536)
            self.assertEqual(d.validate(raw, mode)['status'], 'PASS_FRAMING_REPLAY')
            for name, a in raw.items():
                for idx in np.ndindex(a.shape):
                    a[idx] ^= np.uint32(1)
                    self.assertEqual(d.validate(raw, mode)['status'], 'FAIL_FRAMING_CONTENT')
                    a[idx] ^= np.uint32(1)

    def test_explicit_wire_index_and_complete_capture(self):
        for mode in [0, 1]:
            calls = []
            with tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                v = d.run_session(Path('NO_BUILD'), out, mode, fake_sdk(mode, '', calls))
                self.assertEqual(v['raw_words'], 544)
                cap = json.loads((out/'capture.json').read_text())
                self.assertEqual(len(cap['records']), 7)
                for record in cap['records']:
                    self.assertEqual(record['sha256'], digest(out/record['file']))
                self.assertEqual(calls.count('new'), 1)
                self.assertEqual(calls.count('prepare'), 1)
                self.assertEqual(calls.count('start'), 1)
                self.assertEqual(calls[-1], 'stop')

    def test_no_output_is_failure(self):
        calls = []
        with tempfile.TemporaryDirectory() as temp:
            v = d.run_session(Path('NO_BUILD'), Path(temp), 0, fake_sdk(0, 'no_output', calls))
            self.assertEqual(v['status'], 'FAIL_FRAMING_CONTENT')

    def test_bad_prepare_blocks_start(self):
        calls = []
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'Prepared config'):
                d.run_session(Path('NO_BUILD'), Path(temp), 0, fake_sdk(0, 'bad_prepare', calls))
        self.assertNotIn('start', calls)
        self.assertEqual(calls[-1], 'stop')

    def test_partial_capture_and_stop_error_are_preserved(self):
        for behaviour in ['partial', 'stop_error']:
            calls = []
            with tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                with self.assertRaises(RuntimeError):
                    d.run_session(Path('NO_BUILD'), out, 0, fake_sdk(0, behaviour, calls))
                cap = json.loads((out/'capture.json').read_text())
                if behaviour == 'partial':
                    self.assertFalse(cap['records'][-1]['complete'])
                    with np.load(out/cap['records'][-1]['file']) as z:
                        self.assertEqual(np.count_nonzero(z['rows_history'] == 0xa5a5a5a5), 191)
                    self.assertNotIn('d2h:value_history', calls)
                else:
                    self.assertIn('SDK stop failure', cap['stop_error'])
                self.assertEqual(calls[-1], 'stop')


class OrchestrationTests(unittest.TestCase):
    def exercise(self, first='pass'):
        calls = []
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/'qeq-horizontal-framing-replay-20260910-v1'
            root.mkdir()
            (root/'package_manifest.json').write_text('{"files":{}}')
            meminfo = Path(temp)/'meminfo'
            meminfo.write_text('MemTotal: 16000000 kB\nMemAvailable: 15000000 kB\n')
            def fake_path(s): return meminfo if str(s) == '/proc/meminfo' else Path(s)
            def fake_sha(p):
                return ('4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
                        if p == r.IMAGE else '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6')
            def fake_command(label, args, limit, cwd):
                calls.append((label, limit, str(cwd)))
                if label == 'compile':
                    self.assertEqual(limit, 120)
                    return first != 'compile_error'
                self.assertEqual(limit, 90)
                mode = int(label[-1])
                self.assertEqual(Path(cwd).name, f'mode-{mode}')
                out = cwd/'runtime-output'; out.mkdir()
                fail = mode == 0 and first != 'pass'
                proc = dict(returncode=2 if fail else 0, timeout=first == 'timeout' and mode == 0,
                    monitor_error=None, termination_error=None, trace_inventory_error=None,
                    trace_limit_exceeded=False, simlog_limit_exceeded=False)
                if fail and first in ['monitor_error', 'termination_error', 'trace_inventory_error']:
                    proc[first] = 'injected'
                if fail and first in ['trace_limit_exceeded', 'simlog_limit_exceeded']: proc[first] = True
                if fail and first == 'deadline': proc = {'status': 'NOT_STARTED_DEADLINE'}
                (root/'logs'/f'{label}.status.json').write_text(json.dumps(proc))
                (root/f'{label}-trace-state.json').write_text(json.dumps({'files': [1] if fail and first == 'trace' else []}))
                (out/'result.json').write_text(json.dumps({'status': 'FAIL_FRAMING_CONTENT' if fail else 'PASS_FRAMING_REPLAY'}))
                (out/'capture.json').write_text(json.dumps({'stop_error': 'SDK stop failed' if fail and first == 'sdk_stop_error' else None}))
                return not fail
            with patch.object(r, 'ROOT', root), patch.object(r, 'Path', fake_path), \
                 patch.object(r, 'sha', fake_sha), patch.object(r, 'command', fake_command), \
                 patch.object(r, 'memory', lambda: None), patch.object(r.time, 'time', lambda: 0), \
                 patch.object(r.shutil, 'disk_usage', lambda _: type('Disk', (), {'free': 10*1024**3})()), \
                 patch.dict(r.os.environ, dict(r.os.environ), clear=True):
                r.main()
            result = json.loads((root/'operation.json').read_text())
        return result, calls

    def test_two_distinct_controls_and_normal_failures_continue(self):
        for first in ['pass', 'content', 'timeout']:
            result, calls = self.exercise(first)
            self.assertEqual([c[0] for c in calls], ['compile', 'runtime-mode-0', 'runtime-mode-1'])
            self.assertEqual(result['status'], 'FRAMING_CONTROLS_COMPLETED')

    def test_infrastructure_failures_stop_next_mode(self):
        for first in ['monitor_error', 'termination_error', 'trace_inventory_error',
                      'trace_limit_exceeded', 'simlog_limit_exceeded', 'trace', 'deadline', 'sdk_stop_error']:
            with self.subTest(first=first):
                result, calls = self.exercise(first)
                self.assertEqual([c[0] for c in calls], ['compile', 'runtime-mode-0'])
                self.assertNotEqual(result['status'], 'FRAMING_CONTROLS_COMPLETED')

    def test_compile_failure_never_starts_runtime(self):
        result, calls = self.exercise('compile_error')
        self.assertEqual([c[0] for c in calls], ['compile'])
        self.assertEqual(result['status'], 'FAIL_COMPILE')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); args.output.mkdir(parents=True, exist_ok=False)
    paths = [ROOT/'simulator_driver.py', ROOT/'remote_runner.py', ROOT/'launch_tiny.py',
             ROOT/'device/pe_replay.csl', ROOT/'device/layout_halo.csl', Path(__file__)]
    before = {str(p): digest(p) for p in paths}
    with (args.output/'unittest.txt').open('x') as log:
        suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    after = {str(p): digest(p) for p in paths}
    record = dict(status='PASS' if result.wasSuccessful() and before == after else 'FAIL',
                  tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  source_sha256_before=before, source_sha256_after=after,
                  scope='Independent known-word host driver and mocked two-control orchestration only; zero processes or SDK invocations')
    with (args.output/'result.json').open('x') as handle: json.dump(record, handle, indent=2)
    print(json.dumps(record, indent=2))
    return 0 if record['status'] == 'PASS' else 1


if __name__ == '__main__': raise SystemExit(main())
