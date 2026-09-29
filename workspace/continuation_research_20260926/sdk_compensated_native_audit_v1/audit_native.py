"""Local-only compensated SDK terminal release using authenticated prior gates.

No SSH, compiler, SDK execution or ACK dispatch. The only enlarged default
read allowance is for two exact launch-source files pinned by preparation.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import sys
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
OLD = WINDOW / 'sdk_bridge_native_audit_v1/audit_native.py'
OLD_SHA = '59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838'
SOURCE_SHA = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
POLICY = 'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1'
DEFAULT_LIMIT = 64 * 1024**2
LAUNCH_LIMIT = 96 * 1024**2
# Final reviewed dependencies are frozen before any actual audit can proceed.
PINS = {
    'sdk_compensated_numeric_review_v1/harness/contract.py': 'd17494b9377700e97b0abe19e887e5d13518fd7cc3d031a7614deb13f3005fd7',
    'sdk_compensated_numeric_review_v1/harness/driver.py': '0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38',
    'sdk_compensated_numeric_review_v1/harness/audit.py': 'ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698',
    'sdk_compensated_numeric_review_v1/harness/FREEZE.json': 'a97465b4e12ccb625a27f323e5091b9fd71b3fe95a536e75b8555b8120d85020'}
RUNTIME_PINS = {
    'sdk_compensated_transport_v1/runtime_adapter.py': '144e2d22473c9825a4661814fd7e307a54e0820538f82b78d19894a5435313a6',
    'sdk_compensated_transport_v1/provenance.py': '994500f7a550a641b75767dd5ac1e113b0690ed09312ce119ecd58d11f58360c',
    'sdk_compensated_transport_v1/remote_runtime.py': '4ca962e8cf22ec93983ed0f37fd43fc466e4ae3da6173f86671217d452ed5e52'}


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def once(source, before, after):
    need(source.count(before) == 1, 'Unique outer-audit adaptation anchor: ' + before)
    return source.replace(before, after, 1)


def adapted_source():
    need(OLD.is_file() and not OLD.is_symlink(), 'Preserved regular base auditor')
    before = OLD.stat()
    need(before.st_size <= DEFAULT_LIMIT, 'Bounded base auditor')
    raw = OLD.read_bytes()
    after = OLD.stat()
    need(identity(raw)['sha256'] == OLD_SHA and
         (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
         'Exact stable preserved auditor')
    source = raw.decode('utf8')
    source = source.replace('sdk_bridge_harness_v1', 'sdk_compensated_numeric_review_v1/harness')
    source = source.replace('sdk_bridge_runtime_tools_v1/adapter.py',
                            'sdk_compensated_transport_v1/runtime_adapter.py')
    source = source.replace('sdk_bridge_runtime_tools_v1', 'sdk_compensated_transport_v1')
    source = once(source, "('adapter.py','remote_runtime.py','provenance.py')",
                          "('runtime_adapter.py','remote_runtime.py','provenance.py')")
    source = once(source, 'PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY',
                          'PASS_SDK_COMPENSATED3000_TWO_H_READBACK_ONLY')
    source = once(source, 'PASS_SDK_ORDINARY_TWO_H_NATIVE_SIMULATOR_RELEASE',
                          'PASS_SDK_COMPENSATED_TWO_H_NATIVE_SIMULATOR_RELEASE')
    source = once(source, 'PASS_SDK_TWO_H_LOCAL_AUDIT_PENDING_ACTUAL_ACK',
                          'PASS_SDK_COMPENSATED_TWO_H_LOCAL_AUDIT_PENDING_ACTUAL_ACK')
    source = once(source, 'seed-0 SDK ordinary 2D operator',
                          'seed-0 SDK parallel-Neumaier 2D operator')
    return source


def load_base():
    module = types.ModuleType('sdk_compensated_authenticated_outer_gates')
    module.__file__ = str(Path(__file__).resolve())
    exec(compile(adapted_source(), str(OLD) + '::compensated', 'exec'), module.__dict__)
    module.PINS = dict(PINS)
    module.RUNTIME_PINS = dict(RUNTIME_PINS)
    return module


def preparation_binding(base, runtime, expected_sha):
    runtime = Path(runtime)
    need(runtime.is_absolute() and runtime == runtime.resolve() and not runtime.is_symlink(),
         'Canonical absolute runtime root')
    need(re.fullmatch('[0-9a-f]{64}', expected_sha or ''), 'Explicit preparation SHA')
    raw = base.read(runtime / 'preparation.json')
    need(identity(raw)['sha256'] == expected_sha, 'Exact frozen preparation document')
    prepared = base.doc(raw)
    pin = prepared['bootstrap']
    need(set(pin) == {'bytes', 'sha256'} and type(pin['bytes']) is int and
         0 < pin['bytes'] <= LAUNCH_LIMIT and
         re.fullmatch('[0-9a-f]{64}', pin['sha256'] or ''), 'Bounded exact bootstrap identity')
    need(prepared['manifest']['schema'] == 'sdk-compensated3000-runtime-v1' and
         prepared['manifest']['arm'] == 'sdk', 'Compensated runtime preparation only')
    return raw, pin


def reviewed_reader(original_read, runtime, pin):
    paths = frozenset((runtime / 'bootstrap.py', runtime / 'launch-v1/remote-source.py'))
    def read(path, limit=DEFAULT_LIMIT):
        path = Path(path)
        # No resolve: lexical aliases, symlinks and other transport files cannot
        # acquire a larger limit by pointing at an allowed launch-source path.
        if path in paths and limit == DEFAULT_LIMIT:
            raw = original_read(path, LAUNCH_LIMIT)
            need(identity(raw) == pin, 'Exact preparation-pinned launch source')
            return raw
        return original_read(path, limit)
    return read


def checked_dependencies(base):
    need(set(PINS) == {'sdk_compensated_numeric_review_v1/harness/' + name for name in
                       ('driver.py', 'contract.py', 'audit.py', 'FREEZE.json')},
         'Complete frozen compensated harness pins')
    deps = base.dependencies()
    contract = deps[0]
    need(contract.SOURCE_SHA == SOURCE_SHA and contract.POLICY == POLICY,
         'Exact compensated candidate and execution policy')
    return deps


def audit(folder, admission_path, admission_sha, preparation_sha, require_ack=False):
    base = load_base()
    checked_dependencies(base)
    folder = Path(folder).resolve()
    preparation_raw, launch_pin = preparation_binding(base, folder, preparation_sha)
    base.read = reviewed_reader(base.read, folder, launch_pin)
    value = base.audit(folder, admission_path, admission_sha, require_ack)
    need(base.read(folder / 'preparation.json') == preparation_raw,
         'Frozen preparation stable through native audit')
    checked_dependencies(base)
    value.update(preserved_audit_source_sha256=OLD_SHA,
        arithmetic_variant='sdk-parallel-neumaier-two-h-v1',
        source_manifest_sha256=SOURCE_SHA,
        numerical_acceptance_rule='Unchanged exact gamma117 inequality; common empirical acceptance criterion',
        ordinary_depth117_theorem_applies_to_compensated_tree=False,
        compiled_arithmetic_equal_to_prior_single_call_binary_proven=False,
        local_transport_read_correction=dict(
            preparation=identity(preparation_raw), exact_source=launch_pin,
            permitted_paths=[str(folder / 'bootstrap.py'), str(folder / 'launch-v1/remote-source.py')],
            default_limit_bytes=DEFAULT_LIMIT, exact_launch_limit_bytes=LAUNCH_LIMIT,
            all_other_read_limits_unchanged=True,
            archive_stdout_limit_bytes=768 * 1024**2,
            archive_file_limit_bytes=516 * 1024**2,
            scientific_receipt_clock_ACK_gates_unchanged=True))
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('single', 'final'))
    for name in ('runtime-root', 'admission', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--admission-sha256', required=True)
    p.add_argument('--preparation-sha256', required=True)
    args = p.parse_args()
    output = args.output.resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh owned audit output')
    value = audit(args.runtime_root, args.admission, args.admission_sha256,
                  args.preparation_sha256, args.mode == 'final')
    with output.open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
    print(json.dumps(dict(status=value['status'], output=str(output),
        native_simulator_execution_proven=value['native_simulator_execution_proven'], publication_claim=False)))
