"""Tiny driver-only mocks: no real input loader, solver, H product or references."""
import argparse
from collections import Counter
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import time
import types
import unittest
from unittest.mock import patch
import numpy as np
import driver as d

HERE = Path(__file__).resolve().parent
F = np.float32


def read(path):
    return json.loads(path.read_bytes())


def load(path):
    with np.load(path, allow_pickle=False) as handle:
        return {key: handle[key].copy() for key in handle.files}


class FakeIO:
    def __init__(self, changed=False, final_rss=False):
        self.core = object()
        self.loaded = []
        self.verified = []
        self.sequence_calls = 0
        self.final_samples = 0
        self.changed = changed
        self.final_rss = final_rss
        self.sequence = dict(schema='synthetic', frames=[dict(step=k, manifest_sha256=f'{k:064x}') for k in d.STEPS])

    def load_sequence(self, path, pin):
        assert path == d.INPUTS / 'solver-sequence.json' and pin == d.SEQ_SHA
        self.sequence_calls += 1
        value = copy.deepcopy(self.sequence)
        if self.changed and self.sequence_calls == 2:
            value['frames'][-1]['manifest_sha256'] = '0' * 64
        return value

    def load_bundle(self, path, pin, step):
        assert path == d.INPUTS / f'frame-{step}/solver-only' and pin == f'{step:064x}'
        self.loaded.append(step)
        H = types.SimpleNamespace(shape=(2, 2), nnz=2)
        return H, dict(chi=np.array([1, 2], dtype=F), B=np.ones(2, dtype=F), w=np.ones(2, dtype=F)), dict(n=2, nnz=2, step=step)

    def verify_bundle(self, path, pin, step):
        assert path == d.INPUTS / f'frame-{step}/solver-only' and pin == f'{step:064x}'
        self.verified.append(step)

    def rss(self):
        if len(self.verified) >= 40:
            self.final_samples += 1
            if self.final_rss and self.final_samples >= 2:
                return d.CAP + 1
        return 1024


class FakeKernel:
    def __init__(self, status='FIRST_ACCEPTED', fail=None):
        self.calls = []
        self.status = status
        self.fail = fail

    def run_frame(self, H, chi, B, w, sh, th, core, guard, state, emit):
        self.calls.append((sh.copy(), th.copy()))
        assert not sh.flags.writeable and not th.flags.writeable
        guard()
        number = len(self.calls)
        c = dict(auxiliary=dict(initial_H_products=2, fresh_residual_H_products=1),
                 charge=dict(H32_checkpoint=1), extra=dict(correction_commit_adds=4))
        state.update(phase='synthetic', counts=copy.deepcopy(c), active_solve=dict(
            trace=[np.array([1, 2], dtype=F)], tag=np.array([0xdeadbeef], dtype=np.uint32),
            enabled=True, updates=2))
        emit('prediction', 'predictor', dict(sh=sh, th=th, tag=np.array([0xdeadbeef], dtype=np.uint32)),
             dict(counter=2, enabled=True))
        if self.fail == 'raise':
            raise RuntimeError('Synthetic frame failure after durable event')
        if self.fail == 'history_mutation':
            sh[0, 0] = F(99)
        if self.fail == 'bad_label':
            emit('check', '../escape', {}, {})
        if self.fail == 'object_array':
            emit('check', 'object', {'bad': np.asarray([object()], dtype=object)}, {})
        s = np.full(2, number, dtype=F)
        t = np.full(2, -number, dtype=F)
        q = np.zeros(2, dtype=F)
        emit('check', 'check-00', dict(q=q), dict(accepted=self.status == 'FIRST_ACCEPTED'))
        result = dict(status=self.status, reason='SYNTHETIC_ONLY', s=s, t=t, q=q,
                      updates=dict(s=1, t=1), refinement_rounds=1,
                      checks=[dict(accepted=self.status == 'FIRST_ACCEPTED')], solves=[], events=[], counts=c)
        if self.fail == 'bad_counts':
            result['counts']['extra']['invented'] = -1
        if self.fail == 'history_counts_overlap':
            result['counts']['extra']['history_copy_elements'] = 1
        state.update(result)
        return result


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='synthetic-reliable-driver-', dir=HERE)
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        for name in ('PLAN.md', 'kernel.py', 'driver.py', 'stock.cpp'):
            (self.root / name).write_text('synthetic identity only: ' + name, encoding='utf8')

    def args(self, name):
        return argparse.Namespace(output=self.root / name,
            plan_sha256=d.sha(self.root / 'PLAN.md'), kernel_sha256=d.sha(self.root / 'kernel.py'),
            driver_sha256=d.sha(self.root / 'driver.py'))

    def invoke(self, name, kernel=None, loader=None, change=None):
        kernel = kernel or FakeKernel()
        loader = loader or FakeIO()
        args = self.args(name)
        for key, value in (change or {}).items():
            setattr(args, key, value)
        with patch.object(d, 'HERE', self.root), patch.object(d, 'STOCK', self.root / 'stock.cpp'), \
             patch.object(d, 'STOCK_SHA', d.sha(self.root / 'stock.cpp')), patch.object(d, 'dependency_pins'), \
             patch.object(d, 'dependencies', return_value=(kernel, loader)) as deps, \
             patch.object(d, 'START', 0), patch.object(d, 'CPU', time.process_time()), \
             patch.object(d.time, 'perf_counter', return_value=.1), contextlib.redirect_stdout(io.StringIO()):
            rc = d.run(args)
        return rc, args.output, read(args.output / 'result.json'), kernel, loader, deps.call_count

    def test_complete_twenty_frames_own_zero_histories_and_exact_aggregates(self):
        rc, out, result, kernel, loader, deps = self.invoke('complete')
        self.assertEqual(rc, 0)
        self.assertTrue(result['passed'])
        self.assertEqual(result['status'], 'COMPLETE_RELIABLE_AUXILIARY_SEQUENCE')
        self.assertEqual((len(kernel.calls), deps), (20, 1))
        self.assertEqual(loader.loaded, d.STEPS)
        self.assertEqual(result['uncompleted_steps'], [])
        self.assertEqual(result['frame_invocations_started'], 20)
        self.assertEqual((result['reference_reads'], result['child_processes']), (0, 0))
        sh = np.zeros((4, 2), dtype=F)
        th = np.zeros_like(sh)
        total = {key: Counter() for key in ('auxiliary', 'charge', 'extra')}
        for index, step in enumerate(d.STEPS, 1):
            frame = out / f'frame-{step}'
            record = read(frame / 'result.json')
            incoming = load(frame / 'incoming.npz')
            self.assertEqual(set(incoming), {'s_history', 't_history'})
            np.testing.assert_array_equal(incoming['s_history'].view('u4'), sh.view('u4'))
            np.testing.assert_array_equal(incoming['t_history'].view('u4'), th.view('u4'))
            self.assertEqual(record['own_history_steps'], list(range(max(997, step-4), step))[::-1])
            endpoint = load(frame / 'endpoint.npz')
            self.assertEqual(set(endpoint), {'s', 't', 'q'})
            sh[1:] = sh[:-1].copy()
            th[1:] = th[:-1].copy()
            sh[0] = endpoint['s']; th[0] = endpoint['t']
            after = load(frame / 'history-after.npz')
            np.testing.assert_array_equal(after['s_history'].view('u4'), sh.view('u4'))
            np.testing.assert_array_equal(after['t_history'].view('u4'), th.view('u4'))
            self.assertTrue(record['history_committed'])
            self.assertEqual(record['counts']['extra']['history_copy_elements'], 16)
            self.assertEqual(record['counts']['extra']['history_copy_bytes'], 64)
            self.assertEqual(record['counts']['extra']['history_zero_initialization_elements'], 16 if step == 997 else 0)
            self.assertEqual(record['history_persistent_bytes'], 64)
            for group in total:
                total[group].update(record['counts'][group])
            self.assertEqual(len(record['event_receipts']), 2)
            for receipt in record['event_receipts']:
                metadata = read(frame / receipt['metadata_file'])
                self.assertEqual(d.sha(frame / receipt['metadata_file']), receipt['metadata_sha256'])
                self.assertEqual(d.sha(frame / receipt['arrays_file']), receipt['arrays_sha256'])
                data = load(frame / receipt['arrays_file'])
                self.assertEqual(set(data), set(metadata['array_inventory']))
                for key, value in data.items():
                    self.assertEqual(metadata['array_inventory'][key], dict(shape=list(value.shape), dtype=str(value.dtype)))
        self.assertEqual(result['aggregate']['all']['counts'], {k: dict(v) for k, v in total.items()})
        self.assertEqual(result['aggregate']['bootstrap']['frames'], 4)
        self.assertEqual(result['aggregate']['evaluation']['frames'], 16)

    def test_every_scientific_stop_is_exit_three_without_commit_or_next_frame(self):
        for status in ('BOTH_UPDATE_CAP', 'ROUND_CAP', 'STAGNATION', 'NUMERICAL_BREAKDOWN'):
            with self.subTest(status=status):
                rc, out, result, kernel, loader, _ = self.invoke(status, FakeKernel(status=status))
                self.assertEqual(rc, 3); self.assertFalse(result['passed'])
                self.assertEqual(result['first_terminal_status'], status)
                self.assertEqual(result['uncompleted_steps'], d.STEPS)
                self.assertEqual(loader.loaded, [997]); self.assertEqual(len(kernel.calls), 1)
                self.assertFalse((out / 'frame-997/history-after.npz').exists())
                self.assertFalse((out / 'frame-998').exists())

    def test_partial_exception_keeps_typed_event_state_and_counts(self):
        rc, out, result, kernel, _, _ = self.invoke('partial', FakeKernel(fail='raise'))
        self.assertEqual(rc, 2); self.assertFalse(result['passed'])
        frame = out / 'frame-997'
        record = read(frame / 'result.json')
        self.assertTrue((out / 'failure.json').is_file())
        self.assertEqual(len(record['event_receipts']), 1)
        self.assertTrue(record['partial_costs_not_certified'])
        self.assertFalse(result['aggregate']['all']['complete_cost_ledger'])
        partial = load(frame / 'partial-state.npz')
        self.assertIn(np.dtype('uint32'), [v.dtype for v in partial.values()])
        meta = read(frame / 'partial-state.json')['state']['active_solve']
        self.assertIs(meta['enabled'], True); self.assertEqual(meta['updates'], 2)
        self.assertEqual(record['counts']['auxiliary']['fresh_residual_H_products'], 1)
        self.assertEqual(record['counts']['extra']['history_zero_initialization_elements'], 16)

    def test_returned_breakdown_retains_partial_state_and_incomplete_cost_ledger(self):
        rc, out, result, kernel, loader, _ = self.invoke('returned-breakdown', FakeKernel(status='NUMERICAL_BREAKDOWN'))
        self.assertEqual(rc, 3); self.assertFalse(result['passed'])
        self.assertEqual(result['status'], 'STOPPED_RELIABLE_AUXILIARY_SEQUENCE')
        self.assertEqual(result['first_terminal_status'], 'NUMERICAL_BREAKDOWN')
        self.assertEqual(loader.loaded, [997]); self.assertEqual(len(kernel.calls), 1)
        frame = out / 'frame-997'
        record = read(frame / 'result.json')
        self.assertTrue(record['partial_costs_not_certified'])
        self.assertTrue(result['frames'][0]['partial_costs_not_certified'])
        for scope in ('all', 'bootstrap'):
            self.assertFalse(result['aggregate'][scope]['complete_cost_ledger'])
        self.assertEqual(len(record['event_receipts']), 2)
        self.assertFalse(record['history_committed'])
        self.assertFalse((frame / 'history-after.npz').exists())
        self.assertFalse((out / 'frame-998').exists())
        self.assertFalse((out / 'failure.json').exists())
        self.assertEqual(result['uncompleted_steps'], d.STEPS)
        partial = load(frame / 'partial-state.npz')
        self.assertIn(np.dtype('uint32'), [v.dtype for v in partial.values()])
        meta = read(frame / 'partial-state.json')
        self.assertEqual(meta['state']['status'], 'NUMERICAL_BREAKDOWN')
        self.assertTrue(meta['state']['active_solve']['enabled'])
        self.assertEqual(record['partial_state']['metadata_sha256'], d.sha(frame / 'partial-state.json'))
        self.assertEqual(meta['arrays_sha256'], d.sha(frame / 'partial-state.npz'))

    def test_malformed_events_and_counts_fail_closed(self):
        for failure in ('bad_label', 'object_array', 'bad_counts', 'history_counts_overlap', 'history_mutation'):
            rc, out, result, _, loader, _ = self.invoke(failure, FakeKernel(fail=failure))
            self.assertEqual(rc, 2); self.assertFalse(result['passed'])
            self.assertEqual(loader.loaded, [997]); self.assertFalse((out / 'frame-998').exists())
            self.assertFalse((out / 'frame-997/history-after.npz').exists())

    def test_bad_plan_kernel_driver_stops_before_dependencies(self):
        for key in ('plan_sha256', 'kernel_sha256', 'driver_sha256'):
            rc, out, result, kernel, loader, deps = self.invoke(key, change={key: '0'*64})
            self.assertEqual(rc, 2); self.assertEqual(deps, 0)
            self.assertEqual(kernel.calls, []); self.assertEqual(loader.loaded, [])
            self.assertTrue((out / 'failure.json').exists())

    def test_postcheck_mutation_preserves_all_results_but_rejects(self):
        rc, out, result, kernel, loader, _ = self.invoke('changed', loader=FakeIO(changed=True))
        self.assertEqual(rc, 2); self.assertFalse(result['passed'])
        self.assertEqual(len(result['frames']), 20); self.assertEqual(len(kernel.calls), 20)
        self.assertEqual(loader.sequence_calls, 2); self.assertIn('Immutable solver', result['error'])

    def test_final_resource_sidecar_invalidates_complete_result(self):
        rc, out, result, _, _, _ = self.invoke('final-resource', loader=FakeIO(final_rss=True))
        self.assertEqual(rc, 2)
        self.assertEqual(result['status'], 'COMPLETE_RELIABLE_AUXILIARY_SEQUENCE')
        self.assertTrue((out / 'final_resource_failure.json').is_file())

    def test_existing_output_and_dependency_pin_prevent_side_effects(self):
        args = self.args('existing'); args.output.mkdir()
        with patch.object(d, 'dependencies') as deps, self.assertRaises(FileExistsError):
            d.run(args)
        deps.assert_not_called()
        with patch.object(d, 'sha', return_value='0'*64), patch.object(d.importlib.util, 'spec_from_file_location') as spec:
            with self.assertRaises(ValueError):
                d.dependencies('1'*64)
            spec.assert_not_called()

    def test_json_metadata_rejects_nonfinite_or_undocumented_array(self):
        for value in (float('nan'), float('inf'), np.zeros(2, dtype=F), object()):
            with self.assertRaises(ValueError): d.plain(value)


if __name__ == '__main__':
    pins = {name: d.sha(HERE / name) for name in ('driver.py', 'test_driver.py')}
    started = time.perf_counter()
    tested = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if pins != {name: d.sha(HERE / name) for name in pins}:
        raise AssertionError('Tested source changed')
    print(json.dumps(dict(tests=tested.testsRun, passed=tested.wasSuccessful(),
        test_wall_seconds=time.perf_counter()-started, source_pins=pins,
        scientific_input_reads=0, reference_reads=0, solver_invocations=0, H_products=0, maximum_mock_rows=2)))
    raise SystemExit(0 if tested.wasSuccessful() else 2)
