# Fresh 50x30 L2 integration; the preserved predecessor is unchanged.
"""Independent LOCAL numerical/trace audit of one complete resident pilot capture.

This never launches SDK, a compiler, runtime, SSH, or a solver. A supplied
receipt string is provenance, not a verified custody claim. Run the actual
audit under the existing bounded local_once launcher; outputs are exclusive.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import zipfile
import numpy as np

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
SOURCE_TREE = HERE / 'full-candidate-50x30-v1/source'
WIDTH, HEIGHT, OWNERS, LOCAL_SIZE, N = 50, 30, 1500, 2, 3000
ROOT, H_RECORD = 1499, 100
FROZEN = WORKSPACE / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
PERMUTATION_PATH = WORKSPACE / 'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz'
KERNEL_SHA = 'd84b5c6adedb8d72224b0d17ed47aa0271d0497ed44cc2e42c0e65f42dcc9657'
FRAGMENT_SHA = '45310bc0fbe79cffb91b7e39b8a8b7718ecce8c8bfc89538e66dfd2520786a89'
NATIVE_SHA = 'fa885f0298b14d43f4750db7f59a30bd7f87c72a222f185b3f30150d52a06d1d'
SOLVER_PIN = (744, '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331')
PERMUTATION_PIN = (14538, '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182')
MATRIX_PIN = (5605107, '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421')
HELPER_PINS = {
    'protocol': (HERE / 'capture_audit.py', 'd2f31623e9370d1907e701ec1c3e19b268767a6e2196904023ed4ad986c7fe85'),
    'replay': (HERE / 'recurrence_replay.py', '641bf59b8532555190230198265a1e375a147e7eed462aeed463503883c889d7'),
    'hp': (HERE / 'dynamic_hp_audit.py', '91703acf609b4e53f15a3570e29358e1298f8538752f448bb957cdb099bc71ed'),
    'reduce': (HERE / 'native_reduce_model.py', 'e701376c4de265946b06d9fb9d968f95ae4bb9d9de4e55597afdc4cc81b69f40'),
}
SPEC = {'pilot_input_bits': (4, 'u4'), 'pilot_status': (16, 'u4'),
        'pilot_vectors': (8, 'u4'), 'pilot_sums': (24, 'u4'),
        'pilot_scalars': (46, 'u4'), 'pilot_h_trace': (200, 'u4'), 'pilot_time': (171, 'u2')}
PASS = 'PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def sha_argument(value):
    need(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None,
         'Explicit lowercase 64-digit SHA-256 argument')
    return value


def read_regular(path, max_bytes):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular non-symlink local file: ' + str(path))
    need(path.stat().st_size <= max_bytes, 'Bounded local file size')
    return path.read_bytes()


def pinned(path, pin):
    raw = read_regular(path, pin[0])
    need(identity(raw) == dict(bytes=pin[0], sha256=pin[1]), 'Pinned file identity: ' + str(path))
    return raw


def load_auditors():
    result, records = {}, {}
    for key, (path, digest) in HELPER_PINS.items():
        raw = read_regular(path, 100000)
        records[key] = identity(raw)
        need(records[key]['sha256'] == digest, 'Audit helper pin: ' + key)
        name = 'resident_grid50x30_capture_independent_' + key
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        result[key] = module
    return result, records


def check_sources(source_tree, expected_kernel_sha, auditors):
    need(sha_argument(expected_kernel_sha) == KERNEL_SHA, 'Reviewed frozen kernel argument')
    source_tree = Path(source_tree)
    kernel = read_regular(source_tree / 'kernel.csl', 200000)
    need(identity(kernel)['sha256'] == KERNEL_SHA, 'Frozen resident kernel identity')
    fragment = read_regular(source_tree.parent / 'pilot_math.csl', 100000)
    need(identity(fragment)['sha256'] == FRAGMENT_SHA, 'Frozen source fragment identity')
    text, fragment_text = kernel.decode('utf8'), fragment.decode('utf8')
    need(text.count(fragment_text.rstrip()) == 1, 'Exact reviewed fragment embedded once')
    need('fn before_root_broadcast() void {\n    // Math may run while the single-H wrapper is inactive.\n'
         '    if (pilot_before_root_broadcast()) { return; }\n' in text, 'Math root-broadcast bypass')
    for token in ('transpose_status[8] != 2 or', 'transpose_status[8] += 2;',
                  'transpose_status[8] = 2;'):
        need(text.count(token) == 1, 'Reviewed L2 transpose committed-values source: ' + token)
    native = read_regular(source_tree / 'hypersparse_spmv/pe.csl', 200000)
    need(identity(native)['sha256'] == NATIVE_SHA, 'Frozen ordinary native source identity')
    source_abi = auditors['protocol'].audit_source_abi(text, native.decode('utf8'))
    reductions = auditors['reduce'].authenticate_sources(source_tree)
    return dict(kernel=identity(kernel), fragment=identity(fragment), native=identity(native),
                source_abi=source_abi, transpose_committed_values=2, reduction_sources=reductions,
                scope='Local reviewed source identity only; compiled image/runtime custody remain external')


def load_inputs():
    solver_raw = pinned(FROZEN / 'solver-inputs.npz', SOLVER_PIN)
    permutation_raw = pinned(PERMUTATION_PATH, PERMUTATION_PIN)
    with np.load(io.BytesIO(solver_raw), allow_pickle=False) as archive:
        need(len(archive.files) == 3 and set(archive.files) == {'chi', 'B', 'w'}, 'Closed solver input inventory')
        values = {key: archive[key].copy() for key in archive.files}
    with np.load(io.BytesIO(permutation_raw), allow_pickle=False) as archive:
        need(len(archive.files) == 2 and set(archive.files) == {'new_to_old', 'old_to_new'}, 'Closed permutation inventory')
        permutation = {key: archive[key].copy() for key in archive.files}
    for key, v in values.items():
        need(v.shape == (3000,) and v.dtype == np.dtype('f4') and np.isfinite(v).all(), 'Source FP32 vector ' + key)
    need(np.all(values['B'] > 0) and np.array_equal(values['B'].view('u4'), values['w'].view('u4')),
         'Positive B and bitwise w=B')
    for key, v in permutation.items():
        need(v.shape == (3000,) and v.dtype == np.dtype('i8') and np.array_equal(np.sort(v), np.arange(3000)),
             'Permutation bijection ' + key)
    p, inverse = permutation['new_to_old'], permutation['old_to_new']
    need(np.array_equal(inverse[p], np.arange(3000)), 'Permutation inverse consistency')
    relabeled = {key: value[p].copy() for key, value in values.items()}
    packed = np.concatenate((relabeled['chi'].reshape(OWNERS, LOCAL_SIZE), relabeled['B'].reshape(OWNERS, LOCAL_SIZE)), axis=1).view('u4').copy()
    return dict(values=relabeled, original_values=values, old_to_new=inverse,
                expected_input_bits=packed, pins=dict(solver=identity(solver_raw), permutation=identity(permutation_raw)))


def load_matrix():
    from scipy import sparse
    raw = pinned(FROZEN / 'h32_csr.npz', MATRIX_PIN)
    matrix = sparse.load_npz(io.BytesIO(raw))
    need(sparse.isspmatrix_csr(matrix) and matrix.dtype == np.dtype('f4')
         and matrix.shape == (3000, 3000) and matrix.nnz == 1259670
         and matrix.has_sorted_indices and matrix.has_canonical_format, 'Frozen canonical CSR contract')
    return matrix, identity(raw)


def decode_capture_bytes(raw, expected_sha):
    need(identity(raw)['sha256'] == sha_argument(expected_sha), 'Capture identity differs from supplied outer binding')
    with zipfile.ZipFile(io.BytesIO(raw)) as container:
        items = container.infolist()
        need(len(items) == 7 and {item.filename for item in items} == {key + '.npy' for key in SPEC},
             'Closed seven-array NPZ zip inventory')
        need(sum(item.file_size for item in items) <= 4000000, 'Bounded uncompressed capture')
    with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
        need(len(archive.files) == 7 and set(archive.files) == set(SPEC), 'Closed capture inventory')
        capture = {name: archive[name].copy() for name in SPEC}
    for name, (extent, kind) in SPEC.items():
        value = capture[name]
        need(value.shape == (OWNERS, extent) and value.dtype == np.dtype(kind), 'Capture owner-major shape/type: ' + name)
    return capture


def decode_trace(capture):
    root = capture['pilot_scalars'][ROOT].copy().view('f4')
    result = dict(sums=root[:24].copy(), divisions=root[24:43].copy(), roots=root[43:46].copy(),
                  local_sums=capture['pilot_sums'].copy().view('f4').T.copy())
    result.update({key: np.empty((2, 3000), dtype='f4') for key in ('p', 'hp', 'q', 'r')})
    for k in range(2):
        h = capture['pilot_h_trace'][:, H_RECORD*k:H_RECORD*(k+1)]
        result['p'][k] = h[:, 2:4].copy().reshape(3000).view('f4')
        result['hp'][k] = h[:, 6:8].copy().reshape(3000).view('f4')
        result['q'][k] = capture['pilot_vectors'][:, 4*k:4*k+2].copy().reshape(3000).view('f4')
        result['r'][k] = capture['pilot_vectors'][:, 4*k+2:4*k+4].copy().reshape(3000).view('f4')
    return result


def audit_complete_math(capture, inputs, matrix, auditors):
    trace = decode_trace(capture)
    values = inputs['values']
    replay = auditors['replay'].audit_trace(values['chi'], values['B'], values['w'], trace,
                                           native_reduce=auditors['reduce'].native_reduce)
    need(replay['status'] == 'PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY'
         and replay['local_contributions_checked'] and replay['global_reduction_checked'], 'Complete recurrence/reduction checks')
    need(not replay['checkpoint_requested_after_update2'], 'Reason1 contradicts computed recursive checkpoint request')
    inverse = inputs['old_to_new']
    indptr, indices, coefficients = matrix.indptr.tolist(), matrix.indices.tolist(), matrix.data.view('u4').tolist()
    products = []
    for k in range(2):
        # new_to_old[new]=old => inverse gather is OLD order.
        old_p = trace['p'][k].copy().view('u4')[inverse]
        old_hp = trace['hp'][k].copy().view('u4')[inverse]
        result = auditors['hp'].audit_csr(indptr, indices, coefficients, old_p.tolist(), old_hp.tolist())
        products.append(dict(epoch=k+1, original_coordinate_input_sha256=hashlib.sha256(old_p.tobytes()).hexdigest(),
                             original_coordinate_output_sha256=hashlib.sha256(old_hp.tobytes()).hexdigest(), **result))
    # Full operand/local-sum arrays are reproducible from the capture; avoid
    # repeating them in JSON. Persist a compact exact identity for those arrays.
    replay_arrays = {}
    for key in ('expected_division_inputs', 'expected_root_inputs', 'expected_local_sums'):
        array = replay.pop(key)
        replay_arrays[key] = dict(shape=list(array.shape), dtype=str(array.dtype), **identity(array.tobytes()))
    return dict(replay=replay, reconstructed_array_identities=replay_arrays, h_products=products,
                hp_pass=all(item['accepted'] for item in products))


def run_audit(capture_path, expected_capture_sha, receipt_sha, source_tree, expected_kernel_sha):
    receipt_sha = sha_argument(receipt_sha)
    raw = read_regular(capture_path, 8000000)
    capture = decode_capture_bytes(raw, expected_capture_sha)
    result = dict(status='FAIL_LOCAL_PILOT_CAPTURE_AUDIT', capture=identity(raw),
                  geometry=dict(width=WIDTH, height=HEIGHT, owners=OWNERS, local_size=LOCAL_SIZE, n=N),
                  supplied_receipt_sha256=receipt_sha, supplied_receipt_verified=False,
                  runtime_custody_verified=False, compiled_binary_identity_verified=False,
                  native_scalar_accuracy_certified=False, full_solver_qualified=False,
                  numerical_scope='Independent captured-Hp, global ADD and vector-trace checks; no accepted endpoint')
    auditors, helper_records = load_auditors()
    result['audit_helpers'] = helper_records
    result['local_sources'] = check_sources(source_tree, expected_kernel_sha, auditors)
    inputs = load_inputs()
    result['input_pins'] = inputs['pins']
    protocol = auditors['protocol'].audit_capture(capture, expected_input_bits=inputs['expected_input_bits'])
    result['protocol_timing'] = protocol
    if protocol['status'] != 'PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY' or not protocol['complete_capture']:
        result['status'] = 'UNQUALIFIED_CAPTURE_NO_NUMERICAL_AUDIT'
        return result
    matrix, result['matrix_pin'] = load_matrix()
    result['math'] = audit_complete_math(capture, inputs, matrix, auditors)
    result['status'] = PASS if result['math']['hp_pass'] else 'FAIL_CAPTURED_HP_NUMERICS'
    return result


def exclusive_json(path, value):
    with Path(path).open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--expected-capture-sha256', required=True)
    parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--source-tree', type=Path, required=True)
    parser.add_argument('--kernel-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_LOCAL_PILOT_CAPTURE_AUDIT', runtime_custody_verified=False,
                  full_solver_qualified=False, native_scalar_accuracy_certified=False)
    try:
        result = run_audit(args.capture, args.expected_capture_sha256, args.receipt_sha256,
                           args.source_tree, args.kernel_sha256)
    except Exception as exc:
        result['error'] = repr(exc)
    exclusive_json(args.output / 'result.json', result)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'] == PASS else 2


if __name__ == '__main__':
    raise SystemExit(main())
