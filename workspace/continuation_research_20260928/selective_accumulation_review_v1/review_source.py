"""Independent local source-only admission review. Never imports the source generator."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'cho105_resident_v1/candidate-v1'
CANDIDATES = [HERE.parent / 'selective_accumulation_v1' / n for n in
              ('candidate-allcomp-v1', 'candidate-selective-v1')]
PARENT_SHA = 'd095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'
PINS = ['41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
        'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18']
NATIVE = 'hypersparse_spmv/pe.csl'


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def require(ok, text):
    if not ok:
        raise ValueError(text)


def lex(text):
    return re.sub(r'//[^\n]*|"(?:[^"\\]|\\.)*"', lambda m: ' ' * len(m[0]), text)


def functions(text):
    masked = lex(text)
    result = {}
    for m in re.finditer(r'\bfn\s+(\w+)\s*\(', masked):
        start = m.start()
        end = masked.index('{', start) + 1
        depth = 1
        while depth:
            depth += (masked[end] == '{') - (masked[end] == '}')
            end += 1
        require(m[1] not in result, 'Unique function')
        result[m[1]] = text[start:end]
    return result


def closed(folder, expected):
    paths = list(folder.rglob('*'))
    require(not any(p.is_symlink() for p in paths), 'No source links')
    raw = {p.relative_to(folder).as_posix(): p.read_bytes() for p in paths if p.is_file()}
    require({k: identity(v) for k, v in raw.items()} == expected and len(raw) == 44,
            'Closed exact44 source inventory')
    return raw


def review():
    parent_raw = (PARENT / 'manifest.json').read_bytes()
    require(identity(parent_raw)['sha256'] == PARENT_SHA, 'Frozen ABI29 parent')
    parent = json.loads(parent_raw)
    before = closed(PARENT / 'source', parent['sources'])
    manifests = []
    all_sources = []
    for policy, folder in enumerate(CANDIDATES):
        raw = (folder / 'manifest.json').read_bytes()
        require(identity(raw)['sha256'] == PINS[policy], 'Exact prospective policy manifest')
        m = json.loads(raw)
        require(m['abi'] == 30 and m['policy_id'] == policy, 'Declared policy ABI')
        params = dict(m['compiler_params'])
        require(params.pop('accumulation_policy') == policy and params == parent['compiler_params'],
                'Only accumulation policy added to compiler parameters')
        for field in ('checkpoint_period', 'max_h', 'max_updates', 'neutrality_tolerance',
                      'online_tolerance', 'initial_q', 'inactive_atom_padding', 'host_inputs', 'provenance'):
            require(m[field] == parent[field], 'Unchanged method/input contract: ' + field)
        require(m['artifacts'] == parent['artifacts'], 'Every parent artifact pin unchanged')
        for name, pin in m['artifacts'].items():
            require(identity((folder / name).read_bytes()) == pin == identity((PARENT / name).read_bytes()),
                    'Actual artifact unchanged: ' + name)
        manifests.append(m)
        all_sources.append(closed(folder / 'source', m['sources']))
    after = all_sources[0]
    require(after == all_sources[1], 'Both policies have identical actual source bytes')
    changed = {n for n in before if before[n] != after[n]}
    require(changed == {'kernel.csl', 'layout.csl', NATIVE}, 'Only three reviewed source files changed')
    k, n, layout = [after[x].decode() for x in ('kernel.csl', NATIVE, 'layout.csl')]
    pk, pn = [before[x].decode() for x in ('kernel.csl', NATIVE)]
    kf, nkf, nf, nnf = functions(pk), functions(k), functions(pn), functions(n)
    pilot = [name for name in kf if name.startswith('pilot_')]
    require(len(pilot) == 24, 'All24 controller functions enumerated')
    for name in pilot:
        old = kf[name]
        if name == 'pilot_start':
            old = old.replace('pilot_status[23] = 29;', 'pilot_status[23] = 30;').replace('qfp_root(1, 29);', 'qfp_root(1, 30);')
        require(nkf[name] == old, 'Controller math unchanged: ' + name)
    kernel_changed = {name for name in kf if kf[name] != nkf[name]}
    require(kernel_changed == {'native_complete', 'pilot_start', 'start_operator', 'start'},
            'Only four reviewed kernel functions changed')
    native_changed = {name for name in nf if nf[name] != nnf[name]}
    require(native_changed == {'compute_north_fn', 'compute_south_fn', 'post_processing', 'start_reduce',
                              'reduce_local_west', 'reduce_local_east', 'start_h'},
            'Only seven reviewed native functions changed')
    require(set(nnf) - set(nf) == {'accumulation_error', 'latch_accumulation'}, 'Only two latch helpers added')
    require(layout.count('.accumulation_policy = accumulation_policy,') == 35, 'All35 policy bindings')
    require(layout.count('@export_name("arith_status", [*]u32, true);') == 1 and
            k.count('@export_symbol(arith_status_ptr, "arith_status");') == 1 and
            'var arith_status = @zeros([8]u32);' in k, 'New eight-word zero-initialized observation only')
    # The per-epoch wrapper reset does not erase a latch error: cumulative_errors
    # survives and is the actual existing READY collective's third input.
    require('cumulative_errors[0] += 1;' in nkf['record_wrapper_error'] and
            not re.search(r'cumulative_errors\s*\[.*?\]\s*=', lex(nkf['bridge_begin_epoch'])) and
            'collective[2] = if (cumulative_errors[0] == 0)' in nkf['bridge_agreement'],
            'Latch error survives reset into existing READY census')
    start = nkf['start_operator']
    anchor = 'if (!spmv_mod.latch_accumulation(epoch_config[0], pilot_status[22])) { record_wrapper_error(); }'
    require(anchor in start and start.index(anchor) < start.index('bridge_begin_epoch();') and
            'return' not in lex(start[start.index(anchor):]), 'Latch before READY, no new unilateral return')
    latch = nnf['latch_accumulation']
    for required in ('logical_purpose > 1', 'epoch > 400', 'accumulation_pending',
                     'epoch != (arith_status.*)[1] + 1', '(native_status.*)[18] == 0',
                     '(native_status.*)[18] == 1', 'accumulation_policy == 0 or logical_purpose == 1'):
        require(required in latch, 'Exact latch guard/classification ' + required)
    late = nnf['start_h'].split('// A late selector fault', 1)[1]
    require('return;' not in lex(late) and 'h_mode = 0;' in late and 'accumulation_error(); hq_error();' in late,
            'Late fault records failure and drains physical0 transport')
    require('spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], 0);' in k and
            not re.search(r'wrapper_phase\s*=\s*Q_READY\b', lex(k)), 'Physical mode0 and legacy unreachable')
    require(nnf['zero_out_flags_and_data'] == nf['zero_out_flags_and_data'] and
            nnf['reset_hq'] == nf['reset_hq'], 'Correction and epoch resets byte-identical')
    for direction in ('north', 'south'):
        body = nnf['compute_' + direction + '_fn']
        require('if (use_compensated)' in body and
                'compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_' + direction + '_buf[y_idx], product);' in body and
                '(y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];' in body,
                'Product/accumulation policy site ' + direction)
    require(nnf['start_reduce'].count('compensated_add(&merged_sum, &merged_correction,') == 4 and
            'curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];' in nnf['start_reduce'] and
            '(y_local_buf.*)[owner_index] += curr_val;' in nnf['start_reduce'], 'Four-partial merge and local owner')
    for direction in ('west', 'east'):
        require('(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];' in nnf['reduce_local_' + direction],
                'Remote owner policy site ' + direction)
    require('if (use_compensated)' in nnf['post_processing'] and
            '(y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];' in nnf['post_processing'],
            'Accurate-only final correction')
    owners = [v for v in manifests[0].values() if isinstance(v, list) and len(v) == 35 and
              isinstance(v[0], dict) and 'owner' in v[0] and 'nnz' in v[0]]
    require(len(owners) == 1 and sum(x['nnz'] for x in owners[0]) == 4239 and
            sorted(x['owner'] for x in owners[0]) == list(range(35)), '35 owners,4239 matrix nnz')
    inventory = manifests[0]['sources']
    checks = dict(closed44_sources=True, identical_sources_between_policies=True,
                  exact35_matrix_payloads_and_ownership_unchanged=True, all24_controller_math_unchanged=True,
                  inputs_and_numerical_gates_unchanged=True, timing_stamp_placement_unchanged=True,
                  six_arithmetic_regions_reviewed=True, unconditional_correction_resets_unchanged=True,
                  selector_purpose_based_not_epoch_parity=True, policy_is_compile_time_no_new_host_input=True,
                  latch_errors_survive_into_existing_READY_consensus=True, late_errors_drain_and_reject=True,
                  existing_communication_and_transpose_functions_unchanged=True,
                  complete_cold_controller_preserved=True, common_source_pair_required_for_comparison=True)
    return dict(schema='cho105-selective-source-review-v1', status='PASS_INDEPENDENT_SOURCE_ONLY', abi=30,
                source_manifest_sha256_by_policy={str(p): pin for p, pin in enumerate(PINS)},
                parent_manifest_sha256=PARENT_SHA, common_source_inventory=inventory,
                common_source_inventory_sha256=hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
                rows=105, owners=35, source_files=44, matrix_nnz=4239, checks=checks,
                input_archive_sha256=manifests[0]['artifacts']['inputs.npz']['sha256'],
                matrix_archive_sha256=manifests[0]['artifacts']['matrix-arrays.npz']['sha256'],
                compiler_params_by_policy={str(p): m['compiler_params'] for p, m in enumerate(manifests)},
                compiler_executed=False, native_execution=False, source_only=True,
                compiled_fit_proven=False, compiled_arithmetic_proven=False, runtime_admission=False,
                numerical_success_claim=False, publication_gain_claim=False,
                transpose_proof_scope='unchanged authenticated source only; fresh actual ELF review required',
                timing_scope='unchanged timestamp placement; added common selector/census work remains charged',
                reviewer=identity(Path(__file__).read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = review()
    with args.out.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': result['status'], 'review': str(args.out), 'identity': identity(args.out.read_bytes())}))
