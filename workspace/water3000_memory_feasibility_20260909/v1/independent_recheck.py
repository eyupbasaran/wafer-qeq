"""Independent saved-count accounting audit; no model imports or scientific runs.

The modeled contracts are checked as byte arithmetic, not as compiled fit proof.
This program deliberately consumes only authenticated saved JSON and hashes the
source sparse files without loading their numerical arrays.
"""
from pathlib import Path
from itertools import product
import hashlib
import json

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent.parent
SOURCE = WORKSPACE / 'water3000_source_qualification_20260909/v1/validation-v1'
CAPACITY = 49152
EXPECTED = {
    'counts': (HERE / 'counts-v1/counts.json', '3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'),
    'model': (HERE / 'model-v1/memory-model.json', '7d934455919c82e045d9c62e82509feeb313ecff6fc042bb127f3c20a8b70517'),
    'model_script': (HERE / 'memory_model.py', 'a37ae9ade4add83fe09d6e605440e63a0a5fc7096078f1178dbdaccda444c86f'),
    'counts_script': (HERE / 'count_partitions.py', 'eeeb8a64f9d05df2a1aadc71222ef130c5cf89b035005fff202b8e42c323f485'),
    'validation': (SOURCE / 'validation.json', '2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97'),
    'matrix': (SOURCE / 'source_hessian_csr.npz', '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'),
    'vectors': (SOURCE / 'source_vectors.npz', '48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'),
}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def aligned_u16(count):
    # Independent form: two u16 elements occupy each four-byte allocation unit.
    return 4 * ((count + 1) // 2)


def need(condition, label):
    if not condition:
        raise ValueError(label)


def same(actual, expected, label):
    need(actual == expected, f'{label}: actual={actual!r}, expected={expected!r}')


def strict_nonnegative(value, label):
    need(type(value) is int and value >= 0, label)


def independent_ledger(r, n, h, s, p, peer, history):
    # Seven separately retained paired local arrays, separate final q / eta / IDs,
    # triangle and block scratch, concatenated local+halo staging, and bitmap.
    ledger = {
        'matrix_fp32_values': n * 4,
        'matrix_u16_slot_indices_aligned': aligned_u16(n),
        'matrix_u32_row_pointers': (r + 1) * 4,
        'paired_solver_vectors_b_x_r_z_p_ap_fresh_r': r * 2 * 7 * 4,
        'charge_eta_and_owned_global_ids': r * 3 * 4,
        'preconditioner_storage': (r * (r + 1) // 2) * 4,
        'block_apply_scratch_two_rhs': r * 2 * 4,
        'owned_plus_halo_two_rhs_staging': (r + h) * 2 * 4,
        'halo_arrival_bitmap': ((h + 31) // 32) * 4,
        'native_four_history_two_rhs': r * 4 * 2 * 4 if history else 0,
        'declared_scalar_control_arena': 512,
        'tx_rx_packet_staging': (r * 3 * 4 * 2) if peer else 32,
        'optional_per_iteration_traces': 0,
        'send_destination_halo_slot_u16': aligned_u16(s),
    }
    if peer:
        ledger.update(send_source_local_slot_u16=aligned_u16(s),
                      send_peer_ids_u16=aligned_u16(p),
                      send_peer_offsets_u32=(p + 1) * 4)
    else:
        ledger.update(send_destination_owner_u16=aligned_u16(s),
                      send_source_row_offsets_u32=(r + 1) * 4)
    # Separately grouped total gives a second arithmetic path through the ledger.
    numerical = 4*n + aligned_u16(n) + 4*(r+1) + 84*r + 8*h
    numerical += 2*r*(r+1) + 4*((h+31)//32) + 32*r*history
    schedule = 2*aligned_u16(s)
    schedule += aligned_u16(p) + 4*(p+1) + 24*r if peer else 4*(r+1) + 32
    same(sum(ledger.values()), numerical + schedule + 512, 'independent grouped sum')
    return ledger


def check_record(count, model):
    r = count['rows_per_owner']
    owners = count['per_owner']
    N = sum(p['rows'] for p in owners)
    same(N, 3000, 'N')
    same(len(owners), N // r, 'owner count')
    same([p['owner'] for p in owners], list(range(N // r)), 'owner order')
    same(sorted(j for p in owners for j in p['owned_original_rows']), list(range(N)), 'row cover')
    for key in ('name', 'ordering', 'rows_per_owner', 'owner_count'):
        same(model[key], count[key], f'record {key}')
    maxima = {key: max(p[key] for p in owners) for key in
              ('total_nnz', 'halo_inputs', 'outbound_deliveries', 'outbound_peers')}
    for p in owners:
        same(p['rows'], r, 'rows per owner')
        for field in ('owner', 'rows', 'total_nnz', 'halo_inputs', 'outbound_deliveries', 'outbound_peers'):
            strict_nonnegative(p[field], field)
        same(p['total_nnz'], sum(p['row_nnz']), 'row nonzero sum')
        same(p['csr_matrix_bytes'], 4*p['total_nnz'] + aligned_u16(p['total_nnz']) + 4*(r+1), 'saved CSR count')
        same(p['send_schedule_metadata_bytes'], 2*aligned_u16(p['outbound_deliveries'])+4*(r+1), 'saved source-major metadata')
    same(sum(p['total_nnz'] for p in owners), 1259866, 'total nonzeros')
    same(sum(p['halo_inputs'] for p in owners), sum(p['outbound_deliveries'] for p in owners), 'halo delivery conservation')
    degree = max(z for p in owners for z in p['row_nnz']) - 1
    same(degree, 444, 'offdiagonal ELL degree')
    same(count['global']['max_row_nnz'], degree+1, 'global row degree')
    current = model['current_backend']
    same(current['status'], 'UNCHANGED_LAYOUT_REJECTS_N3000', 'current layout status')
    partial = {'offdiag_ell_fp32_plus_u32': r*degree*(4+4),
               'full_two_rhs_vector_replica': 2*N*4,
               'permanent_128_iteration_traces': 128*(16*r+16)}
    same(current['generalized_same_storage_partial_lower_bound'], partial, 'current ELL bound ledger')
    same(current['partial_lower_bound_bytes'], sum(partial.values()), 'current ELL partial sum')
    same(current['remaining_after_partial_lower_bound_bytes'], CAPACITY-sum(partial.values()), 'current ELL remaining')
    same(current['trace_stripped_ell_plus_gather_bytes'], partial['offdiag_ell_fp32_plus_u32']+2*N*4, 'current ELL without traces')
    same(model['preconditioner_storage_bytes_per_owner'],
         {'jacobi': 4*r, 'cholesky': 4*(r*(r+1)//2), 'dense_inverse': 4*r*r}, 'factor alternatives')

    expected_keys = set(product(('source_major', 'peer_major'),
                                ('owner_specialized', 'uniform_global_capacities'), (False, True)))
    cases = model['halo_contract_cases']
    same(len(cases), 8, 'case count')
    by_key = {(c['communication'], c['allocation'], c['history']): c for c in cases}
    same(set(by_key), expected_keys, 'case identities')
    derived = {}
    brief = []
    for key, case in by_key.items():
        communication, allocation, history = key
        need(type(history) is bool, 'history is boolean')
        same(case['factor_kind'], 'cholesky', 'case factor')
        uniform = allocation == 'uniform_global_capacities'
        ledgers = []
        for owner in owners:
            quantities = maxima if uniform else owner
            ledgers.append(independent_ledger(r, quantities['total_nnz'], quantities['halo_inputs'],
                          quantities['outbound_deliveries'], quantities['outbound_peers'],
                          communication == 'peer_major', history))
        sizes = [sum(d.values()) for d in ledgers]
        peak = max(sizes)
        peak_owner = sizes.index(peak)
        expected_owners = [{'owner': i, 'data_bytes': size} for i, size in enumerate(sizes)]
        same(case['owners'], expected_owners, f'{key} all owner byte sums')
        same(case['maximum_data_bytes'], peak, f'{key} maximum')
        same(case['peak_owner'], peak_owner, f'{key} earliest peak owner')
        same(case['peak_owner_ledger'], ledgers[peak_owner], f'{key} peak component ledger')
        same(case['minimum_remaining_for_code_runtime_routes_stack_bytes'], CAPACITY-peak, f'{key} remaining')
        same(case['owners_data_alone_over_capacity'], sum(x>CAPACITY for x in sizes), f'{key} data-only rejects')
        same(case['data_fit_status'], 'DATA_ALONE_REJECT' if peak>CAPACITY else 'UNCOMPILED_REMAINING_BUDGET', f'{key} no device FIT classification')
        envelopes = {}
        for extra in (16384, 20480, 24576, 28672):
            envelopes[str(extra)] = {'assumed_extra_bytes': extra, 'maximum_total_bytes': peak+extra,
                                     'owners_exceed_capacity': sum(x+extra>CAPACITY for x in sizes),
                                     'minimum_remaining_bytes': CAPACITY-peak-extra}
        same(case['extra_envelope_sensitivity'], envelopes, f'{key} all envelope scenarios')
        if uniform:
            same(len(set(sizes)), 1, 'uniform capacities produce uniform data allocation')
        derived[key] = sizes
        brief.append({'communication': communication, 'allocation': allocation, 'history': history,
                      'maximum_data_bytes': peak, 'peak_owner': peak_owner})
    for communication, allocation in product(('source_major','peer_major'), ('owner_specialized','uniform_global_capacities')):
        cold, warm = derived[(communication,allocation,False)], derived[(communication,allocation,True)]
        same([b-a for a,b in zip(cold,warm)], [32*r]*len(owners), 'four-history delta at every owner')
    for allocation, history in product(('owner_specialized','uniform_global_capacities'), (False,True)):
        for p, source, peer in zip(owners, derived[('source_major',allocation,history)], derived[('peer_major',allocation,history)]):
            peers = maxima['outbound_peers'] if allocation=='uniform_global_capacities' else p['outbound_peers']
            same(peer-source, aligned_u16(peers)+4*peers+20*r-32, 'peer vs source metadata/staging delta')
    for communication, history in product(('source_major','peer_major'), (False,True)):
        need(all(a<=b for a,b in zip(derived[(communication,'owner_specialized',history)], derived[(communication,'uniform_global_capacities',history)])), 'uniform capacity never below actual-owner contract')
    return {'name': count['name'], 'owner_count': len(owners), 'case_count': 8,
            'owner_case_byte_sums_checked': 8*len(owners), 'current_backend_partial_bytes': sum(partial.values()), 'cases': brief}


def main():
    out = HERE / 'recheck-v1'
    out.mkdir()  # Exclusive: a failure remains evidence and cannot be overwritten.
    result = {'schema': 'independent-water3000-memory-recheck-v1', 'status': 'INCOMPLETE',
              'script_sha256': digest(Path(__file__)), 'checks': []}
    try:
        before = {key: digest(path) for key, (path, _) in EXPECTED.items()}
        result['input_hashes_before'] = before
        for key, (_, expected_hash) in EXPECTED.items():
            same(before[key], expected_hash, f'frozen {key} hash')
        parsed = {}
        for name in ('counts', 'model', 'validation'):
            wire = EXPECTED[name][0].read_bytes()
            same(hashlib.sha256(wire).hexdigest(), before[name], f'exact parsed {name} bytes')
            parsed[name] = json.loads(wire)
        counts, model = parsed['counts'], parsed['model']
        same(counts['schema'], 'exact-water3000-per-owner-counts-v1', 'count schema')
        same(counts['status'], 'PASS_COUNTS_ONLY', 'count status')
        same(model['schema'], 'water3000-memory-contract-model-v1', 'model schema')
        same(model['status'], 'HOST_ACCOUNTING_ONLY', 'no fit claim at model level')
        same(model['capacity_bytes'], CAPACITY, 'per-owner byte budget')
        same(model['counts_sha256'], before['counts'], 'model count binding')
        same(model['script_sha256'], before['model_script'], 'model script binding')
        same(counts['script_sha256'], before['counts_script'], 'count script binding')
        same(parsed['validation']['status'], 'PASS_SOURCE_FRAME', 'qualified source status')
        for field in ('validation', 'matrix', 'vectors'):
            same(counts['inputs'][field+'_sha256'], before[field], 'qualified source '+field+' binding')
        wanted = {f'{o}_r{r}' for o,r in product(('identity','atom_morton','strength_greedy'),(3,6,12))}
        same(len(counts['records']), 9, 'nine count records')
        same(len(model['records']), 9, 'nine model records')
        count_records = {r['name']: r for r in counts['records']}
        model_records = {r['name']: r for r in model['records']}
        same(set(count_records), wanted, 'count configuration names')
        same(set(model_records), wanted, 'model configuration names')
        for name, record in count_records.items():
            result['checks'].append(check_record(record, model_records[name]))
        result['configurations_checked'] = len(result['checks'])
        result['contract_cases_checked'] = sum(c['case_count'] for c in result['checks'])
        result['owner_case_byte_sums_checked'] = sum(c['owner_case_byte_sums_checked'] for c in result['checks'])
        result['status'] = 'PASS_INDEPENDENT_BYTE_ACCOUNTING'
        result['limitations'] = ['No count regeneration, sparse numeric load, solve, source run, compile, simulator or device execution.',
            'Agreement authenticates the specified arithmetic only; code, stack, framing, routes and resources remain unqualified.',
            'Source- and peer-major are proposed storage contracts; no timing or route-feasibility comparison is implied.']
    except Exception as error:
        result['status'] = 'FAIL'
        result['error'] = f'{type(error).__name__}: {error}'
    finally:
        after = {key: digest(path) for key, (path, _) in EXPECTED.items()}
        result['input_hashes_after'] = after
        result['input_hashes_unchanged'] = after == result.get('input_hashes_before')
        if not result['input_hashes_unchanged']:
            result['status'] = 'FAIL'
            result['mutation_error'] = 'An input hash changed during the independent audit'
        with (out/'result.json').open('x', encoding='utf8') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps({k: result.get(k) for k in ('status','configurations_checked','contract_cases_checked',
                     'owner_case_byte_sums_checked','input_hashes_unchanged','error')}, indent=2))
    if result['status'] != 'PASS_INDEPENDENT_BYTE_ACCOUNTING':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
