"""Descriptive host-FP64 quality of q0/q1/q2 after a qualified captured pilot.

No solver, SDK, network, acceptance threshold, or native-accuracy certificate.
Actual matrix products are permitted only after receipt/capture/audit binding.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
AUDITOR_PATH = HERE / 'audit_pilot_capture.py'
AUDITOR_SHA = 'd013f18ce13dde9392635b35a9db9a8b86cc54b5f841d715a638780db3d6d24a'
DEFINITION_PATH = WORKSPACE / 'continuation_research_20260911/warm_start_v1/review/audit_trace.py'
DEFINITION_SHA = '4be62ce0bfef5aeb6b9c10d6c8a4b5f6dd51a8dec82d6226250086cdaacbb5cf'
CORE_PATH = WORKSPACE / 'continuation_research_20260911/warm_start_v1/candidate/core.py'
CORE_SHA = '0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a'
RUNTIME_JOB = 'resident-grid50x30-runtime-v1-20260916'
CAPTURE_NAME = 'output/capture.npz'
COMPLETE = 'COMPLETED_DESCRIPTIVE_HOST_FP64_QUALITY_ONLY'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def sha_argument(value):
    need(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None,
         'Explicit lowercase SHA256 required')
    return value


def read_bound(path, expected_sha, limit):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit,
         'Bounded regular non-symlink file')
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == sha_argument(expected_sha), 'Exact supplied file identity')
    return raw


def authenticated_auditor():
    pins = {}
    for name, path, digest in (('auditor', AUDITOR_PATH, AUDITOR_SHA),
                              ('prior_quality_definition', DEFINITION_PATH, DEFINITION_SHA),
                              ('prior_recurrence_core', CORE_PATH, CORE_SHA)):
        pins[name] = identity(read_bound(path, digest, 200000))
    spec = importlib.util.spec_from_file_location('grid_quality_bound_auditor', AUDITOR_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, pins


def validate_binding(capture_identity, receipt, receipt_sha, audited, auditor):
    """Validate supplied audit identity separately before calling this function."""
    need(receipt.get('job') == RUNTIME_JOB and type(receipt.get('returncode')) is int
         and receipt['returncode'] == 0, 'Successful runtime receipt identity')
    need(receipt.get('guard_phase') == 'awaiting_results' and receipt.get('shutdown_armed') is False,
         'Preserved receipt guard contract')
    need(receipt.get('files', {}).get(CAPTURE_NAME) == capture_identity,
         'Receipt binds exact captured bytes')
    need(audited.get('status') == auditor.PASS and audited.get('capture') == capture_identity,
         'Successful complete audit of this exact capture')
    need(audited.get('supplied_receipt_sha256') == receipt_sha,
         'Audit names this exact receipt')
    need(audited.get('geometry') == dict(width=50,height=30,owners=1500,local_size=2,n=3000),
         'Fresh L2 geometry')
    protocol = audited.get('protocol_timing', {})
    need(protocol.get('status') == 'PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY'
         and protocol.get('complete_capture') is True, 'Complete two-update protocol audit')
    mathematics = audited.get('math', {})
    replay = mathematics.get('replay', {})
    need(replay.get('status') == 'PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY'
         and replay.get('local_contributions_checked') is True
         and replay.get('global_reduction_checked') is True
         and replay.get('scalar_accuracy_certified') is False,
         'Complete captured recurrence and reduction audit')
    products = mathematics.get('h_products', [])
    need(mathematics.get('hp_pass') is True and len(products) == 2
         and [p.get('epoch') for p in products] == [1,2]
         and all(p.get('accepted') is True for p in products), 'Both captured Hp audits accepted')
    sources = audited.get('local_sources', {})
    for name, digest in (('kernel', auditor.KERNEL_SHA), ('fragment', auditor.FRAGMENT_SHA),
                         ('native', auditor.NATIVE_SHA)):
        need(sources.get(name, {}).get('sha256') == digest, 'Audit source binding: '+name)
    for name, (_, digest) in auditor.HELPER_PINS.items():
        need(audited.get('audit_helpers', {}).get(name, {}).get('sha256') == digest,
             'Audit helper binding: '+name)
    return dict(receipt_capture_entry_verified=True, complete_audit_bound=True,
                entire_receipt_inventory_reverified=False, remote_process_custody_reverified=False)


def quality(H, chi, q):
    """Same residual/neutrality definitions as prior true_quality; no gates.

    H32 and chi32 are the represented system, q32 the saved state. Arithmetic
    here is host FP64 with math.fsum projection/norm totals, not exact arithmetic.
    """
    need(sparse.isspmatrix_csr(H) and H.dtype == np.dtype('f4')
         and H.shape[0] == H.shape[1] > 0 and H.has_canonical_format
         and H.has_sorted_indices and np.isfinite(H.data).all(), 'Canonical finite represented FP32 CSR')
    n = H.shape[0]
    for name, value in (('chi',chi),('q',q)):
        need(isinstance(value,np.ndarray) and value.dtype == np.dtype('f4')
             and value.shape == (n,) and np.isfinite(value).all(), 'Finite FP32 '+name)
    q64 = q.astype(np.float64)
    g = H.astype(np.float64) @ q64 + chi.astype(np.float64)
    need(np.isfinite(g).all(), 'Finite host FP64 represented gradient')
    projected = g - math.fsum(g)/n
    c = chi.astype(np.float64)
    c = c - math.fsum(c)/n
    denominator = math.sqrt(math.fsum(float(v)*float(v) for v in c))
    numerator = math.sqrt(math.fsum(float(v)*float(v) for v in projected))
    eta = numerator/denominator if denominator else numerator
    charge_sum = math.fsum(q64)
    l1 = math.fsum(abs(v) for v in q64)
    need(l1 != 0 or np.all(q64 == 0), 'Zero L1 requires exactly zero q')
    xi = abs(charge_sum)/l1 if l1 else 0.0
    result = dict(projected_residual_l2=numerator, projected_chi_l2=denominator,
                  eta_true_host_fp64=eta, charge_sum=charge_sum,
                  absolute_charge_sum=abs(charge_sum), charge_l1=l1,
                  scaled_neutrality=xi, zero_denominator_absolute_fallback=denominator==0)
    need(all(math.isfinite(v) for k,v in result.items() if type(v) is float), 'Finite diagnostic metrics')
    return result


def run_diagnostics(capture_path, capture_sha, receipt_path, receipt_sha, audit_path, audit_sha):
    receipt_raw = read_bound(receipt_path, receipt_sha, 32000000)
    audit_raw = read_bound(audit_path, audit_sha, 32000000)
    capture_raw = read_bound(capture_path, capture_sha, 8000000)
    receipt, audited = json.loads(receipt_raw), json.loads(audit_raw)
    auditor, source_pins = authenticated_auditor()
    binding = validate_binding(identity(capture_raw), receipt, receipt_sha, audited, auditor)
    # No actual H product is computed before this closed receipt/audit gate.
    captured = auditor.decode_capture_bytes(capture_raw, capture_sha)
    inputs = auditor.load_inputs()
    matrix, matrix_pin = auditor.load_matrix()
    need(audited.get('input_pins') == inputs['pins'] and audited.get('matrix_pin') == matrix_pin,
         'Audited and current frozen represented inputs agree')
    trace = auditor.decode_trace(captured)
    inverse = inputs['old_to_new']
    charges = [np.zeros(3000,dtype='f4')] + [trace['q'][k][inverse].copy() for k in range(2)]
    rows = []
    for step, q in enumerate(charges):
        rows.append(dict(step=step, state='zero initialization' if step==0 else 'captured update',
                         original_order_q=identity(q.tobytes()),
                         **quality(matrix,inputs['original_values']['chi'],q)))
    initial = rows[0]['eta_true_host_fp64']
    for row in rows:
        row['eta_ratio_to_q0'] = row['eta_true_host_fp64']/initial if initial else None
    return dict(status=COMPLETE, capture=identity(capture_raw), receipt=identity(receipt_raw),
                numerical_audit=identity(audit_raw), binding=binding, source_pins=source_pins,
                frozen_inputs=dict(**inputs['pins'],matrix=matrix_pin), rows=rows,
                formulas=dict(projector='P(v)=v-1*fsum(v)/n',
                    eta='||P(H32*q32+chi32)||_2 / ||P(chi32)||_2; numerator if denominator is zero',
                    neutrality='charge_sum=fsum(q32); xi=abs(charge_sum)/fsum(abs(q32)); xi=0 for q=0'),
                diagnostic_H_products=3, matrix_product_precision='host FP64 CSR',
                quality_thresholds_applied=False, accepted_endpoint=False,
                native_scalar_accuracy_certified=False, full_solver_qualified=False,
                limitations=['Host FP64 diagnostics are not exact residual certificates.',
                    'Two updates do not establish convergence, time-to-solution, or a completed QEq solve.',
                    'No reference-solution charge error or final solver gate is evaluated.',
                    'Diagnostic host products are additional offline work, not device solver performance.',
                    'The zero initialization is specified by the authenticated kernel, not an extra captured update.'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','receipt','audit'):
        parser.add_argument('--'+name,type=Path,required=True)
        parser.add_argument('--'+name+'-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    need(not args.output.exists(),'Exclusive fresh diagnostic output')
    args.output.mkdir(parents=True,exist_ok=False)
    result=dict(status='DIAGNOSTIC_INPUT_OR_COMPUTATION_ERROR',quality_thresholds_applied=False,
                accepted_endpoint=False,full_solver_qualified=False)
    try:
        result=run_diagnostics(args.capture,args.capture_sha256,args.receipt,args.receipt_sha256,
                               args.audit,args.audit_sha256)
    except Exception as exc:
        result['error']=repr(exc)
    with (args.output/'result.json').open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False); stream.write('\n')
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result['status']==COMPLETE else 2


if __name__=='__main__':
    raise SystemExit(main())
