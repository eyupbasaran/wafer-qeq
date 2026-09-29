"""Local complete-capture known-answer audit; no full device-matrix identity claim."""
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
from audit_runtime import authenticate, verify_compiled_provenance, bind_oracle, load_record, read, sha
from protocol_validation import MATRIX, SPEC, SEQUENCE, H, W, validate
from numerical_oracle import audit_output_bits
spec = importlib.util.spec_from_file_location('known_answer_v2_driver', HERE/'driver.py')
driver_module = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver_module)


def expected_operations():
    ops = []
    def add(kind, name, **extra):
        ops.append(dict(operation=kind, symbol=name, complete=True, **extra))
    for name, (extent, _) in MATRIX.items():
        add('h2d', name, extent=extent)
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
         and driver['entrypoint_calls'] == 4 and driver['numerical_audit_required'] is True,
         'Complete known-answer-v2 four-call result')
    for record in (driver, capture):
        need(record['matrix_source'] == driver_module.MATRIX_SOURCE and record['matrix_echo_scope'] == driver_module.ECHO_SCOPE
             and record['complete_device_matrix_persistence_verified'] is False, 'Explicit limited matrix-check scope')
    need(capture['primary_error'] is None and capture['stop_error'] is None, 'Clean SDK stop')
    need(len(capture['calls']) == len(driver['calls']) == 4, 'Exactly four protocol verdicts')
    need(capture['operations'] == expected_operations(), 'Fixed transfer extents and four launches')
    labels = ['initial-matrix-prefix', 'call-1', 'call-2', 'call-3', 'call-4', 'final-matrix-prefix']
    need([r['label'] for r in capture['records']] == labels, 'Six complete ordered raw records')
    need([r['path'] for r in capture['records']] == ['raw/'+label+'.npz' for label in labels], 'Canonical distinct raw paths')
    snapshots = [load_record(output, r) for r in capture['records']]
    check_matrix_prefix(snapshots[0], fixture); check_matrix_prefix(snapshots[-1], fixture)
    need(oracle['source_vector_bits'].tobytes() == fixture['global_rhs_bits'].tobytes(), 'Exact oracle source vectors')
    calls = []
    for epoch, (mode, label) in enumerate(SEQUENCE, 1):
        raw = snapshots[epoch]
        protocol = validate(raw, fixture['global_rhs_bits'], fixture['input_local_nnz'], epoch)
        need(protocol == capture['calls'][epoch-1] == driver['calls'][epoch-1]
             == read(output/f'call-{epoch}-protocol.json'), 'Independent protocol replay')
        numerical = audit_output_bits(raw['output_bits'].reshape(3000), mode, label, oracle)
        need(numerical['accepted'] is True and numerical['failed_entries'] == [],
             f'Numerical failure on call {epoch}: '+json.dumps(numerical))
        calls.append(dict(epoch=epoch, mode=mode, input=label, numerical=numerical,
                          instrumented_cycles=protocol['instrumented_cycles']))
    return calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--attempt', type=Path, required=True)
    parser.add_argument('--oracle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_KNOWN_ANSWER_V2_AUDIT', complete_device_matrix_persistence_verified=False)
    try:
        root, transport, package = authenticate(args.attempt)
        need(package['qualification_scope'] == 'known-answer-v2'
             and package['matrix_source'] == driver_module.MATRIX_SOURCE, 'Separate prospective gate and matrix source')
        for packaged, local in (('simulator_driver.py', HERE/'driver.py'), ('protocol_validation.py', BASE/'protocol_validation.py')):
            need(package['files'][packaged] == dict(bytes=local.stat().st_size, sha256=sha(local)), 'Exact reviewed known-answer source: '+packaged)
        verify_compiled_provenance(root, package)
        operation = read(root/'operation.json')
        need(operation['status'] == 'PASS_RUNTIME_PROTOCOL_ONLY' and operation['compile_invocations'] == 0
             and operation['runtime_sessions_requested'] == 1, 'One runtime-only operation')
        custody = read(root/'logs/runtime.status.json')
        need(custody['known_terminated'] is True and custody['returncode'] == 0, 'Terminated successful runtime process')
        before = read(root/'prelaunch-memory.json')
        need(before == read(root/'provenance/compile-memory.json'), 'Pinned original compiled memory record')
        elf_spec = importlib.util.spec_from_file_location('known_answer_elf_gate', root/'elf_gate.py')
        elf = importlib.util.module_from_spec(elf_spec); sys.modules[elf_spec.name] = elf; elf_spec.loader.exec_module(elf)
        need(elf.recheck(root/'build', before, before['expected_params']) == read(root/'postruntime-memory.json'),
             'Original ELF persistence and generated auxiliary inventory')
        oracle, oracle_manifest = bind_oracle(args.oracle, package, read(args.attempt/'intent.json'))
        fixture = driver_module.load_fixture(root/'fixture')
        calls = audit_capture(root/'output', fixture, oracle)
        result.update(status='PASS_FULL3000_TWO_VECTOR_FOUR_CALL_KNOWN_ANSWER_V2', calls=calls,
                      rows=3000, compute_pes=1000, nonzeros=1259670, matrix_source=driver_module.MATRIX_SOURCE,
                      matrix_echo_scope=driver_module.ECHO_SCOPE, full_solver_executed=False,
                      accepted_qeq_endpoint=False, arbitrary_input_correctness_proven=False,
                      physical_hardware_executed=False, compile_invocations=0, runtime_sessions=1,
                      retrieval_receipt_sha256=transport['receipt_sha256'],
                      oracle_manifest_sha256=sha(args.oracle/'manifest.json'),
                      permitted_claim='All 3000 output rows passed for two fixed vectors across four mixed-mode invocations.',
                      limitation='Prefix echoes do not establish complete device-matrix persistence. Two vectors cannot identify every matrix coefficient or prove arbitrary-input correctness.',
                      timing_scope='Instrumented same-root READY release to DONE gather only; includes preparation, redistribution, barriers and native H; excludes PRECHECK, host transfer, compile and final DONE broadcast. No full-solver, pure-kernel or speedup claim.')
    except Exception as exc:
        result['error'] = repr(exc)
    with (args.output/'result.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
