"""Post-hoc numerical diagnosis of the preserved clock-reset capture.

The original full gate remains FAILED. Only its exact, source-ordered final
timing failure admits this diagnostic. No checker or tolerance is replaced.
Uses the original Hp, reduction, recurrence and descriptive-quality functions.
No network, SDK, compiler, new simulation or accepted-solver verdict.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
GRID = HERE.parent / 'grid_pilot_v1'
RECEIPT_SHA = '9916f0e98d29055631d7a188908c9f45ff493b27f2d5e8bcab3bd3d3df4d6c1f'
CAPTURE_SHA = 'c7ed1387f26b6e867ef472979be3d83a4c6171e495484912a2ffd2084630ded0'
FAILURE_SHA = 'e495d9c362dc8e9338cf0f71e49d1231b42c78d7203b5602975b58a0e17b5c0b'
AUDITOR_SHA = 'd013f18ce13dde9392635b35a9db9a8b86cc54b5f841d715a638780db3d6d24a'
ACK_SHA = '5c8dc4c904a5493a6e935e8532a8b69731204ee91372a0c275b9a0ccc379fd07'
QUALITY_SHA = '64063facf3dd9e15635ce9b70b7ce86ba88c9afbd966a106d58701fddbe73cc3'
TIME_PATH = WORKSPACE / 'halo_transport_prototype_20260909/v1/resource-inspection-v1/011-internal.csl'
TIME_SHA = '4a0cf8108833e22d7bb6b3e91b8ab6dba775f03cafb522dc0a835719988d2c8a'
EXPECTED_ERROR = 'time: nine strictly ordered nonzero coarse markers'
PASS = 'PASS_POSTHOC_CAPTURED_MATH_DIAGNOSTIC_TIMING_INVALID'


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def bound(path, digest, maximum=200000):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= maximum,
         'Bounded regular local file: ' + str(path))
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == digest, 'Exact preserved identity: ' + str(path))
    return raw


def module(path, digest, name):
    raw = bound(path, digest)
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    exec(compile(raw, str(path), 'exec'), result.__dict__)
    return result


def timing_only_failure(protocol):
    need(protocol.get('status') == 'FAIL_CAPTURE_PROTOCOL_OR_TIMING'
         and protocol.get('error') == EXPECTED_ERROR
         and protocol.get('complete_capture') is False
         and protocol.get('terminal_reason') == 1
         and protocol.get('completed_updates') == 2
         and protocol.get('input_identity_checked') is True,
         'Only the exact complete-path final clock-order failure admits diagnosis')


def reset_source_evidence(auditor):
    kernel = bound(auditor.SOURCE_TREE / 'kernel.csl', auditor.KERNEL_SHA)
    timer = bound(TIME_PATH, TIME_SHA)
    # Both functions are source-pinned; these anchors document the mechanism.
    operator = kernel.split(b'fn start_operator() void {', 1)[1].split(
        b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN', 1)[0]
    pilot = kernel.split(b'fn pilot_start() void {', 1)[1]
    need(operator.count(b'timestamp.enable_tsc();') == 1 and
         pilot.count(b'timestamp.enable_tsc();') == 1 and
         kernel.count(b'timestamp.enable_tsc();') == 2, 'Initial and each-H clock enables')
    enable = timer.split(b'fn enable_tsc() void {', 1)[1].split(b'fn disable_tsc()', 1)[0]
    need(enable.count(b'reset_tsc_counter();') == 1, 'Installed SDK enable resets clock')
    return dict(kernel_sha256=auditor.KERNEL_SHA, sdk_timer=identity(timer),
                clock_resets_at_initialization_and_each_H=True,
                global_monotonic_time_valid=False, repaired_capture=False)


def compute_math_and_quality(auditor, quality, capture, inputs, auditors):
    matrix, matrix_pin = auditor.load_matrix()
    mathematics = auditor.audit_complete_math(capture, inputs, matrix, auditors)
    need(mathematics['hp_pass'] is True, 'Captured Hp arithmetic must pass original gamma112 checks')
    # This is a new explicitly post-hoc diagnostic admission, NOT a call or a
    # forged PASS input to the old quality tool's full-qualification CLI.
    _, quality_sources = quality.authenticated_auditor()
    trace = auditor.decode_trace(capture)
    import numpy as np
    charges = [np.zeros(3000, dtype='f4')] + [
        trace['q'][k][inputs['old_to_new']].copy() for k in range(2)]
    rows = [dict(step=k, original_order_q=identity(q.tobytes()),
                 **quality.quality(matrix, inputs['original_values']['chi'], q))
            for k, q in enumerate(charges)]
    return dict(matrix_pin=matrix_pin, math=mathematics,
                descriptive_quality=dict(rows=rows, source_pins=quality_sources,
                    matrix_product_precision='offline host FP64 CSR', additional_host_H_products=3,
                    quality_thresholds_applied=False, accepted_endpoint=False,
                    reference_charge_error_checked=False))


def run():
    ack = module(HERE / 'acknowledge_once.py', ACK_SHA, 'posthoc_local_custody_only')
    custody = ack.verify_local(RECEIPT_SHA)  # Pure local verification; never acknowledge().
    need(custody['operation']['status'] == 'PASS_RUNTIME_TERMINAL_READBACK_ONLY'
         and custody['operation_returncode'] == 0, 'Successful recorded execution/readback')
    auditor = module(GRID / 'audit_pilot_capture.py', AUDITOR_SHA, 'posthoc_original_auditor')
    quality = module(GRID / 'pilot_quality_diagnostics.py', QUALITY_SHA, 'posthoc_original_quality')
    failure_raw = bound(GRID / 'runtime-v2-numerical-audit-v1/result.json', FAILURE_SHA)
    failure = json.loads(failure_raw)
    need(failure['status'] == 'UNQUALIFIED_CAPTURE_NO_NUMERICAL_AUDIT'
         and failure['capture']['sha256'] == CAPTURE_SHA
         and failure['supplied_receipt_sha256'] == RECEIPT_SHA, 'Exact preserved failed full gate')
    timing_only_failure(failure['protocol_timing'])
    capture_raw = bound(HERE / 'runtime-v2/retrieved/output/capture.npz', CAPTURE_SHA, 8000000)
    capture = auditor.decode_capture_bytes(capture_raw, CAPTURE_SHA)
    auditors, helper_pins = auditor.load_auditors()
    sources = auditor.check_sources(auditor.SOURCE_TREE, auditor.KERNEL_SHA, auditors)
    reset = reset_source_evidence(auditor)
    inputs = auditor.load_inputs()
    protocol = auditors['protocol'].audit_capture(capture, inputs['expected_input_bits'])
    timing_only_failure(protocol)
    need(protocol == failure['protocol_timing'], 'Original full protocol failure reproduced exactly')
    # Source-ordered frozen checker performs all terminal masks, all-owner
    # scalar agreement and both H protocol checks BEFORE the final audit_timing.
    # Explicitly recheck both H records without manufacturing a global timeline.
    h_protocol = [auditors['protocol'].audit_h_protocol(capture['pilot_h_trace'].tolist(), k)
                  for k in (1, 2)]
    result = dict(status='FAIL_POSTHOC_MATH_DIAGNOSTIC', capture=identity(capture_raw),
        receipt_sha256=RECEIPT_SHA, local_receipt_inventory_reverified=True,
        receipt_verified_files=custody['files'], original_full_gate=failure['status'],
        preserved_failure=identity(failure_raw), original_protocol=protocol,
        source_order_admission='All frozen non-timing checks precede this exact final clock-order assertion.',
        sources=sources, audit_helpers=helper_pins, inputs=inputs['pins'],
        reset_source_evidence=reset, h_protocol=h_protocol,
        posthoc_analysis=True, original_full_gate_passed=False, timing_qualified=False,
        full_solver_qualified=False, accepted_endpoint=False,
        native_scalar_accuracy_certified=False, performance_comparison_valid=False,
        runtime_sessions=0, compiler_invocations=0, network_connections=0,
        limitations=['The failed original full gate remains unchanged.',
            'This diagnoses captured Hp, ADD and vector recurrence only.',
            'Division and sqrt outputs are observed operands, with equation errors reported, not universally certified.',
            'Two updates do not establish a converged QEq solution or a speedup.'])
    try:
        result.update(compute_math_and_quality(auditor, quality, capture, inputs, auditors))
    except Exception as exc:
        result['error'] = repr(exc)
    else:
        result['status'] = PASS
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh exclusive local diagnostic output')
    output.mkdir(exist_ok=False)
    result = dict(status='FAIL_POSTHOC_DIAGNOSTIC_ADMISSION', original_full_gate_passed=False,
                  timing_qualified=False, full_solver_qualified=False)
    try:
        result = run()
    except Exception as exc:
        result['error'] = repr(exc)
    with (output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'error', 'timing_qualified') if k in result}))
    return 0 if result['status'] == PASS else 2


if __name__ == '__main__':
    raise SystemExit(main())
