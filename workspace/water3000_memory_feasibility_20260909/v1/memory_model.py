"""Explicit resident-data contracts, not a compiled-device fit claim.

The count generator owns graph/partition quantities. This module owns named
storage/liveness formulas and preserves remaining code/runtime/stack as an
unknown budget, rather than substituting an unmeasured constant and declaring fit.
"""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
CAPACITY=48*1024
CONTROL_RESERVE=512
PACKET_STAGING=32
COUNTS_SHA='3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'

def integer(value):
    if type(value) is not int or value<0: raise ValueError('Count must be a nonnegative integer')
    return value

def align4(n):
    n=integer(n)
    return (n+3)//4*4

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def factors(r,kind):
    r=integer(r)
    if kind=='jacobi': return 4*r
    if kind=='cholesky': return 2*r*(r+1)
    if kind=='dense_inverse': return 4*r*r
    raise ValueError('Unknown factor storage')

def data_ledger(p, *, factor_kind='cholesky', history=False, communication='source_major',
                traces=0, matrix_capacity=None, halo_capacity=None, send_capacity=None,
                peer_capacity=None,source_peer_capacity=None):
    """One PE, with capacities optionally padded to common kernel parameters.

    Sparse coefficients include the diagonal. CSR indices address an explicit
    paired local+halo staging vector, not a hidden N-entry vector replica.
    Source-major subscriptions: destination owner:u16, destination halo slot:u16
    per scalar delivery, grouped by local source row with u32 row pointers.
    Peer-major batching additionally stores a u16 peer list/u32 group pointers;
    per entry stores source-local row:u16 and destination halo slot:u16.
    Both describe metadata and staging contracts, not qualified routing.
    """
    r=integer(p['rows']); nnz=integer(p['total_nnz'] if matrix_capacity is None else matrix_capacity)
    h=integer(p['halo_inputs'] if halo_capacity is None else halo_capacity)
    s=integer(p['outbound_deliveries'] if send_capacity is None else send_capacity)
    peers=integer(p['outbound_peers'] if peer_capacity is None else peer_capacity)
    incoming=integer(p['source_peers'] if source_peer_capacity is None else source_peer_capacity)
    traces=integer(traces)
    if min(r,nnz,h,s,peers,incoming,traces)<0 or r==0: raise ValueError('Invalid graph counts')
    if any(cap<integer(p[field]) for cap,field in [(nnz,'total_nnz'),(h,'halo_inputs'),
          (s,'outbound_deliveries'),(peers,'outbound_peers'),(incoming,'source_peers')]):
        raise ValueError('Allocation capacity below required graph count')
    if r+h>65535 or peers>65535: raise ValueError('u16 slot/peer contract exceeded')
    ledger={
        'matrix_fp32_values':4*nnz,
        'matrix_u16_slot_indices_aligned':align4(2*nnz),
        'matrix_u32_row_pointers':4*(r+1),
        # Seven 2-RHS arrays: b, x, r, z, p, Ap, fresh residual.
        # x_s/x_t ARE the final s/t; do not allocate duplicate final solutions.
        'paired_solver_vectors_b_x_r_z_p_ap_fresh_r':56*r,
        # Retain source eta separately for norms/validation; matrix diag is included above.
        'charge_eta_and_owned_global_ids':12*r,
        'preconditioner_storage':factors(r,factor_kind),
        # Separate 2-RHS block-solve scratch; no undocumented r/z alias assumed.
        'block_apply_scratch_two_rhs':8*r,
        # Pack local p or x then receive halo; reuse this same buffer across phases.
        'owned_plus_halo_two_rhs_staging':8*(r+h),
        'halo_arrival_bitmap':4*((h+31)//32),
        'native_four_history_two_rhs':32*r if history else 0,
        # Declared budget, NOT measured runtime or a proof all control state fits.
        'declared_scalar_control_arena':CONTROL_RESERVE,
        'tx_rx_packet_staging':PACKET_STAGING,
        # Optional full p/Ap + mask + 48-bit interval traces, no history alias.
        'optional_per_iteration_traces':16*(r+1)*traces,
    }
    if communication=='source_major':
        ledger['send_destination_owner_u16']=align4(2*s)
        ledger['send_destination_halo_slot_u16']=align4(2*s)
        ledger['send_source_row_offsets_u32']=4*(r+1)
    elif communication=='peer_major':
        ledger['send_source_local_slot_u16']=align4(2*s)
        ledger['send_destination_halo_slot_u16']=align4(2*s)
        ledger['send_peer_ids_u16']=align4(2*peers)
        ledger['send_peer_offsets_u32']=4*(peers+1)
        # Buffer at most one owning PE's r tagged two-RHS entries per message.
        ledger['tx_rx_packet_staging']=2*align4(12*r)
    else: raise ValueError('Unknown communication storage contract')
    return ledger

def summarize(owners):
    peak=max(owners,key=lambda p:p['data_bytes'])
    return {'maximum_data_bytes':peak['data_bytes'],'peak_owner':peak['owner'],
        'peak_owner_ledger':peak['ledger'],
        'minimum_remaining_for_code_runtime_routes_stack_bytes':CAPACITY-peak['data_bytes'],
        'owners_data_alone_over_capacity':sum(p['data_bytes']>CAPACITY for p in owners),
        'data_fit_status':'DATA_ALONE_REJECT' if peak['data_bytes']>CAPACITY else 'UNCOMPILED_REMAINING_BUDGET',
        'extra_envelope_sensitivity':{
            str(b):{'assumed_extra_bytes':b,'maximum_total_bytes':peak['data_bytes']+b,
                    'owners_exceed_capacity':sum(p['data_bytes']+b>CAPACITY for p in owners),
                    'minimum_remaining_bytes':CAPACITY-peak['data_bytes']-b}
            for b in (16*1024,20*1024,24*1024,28*1024)}}

def evaluate_record(record):
    per=record['per_owner']
    maxima={name:max(int(p[name]) for p in per) for name in
        ('total_nnz','halo_inputs','outbound_deliveries','outbound_peers','source_peers')}
    cases=[]
    for communication in ('source_major','peer_major'):
      for allocation in ('owner_specialized','uniform_global_capacities'):
        for history in (False,True):
          owners=[]
          for p in per:
            kwargs={} if allocation=='owner_specialized' else {
                'matrix_capacity':maxima['total_nnz'],'halo_capacity':maxima['halo_inputs'],
                'send_capacity':maxima['outbound_deliveries'],'peer_capacity':maxima['outbound_peers'],
                'source_peer_capacity':maxima['source_peers']}
            ledger=data_ledger(p,history=history,communication=communication,**kwargs)
            owners.append({'owner':int(p['owner']),'data_bytes':sum(ledger.values()),'ledger':ledger})
          case={'communication':communication,'allocation':allocation,'history':history,
                'factor_kind':'cholesky',**summarize(owners),
                'owners':[{'owner':p['owner'],'data_bytes':p['data_bytes']} for p in owners]}
          cases.append(case)
    # Current ELL stores off-diagonals separately from diag, u32 columns.
    # Degree is unchanged by any permutation; derive from count generator output.
    max_degree=int(record['global']['max_row_nnz'])-1
    r=int(record['rows_per_owner'])
    current={'status':'UNCHANGED_LAYOUT_REJECTS_N3000',
        'generalized_same_storage_partial_lower_bound':{
            'offdiag_ell_fp32_plus_u32':8*r*max_degree,
            'full_two_rhs_vector_replica':8*3000,
            'permanent_128_iteration_traces':16*(r+1)*128},
        'trace_stripped_ell_plus_gather_bytes':8*r*max_degree+8*3000,
        'exclusions':['Current layout is pinned to N105, R1/R3 and degree66.',
            'Partial lower bound excludes all local vectors, scalar state, code, libraries and stack.',
            'Trace-stripped data count is a counterfactual source change, not a tested production build.']}
    current['partial_lower_bound_bytes']=sum(current['generalized_same_storage_partial_lower_bound'].values())
    current['remaining_after_partial_lower_bound_bytes']=CAPACITY-current['partial_lower_bound_bytes']
    return {'name':record['name'],'ordering':record['ordering'],
            'rows_per_owner':r,'owner_count':record['owner_count'],
            'current_backend':current,'halo_contract_cases':cases,
            'preconditioner_storage_bytes_per_owner':{k:factors(r,k) for k in ['jacobi','cholesky','dense_inverse']},
            'factor_caveat':'Triangle assumes triangular solves; existing CPU pilot cached dense inverses. Neither new block implementation is compiled.'}

def validate_counts(raw):
    if raw.get('schema')!='exact-water3000-per-owner-counts-v1' or raw.get('status')!='PASS_COUNTS_ONLY':
        raise ValueError('Expected complete successful exact-source counts')
    expected={(o,r) for o in ('identity','atom_morton','strength_greedy') for r in (3,6,12)}
    records=raw['records']
    if len(records)!=9 or {(p['ordering'],p['rows_per_owner']) for p in records}!=expected:
        raise ValueError('Expected exactly nine configurations')
    identities={'validation_sha256':'2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97',
        'matrix_sha256':'7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236',
        'vectors_sha256':'48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'}
    if any(raw['inputs'].get(k)!=v for k,v in identities.items()):
        raise ValueError('Unqualified source fingerprints')
    for rec in records:
        r=integer(rec['rows_per_owner']); owners=integer(rec['owner_count']); per=rec['per_owner']
        if r*owners!=3000 or len(per)!=owners or owners>65535 or 3*r>65535:
            raise ValueError('Invalid ownership or message extent')
        if [p['owner'] for p in per]!=list(range(owners)) or any(p['rows']!=r for p in per):
            raise ValueError('Invalid owner index or row count')
        if sorted(v for p in per for v in p['owned_original_rows'])!=list(range(3000)):
            raise ValueError('Partition does not cover every source row exactly once')
        for p in per:
            for k in ('total_nnz','local_nnz','remote_nnz','halo_inputs','source_peers','outbound_deliveries','outbound_peers'):
                integer(p[k])
            if (p['total_nnz']!=sum(p['row_nnz']) or p['local_nnz']+p['remote_nnz']!=p['total_nnz']
                or p['halo_inputs']>p['remote_nnz'] or p['source_peers']>p['halo_inputs']
                or p['outbound_peers']>p['outbound_deliveries']):
                raise ValueError('Inconsistent per-owner counts')
            if p['csr_matrix_bytes']!=4*p['total_nnz']+align4(2*p['total_nnz'])+4*(r+1):
                raise ValueError('CSR storage disagreement')
        if (sum(p['total_nnz'] for p in per)!=1259866
            or sum(p['halo_inputs'] for p in per)!=sum(p['outbound_deliveries'] for p in per)):
            raise ValueError('Global conservation failure')

def main():
    path=HERE/'counts-v1/counts.json'; wire=path.read_bytes(); fingerprint=hashlib.sha256(wire).hexdigest()
    if fingerprint!=COUNTS_SHA: raise ValueError('Frozen count file changed')
    raw=json.loads(wire); validate_counts(raw)
    out=HERE/'model-v1'; out.mkdir()
    result={'schema':'water3000-memory-contract-model-v1','status':'HOST_ACCOUNTING_ONLY',
            'capacity_bytes':CAPACITY,'counts_sha256':fingerprint,'script_sha256':sha(Path(__file__)),
            'records':[evaluate_record(r) for r in raw['records']],
            'assumptions':['All counted arrays individually aligned to four bytes.',
               'FP32 matrix/solver data, u16 remapped slots/PE IDs, u32 CSR and schedule pointers.',
               'Same owner-sized Cholesky storage contract and local vectors across all partitions.',
               'Halo staging is reused for p and x; never reused while asynchronous sends/receives are in flight.',
               'No hidden replicated N-entry index map; source maps stay offline; CSR uses owned+halo slots.',
               'Source-major is one tagged 3*u32 payload per scalar subscription; no FP32 bit truncation.',
               'Peer-major groups tagged entries by destination; each pair of staging buffers holds at most one owner-sized group.',
               'Packet staging covers application payload only using recv_message-style reception. Library framing/control state is unqualified; data_task reception may need additional terminator padding.',
               'Receiver uses supplied destination slots, so no additional source-peer lookup array is claimed or silently allocated.',
               '512-byte scalar control arena is a declared design reservation, not measured complete runtime occupancy.',
               'Owner-specialized allocations need per-PE kernel parameter sizes; uniform capacities sum real independently padded maxima by design.',
               'Native four-history adds32 bytes per row; no trajectory was run or qualified here.'],
            'unqualified':['Program text, library/global runtime state beyond explicit reservations, software route tables, DSD descriptors, linker gaps, stack and spill peak.',
               'Transport/library framing, route/color/queue resources, deadlock freedom and completion/reset ordering.',
               'Compiled section bounds and dynamic liveness; no proposed contract is certified to fit.',
               'The 16/20/24/28KiB extra envelopes are sensitivity scenarios, not calibrated estimates or hardware observations.',
               'No latency, throughput, numerical preconditioner quality, temporal reuse or physical performance comparison.']}
    if sha(path)!=result['counts_sha256']: raise ValueError('Counts changed during evaluation')
    with (out/'memory-model.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2,allow_nan=False)
    for rec in result['records']:
        c=next(x for x in rec['halo_contract_cases'] if x['communication']=='source_major' and x['allocation']=='owner_specialized' and not x['history'])
        print(rec['name'],c['maximum_data_bytes'],c['minimum_remaining_for_code_runtime_routes_stack_bytes'])

if __name__=='__main__': main()
