"""Actual ABI28 compiled-image review only; no runtime admission or execution.

All accepted compute ELFs must be parsed anew. Preserved earlier PASS files are
never a substitute for current initializer, inventory, or memory evidence.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WINDOW = ROOT / 'continuation_research_20260928'
BASE = ROOT / 'continuation_research_20260926/sdk_compensated_numeric_review_v1/elf/audit.py'
BASE_SHA = 'e38cac74fe40a17059cd66ad31f5a375015962823245d1ccb131e051fc1dc0de'
ADAPTER = WINDOW / 'sdk_resident_compile_tools_v1/adapter.py'
ADAPTER_SHA = '52908f6ab1d8501510c20b145ae196a943332352102e084ff47b57a4da858fe4'
CANDIDATE = HERE.parent / 'candidate-v1'
CANDIDATE_SHA = '6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74'
QUALIFIED_SOURCE = ROOT / 'continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1'
QUALIFIED_SHA = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'


def load():
    raw = BASE.read_bytes()
    if BASE.is_symlink() or hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise ValueError('Pinned read-only inspection implementation changed')
    spec = importlib.util.spec_from_file_location('resident_static_inspection_helpers', BASE)
    a = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = a
    spec.loader.exec_module(a)
    return a


def candidate_join(a, source):
    cm = json.loads(a.pinned(CANDIDATE / 'manifest.json', CANDIDATE_SHA))
    previous_raw = a.pinned(QUALIFIED_SOURCE / 'manifest.json', QUALIFIED_SHA)
    previous = json.loads(previous_raw)
    a.need(cm['parent_manifest'] == a.ident(previous_raw), 'Exact operator source ancestry')
    a.need(cm['schema'] == 'sdk-resident-cold-qeq-compile-only-source-v1' and cm['abi'] == 28 and
           cm['compiler_params'] == a.PARAMS and cm['arm'] == 'sdk', 'Exact ABI28 compiler source')
    a.need(a.inventory(CANDIDATE / 'source') == cm['sources'] == a.inventory(source),
           'Actual retrieved and current resident source inventories identical')
    a.need(set(cm['sources']) == set(previous['sources']) and len(cm['sources']) == 1009,
           'Complete inherited source-name inventory')
    a.need(a.inventory(QUALIFIED_SOURCE / 'source') == previous['sources'], 'Preserved operator source intact')
    changed = [n for n in cm['sources'] if cm['sources'][n] != previous['sources'][n]]
    a.need(changed == ['kernel.csl', 'layout.csl'], 'Only resident controller/layout delta')
    return cm


def custody(a, compile_root, receipt_sha, failure):
    a.need(re.fullmatch('[0-9a-f]{64}', receipt_sha or ''), 'Explicit actual receipt SHA')
    adapter = a.module('resident_pinned_compile_adapter', ADAPTER, ADAPTER_SHA)
    c, ack = adapter.dependencies()
    prepared = adapter.prepared(c, compile_root)
    _, retrieved = ack.verify(compile_root)  # Local verification only; no ACK transmission.
    root = compile_root / 'retrieval-v1/retrieved'
    receipt_raw = a.raw(root / 'retrieval-manifest.json')
    receipt = json.loads(receipt_raw)
    a.need(a.ident(receipt_raw)['sha256'] == receipt_sha == retrieved['receipt_sha256'], 'Actual receipt binding')
    a.need(a.inventory(root) == {**receipt['files'], 'retrieval-manifest.json': a.ident(receipt_raw)},
           'Closed complete actual retrieval inventory')
    cm = candidate_join(a, root / 'source')
    a.need(a.raw(root / 'candidate-manifest.json') == a.raw(CANDIDATE / 'manifest.json'), 'Actual candidate identity')
    package = a.read(root / 'package-manifest.json')
    op = a.read(root / 'operation.json')
    a.need(package == prepared['manifest'] and package['candidate_manifest_sha256'] == CANDIDATE_SHA,
           'Actual package binding')
    a.need(package['runtime_inputs_packaged'] is False and package['deadline_epoch'] == 1790629200,
           'Compile-only renewed window; no checkpoint-vector fixture')
    a.need(op['compile_invocations'] == 1 and op['runtime_sessions_requested'] == 0 and
           op['automatic_retry'] is False and op['cleanup'] is False, 'One compile; no science/retry/cleanup')
    process = a.read(root / 'logs/compile.status.json')
    a.need(process['known_terminated'] is True and isinstance(process['returncode'], int) and
           process['descendants_after_leader_exit'] == [], 'Terminated compiler and no descendants')
    a.need(not (root / 'logs/runtime.status.json').exists() and
           not any('simfab_traces' in p.parts for p in root.rglob('*')), 'No scientific runtime evidence')
    if failure:
        a.need(receipt['returncode'] == retrieved['operation_returncode'] == 2 and
               op['status'].startswith('FAIL_'), 'Actual failed compile operation')
    else:
        a.need(receipt['returncode'] == retrieved['operation_returncode'] == 0 and
               op['status'] == 'PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY', 'Actual successful compile')
        a.need(process['status'] == 'PASS_COMMAND' and process['returncode'] == 0, 'Successful compiler')
        for flag in ('timeout', 'trace_limit_exceeded', 'simlog_limit_exceeded', 'hostlog_limit_exceeded'):
            a.need(process[flag] is False, 'No compiler failure flag ' + flag)
        for flag in ('monitor_error', 'termination', 'spawn_error'):
            a.need(process[flag] is None, 'No compiler failure ' + flag)
        a.need(a.read(root / 'compiled-inventory.json') ==
               {'build/' + n: v for n, v in a.inventory(root / 'build').items()}, 'Actual closed compiled inventory')
    return root, cm, op, process


def partial_elf(a, init, data, name, payload_owners):
    """Descriptive retained image symbols, never an all-grid fit result."""
    a.need(data[:6] == b'\x7fELF\x02\x01' and len(data) >= 64, 'ELF64 little endian')
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    a.need(h[10] == 64 and h[11] > 0 and h[5] + 64 * h[11] <= len(data), 'Bounded section table')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, h[5] + 64 * i) for i in range(h[11])]
    a.need(0 < h[12] < len(sections), 'Section name table index')
    def table(section):
        a.need(section[4] + section[5] <= len(data), 'Section payload bounds')
        return data[section[4]:section[4] + section[5]]
    names = table(sections[h[12]])
    low = []
    symbols = []
    for s in sections:
        if s[2] & 2 and s[3] < 49152:
            low.append(dict(name=init.string(names, s[0]), address=s[3], bytes=s[5], end=s[3] + s[5]))
        if s[1] != 2:
            continue
        a.need(s[9] == 24 and s[5] % 24 == 0 and s[6] < len(sections), 'Symbol table shape')
        table(s)
        strings = table(sections[s[6]])
        for offset in range(s[4], s[4] + s[5], 24):
            idx, info, _, secidx, address, size = struct.unpack_from('<IBBHQQ', data, offset)
            if (info & 15) in (1, 2) and size:
                symbols.append(dict(name=init.string(strings, idx), bytes=size,
                    kind='function' if (info & 15) == 2 else 'object', address=address))
    attribution = None
    attribution_error = None
    try:
        parsed = init.initialized_objects(data)
        a.need(parsed['payload_sha256'] in payload_owners, 'Exact authored payload owner')
        attribution = payload_owners[parsed['payload_sha256']]
    except ValueError as exc:
        attribution_error = str(exc)
    return dict(file=name, identity=a.ident(data), logical_owner=attribution,
        attribution_error=attribution_error, low_sections=low,
        max_low_section_end=max((s['end'] for s in low), default=None),
        largest_functions=sorted((s for s in symbols if s['kind'] == 'function'), key=lambda s: -s['bytes'])[:20],
        largest_objects=sorted((s for s in symbols if s['kind'] == 'object'), key=lambda s: -s['bytes'])[:20])


def run(compile_root, receipt_sha, output, failure=False):
    a = load()
    compile_root = Path(compile_root).resolve()
    output = Path(output).resolve()
    a.need(output.parent == HERE and not output.exists(), 'Fresh direct result directory')
    output.mkdir()
    started = time.monotonic()
    result = dict(status='FAIL_ABI28_STATIC_REVIEW', runtime_admitted=False,
        numerical_execution_proven=False, performance_claimed=False, actual_ack_required_separately=True,
        historical_pass_used_as_current_evidence=False)
    try:
        root, cm, op, process = custody(a, compile_root, receipt_sha, failure)
        init = a.module('resident_matrix_initializer', a.INIT, a.INIT_SHA)
        memory = a.module('resident_memory_inspector', a.MEM, a.MEM_SHA)
        parent, matrix_check = a.parent_and_matrix(init)
        if failure:
            owners = {t['payload_sha256']: t['owner'] for t in parent['tiles']}
            retained = []
            for p in sorted((root / 'build').rglob('*.elf')):
                retained.append(partial_elf(a, init, a.raw(p), p.relative_to(root).as_posix(), owners))
            a.write(output / 'retained-elf-symbols.json', retained)
            result.update(status='PASS_ACTUAL_FAILED_COMPILE_DIAGNOSTICS_ONLY', compiled_fit=False,
                retained_elf_count=len(retained), attributed_compute_images=sum(v['logical_owner'] is not None for v in retained),
                failure_operation=op, compiler_outcome=process,
                limitations=['Only retained images are described; missing failed linker maps cannot be reconstructed.',
                    'Partial images do not establish all-owner fit or a precise missing-image overflow.',
                    'No retry or modified compiler invocation is authorized by this report.'])
        else:
            storage, mem, plan, loads = a.inspect(root / 'build', root / 'source', parent, init, memory)
            a.need(mem == a.read(root / 'memory.json') and loads == a.read(root / 'load-headroom.json'), 'Actual memory and loads replay')
            a.need(op['static_memory_end'] == mem['max_low_memory_end'] and op['max_low_load_end'] == loads['max_low_load_end'],
                   'Actual operation memory join')
            for name, value in [('matrix-replay.json', storage), ('memory-replay.json', mem),
                                ('source-plan-replay.json', plan), ('load-headroom-replay.json', loads)]:
                a.write(output / name, value)
            result.update(status='PASS_ABI28_ALL1000_COMPILED_MATRIX_STATIC_REVIEW_ONLY',
                stored_compute_images=1000, initialized_matrix_objects=9000,
                matrix_bytes_checked=storage['matrix_bytes_checked'], logical_elements_checked=storage['logical_elements_checked'],
                static_memory_end=mem['max_low_memory_end'], max_low_load_end=loads['max_low_load_end'],
                reserve_bytes=1024, source_plan_owners=1000, matrix_input_check=matrix_check,
                static_stored_image_fit_verified=True, dynamic_stack_fit_verified=False,
                runtime_placement_verified=False, direct_compiled_transpose_initializer_proof=False,
                limitations=['All matrix ELF objects are checked in this actual build; solver scalar semantics are not established.',
                    'Transpose ownership is authenticated source evidence, not direct compiled-constant proof.',
                    'Static section and PT_LOAD extents do not prove dynamic stack safety, liveness, or numerical acceptance.',
                    'Fresh runtime lifecycle, inputs, arithmetic and independent complete QEq endpoint validation remain required.'])
        result.update(candidate_manifest_sha256=CANDIDATE_SHA, compile_receipt_sha256=receipt_sha,
            producer=a.ident(a.raw(Path(__file__))), inspection_helpers=a.ident(a.raw(BASE)),
            initializer_inspector=a.ident(a.raw(a.INIT)), memory_inspector=a.ident(a.raw(a.MEM)),
            local_evidence={p.name: a.ident(a.raw(p)) for p in output.iterdir() if p.is_file()})
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic() - started
    a.write(output / 'result.json', result)
    print(json.dumps({k: result.get(k) for k in ('status', 'error', 'stored_compute_images', 'static_memory_end',
        'retained_elf_count', 'runtime_admitted', 'wall_seconds')}, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compile-root', required=True, type=Path)
    p.add_argument('--receipt-sha256', required=True)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--diagnose-failure', action='store_true')
    args = p.parse_args()
    raise SystemExit(run(args.compile_root, args.receipt_sha256, args.output, args.diagnose_failure))
