"""One frozen checkpoint vector, one ordinary H call, one fresh SDK session.

No compiler, retry, solver, reference oracle, or matrix H2D. The retained
40x25 build enforces modes 0,1,1,0 across epochs; this driver uses epoch 1 only.
Protocol success is not an accuracy result or a 50x30 solver qualification.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
OPERATOR_SHA = 'a34c9f2f6852dea1fe1b8cf0331dd58faea14fe4c50ee473e1f439fdd4536582'
PROTOCOL_SHA = '55a91e479097619a43a055cf55d9401b5a962e9089ef995353a3a583f7d8f18f'
COMPILE_RECEIPT_SHA = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
MATRIX_ARCHIVE_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
H32_SHA = '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
PERMUTATION_SHA = '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
CPU_VECTORS_SHA = 'd0f9f158bb4e3c338fbb9847b2cbb48dd13a567b5dc817d2efefcef1c21886b3'
STATUS = 'PASS_CHECKPOINT_SCREEN_PROTOCOL_ONLY'
UPDATES = (48, 54, 55)


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def sha(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular non-symlink file: ' + str(path))
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def closed_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_json(path, maximum_bytes):
    need(path.stat().st_size <= maximum_bytes, 'Bounded JSON file')
    return json.loads(path.read_text(encoding='utf8'), object_pairs_hook=closed_pairs)


def write(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def load_operator():
    need(sha(HERE / 'operator_driver.py') == OPERATOR_SHA, 'Pinned one-call operator helper')
    need(sha(HERE / 'protocol_validation.py') == PROTOCOL_SHA, 'Pinned protocol helper')
    spec = importlib.util.spec_from_file_location('checkpoint_screen_operator', HERE / 'operator_driver.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    need(module.PROTOCOL_SHA == PROTOCOL_SHA and module.SEQUENCE == ((0, 'checkpoint_q'),),
         'Exactly one ordinary operation')
    return module


def load_checkpoint(root, manifest_sha, update):
    need(type(update) is int and update in UPDATES, 'One selected frozen checkpoint')
    need(re.fullmatch('[0-9a-f]{64}', manifest_sha) is not None, 'Explicit fixture SHA-256')
    path = root / 'native-manifest.json'
    need(sha(path) == manifest_sha, 'Frozen native fixture manifest')
    meta = read_json(path, 32768)
    need(meta['schema'] == 'qeq-parallel-checkpoint-screen-native-input-v1'
         and meta['status'] == 'PASS_PINNED_CHECKPOINT_INPUTS_ONLY', 'Input-only fixture schema')
    need(meta['coordinate_order'] == 'permuted' and meta['checkpoints'] == list(UPDATES),
         'Frozen checkpoint order and coordinates')
    need(meta['geometry'] == {'width': 40, 'height': 25, 'n': 3000}, 'Compiled screen geometry')
    need(meta['numerical_outputs_in_archive'] is False, 'No numerical outputs in runtime inputs')
    for field, expected in [('source_h32_sha256', H32_SHA), ('permutation_sha256', PERMUTATION_SHA),
                            ('source_cpu_vectors_sha256', CPU_VECTORS_SHA),
                            ('compiled_matrix_archive_sha256', MATRIX_ARCHIVE_SHA)]:
        need(meta[field] == expected, 'Frozen input source: ' + field)
    archive = meta['input_archive']
    need(set(archive) == {'path', 'bytes', 'sha256'} and archive['path'] == 'native-inputs.npz',
         'Closed input archive identity')
    native = root / archive['path']
    need(native.stat().st_size == archive['bytes'] and 0 < archive['bytes'] <= 100000
         and sha(native) == archive['sha256'], 'Exact native input archive')
    labels = tuple('q' + str(value) for value in UPDATES)
    need(set(meta['vector_bits_sha256']) == set(labels), 'Closed vector identity inventory')
    with zipfile.ZipFile(native) as zipped:
        names = [item.filename for item in zipped.infolist()]
        need(len(names) == 3 and set(names) == {name + '.npy' for name in labels}, 'Closed NPZ members')
        need(all(0 < item.file_size <= 12512 for item in zipped.infolist()), 'Bounded NPZ member sizes')
    with np.load(native, allow_pickle=False) as arrays:
        need(set(arrays.files) == set(labels), 'Closed input vector arrays')
        vectors = {label: arrays[label].copy() for label in labels}
    for label, vector in vectors.items():
        need(vector.dtype == np.dtype('<u4') and vector.shape == (3000,), 'FP32 bit-vector ABI: ' + label)
        need(hashlib.sha256(vector.tobytes(order='C')).hexdigest() == meta['vector_bits_sha256'][label],
             'Exact checkpoint bit identity: ' + label)
        magnitude = vector & np.uint32(0x7fffffff)
        need(np.all((vector & np.uint32(0x7f800000)) != np.uint32(0x7f800000))
             and np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000))),
             'Only finite normal-or-zero input words')
    return vectors['q' + str(update)], meta


def verify_build(build, receipt_path, closed=True):
    need(build.is_dir() and not build.is_symlink(), 'Real build directory')
    need(sha(receipt_path) == COMPILE_RECEIPT_SHA, 'Exact successful retained compile receipt')
    receipt = read_json(receipt_path, 1024 * 1024)
    expected = {name[6:]: identity for name, identity in receipt['files'].items() if name.startswith('build/')}
    need(expected and len(expected) <= 2000, 'Bounded complete compiled file inventory')
    for name, identity in expected.items():
        rel = PurePosixPath(name)
        need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name,
             'Safe compiled relative path')
        path = build.joinpath(*rel.parts)
        need(all(not build.joinpath(*rel.parts[:i]).is_symlink() for i in range(1, len(rel.parts) + 1)),
             'No symlinked compiled path')
        need(path.stat().st_size == identity['bytes'] and sha(path) == identity['sha256'],
             'Compiled receipt member: ' + name)
    if closed:
        actual = {path.relative_to(build).as_posix() for path in build.rglob('*') if path.is_file()}
        need(actual == set(expected), 'Closed initial build inventory')
    return {'receipt_sha256': COMPILE_RECEIPT_SHA, 'authenticated_original_files': len(expected)}


def run_case(build, matrix_fixture, checkpoint_fixture, fixture_sha, compile_receipt, update, output,
             sdk_loader=None):
    operator = load_operator()
    q_bits, fixture_meta = load_checkpoint(checkpoint_fixture, fixture_sha, update)
    build_binding = verify_build(build, compile_receipt)
    arrays = operator.load_fixture(matrix_fixture)
    # This replaces only the driver's vector argument. It does not upload H,
    # change initialized matrix storage, or evaluate a reference H product.
    arrays['global_rhs_bits'] = q_bits.copy()
    output.mkdir(exist_ok=False)
    binding = {'schema': 'qeq-parallel-checkpoint-screen-execution-v1',
               'fixture_manifest_sha256': fixture_sha, 'checkpoint_update': update,
               'q_input_bits_sha256': fixture_meta['vector_bits_sha256']['q' + str(update)],
               'input_archive_sha256': fixture_meta['input_archive']['sha256'],
               'compiled_receipt_sha256': COMPILE_RECEIPT_SHA,
               'coordinate_order': 'permuted', 'geometry': {'width': 40, 'height': 25, 'n': 3000},
               'planned_calls': [{'epoch': 1, 'mode': 0, 'checkpoint_update': update}],
               'ordinary_calls_planned': 1, 'kahan_calls_planned': 0, 'retry_authorized': False,
               'driver_sha256': sha(Path(__file__)), 'operator_driver_sha256': OPERATOR_SHA,
               'protocol_sha256': PROTOCOL_SHA, 'native_execution_proven': False,
               'custody_audit_required': True, 'numerical_audit_required': True,
               'performance_claim': False, 'current_50x30_qualified': False}
    write(output / 'execution-intent.json', binding)
    result = {'status': 'FAIL_CHECKPOINT_SCREEN_SESSION', 'checkpoint_update': update,
              'runtime_sessions_requested': 1, 'full_solver_executed': False,
              'performance_claim': False, 'current_50x30_qualified': False}
    try:
        protocol_result = operator.run_session(build, arrays, output, sdk_loader)
        need(protocol_result['status'] == operator.STATUS and protocol_result['entrypoint_calls'] == 1
             and protocol_result['runtime_sessions'] == 1 and protocol_result['matrix_h2d_operations'] == 0
             and protocol_result['kahan_entrypoint_calls'] == 0, 'Single ordinary protocol completion')
        after = verify_build(build, compile_receipt, closed=False)
        need(after == build_binding, 'Original compiled files preserved')
        with np.load(output / 'raw/call-1.npz', allow_pickle=False) as captured:
            hq = captured['output_bits'].copy().view('<f4').reshape(1, 3000).copy()
        native_outputs = output / 'outputs.npz'
        with native_outputs.open('xb') as stream:
            np.savez_compressed(stream, checkpoint_updates=np.asarray([update], dtype='<i4'), hq_permuted=hq)
        execution = dict(binding, output_npz_sha256=sha(native_outputs),
                         output_npz_bytes=native_outputs.stat().st_size,
                         capture_manifest_sha256=sha(output / 'capture.json'),
                         protocol_pass=True, sdk_session_completed=True,
                         original_compiled_files_preserved=True)
        write(output / 'execution-manifest.json', execution)
        result.update(status=STATUS, protocol=protocol_result, build_binding=build_binding,
                      output_npz_sha256=execution['output_npz_sha256'],
                      execution_manifest_sha256=sha(output / 'execution-manifest.json'))
    except BaseException as error:
        result['error'] = repr(error)
    write(output / 'result.json', result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--matrix-fixture', type=Path, required=True)
    parser.add_argument('--checkpoint-fixture', type=Path, required=True)
    parser.add_argument('--fixture-manifest-sha256', required=True)
    parser.add_argument('--compile-receipt', type=Path, required=True)
    parser.add_argument('--checkpoint-update', type=int, choices=UPDATES, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run_case(args.build, args.matrix_fixture, args.checkpoint_fixture,
                          args.fixture_manifest_sha256, args.compile_receipt, args.checkpoint_update, args.output)
    except BaseException as error:
        print(json.dumps({'status': 'FAIL_CHECKPOINT_SCREEN_PREFLIGHT', 'error': repr(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0 if result['status'] == STATUS else 2


if __name__ == '__main__':
    raise SystemExit(main())
