"""Compact development-only six-symbol capture; never full pilot qualification.

No compiler or matrix upload. The only H2D payload is chi[2]/B[2] per PE.
The blocking start launch contains the resident updates; there are no intervening
host transfers. Numerical/protocol audits run independently after retrieval.
An enclosing process watchdog must bound the session, including SDK stop.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
from pathlib import Path
import sys
import time

import numpy as np

WIDTH, HEIGHT, OWNERS = 50, 30, 1500
INPUT_BYTES = 1228
INPUT_SHA256 = '06d336944888dd92c8b07df64eb955b8163b65736506ece44db9427d3b62679b'
SPEC = {
    'pilot_input_bits': (4, 'u4'), 'pilot_status': (16, 'u4'),
    'pilot_vectors': (8, 'u4'), 'pilot_sums': (24, 'u4'),
    'pilot_scalars': (46, 'u4'),
    'pilot_time': (171, 'u2'),
}
WIRE_POISON = np.uint32(0xa5a5a5a5)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def write_json(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def write_npz(path, arrays):
    with path.open('xb') as stream:
        np.savez_compressed(stream, **arrays)
    return identity(path.read_bytes())


def validate_input(values):
    need(values.shape == (HEIGHT, WIDTH, 4) and values.dtype == np.dtype('u4'), 'Exact chi/B input ABI')
    magnitude = values & np.uint32(0x7fffffff)
    need(bool(np.all((values & np.uint32(0x7f800000)) != np.uint32(0x7f800000))
              and np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000)))),
         'Finite normal-or-zero chi/B values')
    b = values[:, :, 2:]
    need(bool(np.all((b != 0) & ((b & np.uint32(0x80000000)) == 0))), 'Positive B')


def load_input(path):
    raw = path.read_bytes()
    need(identity(raw) == dict(bytes=INPUT_BYTES, sha256=INPUT_SHA256), 'Exact frozen chi/B-only input archive')
    with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
        need(archive.files == ['pilot_input_bits'], 'Closed chi/B-only input payload')
        values = archive['pilot_input_bits'].copy()
    validate_input(values)
    return values


def to_wire(values):
    need(values.ndim == 3 and values.shape[:2] == (HEIGHT, WIDTH) and values.dtype == np.dtype('u4'),
         '32-bit SDK wire input geometry/type')
    return values.ravel(order='F').copy()


def from_wire(wire, extent, kind, width=WIDTH, height=HEIGHT):
    need(wire.shape == (width * height * extent,) and wire.dtype == np.dtype('u4'), 'Widened SDK wire shape/type')
    values = wire.reshape((height, width, extent), order='F').copy()
    if kind == 'u2':
        # SDK MEMCPY_16BIT uses a uint32 host transport element per device u16.
        # Preserve the full widened wire independently before low16 decoding.
        values = (values & np.uint32(65535)).astype('u2')
    else:
        need(kind == 'u4', 'Closed pilot output type')
    return values.reshape((width * height, extent), order='C').copy()


def run_session(build, input_bits, output, sdk_loader=None):
    validate_input(input_bits)
    need(output.is_dir() and not any(output.iterdir()), 'Empty fresh driver output directory')
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    rawroot = output / 'raw'
    rawroot.mkdir()
    runner = None
    primary_error = stop_error = None
    operations, events, records, captured = [], [], [], {}
    started = time.monotonic()
    counters = dict(runtime_constructors_requested=0, load_calls=0, run_calls=0,
                    h2d_calls=0, start_launch_calls=0, d2h_calls=0, stop_calls=0)
    stop_returned = False

    def event(name, field=None):
        row = dict(stage=name, field=field, elapsed_seconds=time.monotonic() - started,
                   utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   scope='host orchestration only; not device performance')
        events.append(row)
        print(json.dumps(row), file=sys.stderr, flush=True)

    def timed(label, action, **details):
        op = dict(operation=label, complete=False, **details)
        operations.append(op)
        tick = time.monotonic()
        event(label + '_begin', details.get('symbol'))
        try:
            value = action()
            op['complete'] = True
            return value
        except BaseException as exc:
            op['error'] = repr(exc)
            raise
        finally:
            op['host_wall_seconds'] = time.monotonic() - tick
            event(label + '_end', details.get('symbol'))

    def params(kind):
        return dict(streaming=False, data_type=MemcpyDataType.MEMCPY_16BIT if kind == 'u2' else MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR, nonblock=False)

    def upload():
        counters['h2d_calls'] += 1
        timed('h2d', lambda: runner.memcpy_h2d(runner.get_id('pilot_input_bits'),
              to_wire(input_bits), 0, 0, WIDTH, HEIGHT, 4, **params('u4')),
              symbol='pilot_input_bits', extent=4, device_type='u32')

    def read_symbol(name):
        extent, kind = SPEC[name]
        x, y, width, height = (49, 29, 1, 1) if name in ('pilot_scalars', 'pilot_time') else (0, 0, WIDTH, HEIGHT)
        wire = np.full(width * height * extent, WIRE_POISON, dtype='u4')
        counters['d2h_calls'] += 1
        completed = False
        try:
            timed('d2h', lambda: runner.memcpy_d2h(wire, runner.get_id(name),
                  x, y, width, height, extent, **params(kind)),
                  symbol=name, extent=extent, device_type='u16' if kind == 'u2' else 'u32')
            completed = True
        finally:
            # Each attempted symbol is retained, even if its transfer failed.
            # Completion flags, never a poison heuristic, determine validity.
            values = from_wire(wire, extent, kind, width, height)
            captured[name] = values
            path = rawroot / (name + '.npz')
            digest = write_npz(path, dict(values=values, wire_u32=wire))
            records.append(dict(symbol=name, complete=completed, region=dict(x=x,y=y,width=width,height=height), path='raw/' + path.name,
                                extent=extent, owner_shape=list(values.shape), dtype=values.dtype.str,
                                widened_wire_shape=list(wire.shape), **digest))

    try:
        counters['runtime_constructors_requested'] += 1
        runner = timed('constructor', lambda: SdkRuntime(str(build), suppress_simfab_trace=True, simfab_numthreads=5))
        counters['load_calls'] += 1
        timed('load', runner.load)
        counters['run_calls'] += 1
        timed('run', runner.run)
        upload()
        counters['start_launch_calls'] += 1
        timed('launch', lambda: runner.launch('start', nonblock=False), symbol='start')
        # No transfer or additional launch occurs between resident updates.
        # Read every terminal field even when the device reports a failure.
        for name in SPEC:
            read_symbol(name)
    except BaseException as exc:
        primary_error = repr(exc)
    finally:
        if runner is not None:
            counters['stop_calls'] += 1
            try:
                timed('stop', runner.stop)
                stop_returned = True
            except BaseException as exc:
                stop_error = repr(exc)
        capture_identity = write_npz(output / 'capture.npz', captured)
        readback_complete = (set(captured) == set(SPEC) and len(records) == 6
                             and all(record['complete'] for record in records))
        expected_input = input_bits.reshape(OWNERS, 4)
        input_echo = (readback_complete and np.array_equal(captured['pilot_input_bits'], expected_input))
        status = 'PASS_COMPACT_DEVELOPMENT_READBACK_ONLY' if (primary_error is None and stop_error is None
                 and stop_returned and readback_complete and input_echo) else 'FAIL_RESIDENT_PILOT_SESSION'
        reasons = (sorted(map(int, np.unique(captured['pilot_status'][:, 6])))
                   if 'pilot_status' in captured else [])
        result = dict(status=status, capture_schema='development-compact-v1', full_capture_qualification_possible=False,
                      omitted_full_diagnostics=['pilot_h_trace', 'nonroot_scalars', 'nonroot_clocks'],
                      primary_error=primary_error, stop_error=stop_error,
                      sdk_stop_returned=stop_returned, readback_complete=readback_complete,
                      input_terminal_echo_exact=bool(input_echo), counters=counters,
                      terminal_reason_values=reasons[:16], distinct_terminal_reasons=len(reasons),
                      runtime_sessions_requested=counters['runtime_constructors_requested'],
                      entrypoint_calls=counters['start_launch_calls'],
                      matrix_h2d_operations=0, compiler_invocations=0, kahan_entrypoint_calls=0,
                      automatic_retry=False, host_roundtrips_between_updates=0,
                      total_session_host_wall_seconds=time.monotonic() - started,
                      capture=dict(path='capture.npz', owner_order='full rectangles: owner=50*y+x; root-only fields: one row for owner1499', **capture_identity),
                      independent_protocol_timing_audit_required=True,
                      independent_numerical_audit_required=True, numerical_correctness_proven=False,
                      full_solver_qualified=False, complete_device_matrix_persistence_verified=False,
                      external_process_custody_required=True)
        write_json(output / 'capture.json', dict(result=result, records=records, operations=operations,
                   host_events=events, specification={n: dict(extent=e, dtype=k) for n, (e, k) in SPEC.items()},
                   wire_order='SDK COL_MAJOR: flatten/reshape (30,50,extent) with order F; owner rows then C order',
                   u16_decoding='low16 of each widened u32 transport element; full original wire retained in raw symbol NPZ',
                   device_execution_scope='Development smoke capture only: one start/two H calls, all-owner input/status/q/r/local-sums; root scalars/time; H traces and nonroot scalar/time checks omitted; no full qualification'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_RESIDENT_PILOT_SESSION', numerical_correctness_proven=False)
    try:
        result = run_session(args.build, load_input(args.input), args.output)
    except BaseException as exc:
        result['error'] = repr(exc)
    write_json(args.output / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_COMPACT_DEVELOPMENT_READBACK_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
