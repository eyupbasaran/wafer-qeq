"""ABI30: one complete cold CHO105 entry; exhaustive readback, no numerical claim.

Custody structure follows the preserved SDK compensated and ABI27 portable
drivers. Outer supervision supplies the absolute deadline and process timeout.
"""
import argparse
import datetime
import json
from pathlib import Path
import time

import numpy as np
import contract as c


def save_json(path, value):
    with Path(path).open('x', encoding='utf8') as out:
        json.dump(value, out, indent=2, allow_nan=False)


def save_npz(path, values):
    with Path(path).open('xb') as out:
        np.savez_compressed(out, **values)
    return c.identity(c.read(path))


def preflight(build, admission_path, admission_sha, arm, policy):
    c.source_sha(policy)
    c.need(arm == 'sdk', 'Only SDK arm')
    raw = c.read(admission_path)
    c.need(c.identity(raw)['sha256'] == admission_sha, 'Exact fresh CHO105 admission bytes')
    admission = c.check_admission(c.closed_json(raw), policy)
    build = Path(build); c.need(build.is_dir() and not build.is_symlink(), 'Compiled directory')
    actual = {}
    for path in build.rglob('*'):
        c.need(not path.is_symlink(), 'No compiled links')
        if path.is_file():
            actual[path.relative_to(build).as_posix()] = c.identity(c.read(path))
    c.need(actual == admission['build_inventory'] and 36 <= len(actual) <= 256, 'Closed actual CHO105 compiled tree')
    return admission


def run_session(build, inputs, matrix, output, provenance, policy, sdk_loader=None):
    c.source_sha(policy)
    output = Path(output)
    c.need(output.is_dir() and not any(output.iterdir()), 'Fresh empty capture')
    (output/'raw').mkdir()
    capture, records, ops, events = {}, [], [], []
    runner = None; error = stop_error = None; stop_ok = False; audit = {}
    start = time.monotonic()
    counts = dict(constructors=0, loads=0, runs=0, h2d=0, launches=0, d2h=0, stops=0)
    rows, static = c.plan(), c.static_arrays(matrix)

    def call(name, fn, **detail):
        record = dict(operation=name, complete=False, **detail); ops.append(record)
        def event(stage):
            value = dict(stage=stage, operation=name, key=detail.get('key'), symbol=detail.get('symbol'),
                         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), host_elapsed_seconds=time.monotonic()-start)
            events.append(value); print(json.dumps(value), flush=True)
        event('begin'); then = time.monotonic()
        try:
            value = fn(); record['complete'] = True; return value
        except BaseException as exc:
            record['error'] = repr(exc); raise
        finally:
            record['host_seconds'] = time.monotonic()-then; event('end')

    def args(kind):
        return dict(streaming=False, order=Order.COL_MAJOR, nonblock=False,
                    data_type=Type.MEMCPY_16BIT if kind == 'u2' else Type.MEMCPY_32BIT)

    def read(row):
        wire = np.full(c.OWNERS*row['extent'], 0xa5a5a5a5, dtype='<u4')
        complete = False; counts['d2h'] += 1
        try:
            call('d2h', lambda: runner.memcpy_d2h(wire, runner.get_id(row['symbol']), 0, 0, c.W, c.H, row['extent'], **args(row['kind'])), **row)
            complete = True
        finally:
            values = c.decode(wire, row); capture[row['key']] = values
            path = output/'raw'/(row['key']+'.npz')
            pin = save_npz(path, dict(wire_u32=wire, values=values))
            records.append(dict(**row, path='raw/'+path.name, complete=complete, **pin))

    def stage(name):
        for row in rows:
            if row['key'].startswith(name+'_'):
                read(row)

    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType as Type, MemcpyOrder as Order
        else:
            SdkRuntime, Type, Order = sdk_loader()
        counts['constructors'] += 1
        runner = call('constructor', lambda: SdkRuntime(str(build), suppress_simfab_trace=True, simfab_numthreads=5))
        counts['loads'] += 1; call('load', runner.load)
        counts['runs'] += 1; call('run', runner.run)
        stage('initial'); c.check_static(capture, static, 'initial'); c.check_cold(capture)
        # Exactly one method-input transfer. No target/output/matrix H2D, host
        # control state upload, intermediate launch, or numerical host decision.
        name = 'pilot_input_bits'; data = inputs[name]; counts['h2d'] += 1
        call('h2d', lambda: runner.memcpy_h2d(runner.get_id(name), data.ravel(order='F').copy(), 0, 0, c.W, c.H, 6, **args('u4')),
             symbol=name, extent=6, kind='u4', x=0, y=0, width=c.W, height=c.H)
        stage('prepared')
        c.need(np.array_equal(capture['prepared_pilot_input_bits'], data), 'Prepared exact chi/B')
        counts['launches'] += 1
        call('launch', lambda: runner.launch('start', nonblock=False), symbol='start')
        stage('final'); audit = c.check_capture(capture, inputs, matrix)
    except BaseException as exc:
        error = repr(exc)
    finally:
        if runner is not None:
            counts['stops'] += 1
            try:
                call('stop', runner.stop); stop_ok = True
            except BaseException as exc:
                stop_error = repr(exc)
        pin = save_npz(output/'capture.npz', capture)
        complete = len(records) == len(rows) and all(row['complete'] for row in records)
        good = error is None and stop_error is None and stop_ok and complete
        result = dict(status=c.STATUS if good else 'FAIL_CHO105_SELECTIVE_SESSION_ABI30', arm='sdk', accumulation_policy=policy,
                      error=error, stop_error=stop_error, sdk_stop_returned=stop_ok, readback_complete=complete,
                      counters=counts, runtime_sessions_requested=1, input_h2d_only=True, compiler_invocations=0, expected_output_h2d=0,
                      matrix_h2d=0, automatic_retry=False, capture=dict(path='capture.npz', **pin),
                      provenance=provenance, host_seconds=time.monotonic()-start,
                      external_native_custody_required=True, independent_terminal_numerical_clock_audit_required=True,
                      native_execution_proven=False, performance_claimed=False, full_solver_qualified=False,
                      numerical_acceptance=False, H_applications_cap=400, readback_protocol=c.PROTOCOL,
                      full_runtime_matrix_persistence_verified=good and audit.get('full_runtime_matrix_persistence_verified') is True,
                      all_dynamic_initial_terminal_words_preserved=complete,
                      unread_static_tail_bytes_observed=False)
        save_json(output/'capture.json', dict(result=result, records=records, operations=ops, events=events, read_plan=rows,
                  wire_order='COL_MAJOR; reshape(height,width,extent) order F; preserve every raw u32 wire for u16 reads'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('build', 'fixture', 'output', 'admission'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--admission-sha256', required=True)
    parser.add_argument('--arm', choices=('sdk',), required=True)
    parser.add_argument('--accumulation-policy', type=int, choices=(0, 1), required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_CHO105_SELECTIVE_PREFLIGHT_ABI30', runtime_sessions_requested=0,
                  accumulation_policy=args.accumulation_policy)
    try:
        proof = preflight(args.build, args.admission, args.admission_sha256, args.arm, args.accumulation_policy)
        inputs, matrix, manifest = c.load_inputs(args.fixture, args.accumulation_policy)
        c.need(proof['source_inventory'] == manifest['sources'], 'Admission source inventory joins exact candidate')
        result = run_session(args.build, inputs, matrix, args.output, proof, args.accumulation_policy)
    except BaseException as exc:
        result['error'] = repr(exc)
    save_json(args.output/'result.json', result); print(json.dumps(result))
    return 0 if result['status'] == c.STATUS else 2


if __name__ == '__main__':
    raise SystemExit(main())
