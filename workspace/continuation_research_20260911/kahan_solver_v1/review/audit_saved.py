"""Caller-pinned Kahan control audit; unchanged qualified R1_1000 inputs.

Saved evidence only. No source solver, reference solve or production/core import.
"""
from __future__ import annotations
import time
START = time.perf_counter()
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import stat
import sys
import traceback
import zipfile
import numpy as np
from scipy import sparse

CASE = 'R1_1000'
ARMS = ('kahan_hq',)
SCIENTIFIC = {'ONLINE_CANDIDATE_RETURNED', 'ITERATION_CAP',
              'ZERO_RHS_ONLINE_CHECK_FAIL', 'NUMERICAL_BREAKDOWN'}
REFERENCE_OUTPUTS = {'solver-only/h32_csr.npz', 'solver-only/solver-inputs.npz',
                     'solver-only/manifest.json', 'reference/reference-vectors.npz'}
REF_KEYS = {'aux_s', 'aux_t', 'q_aux', 'q_kkt', 'u_aux', 'lambda_kkt'}
CSR_KEYS = {'indices', 'indptr', 'format', 'shape', 'data'}
BASE_PATHS = ('plan', 'driver', 'core', 'model', 'kahan', 'bundle', 'case-result', 'vectors',
              'source-outer', 'reference-result', 'reference-audit', 'kernel', 'association', 'contract')
PREFIX_PATHS = ('prefix-result', 'prefix-vectors', 'prefix-audit')


class UnsupportedPartialAudit(ValueError):
    """A preserved scientific failure whose partial arithmetic needs its own audit."""


def need(condition, message):
    if not bool(condition):
        raise ValueError(message)


def valid_sha(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def identity(path, cap=2 * 1024**3):
    path = Path(path)
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and not path.is_symlink(), 'Regular input file ' + str(path))
    need(0 <= st.st_size <= cap, 'Input size bound ' + str(path))
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    need(path.stat().st_size == st.st_size, 'Stable input size')
    return {'bytes': st.st_size, 'sha256': h.hexdigest()}


def pinned(path, value, cap=2 * 1024**3):
    need(valid_sha(value), 'Explicit SHA256 pin')
    item = identity(path, cap)
    need(item['sha256'] == value, 'Caller pin mismatch ' + str(path))
    return item


def read_json(path, pin=None):
    if pin is None:
        identity(path, 32 * 1024**2)
    else:
        pinned(path, pin, 32 * 1024**2)
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON constant ' + value)
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid)


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def archive(path, expected, cap=2 * 1024**3):
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        need(len(entries) == len(expected) and {e.filename for e in entries} == {k + '.npy' for k in expected},
             'Exact NPZ inventory')
        need(all(not e.is_dir() for e in entries) and sum(e.file_size for e in entries) <= cap,
             'NPZ uncompressed size bound')
    with np.load(path, allow_pickle=False) as z:
        return {name: z[name].copy() for name in z.files}


def same_bits(a, b, label):
    need(a.shape == b.shape and a.dtype == b.dtype, 'Prefix dtype/shape ' + label)
    need(a.tobytes(order='C') == b.tobytes(order='C'), 'Exact prefix bits ' + label)


def check_outer(outer, args, intent):
    need(outer.get('passed') is True and outer.get('known_terminated') is True and
         type(outer.get('returncode')) is int and outer['returncode'] == 0 and
         type(outer.get('processes')) is int and outer['processes'] == 1 and outer.get('failure') is None and
         not outer.get('cpu_accounting_error'), 'Clean single candidate process')
    limit = outer['limit_seconds']
    need(type(limit) in (int, float) and math.isfinite(limit) and 0 < limit <= 120,
         'Candidate outer bound')
    for key in ('wall_seconds', 'cpu_seconds'):
        value = outer[key]
        need(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= limit,
             'Candidate measured bound ' + key)
    command = outer['command']
    need(type(command) is list and len(command) >= 3 and command[1] == '-B' and
         Path(command[2]).resolve() == args.driver.resolve(), 'Candidate executable binding')
    tail = command[3:]
    need(len(tail) % 2 == 0 and len(set(tail[::2])) == len(tail[::2]), 'Unique candidate arguments')
    options = dict(zip(tail[::2], tail[1::2]))
    need(set(options) == {'--bundle', '--bundle-sha256', '--plan', '--plan-sha256',
                          '--arm', '--output', '--allowance'}, 'Closed candidate argument surface')
    for option, path in (('--bundle', args.bundle.parent), ('--plan', args.plan),
                         ('--output', args.case_result.parent)):
        need(Path(options[option]).resolve() == path.resolve(), 'Candidate argument path ' + option)
    need(options['--bundle-sha256'] == args.bundle_sha256 and options['--plan-sha256'] == args.plan_sha256 and
         options['--arm'] == args.arm, 'Candidate argument identities/arm')
    need(float(options['--allowance']) == intent['allowance_seconds'] and
         0 < intent['allowance_seconds'] <= 120, 'Candidate allowance identity')
    need(intent['environment'] == {name: '1' for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS',
                                                        'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')},
         'Candidate single-thread environment intent')
    need(intent['sampled_rss_and_output_limit_bytes'] == 2 * 1024**3, 'Candidate memory/output sample bound')


def case_resources(record, outer):
    for inner, measured in (('case_wall_seconds', 'wall_seconds'), ('case_cpu_seconds', 'cpu_seconds')):
        value = record[inner]
        need(type(value) in (float, int) and math.isfinite(value) and 0 <= value <= outer[measured] + 1e-6,
             'Candidate inner cost covered by parent measurement ' + inner)
    for key in ('peak_sampled_rss_bytes', 'peak_sampled_output_bytes'):
        need(type(record[key]) is int and 0 <= record[key] <= 2 * 1024**3,
             'Candidate declared sample bound ' + key)


def case_scope(record, arm):
    need(record.get('case_id') == CASE and record.get('arm') == arm and record.get('status') in SCIENTIFIC,
         'Actual fixed-case scientific disposition')
    need(record.get('no_reference_inputs') is True and record.get('performance_result') is None and
         type(record.get('child_processes_launched')) is int and record['child_processes_launched'] == 0 and
         type(record.get('candidate_invocations_started')) is int and record['candidate_invocations_started'] == 1,
         'Exactly one reference-free numerical candidate and zero child processes')


def check_bundle(path, manifest):
    directory = path.parent
    need(directory.is_dir() and not directory.is_symlink() and
         {p.name for p in directory.iterdir()} == {'manifest.json', 'h32_csr.npz', 'solver-inputs.npz'},
         'Closed reference-free solver directory')
    need(set(manifest) == {'schema', 'case_id', 'files', 'n', 'nnz', 'vector_names', 'vector_dtype'} and
         manifest['schema'] == 'r1-1000-fp32-solver-only-v1' and manifest['case_id'] == CASE,
         'Exact new solver manifest')
    need(type(manifest['n']) is int and manifest['n'] == 3000 and type(manifest['nnz']) is int and
         3000 <= manifest['nnz'] <= 3000**2, 'New matrix dimensions/count range')
    need(manifest['vector_names'] == ['chi', 'B', 'w'] and manifest['vector_dtype'] == 'float32' and
         set(manifest['files']) == {'h32_csr.npz', 'solver-inputs.npz'}, 'Exact solver vector inventory')
    paths = {}
    for name, pin in manifest['files'].items():
        paths[name] = directory / name
        pinned(paths[name], pin)
    return paths


def check_reference(result, audit, args, manifest):
    need(result.get('schema') == 'r1-1000-represented-h32-reference-v1' and
         result.get('case_id') == CASE and result.get('status') == 'PASS_REPRESENTED_H32_REFERENCE' and
         result.get('failed_gates') == [] and 'exception' not in result, 'Passing new reference result')
    need(isinstance(result.get('gates'), dict) and result['gates'] and
         all(type(v) is bool and v for v in result['gates'].values()), 'Every reference gate passed')
    need(audit.get('status') == 'PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE' and
         audit.get('case_id') == CASE and audit.get('result_sha256') == args.reference_result_sha256 and
         audit.get('solver_only_isolation_passed') is True and audit.get('audit_factorizations') == 0 and
         audit.get('audit_rhs_solves') == 0, 'Independent new reference qualification')
    need(audit['reference_outputs'] == result['outputs'] and
         audit['source_validation_sha256'] == result['source_validation_sha256'],
         'Reference audit/output/source agreement')
    need(set(result['outputs']) == REFERENCE_OUTPUTS, 'Reference exact numerical output map')
    refbase = args.reference_result.parent
    for name, spec in result['outputs'].items():
        need(type(spec) is dict and set(spec) == {'bytes', 'sha256'} and type(spec['bytes']) is int and
             spec['bytes'] > 0 and valid_sha(spec['sha256']), 'Reference output identity schema')
        need(identity(refbase / name) == spec, 'Reference output unchanged ' + name)
    need(identity(args.bundle) == result['outputs']['solver-only/manifest.json'],
         'Candidate bundle is this new qualified reference bundle')
    for name, pin in manifest['files'].items():
        need(pin == result['outputs']['solver-only/' + name]['sha256'], 'Candidate/reference input agreement')
    return refbase / 'reference' / 'reference-vectors.npz'


def model_setup(observed, H):
    lengths = np.diff(H.indptr)
    expected = dict(
        coefficient_products_per_call=int(H.nnz),
        add_sub_operations_per_call=4*int(H.nnz),
        accumulation_order='canonical CSR row order; zero initial sum and correction',
        persistent_numpy_bytes=int(H.nnz)*(np.dtype(np.intp).itemsize+H.indices.dtype.itemsize+H.data.dtype.itemsize),
        accumulator_bytes_per_call=8*H.shape[0],
        maximum_active_rows=int(np.count_nonzero(lengths)),
        maximum_row_entries=int(lengths.max(initial=0)),
        memory_note='CPU model only; array bytes exclude Python objects and transient gather/ufunc arrays; not a per-PE footprint')
    need(observed == expected, 'Kahan CPU model setup and component bytes')
    return expected


def disposition(source_status, trace):
    need(source_status in SCIENTIFIC, 'Known scientific source status')
    if source_status == 'NUMERICAL_BREAKDOWN':
        need(trace.get('breakdown_verified') is True, 'Numerical breakdown independently verified')
        return {'scientific_outcome': 'AUDITED_NUMERICAL_BREAKDOWN', 'scientific_gate_pass': False,
                'false_online_candidate': False, 'complete_trace_verified': False}
    need('endpoint_quality' in trace and type(trace['endpoint_quality'].get('joint_pass')) is bool,
         'Independent endpoint quality disposition')
    passed = source_status == 'ONLINE_CANDIDATE_RETURNED' and trace['endpoint_quality']['joint_pass']
    false = source_status == 'ONLINE_CANDIDATE_RETURNED' and not trace['endpoint_quality']['joint_pass']
    outcome = 'TRUE_ONLINE_ACCEPTANCE' if passed else ('FALSE_ONLINE_ACCEPTANCE' if false else source_status)
    return {'scientific_outcome': outcome, 'scientific_gate_pass': passed,
            'false_online_candidate': false, 'complete_trace_verified': True}


def load_kernel(args):
    need(args.kernel.name == 'audit_trace.py' and args.association.name == 'independent_association.py' and
         args.contract.name == 'trace_contract.py' and args.kernel.parent.resolve() ==
         args.association.parent.resolve() == args.contract.parent.resolve(), 'Agreed independent helper names/directory')
    helpers = (('independent_association', args.association), ('audit_trace', args.kernel),
               ('trace_contract', args.contract))
    for name, path in helpers:
        if name in sys.modules:
            need(Path(sys.modules[name].__file__).resolve() == path.resolve(), 'No foreign cached audit helper')
    sys.path.insert(0, str(args.kernel.parent.resolve()))
    loaded = {}
    for name, path in helpers:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        loaded[name] = module
    return loaded['audit_trace'], loaded['trace_contract']


def audit(args):
    need(args.arm in ARMS, 'Fixed policy arm')
    need(all(os.environ.get(key) == '1' for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                                                   'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS')),
         'Single-thread audit environment')
    inputs = {}
    for name in BASE_PATHS:
        key = name.replace('-', '_'); path = getattr(args, key)
        inputs[name] = {'path': str(path.resolve()), **pinned(path, getattr(args, key + '_sha256'))}
    need(args.bundle.name == 'manifest.json' and args.case_result.name == 'result.json' and
         args.vectors.name == 'vectors.npz' and args.vectors.parent.resolve() == args.case_result.parent.resolve(),
         'Case/bundle path ABI')
    need(args.driver.parent.resolve() == args.core.parent.resolve() == args.model.parent.resolve() == args.kahan.parent.resolve() and
         args.core.name == 'core.py' and args.model.name == 'blocked_model.py' and args.kahan.name == 'kahan_model.py' and args.driver.name == 'driver.py',
         'Production source sibling identity')
    record = read_json(args.case_result, args.case_result_sha256)
    case_scope(record, args.arm)
    scripts = {'core.py': args.core_sha256, 'blocked_model.py': args.model_sha256,
               'kahan_model.py': args.kahan_sha256, 'driver.py': args.driver_sha256}
    need(record['scripts'] == scripts and record['bundle_sha256'] == args.bundle_sha256 and
         record['plan_sha256'] == args.plan_sha256 and record['vectors_sha256'] == args.vectors_sha256,
         'Case code/plan/input/trace identities')
    case_dir = args.case_result.parent
    need({p.name for p in case_dir.iterdir()} == {'intent.json', 'result.json', 'vectors.npz'},
         'Closed case evidence directory')
    intent = read_json(case_dir / 'intent.json')
    inputs['case-intent'] = {'path': str((case_dir / 'intent.json').resolve()), **identity(case_dir / 'intent.json')}
    for key in ('case_id', 'arm', 'scripts', 'bundle_sha256', 'plan_sha256', 'no_reference_inputs', 'performance_result'):
        need(intent[key] == record[key], 'Case intent binding ' + key)
    need(intent['status'] == 'FAIL_PREFLIGHT' and type(intent['candidate_invocations_started']) is int and
         intent['candidate_invocations_started'] == 0, 'Prospective zero-invocation intent')
    need(Path(intent['bundle']).resolve() == args.bundle.parent.resolve() and
         Path(intent['plan']).resolve() == args.plan.resolve() and
         intent['expected_arm_order'] == list(ARMS) and intent['root_enforces_cross_process_order'] is True,
         'Prospective input/plan/order intent')
    outer = read_json(args.source_outer, args.source_outer_sha256)
    check_outer(outer, args, intent)
    case_resources(record, outer)
    need(sum(p.stat().st_size for p in case_dir.iterdir()) <= 2 * 1024**3, 'Actual case output total bound')
    manifest = read_json(args.bundle, args.bundle_sha256)
    need(record['bundle_manifest'] == manifest, 'Recorded new bundle metadata')
    paths = check_bundle(args.bundle, manifest)
    reference = read_json(args.reference_result, args.reference_result_sha256)
    refaudit = read_json(args.reference_audit, args.reference_audit_sha256)
    refpath = check_reference(reference, refaudit, args, manifest)
    for label, path in {**paths, 'reference-vectors': refpath}.items():
        inputs[label] = {'path': str(path.resolve()), **identity(path)}
    def guard():
        if time.perf_counter() - START > 120. or time.process_time() > 120.:
            raise TimeoutError('120-second independent audit bound')
    guard()
    csr = archive(paths['h32_csr.npz'], CSR_KEYS)
    need(csr['format'].shape == () and csr['format'].item() == b'csr' and
         np.array_equal(csr['shape'], [3000, 3000]) and csr['data'].dtype == np.float32,
         'Represented CSR archive ABI')
    H = sparse.load_npz(paths['h32_csr.npz'])
    need(H.has_canonical_format and H.has_sorted_indices and H.nnz == manifest['nnz'] and
         np.isfinite(H.data).all(), 'New represented canonical matrix')
    vectors = archive(paths['solver-inputs.npz'], {'chi', 'B', 'w'})
    for a in vectors.values():
        need(a.dtype == np.float32 and a.shape == (3000,) and np.isfinite(a).all(), 'Frozen FP32 solver vector ABI')
    refarrays = archive(refpath, REF_KEYS)
    model_setup(record['checkpoint_model_setup'], H)
    qref = refarrays['q_kkt']
    need(qref.dtype == np.float64 and qref.shape == (3000,) and np.isfinite(qref).all(), 'New qualified charge reference')
    arrays = archive(args.vectors, set(record['array_inventory']))
    for name, a in arrays.items():
        need(record['array_inventory'][name] == {'shape': list(a.shape), 'dtype': str(a.dtype)},
             'Exact recorded trace array ABI ' + name)
    kernel, contract = load_kernel(args)
    if record['status'] == 'NUMERICAL_BREAKDOWN':
        raise UnsupportedPartialAudit('Partial numerical breakdown retained; complete-trace proof is not applicable')
    else:
        contract.trace_inventory(arrays, record, 3000, args.arm)
        trace = kernel.audit_trace(H, vectors['chi'], vectors['B'], vectors['w'], args.arm,
                                   arrays, record, 200, qref, guard)
    outcome = disposition(record['status'], trace)
    guard()
    # This control reuses the same qualified R1_1000 operator, not the old
    # plan/core. Authenticate the previous CSR trace through its prior audit.
    for name in PREFIX_PATHS:
        key = name.replace('-', '_'); path = getattr(args, key); pin = getattr(args, key + '_sha256')
        need(path is not None, 'Kahan control requires the previously audited CSR prefix')
        inputs[name] = {'path': str(path.resolve()), **pinned(path, pin)}
    prior = read_json(args.prefix_result, args.prefix_result_sha256)
    prior_audit = read_json(args.prefix_audit, args.prefix_audit_sha256)
    need(prior['case_id'] == CASE and prior['arm'] == 'csr' and prior['status'] in SCIENTIFIC and
         prior['bundle_sha256'] == args.bundle_sha256 and prior['vectors_sha256'] == args.prefix_vectors_sha256,
         'Same qualified R1_1000 CSR input/trace identities')
    need(prior_audit['status'] == 'PASS_INDEPENDENT_POLICY_TRACE_AUDIT' and prior_audit['arm'] == 'csr' and
         prior_audit['case_result_sha256'] == args.prefix_result_sha256 and
         prior_audit['vectors_sha256'] == args.prefix_vectors_sha256 and
         prior_audit['reference_result_sha256'] == args.reference_result_sha256,
         'Previous CSR prefix already independently audited')
    previous = archive(args.prefix_vectors, set(prior['array_inventory']))
    contract.trace_inventory(previous, prior, 3000, 'csr')
    prefix = contract.prefix_check(arrays, record, previous, prior)
    for name, item in inputs.items():
        need(identity(Path(item['path'])) == {k: item[k] for k in ('bytes', 'sha256')},
             'Post-audit immutable identity ' + name)
    guard()
    return {'status': 'PASS_INDEPENDENT_POLICY_TRACE_AUDIT', 'case_id': CASE, 'arm': args.arm,
            'source_status': record['status'], 'trace': trace, **outcome, 'prefix': prefix,
            'case_result_sha256': args.case_result_sha256, 'vectors_sha256': args.vectors_sha256,
            'reference_result_sha256': args.reference_result_sha256,
            'reference_audit_sha256': args.reference_audit_sha256,
            'source_solver_calls_by_audit': 0, 'reference_solves_by_audit': 0,
            'audit_H_equivalents': trace['audit_only_H_applications'], 'inputs': inputs,
            'scope': 'One Kahan checkpoint CPU control on existing R1_1000; no native/device performance or chemistry claim'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--arm', choices=ARMS, required=True)
    p.add_argument('--output', type=Path, required=True)
    for name in BASE_PATHS:
        p.add_argument('--' + name, type=Path, required=True)
        p.add_argument('--' + name + '-sha256', required=True)
    for name in PREFIX_PATHS:
        p.add_argument('--' + name, type=Path)
        p.add_argument('--' + name + '-sha256')
    args = p.parse_args(argv)
    args.output.mkdir(exist_ok=False)
    write_json(args.output / 'intent.json', {'arm': args.arm,
        'caller_inputs': {name: {'path': str(getattr(args, name.replace('-', '_'))),
                               'sha256': getattr(args, name.replace('-', '_') + '_sha256')}
                         for name in BASE_PATHS}, 'maximum_cpu_wall_seconds': 120.})
    try:
        result = audit(args)
    except UnsupportedPartialAudit as exc:
        result = {'status': 'UNVERIFIED_PARTIAL_NUMERICAL_BREAKDOWN', 'case_id': CASE, 'arm': args.arm,
                  'error': str(exc), 'complete_trace_verified': False,
                  'source_solver_calls_by_audit': 0, 'reference_solves_by_audit': 0}
    except Exception as exc:
        result = {'status': 'FAIL_INDEPENDENT_POLICY_TRACE_AUDIT', 'case_id': CASE, 'arm': args.arm,
                  'error': repr(exc), 'traceback': traceback.format_exc(),
                  'source_solver_calls_by_audit': 0, 'reference_solves_by_audit': 0}
    result.update(auditor_sha256=identity(Path(__file__))['sha256'],
                  active_wall_seconds=time.perf_counter() - START,
                  process_cpu_seconds_before_terminal_write=time.process_time())
    if max(result['active_wall_seconds'], result['process_cpu_seconds_before_terminal_write']) > 120.:
        result['status'] = 'FAIL_INDEPENDENT_POLICY_AUDIT_BUDGET'
    write_json(args.output / 'result.json', result)
    print(json.dumps({key: result.get(key) for key in ('status', 'arm', 'scientific_outcome',
                       'scientific_gate_pass', 'false_online_candidate', 'error')}))
    return 0 if result['status'] == 'PASS_INDEPENDENT_POLICY_TRACE_AUDIT' else 2


if __name__ == '__main__':
    raise SystemExit(main())


