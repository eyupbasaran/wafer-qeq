"""Replay control flow using authenticated saved H outputs only. Never multiplies H."""
import argparse
from collections import Counter, defaultdict, deque
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np
import mirror

HERE = Path(__file__).resolve().parent
AUX = HERE.parent / 'auxiliary_baseline_v1'
SCHEDULE = AUX / 'batched_ledger_v1/schedule.py'
SCHEDULE_SHA = '59723434f0b4c595d4486499c58ea46cb4370ee23662701e1bc5e98e0724c0f4'
SUM = HERE.parent / 'source_tools/native_sum.py'
SUM_SHA = 'c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0'


def load(path, name, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected: raise ValueError('Pinned source ' + name)
    spec = importlib.util.spec_from_file_location(name, path); module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module; exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def bits_key(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


class SavedProducts:
    def __init__(self):
        self.available = defaultdict(deque); self.total = 0; self.used = 0
    def put(self, mode, value, product):
        self.available[(mode, bits_key(value))].append(np.asarray(product, dtype='f4').copy()); self.total += 1
    def __call__(self, value, mode):
        key = (mode, bits_key(value))
        if not self.available[key]: raise ValueError('Unsaved H input/mode; no new product may be computed')
        self.used += 1; return self.available[key].popleft()
    def finish(self):
        if self.used != self.total or any(self.available.values()): raise ValueError('Every saved useful product exactly once')


def replay():
    schedule = load(SCHEDULE, 'paired_aux_saved_schedule', SCHEDULE_SHA)
    proof = schedule.authenticated()  # joins exact original audit, captures and every H/event hash
    sums = load(SUM, 'paired_aux_saved_SUM', SUM_SHA)
    audit = schedule.read(AUX / 'audit-result-v1.json')
    plan = schedule.read(AUX / 'plan.json', audit['plan'])
    case = AUX / 'cases/reliable_auxiliary_cold'
    result = schedule.read(case / 'result.json', audit['result'])
    input_record = plan['inputs']['solver-inputs.npz']; data = Path(input_record['path']).read_bytes()
    if schedule.identity(data) != {k: input_record[k] for k in ('bytes', 'sha256')}:
        raise ValueError('Exact solver-only vector inputs')
    with np.load(input_record['path'], allow_pickle=False) as archive:
        if set(archive.files) != {'chi', 'B', 'w'}: raise ValueError('Closed input archive')
        chi, B = archive['chi'].copy(), archive['B'].copy()
    products = SavedProducts(); events = {}
    for receipt in result['event_receipts']:
        metadata = schedule.read(case / receipt['metadata_file'])
        arrays = schedule.event_arrays(case / receipt['arrays_file'], metadata)
        events[receipt['label']] = arrays
        kind = receipt['kind']
        if kind == 'solve':
            for x, y in zip(arrays['d'][:-1], arrays['Hd']): products.put('naive', x, y)
        elif kind == 'residual' and 'Hx' in arrays:
            products.put('neumaier', arrays['x'], arrays['Hx'])
        elif kind == 'check':
            products.put('neumaier', arrays['q'], arrays['Hq'])
    if products.total != proof['counts']['useful_H_products']: raise ValueError('Saved product count')
    actual = mirror.run(chi, B, sums.sum_rows, products)
    products.finish()
    if actual['status'] != result['status'] or actual['updates'] != [result['updates']['s'], result['updates']['t']]:
        raise ValueError('Same terminal policy/updates')
    compared = 0
    for label, arrays in actual['solves'].items():
        for name, value in arrays.items():
            if not np.array_equal(value.view('u4'), events[label][name].view('u4')):
                raise ValueError('Exact saved lane arithmetic mismatch: ' + label + '/' + name)
            compared += int(value.size)
    for index, check in enumerate(actual['checks']):
        for name in ('q', 'qraw', 'Hq', 'r_fresh', 'eta', 'xi'):
            value = np.asarray(check[name]); expected = events[f'check-{index:02d}'][name]
            if not np.array_equal(value.view('u4'), expected.view('u4')):
                raise ValueError('Exact saved charge check mismatch: ' + name)
            compared += int(value.size)
    with np.load(case / result['endpoint_arrays']['arrays_file'], allow_pickle=False) as endpoint:
        for name in ('s', 't', 'q'):
            if not np.array_equal(actual[name].view('u4'), endpoint[name].view('u4')):
                raise ValueError('Unchanged accepted endpoint bits: ' + name)
    counts = actual['counts']
    if counts['H_traversals'] != proof['counts']['true_two_RHS_matrix_traversals'] or counts['solver_SUM_calls']-1 != proof['counts']['paired_mathematical_SUM_phases']:
        raise ValueError('Independent saved schedule and actual mirror phase census agree')
    return dict(status='PASS_SAVED_PRODUCTS_CONTROL_FLOW_AND_ARITHMETIC_REPLAY',
                original_audit_sha256=schedule.AUDIT_SHA, original_result=audit['result'],
                policy_status=actual['status'], updates=actual['updates'], groups=actual['groups'], counts=counts,
                exact_FP32_words_compared=compared, stored_H_outputs_consumed=products.used,
                new_H_products_computed=0, new_matrix_solves=0, new_scientific_trajectories=0,
                native_prediction=False, native_execution_proven=False, whole_native_trajectory_proven=False,
                limitation='Host exact arithmetic and control replay conditioned on113 stored product outputs; CSL lowering/division and transport remain unqualified',
                source_hashes={n: hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('mirror.py', 'replay_saved.py')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', required=True, type=Path)
    output = parser.parse_args().output
    if output.exists(): raise ValueError('Exclusive new local evidence path')
    value = replay()
    with output.open('x', encoding='utf-8') as handle: json.dump(value, handle, sort_keys=True, indent=2, allow_nan=False)
    print(json.dumps(value, sort_keys=True))
