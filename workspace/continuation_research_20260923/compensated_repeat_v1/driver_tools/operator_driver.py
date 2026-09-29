"""Single ordinary checkpoint-q protocol test with compiler-initialized storage.

ZERO matrix H2D operations are permitted. Full initialized ELF coefficient
verification is an independent prelaunch requirement. Prefix device readbacks
do not establish full device-matrix persistence. Numerical references stay local.
"""
import argparse
import datetime
import hashlib
import json
import importlib.util
from pathlib import Path
import sys
import numpy as np
_protocol_path = Path(__file__).resolve().with_name('protocol_validation.py')
_protocol_spec = importlib.util.spec_from_file_location('permutation_protocol_checker', _protocol_path)
_protocol = importlib.util.module_from_spec(_protocol_spec)
_protocol_spec.loader.exec_module(_protocol)
W, H, N = _protocol.W, _protocol.H, _protocol.N
MATRIX, SPEC, SEQUENCE = _protocol.MATRIX, _protocol.SPEC, _protocol.SEQUENCE
validate, need = _protocol.validate, _protocol.need

INPUT_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
MANIFEST_SHA = '475be8aa81bbc6df7f87d79b77a9db906c512492a210745d49a1e8ad50be8424'
PROTOCOL_SHA = '5b672925bb9df379b1e35833dbad34e7a6e45283c477d9b1779cf7e7d3f2ff83'
MATRIX_SOURCE = 'compiled-initializers'
ECHO_SCOPE = 'first_min16_per_symbol_per_PE_initial_and_final'
STATUS = 'PASS_REPEAT_ORDINARY_PROTOCOL_ONLY'
SEQUENCE = ((0, 'q55'), (0, 'q48'), (0, 'q55'))  # Fixed reset-qualification sequence; mode0 only.
POISON = np.uint32(0xa5a5a5a5)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def stage(name, field=None):
    print(json.dumps(dict(stage=name, field=field, utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          scope='host orchestration only')), file=sys.stderr, flush=True)


def to_wire(a):
    need(a.ndim == 3 and a.shape[:2] == (H, W), 'Wire geometry')
    need(a.dtype in (np.dtype('u2'), np.dtype('u4'), np.dtype('f4')), 'Wire dtype')
    if a.dtype == np.dtype('u2'):
        a = a.astype('u4')
    return a.ravel(order='F').copy()


def from_wire(a, extent):
    return a.reshape((H, W, extent), order='F').copy()


def load_fixture(root):
    need(sha(root/'manifest.json') == MANIFEST_SHA, 'Frozen input manifest')
    meta = json.loads((root/'manifest.json').read_text())
    need(meta['status'] == 'PASS_PERMUTED_INPUT_ONLY_ORIGINAL_COORDINATE_AND_WIRE_ROUNDTRIP', 'Qualified input fixture')
    need((meta['n'], meta['nnz'], meta['width'], meta['height']) == (3000, 1259670, 40, 25), 'Frozen geometry')
    need(meta['numerical_outputs_generated'] is False, 'No reference outputs in fixture')
    path = root/'arrays.npz'
    need(sha(path) == INPUT_SHA == meta['array_archive']['sha256'] and path.stat().st_size == 5508605,
         'Frozen input archive')
    with np.load(path, allow_pickle=False) as z:
        need(set(z.files) == {'input_'+name for name in MATRIX} | {'global_rhs_bits'}, 'Closed input inventory')
        arrays = {name: z[name].copy() for name in z.files}
    for name, (extent, kind) in MATRIX.items():
        a = arrays['input_'+name]
        need(a.shape == (H, W, extent) and a.dtype == np.dtype(kind), 'Matrix ABI: '+name)
    need(arrays['global_rhs_bits'].shape == (N, 2) and arrays['global_rhs_bits'].dtype == np.dtype('u4'), 'Vector ABI')
    return arrays


def run_session(build, arrays, output, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    rawroot = output/'raw'; rawroot.mkdir()
    runner = None; primary = None; records = []; operations = []; calls = []

    def save(label, values, complete):
        path = rawroot/(label+'.npz')
        with path.open('xb') as f:
            np.savez_compressed(f, **values)
        records.append(dict(label=label, path='raw/'+path.name, complete=complete,
                            bytes=path.stat().st_size, sha256=sha(path),
                            arrays={n: dict(shape=list(v.shape), dtype=v.dtype.str) for n, v in values.items()}))

    def params(kind):
        return dict(streaming=False, data_type=MemcpyDataType.MEMCPY_16BIT if kind == 'u2' else MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR, nonblock=False)

    def upload(name, values):
        need(name not in MATRIX and name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status'),
             'No matrix upload or native vector bypass in compiled-initializer mode')
        extent, kind = MATRIX[name] if name in MATRIX else SPEC[name]
        need(values.shape == (H, W, extent) and values.dtype == np.dtype(kind), 'Upload exact ABI')
        stage('h2d_begin', name)
        op = dict(operation='h2d', symbol=name, extent=extent, complete=False); operations.append(op)
        runner.memcpy_h2d(runner.get_id(name), to_wire(values), 0, 0, W, H, extent, **params(kind))
        op['complete'] = True; stage('h2d_end', name)

    def read(name, matrix_prefix=False):
        extent, kind = MATRIX[name] if name in MATRIX else SPEC[name]
        need(matrix_prefix == (name in MATRIX), 'Matrix reads must use declared prefix scope')
        if matrix_prefix:
            extent = min(16, extent)
        wire = np.full(W*H*extent, POISON, dtype='u4')
        if kind == 'f4':
            wire = wire.view('f4')
        stage('d2h_begin', name)
        op = dict(operation='d2h', symbol=name, extent=extent, complete=False); operations.append(op)
        try:
            runner.memcpy_d2h(wire, runner.get_id(name), 0, 0, W, H, extent, **params(kind))
        except BaseException:
            save('partial-transfer-'+str(len(operations)), {name: from_wire(wire, extent)}, False)
            raise
        op['complete'] = True; stage('d2h_end', name)
        return from_wire(wire, extent)

    def echo(label):
        values = {}
        try:
            for name, (extent, kind) in MATRIX.items():
                actual = read(name, matrix_prefix=True); values[name] = actual
                expected = arrays['input_'+name][..., :min(16, extent)]
                if kind == 'u2':
                    need(np.array_equal(actual & np.uint32(65535), expected.astype('u4')), 'Matrix prefix echo: '+name)
                else:
                    need(actual.tobytes() == expected.tobytes(), 'Matrix prefix echo: '+name)
        except BaseException:
            save(label+'-partial', values, False); raise
        save(label, values, True)

    try:
        stage('constructor_begin'); runner = SdkRuntime(str(build), suppress_simfab_trace=True); stage('constructor_end')
        stage('load_begin'); runner.load(); stage('load_end')
        stage('run_begin'); runner.run(); stage('run_end')
        # Matrix storage is initialized from authenticated compiled ELF sections.
        # No host-to-device matrix operation is issued or silently skipped.
        echo('initial-matrix-prefix')
        for epoch, (mode, label) in enumerate(SEQUENCE, 1):
            config = np.broadcast_to(np.array([epoch, mode], dtype='u4'), (H, W, 2)).copy()
            vector = arrays['global_rhs_bits'][epoch-1]
            row = vector.reshape(H, W, 3).copy()
            upload('run_config', config); upload('row_input_bits', row)
            for name in ('q_column_bits', 'output_bits', 'native_status'):
                upload(name, np.full((H, W, SPEC[name][0]), POISON, dtype='u4'))
            before = {name: read(name) for name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status')}
            save(f'input-{epoch}', before, True)
            need(before['run_config'].tobytes() == config.tobytes(), 'Configuration echo')
            need(before['row_input_bits'].tobytes() == row.tobytes(), 'Row input echo')
            for name in ('q_column_bits', 'output_bits', 'native_status'):
                need(np.all(before[name] == POISON), 'Output/status poison echo: '+name)
            op = dict(operation='launch', symbol='start', epoch=epoch, mode=mode, complete=False); operations.append(op)
            stage('start_begin', epoch); runner.launch('start', nonblock=False); op['complete'] = True; stage('start_end', epoch)
            snapshot = {}
            try:
                for name in SPEC:
                    snapshot[name] = read(name)
            except BaseException:
                save(f'call-{epoch}-partial', snapshot, False); raise
            save(f'call-{epoch}', snapshot, True)
            verdict = validate(snapshot, vector, arrays['input_local_nnz'], epoch)
            calls.append(verdict); write(output/f'call-{epoch}-protocol.json', verdict)
        echo('final-matrix-prefix')
    except BaseException as exc:
        primary = exc; raise
    finally:
        stop_error = None
        if runner is not None:
            try:
                stage('stop_begin'); runner.stop(); stage('stop_end')
            except BaseException as exc:
                stop_error = repr(exc)
        write(output/'capture.json', dict(records=records, operations=operations, calls=calls,
              primary_error=repr(primary) if primary else None, stop_error=stop_error,
              matrix_source=MATRIX_SOURCE, matrix_echo_scope=ECHO_SCOPE,
              matrix_h2d_operations=0, kahan_entrypoint_calls=0,
              complete_device_matrix_persistence_verified=False))
        if stop_error:
            raise RuntimeError('Runtime stop failed: '+stop_error) from primary
    return dict(status=STATUS, entrypoint_calls=3, runtime_sessions=1, numerical_audit_required=True,
                full_solver_executed=False, calls=calls, matrix_source=MATRIX_SOURCE, matrix_echo_scope=ECHO_SCOPE,
                matrix_h2d_operations=0, kahan_entrypoint_calls=0,
                complete_device_matrix_persistence_verified=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_PERMUTED_ORDINARY_CHI_SESSION', complete_device_matrix_persistence_verified=False)
    try:
        need(sha(_protocol_path) == PROTOCOL_SHA, 'Unchanged authenticated protocol checker')
        result = run_session(args.build, load_fixture(args.fixture), args.output)
    except BaseException as exc:
        result['error'] = repr(exc)
    write(args.output/'result.json', result)
    return 0 if result['status'] == STATUS else 2


if __name__ == '__main__':
    raise SystemExit(main())
