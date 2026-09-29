"""Build a fresh host-only input qualification, never a runtime launch package."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np
import scipy

import adapter
import fixture
import upstream

HERE = Path(__file__).resolve().parent
SOURCE_NAMES = ('fixture.py', 'adapter.py', 'upstream.py', 'qualify_inputs.py',
                'test_fixture.py', 'test_adapter.py', 'test_upstream.py',
                'test_qualification.py', 'CONTRACT.md', 'DATASET_READINESS.md')


def qualified_arrays():
    """Authenticate and qualify in memory; no output directory is created."""
    arrays, selection = fixture.load_fixture()
    functions = upstream.load_upstream(HERE / 'vendor-v1')
    payload = adapter.build_matrix_payload(*(arrays[k] for k in fixture.MATRIX_FIELDS),
                                          width=fixture.WIDTH, height=fixture.HEIGHT,
                                          upstream=functions)
    info = payload['matrix_info']
    archive = {name: info[name] for name in adapter.MATRIX_ARRAYS}
    archive.update({'wire_' + name: value for name, value in payload['wire'].items()})
    # Reconstruct coefficients from actual decoded transport words, not the
    # canonical H copy. Retain coordinate/FP32 identity checks before arithmetic.
    decoded = dict(payload)
    decoded['matrix_info'] = dict(info)
    for name in adapter.MATRIX_ARRAYS:
        decoded['matrix_info'][name] = adapter.wire_decode(
            payload['wire'][name], fixture.HEIGHT, fixture.WIDTH,
            info[name].shape[2], info[name].dtype, functions)
    converted = adapter.ell_to_sparse(*(arrays[k] for k in fixture.MATRIX_FIELDS))
    adapter.validate_matrix_payload(decoded, converted)
    dense_decoded = np.zeros_like(arrays['dense_h'])
    block_rows, block_cols = payload['stats']['block_rows'], payload['stats']['block_columns']
    decoded_info = decoded['matrix_info']
    for py in range(fixture.HEIGHT):
        for px in range(fixture.WIDTH):
            nc = int(decoded_info['local_nnz_cols'][py, px, 0])
            for ci in range(nc):
                col = px * block_cols + int(decoded_info['mat_col_idx_buf'][py, px, ci])
                start = int(decoded_info['mat_col_loc_buf'][py, px, ci])
                count = int(decoded_info['mat_col_len_buf'][py, px, ci])
                for k in range(start, start + count):
                    ri = int(decoded_info['mat_rows_buf'][py, px, k])
                    row = py * block_rows + int(decoded_info['y_rows_init_buf'][py, px, ri])
                    dense_decoded[row, col] = decoded_info['mat_vals_buf'][py, px, k]
    adapter.bits_equal(dense_decoded, arrays['dense_h'], 'Decoded dense H')
    cases = []
    for case in selection['cases']:
        label = case['label']
        p, ap = arrays[label + '_p'], arrays[label + '_parent_ap']
        packed_x = adapter.pack_x(p, fixture.WIDTH, fixture.HEIGHT, functions)
        packed_y = adapter.pack_y(ap, fixture.WIDTH, fixture.HEIGHT, functions)
        for kind, packed in (('x', packed_x), ('parent_y', packed_y)):
            for rhs in range(2):
                wire = adapter.wire_encode(packed[..., rhs], functions)
                back = adapter.wire_decode(wire, fixture.HEIGHT, fixture.WIDTH,
                                           packed.shape[2], np.float32, functions)
                adapter.bits_equal(back, packed[..., rhs], label + ' wire ' + kind)
                archive[f'{label}_{kind}_rhs{rhs}_wire'] = wire
            archive[label + '_' + kind + '_hwl'] = packed
        restored_p = adapter.unpack_x(packed_x, fixture.N, fixture.WIDTH, fixture.HEIGHT, functions)
        restored_ap = adapter.unpack_y(packed_y, fixture.N, fixture.WIDTH, fixture.HEIGHT, functions)
        adapter.bits_equal(restored_p, p, label + ' input round trip')
        adapter.bits_equal(restored_ap, ap, label + ' output layout round trip')
        ref, scale = fixture.fp64_product(dense_decoded, restored_p)
        adapter.bits_equal(ref, arrays[label + '_fp64_ap'], label + ' decoded FP64 reference')
        adapter.bits_equal(scale, arrays[label + '_sum_abs_terms'], label + ' decoded absolute terms')
        cases.append({'label': label, 'input_and_parent_output_layouts_bitwise_preserved': True,
                      'decoded_matrix_fp64_reference_matches': True,
                      'parent_y_is_historical_layout_test_only': True,
                      'sdk_result_observed': False})
    ownership = adapter.ownership_plan(fixture.N, fixture.WIDTH, fixture.HEIGHT, 1)
    moved_x = sum(row['pcg']['rank'] != row['sdk_x']['rank'] for row in ownership['rows'])
    moved_y = sum(row['pcg']['rank'] != row['sdk_y']['rank'] for row in ownership['rows'])
    local_in, local_out = packed_x.shape[2], packed_y.shape[2]
    memory = functions['memory_per_pe'](info['max_local_nnz'], info['max_local_nnz_cols'],
                                      info['max_local_nnz_rows'], local_in, local_out)
    empty = np.argwhere(info['local_nnz'][..., 0] == 0).tolist()
    report = {
        'schema': 'qeq-sdk-spmv-input-qualification-v1',
        'status': 'host-inputs-qualified-device-gates-open',
        'scope': 'Offline source, matrix representation, vector layout and oracle-input qualification only.',
        'upstream': {'ref': 'refs/heads/rel-sdk-2.10.0', 'commit': upstream.COMMIT,
                     'manifest_sha256': upstream.MANIFEST_SHA256, 'vendor_modified': False},
        'selection': selection, 'matrix': payload['stats'], 'matrix_validation': payload['validation'],
        'cases': cases,
        'ownership': dict(ownership, different_input_owner_rows=moved_x,
                          different_output_owner_rows=moved_y,
                          different_input_owner_fp32_values_for_two_rhs=2 * moved_x,
                          count_meaning='Logical values changing PE owner; excludes routes, hops, protocol and padding. Not measured traffic or cycles.'),
        'source_array_memory_model': {
            'bytes_per_pe_single_rhs_kernel': int(memory), 'local_input_length': local_in,
            'local_output_length': local_out, 'max_local_nnz': int(info['max_local_nnz']),
            'max_local_nnz_cols': int(info['max_local_nnz_cols']),
            'max_local_nnz_rows': int(info['max_local_nnz_rows']),
            'caveat': 'Official listed-array model only; not code/stack/ELF fit or combined two-RHS PCG working set.'},
        'empty_matrix_blocks_yx': empty,
        'open_device_gates': [
            'Qualify official reverse u16 index traversal and empty-block behavior; source concern is not an observed runtime failure.',
            'Prespecify an accumulation-order-aware numerical acceptance bound; host bit parity is not an SDK output requirement.',
            'Qualify repeated-call state reset and two sequential RHS operations, including exact inactive-RHS zero.',
            'Implement and measure device-resident PCG-input redistribution separately from native kernel time.',
            'Freeze matched checking/timing boundaries and qualify compiled memory before any timing comparison.',
        ],
        'new_solver_or_device_execution': False, 'performance_result': None,
        'environment': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__},
    }
    return arrays, archive, report


def npz_bytes(arrays):
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **arrays)
    return buffer.getvalue()


def source_snapshot():
    result = {}
    for name in SOURCE_NAMES:
        source = HERE / name
        if source.is_symlink() or not source.is_file():
            raise ValueError('Invalid qualification source: ' + name)
        result[name] = source.read_bytes()
    return result


def write_qualification(output):
    """Refuse any existing namespace; prevalidate all content before creation.

    If a later local write fails, preserve the partial directory and propagate
    failure. A missing qualification.json never counts as a completed result.
    """
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Qualification namespace already exists: ' + str(output))
    if not output.parent.is_dir():
        raise ValueError('Output parent must already exist')
    sources = source_snapshot()
    arrays, packed, report = qualified_arrays()
    files = {'fixture.npz': npz_bytes(arrays), 'sdk_input_payload.npz': npz_bytes(packed)}
    if source_snapshot() != sources:
        raise ValueError('Qualification sources changed during validation')
    report['local_sources'] = {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                                     'snapshot': 'sources/' + name}
                               for name, data in sources.items()}
    report['artifacts'] = {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                           for name, data in files.items()}
    output.mkdir(exist_ok=False)
    (output / 'sources').mkdir(exist_ok=False)
    files.update({'sources/' + name: data for name, data in sources.items()})
    for name, data in files.items():
        with (output / name).open('xb') as stream:
            stream.write(data)
        if (output / name).read_bytes() != data:
            raise OSError('Written artifact verification failed: ' + name)
    report_bytes = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode('utf-8')
    with (output / 'qualification.json').open('xb') as stream:
        stream.write(report_bytes)
    if (output / 'qualification.json').read_bytes() != report_bytes:
        raise OSError('Written report verification failed')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Fresh local directory; no overwrite')
    args = parser.parse_args()
    result = write_qualification(args.output)
    print(json.dumps({'status': result['status'], 'output': str(args.output.resolve()),
                      'stored_entries': result['matrix']['stored_entries'],
                      'different_input_owner_rows': result['ownership']['different_input_owner_rows'],
                      'empty_matrix_blocks_yx': result['empty_matrix_blocks_yx'],
                      'performance_result': None}, indent=2))
