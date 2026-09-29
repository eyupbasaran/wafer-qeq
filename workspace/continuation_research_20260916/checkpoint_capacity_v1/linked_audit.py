"""Read-only eight-owner Hq capacity gate; the selected stub grid must never run.

Reuses the pinned 50x30 matrix, pilot ABI and SRAM checks without editing them.
Missing private state fails this qualification for compiler/source review. It is
not evidence of incorrect mathematics. No named function symbol is required:
the existing SDK may inline exported source functions into its RPC dispatcher.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GRID_PATH = HERE.parent / 'grid_pilot_v1/linked_audit.py'
GRID_SHA = 'a390eec94f2e39e248d2b81de2489a1e593981e65c4716c2134aa9a2e75384ff'
CANDIDATE_SHA = 'abba635d40f2e4f07462fa9d77cf79570b071cbdbcf300933f5937f587fda6ac'
PARENT_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
LINEAGE_SHA = '9a572c0884ecf0241756a269d40457e6c13b0cde36b76c3429ceb20e4e672bd4'
SELECTED = [0, 49, 51, 621, 775, 1249, 1450, 1499]
# Must match the reviewed compiler transport, never infer it from returned data.
PACKAGE_SCHEMA = 'resident-hq-capacity-selected-compile-v1'
JOB = 'resident-hq-capacity-selected-compile-v1-20260916'
NAMESPACE = '/home/ubuntu/qeq-resident-hq-capacity-selected-20260916-compile-v1'
BOUNDS = dict(compile_seconds=240, runner_seconds=540, outer_seconds=600, transport_seconds=780)
SCHEMA = 'qeq-resident-checkpoint-capacity-source-v1'
PARENT_ENDPOINTS = {0:45040, 49:46864, 51:46720, 621:46752, 775:46752,
                    1249:46976, 1450:46832, 1499:46400}
HQ_BACKINGS = {
    'spmv_mod.h_mode':4, 'spmv_mod.hq_epoch':4, 'spmv_mod.hq_phase':4,
    'spmv_mod.hq_rx_armed':2, 'spmv_mod.hq_tx_armed':2, 'spmv_mod.hq_packet':804,
    'spmv_mod.arith_left':4, 'spmv_mod.arith_right':4, 'spmv_mod.arith_result':4,
    'hq_probe_active':2, 'hq_probe_started':2,
    'q_column_bits':240, 'output_bits':8, 'native_status':96,
    'q_ready_result':12, 'q_ready_time_words':12, 'q_ready_clock_status':4,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


class PrivateStateReview(ValueError):
    """No static qualification; a missing/split private object needs review."""


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def grid_helper():
    raw = GRID_PATH.read_bytes()
    need(not GRID_PATH.is_symlink() and ident(raw)['sha256'] == GRID_SHA, 'Exact unchanged grid audit helper')
    spec = importlib.util.spec_from_file_location('checkpoint_capacity_grid_audit', GRID_PATH)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(GRID_PATH), 'exec'), module.__dict__)
    return module


def source_state_contract(kernel, native):
    """Derive exact byte extents from reviewed declarations, without execution."""
    result = {}
    for full_name, expected in HQ_BACKINGS.items():
        module_name, _, short = full_name.partition('.')
        raw = native if module_name == 'spmv_mod' else kernel
        name = short if module_name == 'spmv_mod' else full_name
        array = re.findall(rb'^var ' + name.encode() + rb' = @zeros\(\[(\d+)\](u32|f32)\);', raw, re.M)
        scalar = re.findall(rb'^var ' + name.encode() + rb': (u32|bool) = (0|false|HQ_RESET);', raw, re.M)
        need(len(array) + len(scalar) == 1, 'One exact mutable source backing: ' + full_name)
        size = int(array[0][0]) * 4 if array else (2 if scalar[0][0] == b'bool' else 4)
        need(size == expected, 'Reviewed source-derived extent: ' + full_name)
        result[full_name] = size
    need(native.count(b'const HQ_RESET: u32 = 0;') == 1, 'Reset phase initializer is zero')
    need(native.count(b'    h_mode = mode;') == 1 and native.count(b'if (h_mode == 1)') == 9,
         'Mode-1 assignment and preserved branches')
    need(native.count(b'(native_status.*)[1] = 1;') == 1 and
         native.count(b'(native_status.*)[1] != 1 or') == 1, 'Reset acknowledgement is unchanged, not mode-dependent')
    need(kernel.count(b'    @export_symbol(hq_probe);') == 1 and
         kernel.count(b'spmv_mod.begin_carry();') == 1, 'Declared probe export and carry entry')
    need(b'if (hq_probe_active) {\n        if (run_config[0] != 1 or run_config[1] != 1)' in kernel,
         'Probe-only mode-1 admission')
    need(b'if (hq_probe_active) {\n            hq_probe_active = false;\n            sys_mod.unblock_cmd_stream();\n            return;' in kernel,
         'Probe completion bypasses ordinary recurrence callback')
    return result


def source_contract(candidate, manifest_sha, helper=None):
    h = helper or grid_helper()
    need(manifest_sha == CANDIDATE_SHA, 'Exact reviewed capacity candidate required')
    candidate = Path(candidate)
    raw = h.read(candidate / 'manifest.json')
    need(ident(raw)['sha256'] == CANDIDATE_SHA, 'Candidate manifest pin')
    m = json.loads(raw)
    need(m['schema'] == SCHEMA and m['status'] == 'PASS_SOURCE_PREPARATION_ONLY_CAPACITY_PROBE', 'Capacity source schema')
    need(m['selected_owners'] == SELECTED and m['real_owner_count'] == 8 and m['stub_count'] == 1492,
         'Exactly reviewed eight selected owners including 1249')
    need(m['stub_grid_must_never_run'] is True and m['capacity_only'] is True,
         'Non-runnable capacity-only grid')
    need(m['parent_manifest_sha256'] == PARENT_SHA and m['params'] == h.PARAMS and
         m['static_limit_bytes'] == h.RESERVE_END, 'Exact parent, parameters and unchanged reserve')
    need(m['compiler_invocations'] == m['runtime_sessions'] == m['H_products'] == m['solver_runs'] == 0,
         'Source-only candidate provenance')
    actual = h.tree(candidate)
    need(actual == dict(m['files'], **{'manifest.json':ident(raw)}), 'Closed authenticated candidate')
    need(m['sources'] == {n[7:]:p for n,p in m['files'].items() if n.startswith('source/')}, 'Complete source inventory')
    inner = json.loads(h.read(candidate / 'source/source-manifest.json'))
    need(inner['outputs'] == {n:p for n,p in m['sources'].items() if n != 'source-manifest.json'}, 'Exact inner source identities')
    proof_raw = h.read(HERE / 'lineage-v1/result.json')
    need(ident(proof_raw)['sha256'] == LINEAGE_SHA, 'Pinned independent source-lineage result')
    proof = json.loads(proof_raw)
    need(proof['status'] == 'PASS_SOURCE_LINEAGE_ONLY' and proof['candidate_manifest_sha256'] == CANDIDATE_SHA and
         proof['parent_manifest_sha256'] == PARENT_SHA and proof['selected_owners'] == SELECTED and
         proof['unchanged_matrix_modules'] == 1500 and proof['ordinary_math_fragment_identical'] is True and
         proof['source_reversal_to_parent_verified'] is True, 'Independent preserved-parent lineage')
    expected = source_state_contract(h.read(candidate / 'source/kernel.csl'),
                                     h.read(candidate / 'source/hypersparse_spmv/pe.csl'))
    need(expected == HQ_BACKINGS, 'Source-derived linked state requirements')
    matrix_raw = h.read(candidate / 'input/matrix.npz')
    need(ident(matrix_raw) == m['matrix_archive'], 'Exact matrix archive')
    with np.load(io.BytesIO(matrix_raw), allow_pickle=False) as archive:
        arrays = {name:archive[name].copy() for name in archive.files}
    return m, h.bind_tiles(m, arrays), ident(raw)


def hq_objects(data, sections, symbols, legacy, requirements=HQ_BACKINGS):
    """Strict structural state qualification, never numerical qualification."""
    result = {}
    loads = [p for p in legacy.loads(data) if p[0] == 1 and p[3] < 49152]
    for p in loads:
        need(0 <= p[5] <= p[6] and 0 <= p[2] <= p[2]+p[5] <= len(data),
             'Valid PT_LOAD file/memory extents for Hq initialization')
    for name, size in requirements.items():
        matches = [s for s in symbols if s['type'] == 1 and legacy.canonical(s['name']) == name]
        unique = {(s['address'],s['bytes'],s['section_index']):s for s in matches}
        if len(unique) != 1:
            raise PrivateStateReview('Private backing missing/split/ambiguous; source/compiler review required: ' + name)
        obj = next(iter(unique.values()))
        if obj['bytes'] != size:
            raise PrivateStateReview('Private backing extent differs; source/compiler review required: ' + name)
        need(obj['section_flags'] & 3 == 3 and obj['section_type'] in (1,8), 'Writable allocated Hq backing: ' + name)
        start, end = obj['address'], obj['address'] + obj['bytes']
        need(0 <= start < end <= 49152, 'Low-SRAM Hq object range: ' + name)
        cover = [p for p in loads if p[3] <= start and end <= p[3]+p[6]]
        need(cover, 'Hq state fully covered by PT_LOAD memory: ' + name)
        for other in symbols:
            if other['type'] != 1 or other['section_index'] != obj['section_index'] or legacy.canonical(other['name']) == name:
                continue
            need(max(start,other['address']) >= min(end,other['address']+other['bytes']), 'Hq overlaps another object: ' + name)
        if obj['section_type'] == 1:
            section = sections[obj['section_index']]
            begin = section['offset'] + start - section['address']
            payload = data[begin:begin+size]
            need(len(payload) == size and not any(payload), 'Hq zero initializer: ' + name)
            need(any(p[3] <= start and end <= p[3]+p[5] and p[2]+start-p[3] == begin for p in cover),
                 'Hq PROGBITS fully file-backed by PT_LOAD: ' + name)
        else:
            # NOBITS alone does not prove zero initialization when a PT_LOAD
            # also supplies file bytes over its address range. Check every such
            # intersection, including partial/non-covering load segments. The
            # full memory cover above places the remaining bytes in zero-fill
            # tails under ELF loading semantics; SDK execution stays unproven.
            for p in loads:
                low, high = max(start,p[3]), min(end,p[3]+p[5])
                if low >= high:
                    continue
                offset = p[2]+low-p[3]
                payload = data[offset:offset+high-low]
                need(len(payload) == high-low and not any(payload),
                     'NOBITS Hq backing overlaps nonzero PT_LOAD file bytes: ' + name)
        result[name] = dict(obj, symbol_aliases=sorted(s['name'] for s in matches))
    return dict(backings=result, named_bytes=sum(s['bytes'] for s in result.values()),
                source_derived_sizes=True, private_backing_review_required=False,
                nobits_load_file_intersections_zero_checked=True,
                named_function_symbol_required=False, compiled_reachability_proven=False,
                mathematical_correctness_proven=False, export_runtime_binding_proven=False)


def analyze_image(data, name, helper_set, by_payload, selected, helper=None):
    h = helper or grid_helper()
    need(selected == SELECTED, 'Exact capacity selection')
    result = h.analyze_image(data, name, helper_set, by_payload, selected)
    legacy, _, scanner, _ = helper_set
    sections, symbols = scanner.parse_symbols(data)
    result['hq_state'] = hq_objects(data, sections, symbols, legacy)
    result['parent_fullgrid_static_end'] = PARENT_ENDPOINTS[result['owner']]
    result['static_end_delta_vs_parent_fullgrid'] = result['static_end'] - result['parent_fullgrid_static_end']
    # Diagnostic only: absence is valid when source functions inline into RPC.
    result['optional_probe_function_symbols'] = [s for s in symbols
        if s['type'] == 2 and legacy.canonical(s['name']) == 'hq_probe']
    return result


def summarize(images, selected, stored, stubs, helper=None):
    h = helper or grid_helper()
    need(selected == SELECTED and stored == 1500 and stubs == 1492, 'Eight real owners and 1492 explicit stubs only')
    for row in images:
        state = row['hq_state']
        need(state['source_derived_sizes'] is True and state['private_backing_review_required'] is False and
             {n:s['bytes'] for n,s in state['backings'].items()} == HQ_BACKINGS,
             'Every selected image passed the complete Hq state gate')
    result = h.summarize(images, selected, stored, stubs)
    result['status'] = ('PASS_SELECTED_HQ_CAPACITY_STATIC_ONLY' if result['all_selected_reserve_pass']
                        else 'FAIL_SELECTED_HQ_CAPACITY_STATIC_RESERVE')
    result.update(capacity_only=True, stub_grid_must_never_run=True, private_backing_review_required=False,
                  source_mode1_state_qualified=True, compiled_reachability_proven=False,
                  complete_checkpoint_implemented=False, mathematical_failure_demonstrated=False,
                  unchanged_pilot_abi_required=True, required_hq_backings=HQ_BACKINGS,
                  no_function_name_gate=True)
    return result


def authenticate(retrieved, receipt_sha, manifest, manifest_ident, helper=None):
    h = helper or grid_helper()
    root = Path(retrieved)
    raw = h.read(root / 'retrieval-manifest.json')
    need(ident(raw)['sha256'] == receipt_sha and re.fullmatch('[0-9a-f]{64}', receipt_sha), 'Exact supplied compile receipt')
    receipt = json.loads(raw)
    need(receipt['job'] == JOB and type(receipt['returncode']) is int and receipt['returncode'] == 0,
         'Exact successful capacity job receipt')
    actual = h.tree(root)
    for name in receipt['files']: h.relative(name)
    need(actual == dict(receipt['files'], **{'retrieval-manifest.json':ident(raw)}), 'Closed returned inventory')
    need(receipt['guard_phase'] == 'awaiting_results' and receipt['shutdown_armed'] is False, 'Returned result guard held')
    package = json.loads(h.read(root / 'package-manifest.json'))
    need(package['schema'] == PACKAGE_SCHEMA and package['params'] == h.PARAMS, 'Explicit capacity compile package')
    need(package['remote_namespace'] == NAMESPACE and package['bounds'] == BOUNDS and
         type(package['compile_invocations_max']) is int and package['compile_invocations_max'] == 1 and
         type(package['runtime_sessions']) is int and package['runtime_sessions'] == 0 and
         type(package['scientific_entrypoints']) is int and package['scientific_entrypoints'] == 0 and
         package['capacity_only'] is True and package['stub_grid_must_never_run'] is True and
         package['static_limit_bytes'] == 48128 and package['source_lineage_sha256'] == LINEAGE_SHA,
         'Exact reviewed namespace, bounded compile-only scope and source lineage')
    need(package['candidate_manifest_sha256'] == CANDIDATE_SHA == manifest_ident['sha256'] and
         package['selected_owners'] == manifest['selected_owners'] == SELECTED, 'Exact candidate and selected owners')
    need(all(actual.get(n) == pin for n,pin in package['files'].items()), 'All packaged bytes receipt-bound')
    need(package['files']['provenance/source-lineage.json']['sha256'] == LINEAGE_SHA,
         'Independent source-lineage artifact is actually packaged and receipt-bound')
    need(ident(h.read(root / 'candidate-manifest.json')) == manifest_ident, 'Returned candidate identity')
    need(all(actual.get('source/'+n) == pin for n,pin in manifest['sources'].items()), 'Every compiled source equals reviewed source')
    status = json.loads(h.read(root / 'logs/compile.status.json'))
    need(status['known_terminated'] is True and type(status['returncode']) is int and status['returncode'] == 0 and
         status['timeout'] is False and status['descendants_after_leader_exit'] == [], 'Successful terminated compiler separately required')
    operation = json.loads(h.read(root / 'operation.json'))
    need(operation['status'] == 'PASS_COMPILER_EXIT_ONLY_UNQUALIFIED' and operation['compile_invocations'] == 1 and
         operation['compile_labels'] == ['compile'] and operation['compile_passed'] is True and
         operation['runtime_sessions_requested'] == 0 and operation['scientific_entrypoints'] == 0,
         'One compiler-only operation, no runtime')
    need(operation['capacity_only'] is True and operation['static_limit_bytes'] == 48128 and
         operation['selected_stub_grid_never_run'] is True and operation['runtime_binding_proven'] is False,
         'Operation retains explicit non-runnable capacity-only classification')
    inventory = {n[6:]:pin for n,pin in actual.items() if n.startswith('build/')}
    need(inventory and not any(n.startswith(('generated/','sim')) for n in inventory), 'Preruntime build only')
    return root / 'build', inventory, dict(receipt_sha256=receipt_sha, candidate_manifest=manifest_ident,
                                         compiler_exit_success=True, compiler_success_is_not_static_fit=True)


def inspect(candidate, manifest_sha, retrieved, receipt_sha):
    h = grid_helper()
    # Reuse the complete existing ELF loop, explicit stub classifier, duplicate
    # owner rejection, matrix scanner and pilot ABI. Bind only this new source,
    # transport schema, additional state inspection and result nomenclature.
    inspect_bound = h.derived(h.inspect,
        source_contract=lambda c,s: source_contract(c,s,h),
        authenticate=lambda r,s,m,i: authenticate(r,s,m,i,h),
        analyze_image=lambda d,n,hs,b,o: analyze_image(d,n,hs,b,o,h),
        summarize=lambda i,s,n,t: summarize(i,s,n,t,h))
    result = inspect_bound(candidate, manifest_sha, retrieved, receipt_sha)
    result.update(producer=ident(Path(__file__).read_bytes()), preserved_grid_helper_sha256=GRID_SHA,
                  source_lineage_sha256=LINEAGE_SHA,
                  limitations=result['limitations'] + [
                      'Static state evidence does not prove Kahan arithmetic or executed control-flow reachability.',
                      'Export declarations may inline into SDK RPC dispatch; source function names are not mandatory ELF symbols.',
                      'A missing private backing triggers source/compiler review, not a mathematical-failure claim.',
                      'Selected layout context differs from full-parent context; endpoint deltas include that context.'])
    return result


def failure_result(exc):
    return dict(status='FAIL_HQ_CAPACITY_PRIVATE_STATE_REVIEW_REQUIRED' if isinstance(exc, PrivateStateReview)
                else 'FAIL_HQ_CAPACITY_LINKED_QUALIFICATION', error=repr(exc),
                private_backing_review_required=isinstance(exc, PrivateStateReview),
                mathematical_failure_demonstrated=False, full_grid_fit_proven=False,
                numerical_correctness_proven=False, runtime_fit_proven=False,
                export_runtime_binding_proven=False, compiled_reachability_proven=False,
                compiler_invoked=False, runtime_executed=False, stub_grid_must_never_run=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--candidate-manifest-sha256', required=True)
    parser.add_argument('--retrieved', type=Path, required=True)
    parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(args.output.resolve().parent == HERE and not args.output.exists(), 'Fresh local no-clobber output')
    args.output.mkdir(exist_ok=False)
    try: result = inspect(args.candidate, args.candidate_manifest_sha256, args.retrieved, args.receipt_sha256)
    except Exception as exc: result = failure_result(exc)
    with (args.output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({k:result[k] for k in ('status','error','selected_max_static_end') if k in result}))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
