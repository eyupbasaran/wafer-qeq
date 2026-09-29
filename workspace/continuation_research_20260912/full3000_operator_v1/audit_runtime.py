"""Independent local replay of complete mixed-operator returned evidence.

Numerical acceptance follows NUMERICAL_GATE.md. Simulator wrapper intervals
are reported only after all four calls, persistence and custody pass.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys
import numpy as np
from protocol_validation import MATRIX, SPEC, SEQUENCE, H, W, validate, need
from simulator_driver import load_fixture

HERE = Path(__file__).resolve().parent
COMPILE_RECEIPT = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()


def read(path): return json.loads(path.read_text(encoding='utf8'))


def safe_name(name):
    p = PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,
         'Safe relative receipt path')
    return name


def authenticate(attempt):
    root = attempt / 'retrieved'
    transport = read(attempt / 'result.json')
    need(transport['status'] == 'PASS_COMPLETE_RETRIEVAL', 'Complete transport')
    receipt_path = root / 'retrieval-manifest.json'
    need(sha(receipt_path) == transport['receipt_sha256'], 'Retrieval receipt hash')
    receipt = read(receipt_path)
    files = receipt['files']
    actual = set()
    for p in root.rglob('*'):
        need(not p.is_symlink(), 'No returned symlinks')
        if p.is_file(): actual.add(p.relative_to(root).as_posix())
    need(actual == set(files) | {'retrieval-manifest.json'}, 'Closed returned file set')
    for name, item in files.items():
        p = root / safe_name(name)
        need(p.stat().st_size == item['bytes'] and sha(p) == item['sha256'], 'Receipt file: ' + name)
    intent = read(attempt / 'intent.json')
    package = read(root / 'package-manifest.json')
    need(package == intent['manifest'], 'Package manifest persistence')
    for name, item in package['files'].items():
        need(files[name] == item, 'Package input persistence: ' + name)
    need(receipt['returncode'] == 0 and transport['returncode'] == 0, 'Successful remote operation')
    return root, transport, package


def expected_operations():
    ops = []
    def add(kind, name, **extra): ops.append(dict(operation=kind, symbol=name, complete=True, **extra))
    for name in MATRIX: add('h2d', name)
    for name in MATRIX: add('d2h', name)
    for epoch, (mode, _) in enumerate(SEQUENCE, 1):
        for name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status'):
            add('h2d', name)
        for name in ('run_config', 'row_input_bits'): add('d2h', name)
        add('launch', 'start', epoch=epoch, mode=mode)
        for name in SPEC: add('d2h', name)
    for name in MATRIX: add('d2h', name)
    return ops


def verify_compiled_provenance(root, package):
    proof = root / 'provenance/compile-retrieval-manifest.json'
    need(sha(proof) == COMPILE_RECEIPT == package['compile_receipt_sha256'],
         'Pinned original compile-v3 receipt')
    compiled = read(proof)
    need(compiled['returncode'] == 0 and compiled['job'] == 'compile-v3-full3000-operator',
         'Successful pinned original compilation')
    expected = {n: e for n, e in compiled['files'].items() if n.startswith('build/')}
    actual = {n: e for n, e in package['files'].items() if n.startswith('build/')}
    need(len(expected) == 1018 and actual == expected, 'Exact original build bytes')
    for destination, source in (('elf_gate.py', 'elf_gate.py'), ('process_support.py', 'process_support.py'),
                                 ('provenance/compile-memory.json', 'memory.json')):
        need(package['files'][destination] == compiled['files'][source],
             'Pinned original support/evidence: ' + destination)


def bind_oracle(directory, package, intent):
    from numerical_oracle import load_oracle
    preflight = intent['local_numerical_preflight']
    need(sha(directory / 'manifest.json') == package['local_preflight_sha256'] == preflight['sha256'],
         'Exact oracle frozen before launch')
    return load_oracle(directory)


def load_record(root, item):
    path = root / safe_name(item['path'])
    need(item['complete'] is True, 'Complete raw record')
    need(path.stat().st_size == item['bytes'] and sha(path) == item['sha256'], 'Raw record hash')
    with np.load(path, allow_pickle=False) as z: arrays = {n: z[n].copy() for n in z.files}
    spec = {n: dict(shape=list(a.shape), dtype=a.dtype.str) for n, a in arrays.items()}
    need(spec == item['arrays'], 'Raw array inventory')
    return arrays


def check_matrix(actual, fixture):
    need(set(actual) == set(MATRIX), 'Complete matrix readback')
    for name, (extent, kind) in MATRIX.items():
        a = actual[name]
        need(a.shape == (H, W, extent), 'Matrix readback shape')
        if kind == 'u2':
            need(a.dtype == np.dtype('u4'), 'SDK 16-bit readback word ABI')
            need(np.array_equal(a & np.uint32(65535), fixture['input_' + name].astype('u4')),
                 '16-bit matrix persistence: ' + name)
        else:
            need(a.dtype == np.dtype(kind) and a.tobytes() == fixture['input_' + name].tobytes(),
                 '32-bit matrix persistence: ' + name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--attempt', type=Path, required=True)
    ap.add_argument('--oracle', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_FULL3000_NUMERICAL_AUDIT', full_solver_executed=False)
    try:
        root, transport, package = authenticate(args.attempt)
        verify_compiled_provenance(root, package)
        operation = read(root / 'operation.json')
        need(operation['status'] == 'PASS_RUNTIME_PROTOCOL_ONLY' and operation['compile_invocations'] == 0
             and operation['runtime_sessions_requested'] == 1, 'Exactly one simulator session, no compile')
        custody = read(root / 'logs/runtime.status.json')
        need(custody['known_terminated'] is True and custody['returncode'] == 0, 'Runtime process custody')
        before = read(root / 'prelaunch-memory.json')
        need(before == read(root / 'provenance/compile-memory.json'), 'Original compiled inventory')
        spec = importlib.util.spec_from_file_location('runtime_audit_elf_gate', root / 'elf_gate.py')
        elf = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = elf
        spec.loader.exec_module(elf)
        after = elf.recheck(root / 'build', before, before['expected_params'])
        need(after == read(root / 'postruntime-memory.json'),
             'Original image persistence and generated auxiliary inventory replay')
        fixture = load_fixture(root / 'fixture')
        output = root / 'output'
        driver = read(output / 'result.json')
        need(driver['status'] == 'PASS_FULL3000_MIXED_PROTOCOL_ONLY' and driver['runtime_sessions'] == 1
             and driver['entrypoint_calls'] == 4 and driver['numerical_audit_required'] is True,
             'Complete four-call driver result')
        capture = read(output / 'capture.json')
        need(len(capture['calls']) == len(driver['calls']) == 4, 'Exactly four call verdicts')
        need(capture['primary_error'] is None and capture['stop_error'] is None, 'Clean runtime stop')
        need(capture['operations'] == expected_operations(), 'Exact closed host transfer/launch sequence')
        labels = ['initial-matrix', 'call-1', 'call-2', 'call-3', 'call-4', 'final-matrix']
        need([r['label'] for r in capture['records']] == labels, 'Complete ordered raw inventory')
        need([r['path'] for r in capture['records']] == ['raw/' + s + '.npz' for s in labels],
             'Distinct canonical raw record paths')
        snapshots = [load_record(output, r) for r in capture['records']]
        check_matrix(snapshots[0], fixture); check_matrix(snapshots[-1], fixture)
        # This is local-only: reference outputs are never uploaded to the VM.
        from numerical_oracle import audit_output_bits
        intent = read(args.attempt / 'intent.json')
        oracle, oracle_manifest = bind_oracle(args.oracle, package, intent)
        need(oracle_manifest['status'] == 'PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY', 'Prospective oracle passed')
        need(oracle['source_vector_bits'].tobytes() == fixture['global_rhs_bits'].tobytes(),
             'Oracle source vectors equal actual runtime input')
        calls = []
        for epoch, (mode, label) in enumerate(SEQUENCE, 1):
            raw = snapshots[epoch]
            protocol = validate(raw, fixture['global_rhs_bits'], fixture['input_local_nnz'], epoch)
            need(protocol == capture['calls'][epoch - 1] == driver['calls'][epoch - 1]
                 == read(output / f'call-{epoch}-protocol.json'), 'Independent protocol replay')
            numerical = audit_output_bits(raw['output_bits'].reshape(3000), mode, label, oracle)
            need(numerical['accepted'] is True and numerical['failed_entries'] == [],
                 f'Numerical gate failed on call {epoch}: ' + json.dumps(numerical))
            calls.append(dict(epoch=epoch, mode=mode, input=label, numerical=numerical,
                              instrumented_cycles=protocol['instrumented_cycles']))
        result = dict(status='PASS_FULL3000_MIXED_OPERATOR_NUMERICAL_QUALIFICATION',
                      calls=calls, compute_pes=1000, rows=3000, nonzeros=1259670,
                      runtime_sessions=1, compile_invocations=0, full_solver_executed=False,
                      accepted_qeq_endpoint=False, physical_hardware_executed=False,
                      retrieval_receipt_sha256=transport['receipt_sha256'],
                      timing_scope='Instrumented same-root READY release to DONE gather; includes preparation, redistribution, barriers and native H. Excludes PRECHECK, host transfers, compile and final DONE broadcast. No full-solver or pure-kernel latency claim.')
    except Exception as exc:
        result['error'] = repr(exc)
    with (args.output / 'result.json').open('x', encoding='utf8') as f: json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__': raise SystemExit(main())
