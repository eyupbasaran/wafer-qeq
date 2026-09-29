"""One ABI4 L3 resident diagnostic SDK session with terminal pilot/native readbacks.

Preflight binds a full, non-stub candidate and exact retrieved compiled bytes.
No compiler or matrix upload. The only H2D payload is chi[3]/B[3] per PE.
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
from pathlib import Path, PurePosixPath
import re
import sys
import time

import numpy as np

WIDTH, HEIGHT, OWNERS = 40, 25, 1000
INPUT_BYTES = 1426
INPUT_SHA256 = 'f6d63373e7b241afbedd86d0280a36d39798b89ec034110c718308350891c398'
CANDIDATE_SHA256 = '2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
PILOT_SPEC = {'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'), 'pilot_vectors': (12, 'u4'), 'pilot_scalars': (12, 'u4'), 'pilot_snapshots': (9, 'u4'), 'pilot_time': (6, 'u2')}
NATIVE_SPEC = {'run_config': (2, 'u4'), 'row_input_bits': (3, 'u4'), 'x_tx_buf': (3, 'u4'), 'y_local_buf': (3, 'u4'), 'q_column_bits': (75, 'u4'), 'output_bits': (3, 'u4'), 'native_status': (24, 'u4'), 'body_status': (4, 'u4'), 'wrapper_status': (12, 'u4'), 'time_words': (6, 'u4'), 'cumulative_errors': (1, 'u4'), 'precheck_result': (3, 'u4'), 'ready_result': (3, 'u4'), 'done_result': (3, 'u4'), 'transpose_status': (12, 'u4'), 'transpose_init_result': (3, 'u4'), 'transpose_phase_results': (9, 'u4'), 'transpose_received': (4, 'u4'), 'q_ready_result': (3, 'u4'), 'q_ready_time_words': (3, 'u4'), 'q_ready_clock_status': (1, 'u4'), 'local_nnz': (1, 'u2')}
SPEC = dict(PILOT_SPEC, **NATIVE_SPEC)
PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
    max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120)
MATRIX_SHA256 = '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
PERMUTATION_SHA256 = '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
SIMFAB_THREADS = 5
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


def digest_argument(value):
    need(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), 'Lowercase SHA256 required')
    return value


def regular(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular local file required: ' + str(path))
    return path


def file_identity(path):
    path = regular(path)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024**2), b''):
            digest.update(chunk)
    return dict(bytes=path.stat().st_size, sha256=digest.hexdigest())


def bounded_json(path, expected_sha, limit):
    path = regular(path)
    need(path.stat().st_size <= limit, 'JSON size bound')
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == digest_argument(expected_sha), 'Pinned JSON hash mismatch: ' + str(path))
    return json.loads(raw), identity(raw)


def check_candidate(manifest):
    need(manifest['schema']=='resident-compensated-L3-three-H-snapshot-source-v1','ABI4 source schema')
    need(manifest['geometry']==dict(pcols=40,prows=25,participants=1000,n=3000,lanes_per_owner=3),'Full geometry')
    need(manifest['source_matrix_sha256']==MATRIX_SHA256 and manifest['permutation_sha256']==PERMUTATION_SHA256,'Frame997 identity')
    need(manifest['abi_version']==4 and manifest['max_h_epochs']==3 and manifest['external_starts_max']==1,'One start/three H ABI4')
    need(manifest['physical_H_sequence']==[0,0,0] and manifest['logical_H_sequence']==[0,1,0],'Physical/logical mode distinction')
    need(manifest['complete_reason']==5 and manifest['not_exercised_reason']==1,'Diagnostic versus accepted branch')
    expected={n:dict(elements=e,element_type='u16' if k=='u2' else 'u32',bytes=e*np.dtype(k).itemsize) for n,(e,k) in PILOT_SPEC.items()}
    need(manifest['abi']['exports']==expected,'Exact six pilot exports')
    need(len(manifest['sources'])==1009 and sum(n.startswith('matrix/') for n in manifest['sources'])==1000,'All real matrix initializers')
    need(manifest['all1000_matrix_initializers_byte_identical'] and manifest['native_compensated_operator_byte_identical'],'Frozen matrix/operator')

def safe_relative(name):
    need(isinstance(name, str) and '\\' not in name and ':' not in name, 'POSIX relative receipt path')
    path = PurePosixPath(name)
    need(not path.is_absolute() and str(path) == name and all(p not in ('.', '..') for p in path.parts),
         'Canonical relative receipt path')
    return path


def verify_build(build, receipt):
    build = Path(build)
    need(build.is_dir() and not build.is_symlink(), 'Regular build directory required')
    expected = {}
    for name, pin in receipt['files'].items():
        rel = safe_relative(name)
        if rel.parts and rel.parts[0] == 'build':
            need(len(rel.parts) > 1, 'Compiled file below build directory')
            need(set(pin) == {'bytes', 'sha256'} and type(pin['bytes']) is int and pin['bytes'] >= 0,
                 'Exact compiled-file identity schema')
            digest_argument(pin['sha256'])
            expected[PurePosixPath(*rel.parts[1:]).as_posix()] = pin
    need(1001 <= len(expected) < 5000 and sum(p['bytes'] for p in expected.values()) < 512 * 1024**2,
         'Bounded full compiled inventory')
    actual = {}
    for path in build.rglob('*'):
        need(not path.is_symlink(), 'No links in compiled build')
        if path.is_file():
            actual[path.relative_to(build).as_posix()] = path
        else:
            need(path.is_dir(), 'Only files and directories in compiled build')
    need(set(actual) == set(expected), 'Exact compiled build inventory required')
    for name, path in actual.items():
        need(file_identity(path) == expected[name], 'Compiled file hash/size mismatch: ' + name)
    need('out.json' in actual, 'Compiler geometry metadata required')
    metadata = json.loads(actual['out.json'].read_text())
    need(set(metadata['params']) == set(PARAMS) and
         {key: int(value) for key, value in metadata['params'].items()} == PARAMS, 'Compiled geometry mismatch')
    return dict(file_count=len(expected), total_bytes=sum(p['bytes'] for p in expected.values()),
                exact_inventory_verified=True, independent_elf_qualification_required=True)


def preflight(build, candidate_manifest, expected_candidate_sha256, compile_receipt, expected_receipt_sha256):
    candidate, candidate_id = bounded_json(candidate_manifest, expected_candidate_sha256, 16 * 1024**2)
    check_candidate(candidate)  # Reject stubs before inspecting a build or importing the SDK.
    receipt, receipt_id = bounded_json(compile_receipt, expected_receipt_sha256, 4 * 1024**2)
    need(candidate_id['sha256']==CANDIDATE_SHA256,'Exact ABI4 candidate pin')
    need(type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile receipt')
    need(receipt['files']['candidate-manifest.json']==candidate_id,'Receipt candidate binding')
    need({n[7:]:p for n,p in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'Receipt source inventory')
    build_id = verify_build(build, receipt)
    return dict(candidate_manifest=candidate_id, compile_receipt=receipt_id, compiled_build=build_id,
                full_nonstub_manifest_verified=True, problem='represented frame997 H32/chi32',
                runtime_custody_independently_verified=False)


def validate_input(values):
    need(values.shape == (HEIGHT, WIDTH, 6) and values.dtype == np.dtype('u4'), 'Exact chi/B input ABI')
    magnitude = values & np.uint32(0x7fffffff)
    need(bool(np.all((values & np.uint32(0x7f800000)) != np.uint32(0x7f800000))
              and np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000)))),
         'Finite normal-or-zero chi/B values')
    b = values[:, :, 3:]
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


def from_wire(wire, extent, kind):
    need(wire.shape == (OWNERS * extent,) and wire.dtype == np.dtype('u4'), 'Widened SDK wire shape/type')
    values = wire.reshape((HEIGHT, WIDTH, extent), order='F').copy()
    if kind == 'u2':
        # SDK MEMCPY_16BIT uses a uint32 host transport element per device u16.
        # Preserve the full widened wire independently before low16 decoding.
        values = (values & np.uint32(65535)).astype('u2')
    else:
        need(kind == 'u4', 'Closed pilot output type')
    return values.reshape((OWNERS, extent), order='C').copy()


def run_session(build, input_bits, output, provenance, sdk_loader=None):
    validate_input(input_bits)
    need(output.is_dir() and not any(output.iterdir()), 'Empty fresh driver output directory')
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
              to_wire(input_bits), 0, 0, WIDTH, HEIGHT, 6, **params('u4')),
              symbol='pilot_input_bits', extent=6, device_type='u32')

    def read_symbol(name):
        extent, kind = SPEC[name]
        wire = np.full(OWNERS * extent, WIRE_POISON, dtype='u4')
        counters['d2h_calls'] += 1
        completed = False
        try:
            timed('d2h', lambda: runner.memcpy_d2h(wire, runner.get_id(name),
                  0, 0, WIDTH, HEIGHT, extent, **params(kind)),
                  symbol=name, extent=extent, device_type='u16' if kind == 'u2' else 'u32')
            completed = True
        finally:
            # Each attempted symbol is retained, even if its transfer failed.
            # Completion flags, never a poison heuristic, determine validity.
            values = from_wire(wire, extent, kind)
            captured[name] = values
            path = rawroot / (name + '.npz')
            digest = write_npz(path, dict(values=values, wire_u32=wire))
            records.append(dict(symbol=name, complete=completed, path='raw/' + path.name,
                                extent=extent, owner_shape=list(values.shape), dtype=values.dtype.str,
                                widened_wire_shape=list(wire.shape), **digest))

    try:
        if sdk_loader is None:
            from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
        else:
            SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
        counters['runtime_constructors_requested'] += 1
        runner = timed('constructor', lambda: SdkRuntime(str(build), suppress_simfab_trace=True, simfab_numthreads=SIMFAB_THREADS))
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
        readback_complete = (set(captured) == set(SPEC) and len(records) == len(SPEC)
                             and all(record['complete'] for record in records))
        expected_input = input_bits.reshape(OWNERS, 6)
        input_echo = (readback_complete and np.array_equal(captured['pilot_input_bits'], expected_input))
        status = 'PASS_TERMINAL_READBACK_ONLY' if (primary_error is None and stop_error is None
                 and stop_returned and readback_complete and input_echo) else 'FAIL_CHECKPOINT_PROBE_SESSION'
        reasons = (sorted(map(int, np.unique(captured['pilot_status'][:, 6])))
                   if 'pilot_status' in captured else [])
        result = dict(status=status, primary_error=primary_error, stop_error=stop_error,
                      sdk_stop_returned=stop_returned, readback_complete=readback_complete,
                      input_terminal_echo_exact=bool(input_echo), counters=counters,
                      terminal_reason_values=reasons[:16], distinct_terminal_reasons=len(reasons),
                      runtime_sessions_requested=counters['runtime_constructors_requested'],
                      entrypoint_calls=counters['start_launch_calls'],
                      matrix_h2d_operations=0, compiler_invocations=0, kahan_entrypoint_calls=0,
                      automatic_retry=False, host_roundtrips_between_updates=0,
                      total_session_host_wall_seconds=time.monotonic() - started,
                      capture=dict(path='capture.npz', owner_order='owner=40*y+x', **capture_identity),
                      independent_protocol_timing_audit_required=True,
                      independent_numerical_audit_required=True, numerical_correctness_proven=False,
                      full_solver_qualified=False, complete_device_matrix_persistence_verified=False,
                      external_process_custody_required=True, provenance=provenance,
                      simfab_numthreads=SIMFAB_THREADS, exported_entrypoint='start',
                      root=dict(owner=999, x=39, y=24), device_timing_qualified=False)
        write_json(output / 'capture.json', dict(result=result, records=records, operations=operations,
                   host_events=events, specification={n: dict(extent=e, dtype=k) for n, (e, k) in SPEC.items()},
                   wire_order='SDK COL_MAJOR: flatten/reshape (25,40,extent) with order F; owner rows then C order',
                   u16_decoding='low16 of each widened u32 transport element; full original wire retained in raw symbol NPZ',
                   device_execution_scope='One exported start invokes pilot_start; at most three H epochs in the separate one-update checkpoint/restart probe. Terminal readback alone does not qualify acceptance',
                   timestamp_scope='Root owner999=(39,24); u16 words0:3 start,3:6 terminal. Raw only; independent scope and wrap audit required'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-manifest', type=Path, required=True)
    parser.add_argument('--expected-candidate-sha256', required=True)
    parser.add_argument('--compile-receipt', type=Path, required=True)
    parser.add_argument('--expected-receipt-sha256', required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_CHECKPOINT_PROBE_PREFLIGHT', numerical_correctness_proven=False,
                  runtime_sessions_requested=0, compiler_invocations=0, full_solver_qualified=False)
    try:
        provenance = preflight(args.build, args.candidate_manifest, args.expected_candidate_sha256,
                               args.compile_receipt, args.expected_receipt_sha256)
        result = run_session(args.build, load_input(args.input), args.output, provenance)
    except BaseException as exc:
        result['error'] = repr(exc)
    write_json(args.output / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_TERMINAL_READBACK_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
