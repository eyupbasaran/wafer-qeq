"""Local-only join of the actual CHO105 compile, static audit and receipt ACK.

No SDK, remote process or numeric reference is loaded. Evidence is copied into
one fresh directory with canonical relative paths for the portable admission.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
PINS = {
    'adapter': 'd6a763c9485747396e41fd26a46b13a498a106a4374c15b5411b19b005a940f0',
    'manifest': 'd095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e',
    'receipt': '4c569157662702a704c5be2ce428dc4e069028e1a5bf956f35cb09d1bf84421d',
    'ack': 'e737923a0f3444bb25bbb678a442003d2fe006bc240517283e2461dc97bed7b0',
    'static': 'd7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad',
    'source': '5b004a9be2ff3d5e3a7331ce2a8d169e789815caacff41d7fe0195308b587e3e',
    'static_producer': 'fcb376d3855b1085f33bf2b96a74d6c6e6deef6b9db0b0a68c0489788593921d',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def raw(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence: '+str(path))
    before = path.stat(); data = path.read_bytes(); after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Stable evidence')
    return data


def inventory(path):
    out = {}
    for p in path.rglob('*'):
        need(not p.is_symlink(), 'No tree links')
        if p.is_file():
            out[p.relative_to(path).as_posix()] = ident(raw(p))
    return out


def load(path, name, pin=None):
    if pin:
        need(ident(raw(path))['sha256'] == pin, 'Pinned producer '+name)
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def assemble(output):
    need(not output.exists() and output.parent.is_dir(), 'Fresh admission namespace')
    compile_root = WINDOW/'cho105_compile_v1'
    returned = compile_root/'retrieval-v1/retrieved'
    adapter = load(WINDOW/'cho105_compile_tools_v1/adapter.py', 'cho105_admission_adapter', PINS['adapter'])
    control, ack_module = adapter.dependencies()
    prepared = adapter.prepared(control, compile_root)
    verified_preparation, retrieval = ack_module.verify(compile_root)
    need(prepared == verified_preparation, 'Current compile preparation and retrieval join')
    manifest = prepared['manifest']
    blobs = {}
    origins = {}

    def record(name, path, pin=None):
        data = raw(path)
        if pin:
            need(ident(data)['sha256'] == pin, 'Pinned '+name)
        need(name not in blobs and '/' not in name and '\\' not in name, 'Unique direct evidence name')
        blobs[name] = data; origins[name] = path
        return json.loads(data)

    receipt = record('compile-receipt.json', returned/'retrieval-manifest.json', PINS['receipt'])
    need(receipt['job'] == manifest['job'] == 'qeq-cho105resident-compile-v1-20260928', 'Actual compile job')
    need(receipt['returncode'] == retrieval['operation_returncode'] == 0 and
         retrieval['receipt_sha256'] == PINS['receipt'], 'Successful receipt')
    need(inventory(returned) == {**receipt['files'], 'retrieval-manifest.json': ident(blobs['compile-receipt.json'])},
         'Complete closed actual returned tree')
    ack_dir = compile_root/'acknowledgement-v1'
    ack = record('compile-ack.json', ack_dir/'result.json', PINS['ack'])
    need(ack == json.loads(raw(ack_dir/'stdout.txt')), 'Exact captured ACK stdout')
    transport = record('ack-transport.json', ack_dir/'transport-result.json')
    need(transport['returncode'] == 0 and transport['ssh_known_terminated'] is True and
         transport['ssh_processes_requested'] == 1 and transport['automatic_retry'] is False, 'Terminal one-process ACK')
    need(ack == dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job=manifest['job'], receipt_sha256=PINS['receipt'],
                     shutdown_requested=False, deadline_uptime=None, all_jobs_received=True, remote_evidence_modified=False),
         'Actual received transition; shutdown unarmed')
    expected_code = ('manifest='+repr(manifest)+'\nreceipt_sha='+repr(PINS['receipt'])+'\n'+ack_module.REMOTE).encode()
    need(raw(ack_dir/'remote-source.py') == expected_code, 'Exact actual ACK implementation')
    intent = record('ack-intent.json', ack_dir/'intent.json')
    need(intent['command'] == control.ssh('13.49.240.46') and intent['source'] == ident(expected_code) and
         intent['timeout_seconds'] == 120 and intent['automatic_retry'] is False and intent['ssh_processes_requested'] == 1,
         'ACK intent binds implementation and pinned target')
    static = record('static-audit.json', WINDOW/'cho105_review_v1/elf-audit-v2/result.json', PINS['static'])
    source = record('source-review.json', WINDOW/'cho105_review_v1/source-review-v1.json', PINS['source'])
    need(ident(raw(WINDOW/'cho105_review_v1/audit_elf_v2.py'))['sha256'] == static['script_sha256'] == PINS['static_producer'],
         'Actual audited static producer')
    need(static['status'] == 'PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and
         static['source_review_sha256'] == PINS['source'] and static['source_manifest_sha256'] == PINS['manifest'] and
         static['stored_compute_images'] == 35 and static['stored_auxiliary_images'] == 14 and
         static['initialized_matrix_objects'] == 315 and static['matrix_bytes_checked'] == 67410 and
         static['all_initializers_verified'] is True and static['all_transpose_plans_verified'] is True,
         'Actual all-owner static proof')
    scope = 'authenticated-source-replay-not-direct-ELF-plan-proof'
    need(static['transpose_plan_proof_scope'] == scope and static['runtime_admitted'] is False and
         static['runtime_placement_verified'] is False and static['dynamic_stack_safety_proven'] is False and
         static['compiled_scalar_arithmetic_qualified'] is False, 'Preserve static proof limits')
    need(source['status'] == 'PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW' and
         source['candidate_manifest_sha256'] == PINS['manifest'] and source['rows'] == 105 and
         source['owners'] == 35 and source['source_files'] == 44, 'Independent source proof')
    candidate_raw = raw(returned/'candidate-manifest.json')
    need(ident(candidate_raw)['sha256'] == manifest['candidate_manifest_sha256'] == PINS['manifest'], 'Exact source manifest')
    candidate = json.loads(candidate_raw)
    build, sources = inventory(returned/'build'), inventory(returned/'source')
    need(build == static['build_inventory'] and sources == static['source_inventory'] == candidate['sources'],
         'Static proof bound to actual closed source/build trees')
    need(json.loads(raw(returned/'compiled-inventory.json')) == {'build/'+n: v for n, v in build.items()}, 'Compiled inventory')
    need(json.loads(raw(returned/'package-manifest.json')) == manifest, 'Prepared/returned package identity')
    operation = record('compile-operation.json', returned/'operation.json')
    need(operation == retrieval['operation'] and operation['status'] == 'PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and
         operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0 and
         operation['automatic_retry'] is False and operation['cleanup'] is False, 'One compile only')
    need(operation['static_memory_end'] == static['max_low_memory_end'] == 42032 and
         operation['max_low_load_end'] == static['max_low_load_end'] == 42032, 'Matching actual reserve')
    process = record('compile-process.json', returned/'logs/compile.status.json')
    need(process['status'] == 'PASS_COMMAND' and process['returncode'] == 0 and process['known_terminated'] is True and
         all(process[k] is False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded')) and
         all(process[k] is None for k in ('monitor_error','termination','spawn_error')) and
         process['descendants_after_leader_exit'] == [], 'Known successful compiler termination')
    contract = load(WINDOW/'cho105_portable_v1/contract.py', 'cho105_admission_contract',
                    'bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b')
    result = dict(schema='cho105-sdk-resident-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION', arm='sdk', abi=29,
        source_manifest_sha256=PINS['manifest'], input_archive_sha256=contract.INPUT_SHA, matrix_archive_sha256=contract.MATRIX_SHA,
        stored_compute_images=35, stored_auxiliary_images=14, initialized_matrix_objects=315,
        all_initializers_verified=True, all_transpose_plans_verified=True, transpose_plan_proof_scope=scope,
        full_runtime_matrix_persistence_verified=False, compile_ack_verified=True,
        compile_receipt_sha256=PINS['receipt'], compile_ack_sha256=PINS['ack'], static_audit_sha256=PINS['static'], source_review_sha256=PINS['source'],
        compile_job=manifest['job'], compile_namespace=manifest['namespace'],
        max_low_memory_end=42032, max_low_load_end=42032, build_inventory=build, source_inventory=sources,
        evidence_files={n: ident(v) for n, v in blobs.items()}, assembler=ident(raw(Path(__file__))),
        runtime_sessions_requested=0, runtime_placement_verified=False, compiled_scalar_arithmetic_qualified=False,
        dynamic_stack_safety_proven=False, numerical_acceptance=False, performance_claimed=False)
    for key, name in [('input_archive_sha256','inputs.npz'), ('matrix_archive_sha256','matrix-arrays.npz')]:
        need(ident(raw(WINDOW/'cho105_resident_v1/candidate-v1'/name)) == candidate['artifacts'][name] and
             result[key] == candidate['artifacts'][name]['sha256'], 'Exact authorized runtime input '+name)
    contract.check_admission(result)
    for name, path in origins.items():
        need(raw(path) == blobs[name], 'Evidence unchanged before publication')
    output.mkdir()
    for name, data in blobs.items():
        with (output/name).open('xb') as f:
            f.write(data)
    with (output/'admission.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    return dict(status=result['status'], admission=ident(raw(output/'admission.json')), stored_compute_images=35,
                stored_auxiliary_images=14, initialized_matrix_objects=315, numerical_acceptance=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    print(json.dumps(assemble(p.parse_args().output)))
