"""Local resident compile-only receipt, owner CSR and static-memory replay."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import time
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SESSION = HERE.parent
BASE = SESSION/'experiment_control_v2'
CANDIDATE = SESSION/'resident_integration_v1/candidate-v2/dense'
CANDIDATE_SHA = '885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609'
OLD_AUDIT = SESSION/'operator_source_v1/elf_audit_v1/audit.py'
OLD_AUDIT_SHA = '44dd2082f4fea8ddc1fa91677bf5d6c14c6a61218f6921a97021ec3d455e71c8'
MEMORY = SESSION.parent/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py'
MEMORY_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
CONTROL_SHA = '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'
ACK_SHA = '2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'
PARAMS = dict(pcols=40, prows=25)
NAMESPACE = '/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4'
JOB = 'qeq-operator3000-dense-compile-v4-20260926'


def need(ok, message):
    if not bool(ok): raise ValueError(message)


def ident(data): return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def raw(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular non-symlink file '+str(path))
    before = path.stat(); need(before.st_size <= 256*1024**2, 'Bounded local read')
    data = path.read_bytes(); after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
         and len(data) == before.st_size, 'Stable local read')
    return data


def read(path): return json.loads(raw(path))


def pinned(path, sha):
    data = raw(path); need(ident(data)['sha256'] == sha, 'Pinned source '+str(path)); return data


def module(name, path, sha):
    data = pinned(path, sha)
    result = types.ModuleType(name); result.__file__ = str(path)
    sys.modules[name] = result
    exec(compile(data, str(path), 'exec'), result.__dict__)
    return result


def initializer_audit():
    data = pinned(OLD_AUDIT, OLD_AUDIT_SHA).decode()
    substitutions = [
        ("need(manifest['schema']=='matched-full3000-operator-source-v1' and manifest['arm'] in ('dense','sparse'),'Exact source schema and arm')",
         "need(manifest['schema']=='geometric-resident-qeq-source-v1' and manifest['arm']=='dense','Exact resident source schema and dense arm')"),
        ("need(manifest['params']=={'pcols':40,'prows':25} and manifest['RHS']==1 and manifest['operator_entries']==2,'Exact full3000 R1 two-entry scope')",
         "need(manifest['params']=={'pcols':40,'prows':25} and manifest['RHS']==1 and manifest['operator_entries']=='dynamic, at most 400' and manifest['cold_start'] is True and manifest['max_updates']==200 and manifest['runtime_contract_ready'] is False,'Exact full3000 resident source-only scope')")]
    for before, after in substitutions:
        need(data.count(before) == 1, 'Unique manifest-scope adaptation')
        data = data.replace(before, after)
    result = types.ModuleType('resident_pinned_initializer_audit')
    result.__file__ = str(OLD_AUDIT)
    exec(compile(data, str(OLD_AUDIT), 'exec'), result.__dict__)
    result.scope_adaptation_sha256 = ident(data.encode())['sha256']
    return result


def dependencies():
    controller = module('resident_static_control', BASE/'control.py', CONTROL_SHA)
    previous = sys.modules.get('control')
    try:
        sys.modules['control'] = controller
        ack = module('resident_static_local_receipt', BASE/'acknowledge.py', ACK_SHA)
    finally:
        if previous is None: sys.modules.pop('control', None)
        else: sys.modules['control'] = previous
    return controller, ack, initializer_audit(), module('resident_static_memory', MEMORY, MEMORY_SHA)


def inventory(directory):
    directory = Path(directory)
    need(directory.is_dir() and not directory.is_symlink(), 'Regular tree')
    found = {}
    for path in directory.rglob('*'):
        need(not path.is_symlink(), 'No tree symlinks')
        if path.is_file(): found[path.relative_to(directory).as_posix()] = ident(raw(path))
    return found


def safe(name):
    p = PurePosixPath(name)
    need(name and name != '.' and not p.is_absolute() and '..' not in p.parts
         and '\\' not in name and ':' not in name and p.as_posix() == name, 'Safe receipt path')


def receipt_join(controller, ack, folder, receipt_sha):
    need(re.fullmatch('[0-9a-f]{64}', receipt_sha or ''), 'Explicit actual receipt SHA')
    prepared = controller.prepared(folder)
    checked, retrieved = ack.verify(folder)  # Local reads only; never ACK main/REMOTE.
    need(checked == prepared, 'Same prepared operation through local receipt replay')
    root = folder/'retrieval-v1/retrieved'; manifest = prepared['manifest']
    need(manifest['namespace'] == NAMESPACE and manifest['job'] == JOB
         and manifest['kind'] == 'compile' and manifest['arm'] == 'dense'
         and manifest['params'] == PARAMS and manifest['automatic_retry'] is False
         and manifest['candidate_manifest_sha256'] == CANDIDATE_SHA,
         'Exact resident compile-only prepared scope')
    receipt_raw = pinned(root/'retrieval-manifest.json', receipt_sha)
    receipt = json.loads(receipt_raw)
    need(retrieved['receipt_sha256'] == receipt_sha and receipt['job'] == JOB
         and receipt['returncode'] == retrieved['operation_returncode'] == 0,
         'Actual successful resident compile receipt')
    for name in receipt['files']: safe(name)
    complete = inventory(root)
    need(complete == {**receipt['files'], 'retrieval-manifest.json': ident(receipt_raw)},
         'Closed complete retrieved evidence inventory')
    need(read(root/'package-manifest.json') == manifest, 'Actual prepared package join')
    return root, prepared, retrieved, complete


def candidate_join(root):
    data = pinned(CANDIDATE/'manifest.json', CANDIDATE_SHA)
    need(raw(root/'candidate-manifest.json') == data, 'Exact unrelabelled resident manifest')
    manifest = json.loads(data)
    for name in manifest['sources']: safe(name)
    need(len(manifest['sources']) == 1004, 'Closed resident source count')
    need(inventory(CANDIDATE/'source') == manifest['sources'] == inventory(root/'source'),
         'Exact unchanged authored and retrieved resident sources')
    return manifest, ident(data)


def operation_join(root, retrieved):
    op = read(root/'operation.json'); process = read(root/'logs/compile.status.json')
    need(op == retrieved['operation'] and op['status'] == 'PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY'
         and op['compile_invocations'] == 1 and op['runtime_sessions_requested'] == 0
         and op['automatic_retry'] is False and op['solver_accepted'] is False
         and op['performance_claimed'] is False, 'Successful single compile-only operation')
    need(process['status'] == 'PASS_COMMAND' and process['returncode'] == 0
         and process['known_terminated'] is True, 'Known-terminated successful compiler')
    for flag in ('timeout', 'trace_limit_exceeded', 'simlog_limit_exceeded', 'hostlog_limit_exceeded'):
        need(process[flag] is False, 'No compiler failure '+flag)
    for flag in ('monitor_error', 'termination', 'spawn_error'):
        need(process[flag] is None, 'No compiler failure '+flag)
    need(process['descendants_after_leader_exit'] == [], 'No compiler descendants')
    need(not (root/'logs/runtime.status.json').exists(), 'No runtime status')
    need(not any('simfab_traces' in p.parts for p in root.rglob('*')), 'No simulator traces')
    return op


def load_headroom(build):
    records = []
    for path in sorted(build.rglob('*.elf')):
        data = raw(path); header = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
        need(header[8] == 56 and header[9] > 0 and header[4]+56*header[9] <= len(data), 'Bounded program table')
        ends = []
        for index in range(header[9]):
            p = struct.unpack_from('<IIQQQQQQ', data, header[4]+56*index)
            need(p[2]+p[5] <= len(data), 'Bounded program payload')
            if p[0] == 1:
                need(p[5] <= p[6], 'Bounded load payload')
                if p[3] < 49152: ends.append(p[3]+p[6])
        need(ends and max(ends) <= 48128, 'Every ELF low PT_LOAD preserves 1024-byte reserve')
        records.append(dict(file=path.relative_to(build).as_posix(), max_low_load_end=max(ends)))
    need(records, 'Stored ELFs required')
    return dict(images=records, max_low_load_end=max(v['max_low_load_end'] for v in records), reserve_bytes=1024)


def write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n')


def run(output, compile_root, receipt_sha):
    output = Path(output).resolve(); folder = Path(compile_root).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct output directory')
    output.mkdir(); start = time.monotonic()
    result = dict(status='FAIL_RESIDENT_COMPILE_STATIC_REPLAY', runtime_admitted=False,
        ABI27_runtime_admitted=False, native_execution=False, transport_liveness_verified=False,
        controller_liveness_verified=False, numerical_endpoint_accepted=False, performance_claimed=False,
        runtime_placement_verified=False, dynamic_stack_safety_verified=False, actual_ack_verified=False)
    try:
        c, ack, init, memory = dependencies()
        root, prepared, retrieved, before = receipt_join(c, ack, folder, receipt_sha)
        manifest, candidate_identity = candidate_join(root)
        op = operation_join(root, retrieved)
        build = root/'build'; built = inventory(build)
        need(read(root/'compiled-inventory.json') == {'build/'+n:v for n,v in built.items()},
             'Closed exact compiled tree')
        storage = init.inspect_build(build, manifest)
        need(storage['compute_images'] == 1000 and storage['initialized_objects_checked'] == 4000,
             'Every resident owner and all four CSR/tag objects')
        mem = memory.inspect_build(build, PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        need(mem['stored_compute_images'] == 1000 and mem['max_low_memory_end'] <= 48128,
             'All1000 stored compute images and static reserve')
        by_file = {r['file']:r for r in mem['images']}
        for image in storage['images']:
            need({k:image[k] for k in ('file','bytes','sha256')} ==
                 {k:by_file[image['file']][k] for k in ('file','bytes','sha256')}, 'Memory and CSR same-image join')
        headroom = load_headroom(build)
        need(mem == read(root/'memory.json') and headroom == read(root/'load-headroom.json'),
             'Exact remote section-memory and all-ELF load replay')
        need(op['stored_compute_images'] == 1000 and op['static_memory_end'] == mem['max_low_memory_end']
             and op['max_low_load_end'] == headroom['max_low_load_end'] and op['static_reserve_bytes'] == 1024,
             'Actual compile outcome joins all-image memory result')
        candidate_join(root)
        need(inventory(root) == before, 'All receipt-bound evidence unchanged after replay')
        for name, value in [('csr-replay.json',storage), ('memory-replay.json',mem), ('load-headroom-replay.json',headroom)]:
            write(output/name, value)
        result.update(status='PASS_RESIDENT_COMPILE_STATIC_CSR_AND_MEMORY_ONLY',
            candidate_manifest=candidate_identity, compile_receipt_sha256=receipt_sha,
            compute_images=1000, initialized_objects_checked=4000,
            initialized_bytes_checked=storage['initialized_bytes_checked'],
            static_memory_end=mem['max_low_memory_end'], max_low_load_end=headroom['max_low_load_end'],
            static_reserve_bytes=1024, initializer_audit_sha256=OLD_AUDIT_SHA,
            scope_adaptation_sha256=init.scope_adaptation_sha256,
            preserved_elf_parser_sha256=init.PARSER_SHA, memory_parser_sha256=MEMORY_SHA,
            checker=ident(raw(Path(__file__))), prepared_controller_sha256=CONTROL_SHA,
            source_inventory=manifest['sources'], build_inventory=built,
            evidence_files={p.name:ident(raw(p)) for p in output.iterdir() if p.is_file()},
            limitations=['Exact owner_tag and CSR bytes prove static logical attribution only.',
                'No ABI27 runtime admission, loaded physical placement or dynamic stack proof.',
                'No solver/transport liveness, endpoint quality or performance acceptance.',
                'Actual remote receipt acknowledgement must be checked separately.'])
    except Exception as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic()-start
    write(output/'result.json', result)
    print(json.dumps({k:result.get(k) for k in ('status','error','compute_images','static_memory_end','max_low_load_end','wall_seconds')}, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compile-root', type=Path, required=True)
    p.add_argument('--receipt-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(); raise SystemExit(run(args.output, args.compile_root, args.receipt_sha256))
