"""Single permuted ordinary(chi) capture audit with unchanged original gamma117."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BASE_AUDIT_SHA = '8affa3ac36954f20183907688b3442c78d64d4ff0e7daf6c48add590fafa4963'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


need(hashlib.sha256((BASE/'audit_runtime.py').read_bytes()).hexdigest() == BASE_AUDIT_SHA, 'Preserved base audit identity')
sys.path.insert(0, str(BASE))
from audit_runtime import bind_oracle, load_record, read, sha
protocol_spec = importlib.util.spec_from_file_location('permutation_independent_protocol', HERE/'protocol_validation.py')
protocol = importlib.util.module_from_spec(protocol_spec); protocol_spec.loader.exec_module(protocol)
MATRIX, SPEC, H, W, validate = protocol.MATRIX, protocol.SPEC, protocol.H, protocol.W, protocol.validate
SEQUENCE = ((0, 'chi'),)
from numerical_oracle import audit_output_bits
spec = importlib.util.spec_from_file_location('permutation_known_answer_v1_driver', HERE/'driver.py')
driver_module = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver_module)


def expected_operations():
    ops = []
    def add(kind, name, **extra):
        ops.append(dict(operation=kind, symbol=name, complete=True, **extra))
    for name, (extent, _) in MATRIX.items():
        add('d2h', name, extent=min(16, extent))
    for epoch, (mode, _) in enumerate(SEQUENCE, 1):
        for name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status'):
            add('h2d', name, extent=SPEC[name][0])
        for name in ('run_config', 'row_input_bits'):
            add('d2h', name, extent=SPEC[name][0])
        add('launch', 'start', epoch=epoch, mode=mode)
        for name, (extent, _) in SPEC.items():
            add('d2h', name, extent=extent)
    for name, (extent, _) in MATRIX.items():
        add('d2h', name, extent=min(16, extent))
    return ops


def check_matrix_prefix(actual, fixture):
    need(set(actual) == set(MATRIX), 'All nine matrix prefix symbols')
    for name, (extent, kind) in MATRIX.items():
        actual_value = actual[name]
        expected = fixture['input_'+name][..., :min(16, extent)]
        need(actual_value.shape == (H, W, min(16, extent)), 'Fixed prefix shape: '+name)
        if kind == 'u2':
            need(actual_value.dtype == np.dtype('u4') and np.array_equal(actual_value & np.uint32(65535), expected.astype('u4')),
                 'Matrix prefix low16 mismatch: '+name)
        else:
            need(actual_value.dtype == np.dtype(kind) and actual_value.tobytes() == expected.tobytes(),
                 'Matrix prefix bits mismatch: '+name)


def audit_capture(output, fixture, oracle):
    driver = read(output/'result.json'); capture = read(output/'capture.json')
    need(driver['status'] == driver_module.STATUS and driver['runtime_sessions'] == 1
         and driver['entrypoint_calls'] == 1 and driver['numerical_audit_required'] is True,
         'Complete single ordinary-chi result')
    for record in (driver, capture):
        need(record['matrix_source'] == driver_module.MATRIX_SOURCE and record['matrix_echo_scope'] == driver_module.ECHO_SCOPE
             and record['matrix_h2d_operations'] == 0 and record['kahan_entrypoint_calls'] == 0
             and record['complete_device_matrix_persistence_verified'] is False, 'Explicit limited matrix-check scope')
    need(capture['primary_error'] is None and capture['stop_error'] is None, 'Clean SDK stop')
    need(len(capture['calls']) == len(driver['calls']) == 1, 'Exactly one ordinary protocol verdict')
    need(capture['operations'] == expected_operations(), 'Fixed transfer extents and one ordinary launch')
    labels = ['initial-matrix-prefix', 'call-1', 'final-matrix-prefix']
    need([r['label'] for r in capture['records']] == labels, 'Three complete ordered raw records')
    need([r['path'] for r in capture['records']] == ['raw/'+label+'.npz' for label in labels], 'Canonical distinct raw paths')
    snapshots = [load_record(output, r) for r in capture['records']]
    check_matrix_prefix(snapshots[0], fixture); check_matrix_prefix(snapshots[-1], fixture)
    permutation = load_permutation()
    verify_vector_binding(fixture, oracle, permutation)
    calls = []
    for epoch, (mode, label) in enumerate(SEQUENCE, 1):
        raw = snapshots[epoch]
        protocol = validate(raw, fixture['global_rhs_bits'], fixture['input_local_nnz'], epoch)
        need(protocol == capture['calls'][epoch-1] == driver['calls'][epoch-1]
             == read(output/f'call-{epoch}-protocol.json'), 'Independent protocol replay')
        numerical = audit_mapped_output(raw['output_bits'].reshape(3000), fixture, oracle, permutation)
        need(numerical['accepted'] is True and numerical['failed_entries'] == [],
             f'Numerical failure on call {epoch}: '+json.dumps(numerical))
        calls.append(dict(epoch=epoch, mode=mode, input=label, numerical=numerical,
                          instrumented_cycles=protocol['instrumented_cycles']))
    return calls



INPUT_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
PERMUTATION_SHA = '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
PERMUTATION_PATH = BASE/'partition_candidate_v1/permutation.npz'


def load_permutation(path=PERMUTATION_PATH):
    need(sha(path) == PERMUTATION_SHA, 'Exact candidate permutation archive')
    with np.load(path, allow_pickle=False) as archive:
        need(set(archive.files) == {'new_to_old','old_to_new'}, 'Closed permutation inventory')
        result = {name: archive[name].copy() for name in archive.files}
    check_permutation(result)
    return result


def check_permutation(permutation):
    need(set(permutation) == {'new_to_old','old_to_new'}, 'Exact permutation keys')
    p, inverse = permutation['new_to_old'], permutation['old_to_new']
    for vector in (p, inverse):
        need(vector.shape == (3000,) and vector.dtype == np.dtype('i8'), 'Permutation int64[3000] ABI')
        need(np.array_equal(np.sort(vector), np.arange(3000)), 'Permutation bijection')
    need(np.array_equal(inverse[p], np.arange(3000)), 'Exact inverse permutation')
    # A shape-valid different bijection is not this qualified candidate.
    need(np.array_equal(p, np.random.default_rng(0).permutation(3000)), 'Exact selected seed0 permutation')


def verify_vector_binding(fixture, oracle, permutation):
    check_permutation(permutation)
    candidate = fixture['global_rhs_bits']
    need(candidate.dtype == np.dtype('u4') and candidate.shape == (3000,2), 'Candidate vector ABI')
    need(candidate.tobytes() == oracle['source_vector_bits'][permutation['new_to_old']].tobytes(),
         'Original oracle to candidate vector permutation bits')


def audit_mapped_output(candidate_bits, fixture, oracle, permutation):
    verify_vector_binding(fixture, oracle, permutation)
    need(isinstance(candidate_bits,np.ndarray) and candidate_bits.dtype == np.dtype('u4')
         and candidate_bits.shape == (3000,), 'Candidate new-row-order output bits')
    old_order = np.ascontiguousarray(candidate_bits[permutation['old_to_new']])
    value = audit_output_bits(old_order, 0, 'chi', oracle)
    value['output_relabeling'] = 'old_order_bits = candidate_bits[old_to_new]'
    value['original_oracle_unchanged'] = True
    value['permutation_sha256'] = PERMUTATION_SHA
    return value
