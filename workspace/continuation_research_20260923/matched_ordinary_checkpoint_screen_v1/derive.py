"""Bind the existing q55 screen to a new compensated build; no remote actions.

Numerical equations, thresholds, fixture bits and transfer/protocol helpers are
unchanged. New outputs are exclusive; the old screen and its failed result stay.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
from compile_evidence import require_completed_compile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'parallel_checkpoint_screen_v1'
COMPILE = HERE.parent / 'matched_ordinary_compile_v1/attempt-v1/retrieved'
OLD_RECEIPT = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
JOB = 'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1'
PINS = {
    'driver/driver.py': '8c7521dd092780b9da296070a425a08b9bfbeb1a03512975cac95c54c9ec2630',
    'driver/operator_driver.py': 'a34c9f2f6852dea1fe1b8cf0331dd58faea14fe4c50ee473e1f439fdd4536582',
    'driver/protocol_validation.py': '55a91e479097619a43a055cf55d9401b5a962e9089ef995353a3a583f7d8f18f',
    'driver/audit_capture.py': 'aee09a62eba475301257120f2c78c188d0aaabe76ef1ccfb613fd53c838a4b76',
    'numerics/screen_numerics.py': '6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6',
    'numerics/PROSPECTIVE_GATES.md': 'a454c788f36f69af0d2d54faec87d9da6b5bdcb0072a4acbeee4a3370a790355',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(raw):
    return {'bytes': len(raw), 'sha256': sha(raw)}


def replace_once(raw, before, after):
    before, after = before.encode(), after.encode()
    need(raw.count(before) == 1, 'Exactly one derivation anchor: ' + before[:80].decode())
    return raw.replace(before, after, 1)


def derive_sources(receipt_sha):
    need(re.fullmatch('[0-9a-f]{64}', receipt_sha) is not None and receipt_sha != OLD_RECEIPT,
         'Explicit new compensated compile receipt')
    originals = {name: (OLD / name).read_bytes() for name in PINS}
    need(all(sha(raw) == PINS[name] for name, raw in originals.items()), 'Preserved parent source identities')
    files = dict(originals)
    driver = replace_once(files['driver/driver.py'],
                          "COMPILE_RECEIPT_SHA = '" + OLD_RECEIPT + "'",
                          "COMPILE_RECEIPT_SHA = '" + receipt_sha + "'")
    driver = replace_once(driver,
        'No compiler, retry, solver, reference oracle, or matrix H2D. The retained\n40x25 build enforces modes 0,1,1,0 across epochs; this driver uses epoch 1 only.',
        'No compiler, retry, solver, reference oracle, or matrix H2D. The matched ordinary\n40x25 build admits only mode 0 at epoch 1 in a fresh session.')
    files['driver/driver.py'] = driver
    audit = files['driver/audit_capture.py']
    for before, after in (
        ("DRIVER_SHA = '" + PINS['driver/driver.py'] + "'", "DRIVER_SHA = '" + sha(driver) + "'"),
        ("JOB = 'qeq-parallel-checkpoint55-runtime-v1-20260923'", "JOB = '" + JOB + "'"),
        ("NAMESPACE = '/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1'", "NAMESPACE = '" + NAMESPACE + "'"),
    ):
        audit = replace_once(audit, before, after)
    files['driver/audit_capture.py'] = audit
    numeric = replace_once(files['numerics/screen_numerics.py'],
                           "COMPILED_RECEIPT_SHA = '" + OLD_RECEIPT + "'",
                           "COMPILED_RECEIPT_SHA = '" + receipt_sha + "'")
    files['numerics/screen_numerics.py'] = numeric
    # Every numerical function is exactly the old function, including checks.
    def functions(raw):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(raw).body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    need(functions(numeric) == functions(originals['numerics/screen_numerics.py']),
         'All numerical functions unchanged')
    for name, raw in files.items():
        if name.endswith('.py'):
            compile(raw, name, 'exec')
    return files, {
        'schema': 'matched-ordinary-checkpoint-screen-derivation-v1',
        'compile_receipt_sha256': receipt_sha, 'job': JOB, 'namespace': NAMESPACE,
        'parent_sha256': PINS, 'files': {name: identity(raw) for name, raw in files.items()},
        'all_numerical_functions_unchanged': True, 'numerical_thresholds_unchanged': True,
        'matrix_and_vector_inputs_unchanged': True, 'protocol_helpers_byte_identical': True,
        'sdk_sessions_launched': 0, 'network_connections': 0,
        'scope': 'Compilation binding and operation identity only; not a numerical outcome.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compile-receipt-sha256', required=True)
    args = parser.parse_args()
    require_completed_compile(args.compile_receipt_sha256)
    # Source generation can only be frozen after actual successful compilation.
    receipt_raw = (COMPILE / 'retrieval-manifest.json').read_bytes()
    need(sha(receipt_raw) == args.compile_receipt_sha256, 'Actual retrieved compile receipt')
    receipt = json.loads(receipt_raw)
    need(receipt['returncode'] == 0, 'Successful compile operation')
    operation_raw = (COMPILE / 'operation.json').read_bytes()
    need(identity(operation_raw) == receipt['files']['operation.json'], 'Receipt-bound compiler outcome')
    operation = json.loads(operation_raw)
    need(operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0
         and operation['stored_compute_images'] == 1000
         and operation['status'].startswith('PASS_COMPILED'), 'Successful all-image compile, no runtime')
    files, manifest = derive_sources(args.compile_receipt_sha256)
    need(not any((HERE / name).exists() for name in [*files, 'derivation.json']), 'No-clobber source generation')
    for name, raw in files.items():
        target = HERE / name
        target.parent.mkdir(exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
    with (HERE / 'derivation.json').open('x') as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False)
    print(json.dumps({'status': 'PASS_LOCAL_SCREEN_DERIVATION_ONLY', **manifest}))


if __name__ == '__main__':
    main()
