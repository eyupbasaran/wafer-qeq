"""Read static initialized data first, then verify ordinary host mutability."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import numpy as np


def need(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def stage(value, field=None):
    print(json.dumps(dict(stage=value, field=field,
          utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          scope='Host orchestration only')), file=sys.stderr, flush=True)


def arrays(fixture, written=False):
    prefix = 'written_' if written else ''
    bits = np.array([tile[prefix + 'f32_bits'] for tile in fixture['tiles']], dtype='u4').reshape(1, 2, 4)
    integers = np.array([tile[prefix + 'u16'] for tile in fixture['tiles']], dtype='u2').reshape(1, 2, 6)
    return dict(initialized_f32=bits.view('f4'), initialized_u16=integers)


def run_session(build, fixture, output, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    need(fixture['schema'] == 'public-csl-static-initialization-smoke-v1', 'Exact fixture schema')
    initial, rewritten = arrays(fixture), arrays(fixture, True)
    runner = None
    records, operations = [], []
    primary = None
    output.joinpath('raw').mkdir()

    def params(value):
        return dict(streaming=False, nonblock=False, order=MemcpyOrder.COL_MAJOR,
                    data_type=MemcpyDataType.MEMCPY_16BIT if value.dtype == np.dtype('u2') else MemcpyDataType.MEMCPY_32BIT)

    def read_all(label, expected):
        for name, value in expected.items():
            extent = value.shape[2]
            wire = np.full(2 * extent, 0xa5a5a5a5, dtype='u4')
            if value.dtype == np.dtype('f4'):
                wire = wire.view('f4')
            complete = False
            op = dict(operation='d2h', stage=label, symbol=name, complete=False)
            operations.append(op)
            try:
                stage('d2h_begin', label + ':' + name)
                runner.memcpy_d2h(wire, runner.get_id(name), 0, 0, 2, 1, extent, **params(value))
                complete = True; op['complete'] = True
                stage('d2h_end', label + ':' + name)
            finally:
                actual = wire.reshape(1, 2, extent, order='F').copy()
                if value.dtype == np.dtype('u2'):
                    exact = np.array_equal(actual & np.uint32(65535), value.astype('u4'))
                else:
                    exact = actual.view('u4').tobytes() == value.view('u4').tobytes()
                path = output / 'raw' / (label + '-' + name + '.npz')
                with path.open('xb') as f:
                    np.savez_compressed(f, actual=actual, expected=value)
                records.append(dict(path='raw/' + path.name, complete=complete, exact=exact,
                     bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            need(exact, 'Exact initial/mutable bits: ' + label + ':' + name)

    try:
        stage('constructor_begin'); runner = SdkRuntime(str(build), suppress_simfab_trace=True); stage('constructor_end')
        stage('load_begin'); runner.load(); stage('load_end')
        stage('run_begin'); runner.run(); stage('run_end')
        # No H2D command precedes these initial readbacks.
        read_all('initial', initial)
        for name, value in rewritten.items():
            wire = value.astype('u4') if value.dtype == np.dtype('u2') else value
            op = dict(operation='h2d', stage='mutate', symbol=name, complete=False)
            operations.append(op)
            stage('h2d_begin', name)
            runner.memcpy_h2d(runner.get_id(name), wire.ravel(order='F').copy(),
                              0, 0, 2, 1, value.shape[2], **params(value))
            op['complete'] = True; stage('h2d_end', name)
        read_all('rewritten', rewritten)
    except BaseException as exc:
        primary = repr(exc)
        raise
    finally:
        stop_error = None
        if runner is not None:
            try:
                stage('stop_begin'); runner.stop(); stage('stop_end')
            except BaseException as exc:
                stop_error = repr(exc)
        write(output / 'capture.json', dict(records=records, operations=operations,
              primary_error=primary, stop_error=stop_error, entrypoint_calls=0))
        if stop_error:
            raise RuntimeError('Runtime stop failed: ' + stop_error)
    return dict(status='PASS_PUBLIC_CSL_STATIC_INITIALIZATION_AND_MUTABILITY',
                runtime_sessions=1, entrypoint_calls=0, initial_h2d_commands=0,
                initial_words_checked=20, rewritten_words_checked=20,
                scientific_operator_qualified=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_STATIC_INITIALIZATION_SMOKE')
    try:
        result = run_session(args.build, json.loads(args.fixture.read_text()), args.output)
    except BaseException as exc:
        result['error'] = repr(exc)
    write(args.output / 'result.json', result)
    return 0 if result['status'] == 'PASS_PUBLIC_CSL_STATIC_INITIALIZATION_AND_MUTABILITY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
