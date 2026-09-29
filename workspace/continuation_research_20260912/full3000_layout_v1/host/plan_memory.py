"""Named proposed allocations from the saved structural result, not emitted fit."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    source=a.evidence/'result.json'
    raw=source.read_bytes(); evidence=json.loads(raw)
    assert evidence['status']=='STRUCTURAL_PASS_UNCOMPILED'
    assert (evidence['n'],evidence['width'],evidence['height'])==(3000,40,25)
    M,C,R=[evidence['global_capacities'][k] for k in ['nnz','nonempty_cols','nonempty_rows']]
    entries=[]
    def add(name,count,size,role):
        logical=count*size
        entries.append(dict(name=name,elements=count,element_bytes=size,logical_bytes=logical,
                            aligned_bytes=(logical+3)//4*4,role=role))
    for name,count,size in [('mat_vals',M,4),('mat_rows',M,2),('mat_col_idx',C,2),
                             ('mat_col_loc',C,2),('mat_col_len',C,2),('y_rows_init',R,2),
                             ('local_nnz',1,2),('local_nnz_cols',1,2),('local_nnz_rows',1,2)]:
        add(name,count,size,'matrix')
    add('x_tx',3,4,'spmv')
    for name in ['north0','south0','north1','south1']:add('x_'+name,3,4,'spmv')
    for direction in ['north','south','west','east']:
        add('y_vals_'+direction,R,4,'spmv');add('y_rows_'+direction,R,2,'spmv')
    add('y_local',3,4,'spmv')
    for direction in ['west','east']:add('row_scratch_'+direction,R,2,'spmv')
    for name in ['rx_east0_len','rx_east1_len','tx_west0_len','tx_west1_len',
                 'rx_west0_len','rx_west1_len','tx_east0_len','tx_east1_len']:add(name,1,2,'native-control')
    for name in ['tx_west_off','tx_east_off']:add(name,2,2,'native-control')
    add('ctrl_adv',2,4,'native-control');add('ctrl_rst',1,4,'native-control');add('dummy',1,4,'native-control')
    for name in ['reduce_t0','reduce_t1','legacy_wait_clock']:add(name,3,2,'native-control')
    add('q_column',75,4,'kahan');add('hq_packet',241,4,'kahan')
    for name in ['arith_left','arith_right','arith_result']:add(name,1,4,'local-arithmetic')
    for name in ['mp_tx','mp_rx']:add(name,4,4,'permutation')
    for name in ['chi','B','w','q','r','p','z','local_tmp']:add(name,3,4,'solver')
    add('scalar_state',16,4,'solver')
    for name in ['math_work','local_terms','control']:add(name,3,4,'solver')
    for name in ['solver_status','H_status']:add(name,32,4,'solver')
    for name in ['solve_t0','solve_t1']:add(name,3,2,'solver')
    add('solve_time_words',6,4,'solver')
    # Source review lists 36 bytes of common-AR named array state. A separate
    # aggregate preserves the bound; it does not cover the imported module.
    add('common_AR_named_array_subtotal',9,4,'common-ar-named-only')
    base=sum(e['aligned_bytes'] for e in entries)
    # Bounded, proposed endpoint evidence. No full prefix or per-operation trace.
    add('checkpoint_q_bits',201*3,4,'audit')
    add('checkpoint_Hq_bits',201*3,4,'audit')
    add('sharded_event_record',32,4,'audit')
    audit=sum(e['aligned_bytes'] for e in entries if e['role']=='audit')
    assert 1+401+200+201+1==804 and 804<=1000
    result=dict(schema='full3000-proposed-memory-v1',status='NAMED_ALLOCATION_PROPOSAL_UNCOMPILED',
                source_sha256=hashlib.sha256(raw).hexdigest(),capacities=dict(M=M,C=C,R=R),
                per_array_alignment_assumption_bytes=4,entries=entries,
                named_base_aligned_bytes=base,proposed_audit_bytes=audit,
                named_total_with_audit_bytes=base+audit,
                uncompiled_remaining_bytes=49152-base-audit,
                audit_contract=dict(max_updates=200,max_checkpoints=201,max_H_calls=401,
                                    max_normal_event_records=804,global_event_capacity=1000,
                                    words_per_event=32,slots_per_PE=1),
                unknowns=['Other scalar/bool/pointer state and actual CSL status representation.',
                          'DSDs, message-passing and memcpy imported state, and omitted allreduce state.',
                          'Compiled code, linker layout, alignment beyond the stated assumption, stack and spills.',
                          'No diagnostic prefix, Neumaier arrays or old wrapper observations are retained in this proposal; a port that retains them must count them.'],
                device_fit_qualified=False,performance_measured=False)
    a.output.mkdir(exist_ok=False)
    with (a.output/'memory.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:result[k] for k in ['status','named_base_aligned_bytes','proposed_audit_bytes',
                    'named_total_with_audit_bytes','uncompiled_remaining_bytes','device_fit_qualified']},indent=2))


if __name__=='__main__':main()
