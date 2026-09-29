"""Tiny exact-build memcpy diagnostic; synthetic prefix only, no scientific call."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

W, H = 40, 25


def need(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def stage(name, label=None):
    print(json.dumps(dict(stage=name, label=label,
          utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          scope='Host diagnostic orchestration, not device performance')),
          file=sys.stderr, flush=True)


def payloads():
    single = np.array([0x13579BDF, 0x2468ACE0], dtype='u4').reshape(1, 1, 2)
    owner = np.arange(W * H, dtype='u4').reshape(H, W)
    entire = np.stack((np.uint32(0xA1000000) | owner,
                       np.uint32(0x5EFFFFFF) ^ owner), axis=2)
    y, x, j = np.indices((H, W, 16), dtype='u4')
    prefix = (1 + 4096 * y + 64 * x + j).astype('f4')
    return (('one-pe', 'run_config', 1, 1, single),
            ('all-pes', 'run_config', W, H, entire),
            ('matrix-prefix16', 'mat_vals_buf', W, H, prefix))


def run_session(build, output, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    runner = None
    operations, records = [], []
    primary = None
    stopped = False
    output.joinpath('raw').mkdir()
    try:
        stage('constructor_begin')
        runner = SdkRuntime(str(build), suppress_simfab_trace=True)
        stage('constructor_end')
        stage('load_begin'); runner.load(); stage('load_end')
        stage('run_begin'); runner.run(); stage('run_end')
        params = dict(streaming=False, data_type=MemcpyDataType.MEMCPY_32BIT,
                      order=MemcpyOrder.COL_MAJOR, nonblock=False)
        for label, symbol_name, width, height, expected in payloads():
            symbol = runner.get_id(symbol_name)
            extent = expected.shape[2]
            sent = expected.ravel(order='F').copy()
            op = dict(operation='h2d', label=label, symbol=symbol_name,
                      x=0, y=0, width=width, height=height, length=extent, complete=False)
            operations.append(op)
            stage('h2d_begin', label)
            runner.memcpy_h2d(symbol, sent, 0, 0, width, height, extent, **params)
            op['complete'] = True
            stage('h2d_end', label)
            received = np.full(extent * width * height, 0xDEADBEEF, dtype='u4').view(expected.dtype)
            op = dict(operation='d2h', label=label, symbol=symbol_name,
                      x=0, y=0, width=width, height=height, length=extent, complete=False)
            operations.append(op)
            complete = False
            try:
                stage('d2h_begin', label)
                runner.memcpy_d2h(received, symbol, 0, 0, width, height, extent, **params)
                complete = True
                op['complete'] = True
                stage('d2h_end', label)
            finally:
                target = output / 'raw' / (label + '.npz')
                actual = received.reshape((height, width, extent), order='F').copy()
                with target.open('xb') as f:
                    np.savez_compressed(f, expected=expected, actual=actual)
                records.append(dict(label=label, path='raw/' + target.name, complete=complete,
                      bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                      exact=np.array_equal(expected, actual)))
            need(np.array_equal(expected, actual), 'Exact control-symbol roundtrip: ' + label)
    except BaseException as exc:
        primary = repr(exc)
        raise
    finally:
        stop_error = None
        if runner is not None:
            try:
                stage('stop_begin'); runner.stop(); stopped = True; stage('stop_end')
            except BaseException as exc:
                stop_error = repr(exc)
        write(output / 'capture.json', dict(operations=operations, records=records,
              primary_error=primary, stop_error=stop_error, runtime_stopped=stopped,
              full_matrix_uploads=0, entrypoint_calls=0))
        if stop_error:
            raise RuntimeError('Diagnostic stop failed: ' + stop_error)
    return dict(status='PASS_CONTROL_SYMBOL_IO_ONLY', runtime_sessions=1,
                entrypoint_calls=0, full_matrix_uploads=0, matrix_prefix_uploads=1, roundtrips=3,
                pe_checks=2001, words_checked=18002,
                numerical_operator_qualified=False, full_solver_executed=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_CONTROL_SYMBOL_IO_ONLY')
    try:
        result = run_session(args.build, args.output)
    except BaseException as exc:
        result['error'] = repr(exc)
    write(args.output / 'result.json', result)
    return 0 if result['status'] == 'PASS_CONTROL_SYMBOL_IO_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
