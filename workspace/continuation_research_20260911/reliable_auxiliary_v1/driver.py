"""One bounded, own-history pure-auxiliary sequence; isolated solver inputs only."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import time
START = time.perf_counter()
CPU = time.process_time()
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import stat
import sys
import traceback
import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / 'linear_q_v1/candidate'
INPUTS = HERE.parent / 'warm_start_v1/inputs/evidence-v1'
SEQ_SHA = '98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
PINS = {'driver.py': '764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22',
        'core.py': '0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
        'kahan_model.py': '79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
        'blocked_model.py': '6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
        'predictor.py': 'aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199'}
STOCK = HERE.parents[1] / 'research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp'
STOCK_SHA = '4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03'
STEPS = list(range(997, 1017))
CAP = 2 * 1024**3


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def sha(path):
    path = Path(path)
    need(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode), 'Regular pinned file')
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def plain(value):
    if isinstance(value, np.generic):
        return plain(value.item())
    if isinstance(value, dict):
        need(all(type(k) is str for k in value), 'String metadata keys')
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    need(value is None or type(value) in (str, bool, int, float), 'JSON-only metadata')
    if type(value) is float:
        need(np.isfinite(value), 'Finite JSON metadata')
    return value


def save(path, record):
    encoded = json.dumps(plain(record), indent=2, allow_nan=False) + '\n'
    with path.open('x', encoding='utf8', newline='\n') as handle:
        handle.write(encoded)


def arrays(path, values):
    need(type(values) is dict and all(type(k) is str and re.fullmatch(r'[A-Za-z0-9_]+', k) for k in values), 'Safe array keys')
    for value in values.values():
        need(isinstance(value, np.ndarray) and not value.dtype.hasobject, 'Typed non-object arrays')
    with path.open('xb') as handle:
        np.savez_compressed(handle, **values)
    return dict(arrays_file=path.name, arrays_sha256=sha(path),
                array_inventory={k: dict(shape=list(v.shape), dtype=str(v.dtype)) for k, v in values.items()})


def dependency_pins():
    for name, pin in PINS.items():
        need(sha(SHARED / name) == pin, 'Pinned shared helper ' + name)


def dependencies(kernel_pin):
    need(sha(HERE / 'kernel.py') == kernel_pin, 'Pinned frame kernel before import')
    dependency_pins()
    sys.path.insert(0, str(SHARED))
    spec = importlib.util.spec_from_file_location('reliable_auxiliary_input_io', SHARED / 'driver.py')
    io = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(io)
    need(Path(io.core.__file__).resolve() == (SHARED / 'core.py').resolve(), 'Resolved frozen core')
    for name in ('blocked_model', 'kahan_model', 'predictor'):
        need(Path(sys.modules[name].__file__).resolve() == (SHARED / (name + '.py')).resolve(), 'Resolved shared helper ' + name)
    spec = importlib.util.spec_from_file_location('reliable_auxiliary_frame_kernel', HERE / 'kernel.py')
    kernel = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = kernel
    spec.loader.exec_module(kernel)
    return kernel, io


def snapshot(path, state):
    """Split typed arrays from recursive JSON metadata without dtype coercion."""
    values = {}
    def split(value):
        if isinstance(value, np.ndarray):
            key = 'a' + str(len(values)).zfill(6)
            values[key] = value
            return {'saved_array': key}
        if isinstance(value, dict):
            need(all(type(k) is str for k in value), 'String state keys')
            return {k: split(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [split(v) for v in value]
        return plain(value)
    metadata = split(state)
    record = arrays(path / 'partial-state.npz', values)
    record['state'] = metadata
    save(path / 'partial-state.json', record)
    return dict(metadata_file='partial-state.json', metadata_sha256=sha(path / 'partial-state.json'), **record)


def counts(value):
    need(type(value) is dict and set(value) == {'auxiliary', 'charge', 'extra'}, 'Exact counter groups')
    value = plain(value)
    for group in value.values():
        need(type(group) is dict and all(type(k) is str and type(v) is int and v >= 0 for k, v in group.items()), 'Nonnegative integer counters')
    return value


def frame_summary(frame, path):
    return dict(step=frame['step'], status=frame['status'], reason=frame.get('reason'),
                result_sha256=sha(path / 'result.json'), counts=frame['counts'],
                history_committed=frame['history_committed'],
                partial_costs_not_certified=frame.get('partial_costs_not_certified', False))


def run(args):
    args.output.mkdir(exist_ok=False)
    result = dict(status='STARTED', passed=False, frames=[], expected_steps=STEPS,
                  bootstrap_steps=STEPS[:4], evaluation_steps=STEPS[4:],
                  plan_sha256=args.plan_sha256, kernel_sha256=args.kernel_sha256,
                  driver_sha256=args.driver_sha256, sequence_sha256=SEQ_SHA,
                  shared_pins=PINS, source_sha256=STOCK_SHA, frame_invocations_started=0,
                  reference_reads=0, child_processes=0, performance_result=None,
                  accepted_quality_claim=False, candidate_charges_drive_source_MD=False)
    kernel = io = current = framepath = None
    peak = outsize = 0
    last = -1.0
    state = {}
    def guard(force=False):
        nonlocal peak, outsize, last
        elapsed = time.perf_counter() - START
        if elapsed >= 170 or time.process_time() - CPU >= 170:
            raise TimeoutError('170s inclusive CPU/wall allowance')
        if io is not None and (force or elapsed - last >= 1):
            peak = max(peak, io.rss())
            outsize = max(outsize, sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file()))
            last = elapsed
            if peak > CAP or outsize > CAP:
                raise TimeoutError('Sampled 2GiB RSS/output allowance')
    def codecheck():
        for name, pin in (('PLAN.md', args.plan_sha256), ('kernel.py', args.kernel_sha256), ('driver.py', args.driver_sha256)):
            need(type(pin) is str and re.fullmatch('[0-9a-f]{64}', pin) and sha(HERE / name) == pin, 'Frozen experiment ' + name)
        need(sha(STOCK) == STOCK_SHA, 'Controlling stock source')
        dependency_pins()
    try:
        codecheck()
        kernel, io = dependencies(args.kernel_sha256)
        sequence = io.load_sequence(INPUTS / 'solver-sequence.json', SEQ_SHA)
        need([item['step'] for item in sequence['frames']] == STEPS, 'Exact ordered twenty frames')
        save(args.output / 'intent.json', result)
        sh = th = None
        for item in sequence['frames']:
            guard()
            step = item['step']
            framepath = args.output / f'frame-{step}'
            framepath.mkdir()
            (framepath / 'events').mkdir()
            state = {}
            current = dict(step=step, case_id=f'R1_{step}', phase='bootstrap' if step <= 1000 else 'evaluation',
                           status='STARTED', bundle_sha256=item['manifest_sha256'], history_committed=False,
                           own_history_steps=list(range(max(997, step - 4), step))[::-1],
                           event_receipts=[], failure_stage='load_input',
                           counts=dict(auxiliary={}, charge={}, extra={}))
            save(framepath / 'intent.json', current)
            bundle = INPUTS / f'frame-{step}/solver-only'
            H, z, manifest = io.load_bundle(bundle, item['manifest_sha256'], step)
            current['bundle_manifest'] = manifest
            n = H.shape[0]
            if sh is None:
                sh = np.zeros((4, n), dtype=np.float32)
                th = np.zeros_like(sh)
            need(sh.shape == th.shape == (4, n), 'Constant history geometry')
            history_extra = dict(history_zero_initialization_elements=8*n if step == 997 else 0,
                                 history_copy_elements=0, history_copy_bytes=0)
            current['counts']['extra'].update(history_extra)
            current['history_persistent_bytes'] = 32*n
            current['incoming'] = arrays(framepath / 'incoming.npz', dict(s_history=sh, t_history=th))
            def emit(kind, label, values, metadata):
                need(type(kind) is str and re.fullmatch(r'[A-Za-z0-9_-]+', kind), 'Safe event kind')
                need(type(label) is str and re.fullmatch(r'[A-Za-z0-9_-]+', label), 'Safe event label')
                index = len(current['event_receipts'])
                stem = f'{index:03d}-{label}'
                event_path = framepath / 'events' / (stem + '.npz')
                payload = arrays(event_path, values)
                record = dict(index=index, kind=kind, label=label, **payload, metadata=plain(metadata))
                metadata_path = framepath / 'events' / (stem + '.json')
                save(metadata_path, record)
                receipt = dict(index=index, kind=kind, label=label,
                               arrays_file='events/' + event_path.name, arrays_sha256=payload['arrays_sha256'],
                               metadata_file='events/' + metadata_path.name, metadata_sha256=sha(metadata_path))
                current['event_receipts'].append(receipt)
                guard(force=True)
                return receipt
            current['failure_stage'] = 'frame_kernel'
            result['frame_invocations_started'] += 1
            sh.flags.writeable = th.flags.writeable = False
            try:
                with np.errstate(over='raise', invalid='raise', divide='raise', under='ignore'):
                    solved = kernel.run_frame(H, z['chi'], z['B'], z['w'], sh, th, io.core, guard=guard, state=state, emit=emit)
            finally:
                sh.flags.writeable = th.flags.writeable = True
            current['counts'] = counts(solved['counts'])
            need(not set(history_extra) & set(current['counts']['extra']), 'Driver-owned history counters must not overlap kernel')
            current['counts']['extra'].update(history_extra)
            for key in ('status', 'reason', 'updates', 'refinement_rounds', 'checks', 'solves', 'events'):
                current['kernel_events' if key == 'events' else key] = plain(solved[key])
            endpoints = {name: solved[name] for name in ('s', 't', 'q') if solved.get(name) is not None}
            for value in endpoints.values():
                need(isinstance(value, np.ndarray) and value.dtype == np.float32 and value.shape == (n,) and np.isfinite(value).all(), 'Finite endpoint vector')
            if endpoints:
                current['endpoint'] = arrays(framepath / 'endpoint.npz', endpoints)
            if current['status'] == 'FIRST_ACCEPTED':
                need(set(endpoints) == {'s', 't', 'q'}, 'Complete accepted endpoint')
                for j in range(3, 0, -1):
                    sh[j] = sh[j-1]
                    th[j] = th[j-1]
                sh[0] = endpoints['s']
                th[0] = endpoints['t']
                current['history_after'] = arrays(framepath / 'history-after.npz', dict(s_history=sh, t_history=th))
                current['history_committed'] = True
                current['counts']['extra'].update(history_copy_elements=8*n, history_copy_bytes=32*n)
            else:
                need(current['status'] in ('BOTH_UPDATE_CAP', 'ROUND_CAP', 'STAGNATION', 'NUMERICAL_BREAKDOWN'), 'Recognized scientific terminal status')
                if current['status'] == 'NUMERICAL_BREAKDOWN':
                    current['partial_costs_not_certified'] = True
                    current['partial_state'] = snapshot(framepath, state)
                result.update(status='STOPPED_RELIABLE_AUXILIARY_SEQUENCE', first_terminal_step=step,
                              first_terminal_status=current['status'], first_terminal_reason=current['reason'])
            io.verify_bundle(bundle, item['manifest_sha256'], step)
            guard(force=True)
            current['failure_stage'] = None
            save(framepath / 'result.json', current)
            result['frames'].append(frame_summary(current, framepath))
            print(json.dumps(dict(step=step, status=current['status'], updates=current['updates'], refinement_rounds=current['refinement_rounds'])), flush=True)
            if not current['history_committed']:
                break
            current = framepath = None
            state = {}
        else:
            result.update(status='COMPLETE_RELIABLE_AUXILIARY_SEQUENCE', passed=True)
        codecheck()
        need(io.load_sequence(INPUTS / 'solver-sequence.json', SEQ_SHA) == sequence, 'Immutable solver sequence')
        for item in sequence['frames']:
            io.verify_bundle(INPUTS / f"frame-{item['step']}/solver-only", item['manifest_sha256'], item['step'])
        guard(force=True)
    except BaseException as exc:
        result.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE', passed=False, error=repr(exc), traceback=traceback.format_exc())
        try:
            save(args.output / 'failure.json', dict(error=repr(exc), traceback=result['traceback'],
                step=None if current is None else current['step'],
                failure_stage=None if current is None else current['failure_stage']))
        except BaseException as sidecar_error:
            result['failure_sidecar_error'] = repr(sidecar_error)
        if current is not None and framepath is not None:
            current.update(status='FAILED_FRAME', error=repr(exc), partial_costs_not_certified=True)
            try:
                if state:
                    if 'partial_state' not in current:
                        current['partial_state'] = snapshot(framepath, state)
                    if 'counts' in state:
                        partial_counts = counts(state['counts'])
                        partial_counts['extra'].update({k: v for k, v in current['counts']['extra'].items() if k.startswith('history_')})
                        current['counts'] = partial_counts
                if not (framepath / 'result.json').exists():
                    save(framepath / 'result.json', current)
                if not result['frames'] or result['frames'][-1]['step'] != current['step']:
                    result['frames'].append(frame_summary(current, framepath))
            except BaseException as capture_error:
                result['partial_capture_error'] = repr(capture_error)
    result['uncompleted_steps'] = [s for s in STEPS if s not in {f['step'] for f in result['frames'] if f['status'] == 'FIRST_ACCEPTED'}]
    result['aggregate'] = {}
    for name, selected in (('all', result['frames']), ('bootstrap', [f for f in result['frames'] if f['step'] <= 1000]),
                           ('evaluation', [f for f in result['frames'] if f['step'] >= 1001])):
        groups = {group: Counter() for group in ('auxiliary', 'charge', 'extra')}
        for frame in selected:
            for group in groups:
                groups[group].update(frame['counts'][group])
        result['aggregate'][name] = dict(counts={k: dict(v) for k, v in groups.items()}, frames=len(selected),
            complete_cost_ledger=all(not f['partial_costs_not_certified'] for f in selected))
    result.update(wall_seconds=time.perf_counter()-START, cpu_seconds=time.process_time()-CPU,
                  sampled_rss_bytes=peak, sampled_output_bytes=outsize,
                  runtime=dict(python=sys.version, numpy=np.__version__, scipy=scipy.__version__))
    save(args.output / 'result.json', result)
    try:
        guard(force=True)
    except BaseException as exc:
        save(args.output / 'final_resource_failure.json', dict(error=repr(exc)))
        return 2
    return 0 if result['passed'] else 3 if result['status'] == 'STOPPED_RELIABLE_AUXILIARY_SEQUENCE' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    for name in ('plan-sha256', 'kernel-sha256', 'driver-sha256'):
        parser.add_argument('--' + name, required=True)
    raise SystemExit(run(parser.parse_args()))
