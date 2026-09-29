"""One trace-suppressed session; three saved-input checkpoint-scalar calls.

This driver validates transport/lifecycle, not numerical correctness. All native
arithmetic bits are saved before validation; the local independent audit decides
exact arithmetic and checkpoint agreement. No matrix, reference or oracle loads.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import sys
import traceback
import numpy as np

STATUS = 'PASS_NATIVE_CHECKPOINT_SCALAR_PROTOCOL_THREE_CALLS'
SEQUENCE = ('A', 'B', 'A')
PARAMS = dict(nrows=3000, pcols=8, prows=8, local_size=47)
GEOMETRY = dict(nrows=3000, width=8, height=8, local_size=47)
HOST_POISON = np.uint32(0xa5a5a5a5)
DEVICE_POISON = np.uint32(0xdeadbeef)
SPEC = {name: (extent, 'u4') for name, extent in dict(
    run_config=1, input_bits=141, input_echo_bits=141, vector_bits=423,
    local_sum_bits=9, global_sum_bits=9, scalar_bits=8, gate_status=4,
    body_status=12, wrapper_status=12, time_words=6, cumulative_errors=1).items()}
SPEC.update({name: (3, 'f4') for name in ('precheck_result', 'ready_result', 'done_result')})
POISON_FIELDS = ('vector_bits', 'local_sum_bits', 'global_sum_bits', 'scalar_bits', 'gate_status', 'body_status')
BEFORE = ('run_config', 'input_bits') + POISON_FIELDS


def require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf8') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)


def stage(name, field=None, epoch=None):
    print(json.dumps(dict(host_stage=name, field=field, epoch=epoch,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        scope='Host orchestration only, not device timing')), file=sys.stderr, flush=True)


def check_params(params):
    require(type(params) is dict and set(params) == set(PARAMS), 'Exact compiled parameter keys')
    for name, value in params.items():
        require(type(value) in (int, str) and str(value) == str(PARAMS[name]), 'Compiled parameter ' + name)


def to_wire(value):
    require(value.ndim == 3 and value.shape[:2] == (8, 8) and
            value.dtype in (np.dtype('u4'), np.dtype('f4')), 'Wire geometry/type')
    return value.ravel(order='F').copy()


def from_wire(value, extent):
    return value.reshape((8, 8, extent), order='F').copy()


def equal(actual, expected):
    return actual.shape == expected.shape and actual.dtype == expected.dtype and actual.tobytes() == expected.tobytes()


def valid_count(y, x):
    return min(47, max(0, 3000 - 47 * (8*y + x)))


def validate_inputs(value):
    require(value.shape == (8, 8, 141) and value.dtype == np.dtype('u4'), 'Packed q/Hq/chi input ABI')
    for y in range(8):
        for x in range(8):
            count = valid_count(y, x)
            for block in range(3):
                live = value[y, x, 47*block:47*block+count]
                padding = value[y, x, 47*block+count:47*(block+1)]
                exponent = live & np.uint32(0x7f800000)
                mantissa = live & np.uint32(0x007fffff)
                require(np.all(exponent != np.uint32(0x7f800000)), 'Finite input words')
                require(np.all((exponent != 0) | (mantissa == 0)), 'Only normal/zero live inputs')
                require(np.all(padding == 0), 'Exactly positive-zero input padding')


def load_fixture(root):
    root = Path(root)
    meta = json.loads((root / 'manifest.json').read_bytes())
    require(meta['schema'] == 'native3000-checkpoint-scalar-input-v1' and
            meta['status'] == 'PASS_PINNED_CHECKPOINT_SCALAR_INPUT_REPACK', 'Qualified input-only fixture')
    require(meta['geometry'] == GEOMETRY and meta['call_sequence'] == list(SEQUENCE), 'Fixed geometry/call sequence')
    require(meta['native_expected_outputs_included'] is False and
            meta['reference_charges_included'] is False, 'No remote expected/reference arrays')
    require(type(meta['source_pins']) is dict and meta['source_pins'] and all(
        type(name) is str and type(pin) is str and len(pin) == 64 and all(c in '0123456789abcdef' for c in pin)
        for name, pin in meta['source_pins'].items()), 'Saved-input provenance pins')
    archive = root / 'arrays.npz'
    require(sha(archive) == meta['arrays_sha256'] and archive.stat().st_size == meta['arrays_bytes'], 'Frozen input archive identity')
    with np.load(archive, allow_pickle=False) as handle:
        require(len(handle.files) == 2 and set(handle.files) == {'input_A', 'input_B'}, 'Input-only archive closure')
        values = {name: handle[name].copy() for name in handle.files}
    require(type(meta['included_array_names']) is list and
            len(meta['included_array_names']) == 2 and set(meta['included_array_names']) == set(values), 'Declared input closure')
    for name, value in values.items():
        validate_inputs(value)
    return meta, values


def validate_epoch(raw, inputs, epoch):
    require(set(raw) == set(SPEC), 'Complete native observation set')
    for name, (extent, kind) in SPEC.items():
        require(raw[name].shape == (8, 8, extent) and raw[name].dtype == np.dtype(kind), 'Readback ABI ' + name)
    require(equal(raw['input_bits'], inputs) and equal(raw['input_echo_bits'], inputs), 'Unmodified input/echo bits')
    require(equal(raw['run_config'], np.full((8, 8, 1), epoch, dtype='u4')), 'Epoch config unchanged')
    require(not np.any(raw['cumulative_errors']), 'No sticky device errors')
    wrapper = np.broadcast_to(np.array([1, epoch, 2, 0, 0, 0, 1, 1, 1, 1, epoch, epoch], dtype='u4'), (8, 8, 12)).copy()
    wrapper[7, 7, 4:6] = 1
    require(equal(raw['wrapper_status'], wrapper), 'Exactly-once wrapper lifecycle')
    for name, expected in [('precheck_result', [epoch, 1, 0]),
                           ('ready_result', [64, 64*epoch, 0]), ('done_result', [64, 64*epoch, 0])]:
        require(equal(raw[name], np.broadcast_to(np.array(expected, dtype='f4'), (8, 8, 3))), 'Collective receipt ' + name)
    for y in range(8):
        for x in range(8):
            count = valid_count(y, x)
            expected = np.array([1, epoch, 4, 3, 3, count, 1, 9*count, 8, 0, 1, 1], dtype='u4')
            require(equal(raw['body_status'][y, x], expected), 'Exactly-once body stages and masked counts')
            for block in range(9):
                live = raw['vector_bits'][y, x, 47*block:47*block+count]
                padding = raw['vector_bits'][y, x, 47*block+count:47*(block+1)]
                require(np.isfinite(live.view('f4')).all() and not np.any(live == HOST_POISON) and
                        not np.any(live == DEVICE_POISON), 'Finite overwritten live vector words')
                require(np.all(padding == DEVICE_POISON), 'Untouched masked output padding')
    for name in ('local_sum_bits', 'global_sum_bits', 'scalar_bits'):
        value = raw[name]
        require(np.isfinite(value.view('f4')).all() and not np.any(value == HOST_POISON) and
                not np.any(value == DEVICE_POISON), 'Finite overwritten numeric words ' + name)
    for name in ('global_sum_bits', 'scalar_bits', 'gate_status'):
        require(equal(raw[name], np.broadcast_to(raw[name][7, 7], raw[name].shape)), 'Replicated result ' + name)
    gates = raw['gate_status']
    require(np.all(gates[:, :, 0] == 1) and np.all(gates[:, :, 1:] <= 1), 'Valid finite checkpoint flags')
    require(np.array_equal(gates[:, :, 3], gates[:, :, 1] & gates[:, :, 2]), 'Joint gate flag consistency')
    # A native scientific rejection is valid protocol output, not driver failure.
    # Arithmetic and expected decision comparisons belong to the independent audit.
    clocks = raw['time_words']
    require(np.all(clocks <= 65535) and not np.any(clocks[:7]) and not np.any(clocks[7, :7]), 'Root-only 16-bit clock lanes')
    stamp = lambda words: int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)
    start, end = stamp(clocks[7, 7, :3]), stamp(clocks[7, 7, 3:])
    require(0 < start < end < 2**48, 'Causal same-root component interval')
    return dict(epoch=epoch, status='PASS_CHECKPOINT_SCALAR_PROTOCOL_CALL',
                start=start, end=end, cycles=end-start, body_SUM_calls=3,
                wrapper_allreduce_calls=3, total_allreduce_calls=6, native_H_calls=0,
                gate_flags=gates[7, 7].tolist(), independent_exact_bit_audit_required=True,
                metric='Instrumented scalar-tail READY release to DONE gather only; no Hq or comparative timing claim')


def run_session(build, fixture, output, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    output = Path(output)
    rawroot = output / 'raw'
    rawroot.mkdir()
    records, calls, operations = [], [], []
    runner = primary = None
    previous = {}

    def save(label, values, complete):
        path = rawroot / (label + '.npz')
        with path.open('xb') as handle:
            np.savez_compressed(handle, **values)
        records.append(dict(label=label, file='raw/' + path.name, complete=complete,
            bytes=path.stat().st_size, sha256=sha(path),
            arrays={name: dict(shape=list(value.shape), dtype=value.dtype.str, words=value.size)
                    for name, value in values.items()}))

    def params():
        return dict(streaming=False, data_type=MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR, nonblock=False)

    def upload(name, value, epoch):
        require(name in BEFORE, 'Scoped input/output-poison upload')
        stage('h2d_begin', name, epoch)
        operation = dict(operation='h2d', symbol=name, epoch=epoch, status='started')
        operations.append(operation)
        runner.memcpy_h2d(runner.get_id(name), to_wire(value), 0, 0, 8, 8, value.shape[2], **params())
        operation['status'] = 'completed'
        stage('h2d_end', name, epoch)

    def read(name, epoch):
        extent, kind = SPEC[name]
        stage('d2h_begin', name, epoch)
        operation = dict(operation='d2h', symbol=name, epoch=epoch, status='started')
        operations.append(operation)
        wire = np.full(64*extent, HOST_POISON, dtype='u4')
        if kind == 'f4':
            wire = wire.view('f4')
        try:
            runner.memcpy_d2h(wire, runner.get_id(name), 0, 0, 8, 8, extent, **params())
        except BaseException:
            save('failed-read-' + str(len(records)) + '-' + name, {name: from_wire(wire, extent)}, False)
            raise
        operation['status'] = 'completed'
        stage('d2h_end', name, epoch)
        return from_wire(wire, extent)

    def capture(label, names, epoch):
        values = {}
        try:
            for name in names:
                values[name] = read(name, epoch)
        except BaseException:
            save(label + '-partial', values, False)
            raise
        save(label, values, True)
        return values

    try:
        stage('constructor_begin')
        runner = SdkRuntime(str(build), suppress_simfab_trace=True)
        stage('constructor_end'); stage('load_begin'); runner.load(); stage('load_end')
        stage('run_begin'); runner.run(); stage('run_end')
        for epoch, label in enumerate(SEQUENCE, 1):
            prefix = f'epoch-{epoch:02d}'
            inputs = fixture['input_' + label]
            config = np.full((8, 8, 1), epoch, dtype='u4')
            upload('run_config', config, epoch)
            upload('input_bits', inputs, epoch)
            for name in POISON_FIELDS:
                upload(name, np.full((8, 8, SPEC[name][0]), HOST_POISON, dtype='u4'), epoch)
            before = capture(prefix + '-before', BEFORE, epoch)
            require(equal(before['run_config'], config) and equal(before['input_bits'], inputs), 'Prelaunch input/config echoes')
            for name in POISON_FIELDS:
                require(np.all(before[name] == HOST_POISON), 'Prelaunch host poison ' + name)
            stage('entrypoint_begin', 'start', epoch)
            operation = dict(operation='launch', symbol='start', epoch=epoch, status='started')
            operations.append(operation)
            runner.launch('start', nonblock=False)
            operation['status'] = 'completed'
            stage('entrypoint_end', 'start', epoch)
            raw = capture(prefix, SPEC, epoch)
            verdict = validate_epoch(raw, inputs, epoch)
            verdict['input'] = label
            if label in previous:
                for name in ('vector_bits', 'local_sum_bits', 'global_sum_bits', 'scalar_bits', 'gate_status'):
                    require(equal(raw[name], previous[label][name]), 'Repeated exact native bits ' + name)
            previous[label] = {name: raw[name].copy() for name in
                               ('vector_bits', 'local_sum_bits', 'global_sum_bits', 'scalar_bits', 'gate_status')}
            write(output / (prefix + '-validation.json'), verdict)
            calls.append(verdict)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        stop_error = None
        if runner is not None:
            try:
                stage('stop_begin'); runner.stop(); stage('stop_end')
            except BaseException as exc:
                stop_error = exc
        write(output / 'capture.json', dict(records=records, calls=calls, operations=operations,
            error=repr(primary) if primary else None, stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            raise RuntimeError(f'Primary:{primary!r}; stop:{stop_error!r}')
    return dict(status=STATUS, entrypoint_calls=3, call_sequence=list(SEQUENCE), runtime_sessions=1,
        body_SUM_calls=9, total_allreduce_calls=18, native_H_calls=0,
        raw_record_count=len(records), operation_count=len(operations),
        observation_words=sum(entry['words'] for record in records for entry in record['arrays'].values()),
        calls=calls, independent_saved_audit_required=True,
        scope='3000-entry checkpoint scalar tail on saved q/Hq/chi; no native H product, solver, complete checkpoint or comparative timing claim')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('name', 'fixture', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_NATIVE_CHECKPOINT_SCALAR_PROTOCOL')
    try:
        _, fixture = load_fixture(args.fixture)
        check_params(json.loads((args.name / 'out.json').read_bytes())['params'])
        result = run_session(args.name, fixture, args.output)
    except BaseException as exc:
        result.update(error=repr(exc), traceback=traceback.format_exc())
    write(args.output / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == STATUS else 2


if __name__ == '__main__':
    raise SystemExit(main())
