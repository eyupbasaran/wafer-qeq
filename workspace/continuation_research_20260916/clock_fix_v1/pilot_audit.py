"""Prospective capture audit: new clock-only source, unchanged timing/math gates.

This is local analysis only. Runtime/build custody must be verified separately;
an arbitrary supplied receipt string never certifies that custody.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import types

HERE = Path(__file__).resolve().parent
KERNEL_SHA = '525cad36d58b1cb06ea84aee1d75e500f8159b36b775f1253f56417e0b371fb3'
MANIFEST_SHA = '18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9'
CONTRACT_SHA = 'ee8addd04777831d849c00767592e03aa136f3b29b6b46ed66b42bfe46805cc8'
OLD_AUDIT_SHA = 'd013f18ce13dde9392635b35a9db9a8b86cc54b5f841d715a638780db3d6d24a'


def need(ok, message):
    if not ok: raise ValueError(message)


def load(path, sha, name):
    p = Path(path)
    need(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest() == sha,
         'Exact local audit helper')
    spec = importlib.util.spec_from_file_location(name, p)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def derived(function, **bindings):
    return types.FunctionType(function.__code__, dict(function.__globals__, **bindings),
                              function.__name__, function.__defaults__, function.__closure__)


def configured():
    old = load(HERE.parent / 'grid_pilot_v1/audit_pilot_capture.py', OLD_AUDIT_SHA, 'clock_capture_old')
    contract = load(HERE / 'contract.py', CONTRACT_SHA, 'clock_capture_contract')
    original_check = derived(old.check_sources, KERNEL_SHA=KERNEL_SHA)

    def checked_source(source_tree, expected_kernel_sha, auditors):
        source = Path(source_tree)
        need(source.resolve() == (HERE / 'candidate-full-v1/source').resolve(), 'Only reviewed clock-fixed source')
        files = contract.tree(source.parent); raw = files.pop('manifest.json')
        parent = HERE.parent / 'grid_pilot_v1/full-candidate-50x30-v1'
        proof = contract.validate(files, raw, contract.read(parent / 'manifest.json'),
            contract.read(parent / 'source/kernel.csl'), contract.read(parent / 'source/source-manifest.json'),
            {n: contract.read(HERE / n) for n in ('prepare.py', 'contract.py')}, MANIFEST_SHA)
        # Only the accepted source hash changes. Fragment, native kernel,
        # reductions, capture ABI and all mathematical assertions remain exact.
        checked = original_check(source_tree, expected_kernel_sha, auditors)
        checked['clock_only_source_relation'] = proof
        return checked

    run = derived(old.run_audit, check_sources=checked_source)
    return old, run, checked_source


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--expected-capture-sha256', required=True)
    p.add_argument('--receipt-sha256', required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    need(a.output.resolve().parent == HERE and not a.output.exists(), 'Fresh local audit output')
    a.output.mkdir(exist_ok=False)
    old, run, _ = configured()
    try:
        result = run(a.capture, a.expected_capture_sha256, a.receipt_sha256,
                     HERE / 'candidate-full-v1/source', KERNEL_SHA)
    except Exception as exc:
        result = dict(status='FAIL_LOCAL_PILOT_CAPTURE_AUDIT', error=repr(exc),
                      runtime_custody_verified=False, full_solver_qualified=False)
    result['audit_adapter'] = dict(sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        original_auditor_sha256=OLD_AUDIT_SHA, timing_gate_unchanged=True, mathematical_gates_unchanged=True,
        repaired_captured_timestamps=False, supplied_receipt_is_not_custody_verification=True)
    old.exclusive_json(a.output / 'result.json', result)
    print(json.dumps({k: result[k] for k in ('status', 'error') if k in result}))
    return 0 if result['status'] == old.PASS else 2


if __name__ == '__main__': raise SystemExit(main())
