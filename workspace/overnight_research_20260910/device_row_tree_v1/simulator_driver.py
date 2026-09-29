"""Two fixed four-PE row arithmetic epochs; no compiler/timing/scientific solver."""
import argparse, datetime, hashlib, json, sys
from pathlib import Path
import numpy as np
import model

MANIFEST_SHA = 'dfeeab260e882b1aa431fab548a47a1b8072d2092bd6579d6c362e1b139a4259'
PARAMS = dict(width=2, height=2)
POISON = np.uint32(0xdeadbeef)


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def stage(label, field=None):
    print(json.dumps(dict(host_stage=label, field=field,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scope='Orchestration marker only')), file=sys.stderr, flush=True)


def to_wire(array):
    require(array.dtype == np.dtype('u4') and array.ndim == 3 and array.shape[:2] == (2, 2), 'u32 H2D ABI')
    return array.ravel(order='F').copy()


def from_wire(wire, extent):
    require(wire.dtype == np.dtype('u4') and wire.shape == (4*extent,), 'u32 D2H ABI')
    return wire.reshape(2, 2, extent, order='F').copy()


def check_arrays(meta, arrays):
    require(meta['schema'] == 'device-row-tree-fixture-v1' and meta['status'] == 'PASS_OFFLINE_ROW_TREE_FIXTURE', 'Fixture qualification')
    require(meta['geometry'] == model.GEOMETRY and meta['sequence'] == [1, 2], 'Fixed geometry/epochs')
    require(meta['h2d_extents'] == model.H2D and meta['d2h_spec'] == {k: list(v) for k, v in model.D2H.items()}, 'Exact device ABI')
    names = {'input_coefficient_bits', 'input_q_bits', 'expected_products', 'expected_tree_nodes', 'expected_prefix',
        'epoch_1_row_config', 'epoch_2_row_config', 'expected_epoch_1_status', 'expected_epoch_2_status', 'selected_rows', 'source_columns'}
    require(set(arrays) == set(meta['arrays']) == names, 'Exact array inventory')
    for name, a in arrays.items():
        spec = meta['arrays'][name]
        require(list(a.shape) == spec['shape'] and a.dtype == np.dtype(spec['dtype']), 'Array schema: '+name)
    fixed_shapes = dict(input_coefficient_bits=512, input_q_bits=512, expected_products=512,
        expected_tree_nodes=1023, expected_prefix=513, epoch_1_row_config=4, epoch_2_row_config=4,
        expected_epoch_1_status=12, expected_epoch_2_status=12)
    for name, extent in fixed_shapes.items():
        require(arrays[name].dtype == np.dtype('u4') and arrays[name].shape == (2, 2, extent), 'Fixed bit-array ABI: '+name)
    require(arrays['selected_rows'].dtype == np.dtype('i4') and arrays['selected_rows'].shape == (4,), 'Source row ABI')
    rows = arrays['selected_rows'].tolist()
    require(len(set(rows)) == 4 and rows == meta['selected_rows'], 'Four distinct fixed rows')
    require(arrays['source_columns'].dtype == np.dtype('i4') and arrays['source_columns'].shape == (4, 512), 'Column provenance ABI')
    for owner, row in enumerate(rows):
        y, x = divmod(owner, 2)
        cfg = arrays['epoch_1_row_config'][y, x]
        require(cfg.dtype == np.dtype('u4') and cfg.shape == (4,), 'Row config ABI')
        epoch, row_id, n, width = (int(v) for v in cfg)
        require(epoch == 1 and row_id == row, 'Epoch/source row identity')
        expected = model.row_model(arrays['input_coefficient_bits'][y, x], arrays['input_q_bits'][y, x], n, width)
        columns = arrays['source_columns'][owner]
        require(np.all((columns[:n] >= 0) & (columns[:n] < 3000)) and np.all(np.diff(columns[:n]) > 0) and
            np.all(columns[n:] == -1), 'Canonical column provenance')
        for name, values in expected.items():
            require(np.array_equal(arrays['expected_'+name][y, x], values), 'Independent pure model: '+name)
        for epoch in (1, 2):
            require(np.array_equal(arrays[f'epoch_{epoch}_row_config'][y, x], np.asarray([epoch, row, n, width], dtype='u4')), 'Epoch config')
            require(np.array_equal(arrays[f'expected_epoch_{epoch}_status'][y, x], model.expected_status(owner, row, n, width, epoch)), 'Status model')


def load_fixture(manifest, path):
    require(sha(manifest) == MANIFEST_SHA, 'Parent-reviewed fixture SHA')
    meta = json.loads(Path(manifest).read_bytes())
    require(meta['arrays_file'] == 'arrays.npz' and sha(path) == meta['arrays_sha256'] and
        Path(path).stat().st_size == meta['arrays_bytes'], 'Fixture array custody')
    with np.load(path, allow_pickle=False) as z:
        arrays = {name: z[name].copy() for name in z.files}
    check_arrays(meta, arrays)
    return meta, arrays


def validate(raw, meta, arrays, epoch):
    require(set(raw) == set(model.D2H), 'Complete output inventory')
    for name, (extent, _) in model.D2H.items():
        value = raw[name]
        require(value.dtype == np.dtype('u4') and value.shape == (2, 2, extent), 'Output ABI: '+name)
        expected = arrays[f'expected_epoch_{epoch}_status'] if name == 'status' else arrays['expected_'+name]
        require(np.array_equal(value, expected), 'Exact output bits: '+name)
    return dict(status='PASS_DEVICE_ROW_TREE_EPOCH', epoch=epoch, owners=4,
        checked_output_words=8240, active_and_padding_bits_checked=True)


def run_session(build, meta, arrays, output, sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    else:
        SdkRuntime, MemcpyDataType, MemcpyOrder = sdk_loader()
    (output/'raw').mkdir(exist_ok=False)
    records, operations, epochs = [], [], []
    primary = None
    kwargs = dict(streaming=False, data_type=MemcpyDataType.MEMCPY_32BIT, order=MemcpyOrder.COL_MAJOR, nonblock=False)

    def save(label, name, array, complete=True):
        path = output/'raw'/(label+'.npz')
        with path.open('xb') as f:
            np.savez_compressed(f, **{name: array})
        records.append(dict(label=label, symbol=name, file='raw/'+path.name, complete=complete,
            sha256=sha(path), bytes=path.stat().st_size, shape=list(array.shape), dtype=array.dtype.str))

    def upload(name, value, purpose):
        stage('h2d_begin', name)
        operations.append(dict(operation='h2d', symbol=name, purpose=purpose, status='started'))
        runner.memcpy_h2d(runner.get_id(name), to_wire(value), 0, 0, 2, 2, value.shape[2], **kwargs)
        operations[-1]['status'] = 'completed'
        stage('h2d_end', name)

    def download(label, name, extent):
        stage('d2h_begin', label)
        operations.append(dict(operation='d2h', symbol=name, label=label, status='started'))
        wire = np.full(4*extent, 0xa5a5a5a5, dtype='u4')
        try:
            runner.memcpy_d2h(wire, runner.get_id(name), 0, 0, 2, 2, extent, **kwargs)
        except BaseException:
            save(label+'-partial', name, from_wire(wire, extent), False)
            raise
        value = from_wire(wire, extent)
        save(label, name, value)
        operations[-1]['status'] = 'completed'
        stage('d2h_end', label)
        return value

    static = dict(coefficient_bits=arrays['input_coefficient_bits'], q_bits=arrays['input_q_bits'])
    stage('constructor_begin')
    runner = SdkRuntime(str(build), suppress_simfab_trace=True)
    try:
        stage('constructor_end')
        stage('load_begin'); runner.load(); stage('load_end')
        stage('run_begin'); runner.run(); stage('run_end')
        for name, value in static.items():
            upload(name, value, 'static_input')
        for name, value in static.items():
            require(np.array_equal(download('initial-'+name, name, 512), value), 'Initial static echo: '+name)
        for epoch in (1, 2):
            label = f'epoch-{epoch}'
            inputs = dict(static, row_config=arrays[f'epoch_{epoch}_row_config'])
            upload('row_config', inputs['row_config'], 'epoch_input')
            for name, (extent, _) in model.D2H.items():
                upload(name, np.full((2, 2, extent), POISON, dtype='u4'), 'output_poison')
            for name, value in inputs.items():
                require(np.array_equal(download(label+'-'+name+'-before', name, value.shape[2]), value), 'Precall input echo: '+name)
            stage('entrypoint_begin', 'fmain')
            operations.append(dict(operation='launch', symbol='fmain', epoch=epoch, status='started'))
            runner.launch('fmain', nonblock=False)
            operations[-1]['status'] = 'completed'
            stage('entrypoint_end', 'fmain')
            raw = {name: download(label+'-'+name, name, extent) for name, (extent, _) in model.D2H.items()}
            verdict = validate(raw, meta, arrays, epoch)
            write(output/(label+'-validation.json'), verdict)
            epochs.append(verdict)
            for name, value in inputs.items():
                require(np.array_equal(download(label+'-'+name+'-after', name, value.shape[2]), value), 'Postcall input echo: '+name)
        for name, value in static.items():
            require(np.array_equal(download('final-'+name, name, 512), value), 'Final static echo: '+name)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        stop_error = None
        try:
            stage('stop_begin'); runner.stop(); stage('stop_end')
        except BaseException as exc:
            stop_error = exc
        write(output/'capture.json', dict(records=records, operations=operations, epochs=epochs,
            error=repr(primary) if primary else None, stop_error=repr(stop_error) if stop_error else None))
        if stop_error is not None:
            if primary is not None:
                raise RuntimeError(f'{primary!r}; stop error {stop_error!r}') from primary
            raise stop_error
    return dict(status='PASS_DEVICE_ROW_TREE_TWO_EPOCHS', entrypoint_calls=2, owners=4, output_words=16480,
        raw_record_count=len(records), raw_words=sum(int(np.prod(r['shape'])) for r in records),
        operation_count=len(operations), epochs=epochs,
        scope='Four fixed real rows; no native2D, communication, global stopping, fullHq, solver or performance claim')


def main():
    parser = argparse.ArgumentParser()
    for name in ('build', 'fixture', 'arrays', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_DEVICE_ROW_TREE')
    try:
        meta, arrays = load_fixture(args.fixture, args.arrays)
        require(json.loads((args.build/'out.json').read_bytes())['params'] == {k: str(v) for k, v in PARAMS.items()}, 'Exact compiled parameters')
        result = run_session(args.build, meta, arrays, args.output)
    except BaseException as exc:
        result['error'] = repr(exc)
    write(args.output/'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_DEVICE_ROW_TREE_TWO_EPOCHS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
