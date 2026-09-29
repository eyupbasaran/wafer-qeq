"""Read-only q55 protocol/custody replay after authenticated retrieval and ACK.

The caller must first run the transport's verify_return and receipt-bound ACK.
This helper rechecks the returned receipt, process disposition, build/input/helper
bindings and raw protocol observations. It does not verify ACK, evaluate H, or
provide a numerical/performance result. No returned Python file is executed.
"""
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
DRIVER_SHA = 'a0c3b1ce95015b02973fc211122c062922466ee24161d252271fda90a39c7a4f'
JOB = 'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1'
SDK = '/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python'
STATUS = 'PASS_NATIVE_Q55_PROTOCOL_CUSTODY_ONLY'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def local_driver():
    raw = (HERE / 'driver.py').read_bytes()
    need(hashlib.sha256(raw).hexdigest() == DRIVER_SHA, 'Pinned local driver reader')
    spec = importlib.util.spec_from_file_location('screen_custody_driver_reader', HERE / 'driver.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def typed(value, fields, context):
    for name, expected in fields.items():
        need(name in value and type(value[name]) is type(expected) and value[name] == expected,
             context + ': ' + name)


def safe_path(root, relative):
    need(type(relative) is str and '\\' not in relative, 'Canonical relative path')
    path = PurePosixPath(relative)
    need(path.parts and not path.is_absolute() and '..' not in path.parts
         and str(path) == relative and ':' not in relative, 'Contained evidence path')
    for count in range(1, len(path.parts) + 1):
        need(not root.joinpath(*path.parts[:count]).is_symlink(), 'No symlinked evidence component')
    return root.joinpath(*path.parts)


def identity(path, d):
    return {'bytes': path.stat().st_size, 'sha256': d.sha(path)}


def expected_operations(p):
    operations = []
    def add(kind, name, **fields):
        operations.append(dict(operation=kind, symbol=name, complete=True, **fields))
    for name, (extent, _) in p.MATRIX.items():
        add('d2h', name, extent=min(16, extent))
    for name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status'):
        add('h2d', name, extent=p.SPEC[name][0])
    for name in ('run_config', 'row_input_bits'):
        add('d2h', name, extent=p.SPEC[name][0])
    add('launch', 'start', epoch=1, mode=0)
    for name, (extent, _) in p.SPEC.items():
        add('d2h', name, extent=extent)
    for name, (extent, _) in p.MATRIX.items():
        add('d2h', name, extent=min(16, extent))
    return operations


def load_npz(path, d, expected_names=None):
    need(0 < path.stat().st_size <= 16 * 1024 * 1024, 'Bounded raw NPZ file')
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        need(len(names) == len(set(names)) and 0 < len(names) <= 32, 'Unique bounded NPZ members')
        need(all(name.endswith('.npy') and '/' not in name and '\\' not in name for name in names),
             'Flat NPZ member paths')
        need(sum(entry.file_size for entry in entries) <= 8 * 1024 * 1024
             and all(entry.file_size <= 2 * 1024 * 1024 for entry in entries), 'Bounded decoded arrays')
    with np.load(path, allow_pickle=False) as archive:
        if expected_names is not None:
            need(set(archive.files) == set(expected_names), 'Closed NPZ array inventory')
        return {name: archive[name].copy() for name in archive.files}


def load_record(output, record, d):
    need(set(record) == {'label', 'path', 'complete', 'bytes', 'sha256', 'arrays'}, 'Closed raw record metadata')
    need(record['complete'] is True, 'Complete raw record')
    path = safe_path(output, record['path'])
    need(identity(path, d) == {'bytes': record['bytes'], 'sha256': record['sha256']}, 'Raw record identity')
    arrays = load_npz(path, d, record['arrays'])
    need({name: {'shape': list(value.shape), 'dtype': value.dtype.str} for name, value in arrays.items()}
         == record['arrays'], 'Raw array metadata replay')
    return arrays


def matrix_prefix(actual, fixture, p):
    need(set(actual) == set(p.MATRIX), 'Closed matrix prefix symbols')
    for name, (extent, kind) in p.MATRIX.items():
        value = actual[name]
        expected = fixture['input_' + name][..., :min(16, extent)]
        need(value.shape == (25, 40, min(16, extent)), 'Matrix prefix geometry')
        if kind == 'u2':
            need(value.dtype == np.dtype('u4')
                 and np.array_equal(value & np.uint32(65535), expected.astype('u4')), 'Matrix low16 prefix')
        else:
            need(value.dtype == np.dtype(kind) and value.tobytes() == expected.tobytes(), 'Matrix prefix bits')


def audit(retrieved, expected_receipt_sha, fixture, fixture_sha):
    retrieved, fixture = Path(retrieved), Path(fixture)
    d = local_driver()
    need(re.fullmatch('[0-9a-f]{64}', expected_receipt_sha) is not None, 'Explicit expected runtime receipt')
    receipt_path = retrieved / 'retrieval-manifest.json'
    need(d.sha(receipt_path) == expected_receipt_sha, 'Receipt bound to caller-verified return')
    receipt = d.read_json(receipt_path, 2 * 1024 * 1024)
    typed(receipt, {'job': JOB, 'returncode': 0, 'guard_phase': 'awaiting_results', 'shutdown_armed': False},
          'Successful returned operation')
    need(0 < len(receipt['files']) <= 2048, 'Bounded returned inventory')
    actual = set()
    for path in retrieved.rglob('*'):
        need(not path.is_symlink(), 'No returned symlinks')
        if path.is_file():
            actual.add(path.relative_to(retrieved).as_posix())
    need(actual == set(receipt['files']) | {'retrieval-manifest.json'}, 'Closed returned file inventory')
    for name, pin in receipt['files'].items():
        need(identity(safe_path(retrieved, name), d) == pin, 'Returned file hash: ' + name)
    excluded = receipt['excluded_temporary_files']
    need(not set(excluded) & set(receipt['files']), 'Excluded files disjoint')
    for name, pin in excluded.items():
        safe_path(retrieved, name)
        need(name.startswith('tmp/') and type(pin['bytes']) is int and pin['bytes'] >= 0
             and re.fullmatch('[0-9a-f]{64}', pin['sha256']) is not None, 'Only declared temporary exclusions')

    package = d.read_json(retrieved / 'package-manifest.json', 2 * 1024 * 1024)
    typed(package, {'schema': 'parallel-checkpoint55-screen-v1', 'remote_namespace': NAMESPACE,
                    'compile_invocations': 0, 'runtime_sessions': 1, 'start_entrypoints_max': 1,
                    'H_applications_max': 1, 'automatic_retry': False}, 'Frozen runtime scope')
    need(all(receipt['files'].get(name) == pin for name, pin in package['files'].items()),
         'Packaged source, build and input files preserved')
    for name, pin in [('simulator_driver.py', DRIVER_SHA), ('operator_driver.py', d.OPERATOR_SHA),
                      ('protocol_validation.py', d.PROTOCOL_SHA)]:
        need(d.sha(retrieved / name) == pin and package['files'][name]['sha256'] == pin,
             'Frozen executed driver/helper: ' + name)
    need(d.sha(retrieved / 'checkpoint/native-manifest.json') == fixture_sha
         == d.sha(fixture / 'native-manifest.json'), 'Returned and local native fixtures identical')
    q_bits, input_meta = d.load_checkpoint(fixture, fixture_sha, 55)
    need(d.sha(retrieved / 'checkpoint/native-inputs.npz') == input_meta['input_archive']['sha256'],
         'Returned selected input archive')
    compile_receipt = retrieved / 'provenance/compile-receipt.json'
    build_binding = d.verify_build(retrieved / 'build', compile_receipt, closed=False)

    operation = d.read_json(retrieved / 'operation.json', 32768)
    typed(operation, {'status': 'PASS_PARALLEL_CHECKPOINT_READBACK_ONLY', 'compile_invocations': 0,
                      'runtime_sessions_requested': 1, 'start_entrypoints_max': 1, 'H_applications_max': 1,
                      'checkpoint_update': 55, 'automatic_retry': False, 'cleanup': False,
                      'full_solver_executed': False, 'numerical_correctness_proven': False,
                      'numerical_audit_required': True, 'performance_claimed': False,
                      'known_terminated': True, 'runtime_returncode': 0,
                      'driver_result_status': d.STATUS}, 'Single known-terminated screen')
    need(operation['geometry'] == [40, 25], 'Screen geometry')
    runtime = d.read_json(retrieved / 'logs/runtime.status.json', 65536)
    typed(runtime, {'status': 'PASS_COMMAND', 'known_terminated': True, 'returncode': 0,
                    'timeout': False, 'trace_limit_exceeded': False, 'simlog_limit_exceeded': False,
                    'hostlog_limit_exceeded': False, 'monitor_error': None, 'termination': None,
                    'spawn_error': None, 'descendants_after_leader_exit': []}, 'Successful SDK process')
    expected_args = [SDK, '-B', NAMESPACE + '/simulator_driver.py', '--build', NAMESPACE + '/build',
                     '--matrix-fixture', NAMESPACE + '/fixture', '--checkpoint-fixture', NAMESPACE + '/checkpoint',
                     '--fixture-manifest-sha256', fixture_sha, '--compile-receipt',
                     NAMESPACE + '/provenance/compile-receipt.json', '--checkpoint-update', '55',
                     '--output', NAMESPACE + '/output']
    need(runtime['args'] == expected_args, 'Exact single-case process arguments')

    operator = d.load_operator()
    p = operator._protocol
    matrix = operator.load_fixture(retrieved / 'fixture')
    output = retrieved / 'output'
    result = d.read_json(output / 'result.json', 65536)
    typed(result, {'status': d.STATUS, 'checkpoint_update': 55, 'runtime_sessions_requested': 1,
                   'full_solver_executed': False, 'performance_claim': False,
                   'current_50x30_qualified': False}, 'Driver pass scope')
    protocol_result = result['protocol']
    typed(protocol_result, {'status': operator.STATUS, 'entrypoint_calls': 1, 'runtime_sessions': 1,
                            'numerical_audit_required': True, 'full_solver_executed': False}, 'One SDK session')
    capture = d.read_json(output / 'capture.json', 262144)
    for record in (protocol_result, capture):
        typed(record, {'matrix_source': operator.MATRIX_SOURCE, 'matrix_echo_scope': operator.ECHO_SCOPE,
                       'matrix_h2d_operations': 0, 'kahan_entrypoint_calls': 0,
                       'complete_device_matrix_persistence_verified': False}, 'Explicit matrix scope')
    typed(capture, {'primary_error': None, 'stop_error': None}, 'Clean complete capture')
    need(capture['operations'] == expected_operations(p), 'Exactly one complete mode0 launch and fixed transfers')
    labels = ['initial-matrix-prefix', 'call-1', 'final-matrix-prefix']
    need([record['label'] for record in capture['records']] == labels
         and [record['path'] for record in capture['records']] == ['raw/' + label + '.npz' for label in labels],
         'Exactly three ordered complete raw snapshots')
    snapshots = [load_record(output, record, d) for record in capture['records']]
    matrix_prefix(snapshots[0], matrix, p)
    matrix_prefix(snapshots[2], matrix, p)
    replay = p.validate(snapshots[1], q_bits, matrix['input_local_nnz'], 1)
    need(capture['calls'] == protocol_result['calls'] == [replay]
         and d.read_json(output / 'call-1-protocol.json', 16384) == replay, 'Independent protocol replay')

    execution = d.read_json(output / 'execution-manifest.json', 65536)
    typed(execution, {'schema': 'qeq-parallel-checkpoint-screen-execution-v1',
                      'fixture_manifest_sha256': fixture_sha, 'checkpoint_update': 55,
                      'q_input_bits_sha256': input_meta['vector_bits_sha256']['q55'],
                      'input_archive_sha256': input_meta['input_archive']['sha256'],
                      'compiled_receipt_sha256': d.COMPILE_RECEIPT_SHA, 'coordinate_order': 'permuted',
                      'ordinary_calls_planned': 1, 'kahan_calls_planned': 0, 'retry_authorized': False,
                      'driver_sha256': DRIVER_SHA, 'operator_driver_sha256': d.OPERATOR_SHA,
                      'protocol_sha256': d.PROTOCOL_SHA, 'native_execution_proven': False,
                      'custody_audit_required': True, 'numerical_audit_required': True,
                      'performance_claim': False, 'current_50x30_qualified': False,
                      'protocol_pass': True, 'sdk_session_completed': True,
                      'original_compiled_files_preserved': True}, 'Execution binding')
    need(execution['geometry'] == {'width': 40, 'height': 25, 'n': 3000}
         and execution['planned_calls'] == [{'epoch': 1, 'mode': 0, 'checkpoint_update': 55}], 'Single q55 plan')
    additions = {'output_npz_sha256', 'output_npz_bytes', 'capture_manifest_sha256',
                 'protocol_pass', 'sdk_session_completed', 'original_compiled_files_preserved'}
    need(d.read_json(output / 'execution-intent.json', 65536)
         == {key: value for key, value in execution.items() if key not in additions}, 'Unchanged prospective execution intent')
    need(execution['capture_manifest_sha256'] == d.sha(output / 'capture.json'), 'Bound capture journal')
    outputs_path = output / 'outputs.npz'
    need(identity(outputs_path, d) == {'bytes': execution['output_npz_bytes'], 'sha256': execution['output_npz_sha256']}
         and result['output_npz_sha256'] == execution['output_npz_sha256']
         and result['execution_manifest_sha256'] == d.sha(output / 'execution-manifest.json')
         and result['build_binding'] == build_binding, 'Output and build manifest chain')
    arrays = load_npz(outputs_path, d, {'checkpoint_updates', 'hq_permuted'})
    need(arrays['checkpoint_updates'].dtype == np.dtype('<i4')
         and arrays['checkpoint_updates'].shape == (1,) and arrays['checkpoint_updates'].tolist() == [55], 'q55 output subset')
    hq = arrays['hq_permuted']
    need(hq.dtype == np.dtype('<f4') and hq.shape == (1, 3000), 'Hq output ABI')
    need(hq.view('<u4').reshape(-1).tobytes() == snapshots[1]['output_bits'].reshape(-1).tobytes()
         == snapshots[1]['y_local_buf'].view('<u4').reshape(-1).tobytes(), 'Exported Hq is exactly raw native output')
    expected_output_files = {'execution-intent.json', 'execution-manifest.json', 'capture.json', 'result.json',
                             'call-1-protocol.json', 'outputs.npz'} | {'raw/' + label + '.npz' for label in labels}
    need({path.relative_to(output).as_posix() for path in output.rglob('*') if path.is_file()}
         == expected_output_files, 'Closed successful screen outputs')
    return {'status': STATUS, 'runtime_receipt_sha256': expected_receipt_sha,
            'compile_receipt_sha256': d.COMPILE_RECEIPT_SHA, 'fixture_manifest_sha256': fixture_sha,
            'checkpoint_update': 55, 'output_npz_sha256': execution['output_npz_sha256'],
            'native_execution_proven': True, 'protocol_replayed': True,
            'runtime_sessions': 1, 'ordinary_entrypoints': 1, 'kahan_entrypoints': 0,
            'matrix_h2d_operations': 0, 'full_solver_qualified': False,
            'numerical_acceptance_proven': False, 'performance_claim': False,
            'current_50x30_qualified': False, 'acknowledgement_verified_by_this_helper': False,
            'scope': 'Receipt-bound process, compiled/input identities and raw protocol only; caller verifies transport and ACK.'}
