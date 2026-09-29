"""Host-only synthetic/mutation tests; fabricated captures are NEVER native evidence."""
import argparse
import copy
import io
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import audit_terminal as a

c=a.c
CANDIDATE=a.ROOT/'continuation_research_20260928/cho105_resident_v1/candidate-v1'


def negative(fn,label):
    try: fn()
    except (ValueError,KeyError): return label
    raise AssertionError('Mutation accepted: '+label)


def wordtime(value): return np.asarray([(value>>(16*k))&65535 for k in range(3)],dtype='<u2')


def synthetic_capture(p,inputs,matrix):
    cap={r['key']:np.zeros((7,5,r['extent']),dtype='<'+r['kind']) for r in c.plan()}
    for stage in ('initial','final'):
        for name,value in c.static_arrays(matrix).items():cap[stage+'_'+name]=value.copy()
    for stage in ('prepared','final'):cap[stage+'_pilot_input_bits']=inputs['pilot_input_bits'].copy()
    v={name:cap['final_'+name].reshape(35,extent) for name,(extent,kind) in c.DYNAMIC.items()}
    # A fabricated mathematically good endpoint; no candidate recurrence runs.
    q=p['q_reference'].astype('<f4')
    hq=a.exact_hq(p['H32'],q).astype('<f4')
    firstp=np.linspace(-1,1,105,dtype='<f4');hp=a.exact_hq(p['H32'],firstp).astype('<f4')
    s=np.zeros(12,dtype='<f4');g=a.add(hq,p['chi32'])
    for index in (3,8):s[index]=a.F(a.total(g)/a.F(105));g=a.sub(g,s[index])
    r=a.neg(g);initial=p['chi32'].copy()
    for _ in range(2):initial=a.sub(initial,a.F(a.total(initial)/a.F(105)))
    s[0]=a.F(np.sqrt(a.total(a.mul(initial,initial))));s[1]=a.total(p['B32']);s[2]=1
    s[4]=a.F(a.F(np.sqrt(a.total(a.mul(r,r))))/s[0]);s[5]=a.total(q);s[6]=a.total(np.abs(q));s[7]=a.F(abs(s[5])/s[6])
    assert s[4]<=a.F(5e-7) and s[7]<=a.F(2**-24), 'Synthetic independent endpoint also fits online gate'
    v['pilot_scalars'][:]=s.view('<u4')
    for offset,values in ((0,q),(3,r),(6,firstp),(9,g)):v['pilot_vectors'][:,offset:offset+3]=values.reshape(35,3).view('<u4')
    # Deliberately use a DIFFERENT pre-P2 q, proving that it is not the lastHq operand.
    for offset,values in ((0,hp),(3,a.add(q,a.F(.25))),(6,hq),(9,firstp)):
        v['pilot_snapshots'][:,offset:offset+3]=values.reshape(35,3).view('<u4')
    K,C,H=16,1,17;S=11*K+9*C+5
    status=[1,0,101,H,H,K,1,0,S,C,C-1,K,C,1,1,0,1,K,S,9*K+4*C+2,1+K+C,0,1,29]
    v['pilot_status'][:]=np.asarray(status,dtype='<u4')
    common={'bridge_lifecycle':[1,H,H,0],'run_config':[H,0],'epoch_config':[H,0],'body_status':[1,1,1,0]}
    for name,value in common.items():v[name][:]=np.asarray(value,dtype='<u4')
    native=np.zeros(24,dtype='<u4');native[[0,1,2,7,8,18,22]]=[H,1,1,1,1,1,8];v['native_status'][:]=native
    v['q_column_bits'][:]=a.POISON
    for name,value in [('precheck_result',[35,35,0]),('ready_result',[35,35*H,0]),('done_result',[35,35*H,0]),
                       ('transpose_init_result',[35,35*H,0]),('transpose_phase_results',[16,16,0,16,16,0,0,0,0])]:
        v[name][:]=np.asarray(value,dtype='<f4').view('<u4')
    qw=a.canonical(q.view('<u4').reshape(35,3));v['row_input_bits'][:]=qw
    v['output_bits'][:]=v['y_local_buf'][:]=hq.reshape(35,3).view('<u4')
    for owner in range(35):
        y,x=divmod(owner,5);src=7*x+y;d=int(src==owner);root=int(owner==34)
        v['bridge_status'][owner]=[1,0,0,0,H,H,1,H,H,H,3*H,H,root,root,29,H,0,0,2+6*H,0,3*H,1,H,1]
        v['wrapper_status'][owner]=[1,H,2,0,root,root,1,1,1,0,H,H]
        v['transpose_status'][owner]=[H,0,1,3,1-d,1-d,d,1-d,3,2*(1-d),0,1]
        v['x_tx_buf'][owner]=qw[src]
        v['transpose_received'][owner]=np.full(4,a.POISON,dtype='<u4') if d else [(H<<16)|(3<<10)|src,*qw[src]]
        for k in range(7):v['bridge_time_words'][owner,3*k:3*k+3]=wordtime((k+1)*100)
    for name,start,end in [('root_time',50,800),('pilot_time',350,900),('time_words',480,650)]:
        v[name][-1,:3]=wordtime(start);v[name][-1,3:]=wordtime(end)
    return cap


def fake_admission(manifest):
    zero='0'*64;one='1'*64
    a=dict(schema='cho105-sdk-resident-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',abi=29,
           source_manifest_sha256=c.SOURCE_SHA,input_archive_sha256=c.INPUT_SHA,matrix_archive_sha256=c.MATRIX_SHA,
           stored_compute_images=35,initialized_matrix_objects=315,all_initializers_verified=True,all_transpose_plans_verified=True,
           transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',full_runtime_matrix_persistence_verified=False,
           compile_ack_verified=True,max_low_memory_end=42032,max_low_load_end=42032,compile_receipt_sha256=zero,compile_ack_sha256=one,
           static_audit_sha256=audit_sha('static'),source_review_sha256=audit_sha('source'),
           source_inventory=manifest['sources'],build_inventory={'bin/synthetic-'+str(k)+'.elf':dict(bytes=1,sha256=zero) for k in range(35)},
           evidence_files={})
    for name in ('compile_receipt_sha256','compile_ack_sha256','static_audit_sha256','source_review_sha256'):
        a['evidence_files']['SYNTHETIC-'+name+'.json']=dict(bytes=1,sha256=a[name])
    return a


def audit_sha(kind):return a.STATIC_SHA if kind=='static' else a.SOURCE_REVIEW_SHA


def write_npz(path,values):
    with path.open('xb') as f:np.savez_compressed(f,**values)
    return c.identity(c.read(path))


def write_json(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)


def fabricated_files(folder,cap,admission):
    folder.mkdir();(folder/'raw').mkdir();rows=c.plan();records=[]
    for row in rows:
        value=cap[row['key']];wire=value.astype('<u4').ravel(order='F')
        # Preserve upper16 raw wire bits; only lower16 decode for memcpy16.
        if row['kind']=='u2':wire|=np.uint32(0xa55a0000)
        path=folder/'raw'/(row['key']+'.npz');pin=write_npz(path,dict(wire_u32=wire,values=value))
        records.append(dict(**row,path='raw/'+path.name,complete=True,**pin))
    aggregate=write_npz(folder/'capture.npz',cap)
    result=dict(status=c.STATUS,arm='sdk',error=None,stop_error=None,sdk_stop_returned=True,readback_complete=True,
        counters=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=83,stops=1),runtime_sessions_requested=1,
        input_h2d_only=True,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,automatic_retry=False,
        capture=dict(path='capture.npz',**aggregate),provenance=admission,host_seconds=1,
        external_native_custody_required=True,independent_terminal_numerical_clock_audit_required=True,
        native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,numerical_acceptance=False,
        H_applications_cap=400,readback_protocol=c.PROTOCOL,full_runtime_matrix_persistence_verified=True,
        all_dynamic_initial_terminal_words_preserved=True,unread_static_tail_bytes_observed=False)
    expected=[('constructor',{}),('load',{}),('run',{})]+[('d2h',r) for r in rows if r['key'].startswith('initial_')]
    expected+=[('h2d',dict(symbol='pilot_input_bits',extent=6,kind='u4',x=0,y=0,width=5,height=7))]
    expected+=[('d2h',r) for r in rows if r['key'].startswith('prepared_')]+[('launch',dict(symbol='start'))]
    expected+=[('d2h',r) for r in rows if r['key'].startswith('final_')]+[('stop',{})]
    ops=[dict(operation=name,complete=True,host_seconds=.01,**detail) for name,detail in expected]
    events=[]
    for i,op in enumerate(ops):
        for j,stage in enumerate(('begin','end')):
            events.append(dict(stage=stage,operation=op['operation'],key=op.get('key'),symbol=op.get('symbol'),
                               utc='2026-09-28T00:00:00+00:00',host_elapsed_seconds=(2*i+j)/100))
    meta=dict(result=result,records=records,operations=ops,events=events,read_plan=rows,
              wire_order='COL_MAJOR; reshape(height,width,extent) order F; preserve every raw u32 wire for u16 reads')
    write_json(folder/'result.json',result);write_json(folder/'capture.json',meta)
    write_json(folder/'SYNTHETIC_NOT_NATIVE.json',dict(synthetic=True,solver_executed=False,native_execution=False))
    return meta


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    inputs=c.arrays(c.read(CANDIDATE/'inputs.npz'));matrix=c.arrays(c.read(CANDIDATE/'matrix-arrays.npz'))
    manifest=c.closed_json(c.read(CANDIDATE/'manifest.json'));p=a.load_problem(inputs,matrix,manifest)
    cap=synthetic_capture(p,inputs,matrix);tests=[]
    c.check_capture(cap,inputs,matrix);result=a.numerical(cap,p)
    assert result['online_and_independent_endpoint_pass'] and not result['native_execution_proven'];tests.append('synthetic_complete_positive')
    def changed(name,index,value,fn):
        bad={k:v.copy() for k,v in cap.items()};bad[name].reshape(-1)[index]=value;return fn(bad)
    tests.append(negative(lambda:changed('final_pilot_status',8,0,a.terminal_ledger),'SUM_count_mutation'))
    tests.append(negative(lambda:changed('final_bridge_status',18,0,a.terminal_ledger),'bridge_count_mutation'))
    tests.append(negative(lambda:changed('final_row_input_bits',0,0,lambda z:a.numerical(z,p)),'actual_Hq_operand_mutation'))
    tests.append(negative(lambda:changed('final_transpose_received',4,0,lambda z:a.numerical(z,p)),'transpose_packet_tag_mutation'))
    tests.append(negative(lambda:changed('final_pilot_vectors',0,0x7f800000,lambda z:a.numerical(z,p)),'nonfinite_terminal'))
    tests.append(negative(lambda:changed('final_pilot_vectors',0,1,lambda z:a.numerical(z,p)),'subnormal_terminal'))
    tests.append(negative(lambda:changed('final_mat_vals_buf',0,0,lambda z:c.check_capture(z,inputs,matrix)),'static_coefficient_mutation'))
    tests.append(negative(lambda:changed('initial_pilot_vectors',0,1,lambda z:c.check_capture(z,inputs,matrix)),'warm_initial_state_mutation'))
    tests.append(negative(lambda:changed('final_root_time',34*6+3,0,lambda z:a.terminal_ledger(z)),'clock_order_mutation'))
    words=cap['final_pilot_snapshots'].reshape(35,12)
    wrong=words[:,6:9].reshape(105).copy();wrong[0]=0
    assert not a.product_audit(p['H32'],cap['final_row_input_bits'].reshape(105),wrong,'mutated')['all_entries_accepted'];tests.append('gamma_bad_output_rejected')
    assert not a.product_audit(p['H32'],words[:,3:6].reshape(105),words[:,6:9].reshape(105),'wrong_preP2')['all_entries_accepted'];tests.append('preP2_is_not_last_Hq_operand')
    assert not a.quality(p['H32'],p['chi32'],np.zeros(105,dtype='<f4'),p['q_reference'])['endpoint_joint_pass'];tests.append('bad_true_endpoint_rejected')
    error={k:v.copy() for k,v in cap.items()};error['final_pilot_status'][:,:,6]=3
    assert not a.numerical(error,p)['online_and_independent_endpoint_pass'];tests.append('reported_error_never_accepted')
    # Explicit cancellation-order test: owning rightmost then x0..3, bottom then y0..5.
    local=[0]*35;local[4]=int(np.asarray([2**24],dtype='<f4').view('<u4')[0]);local[0]=0x3f800000;local[1]=0xcb800000
    assert a.red.native_reduce_words(local)==0;tests.append('5x7_collective_sensitive_association')
    admission=fake_admission(manifest);folder=args.output/'SYNTHETIC-capture';meta=fabricated_files(folder,cap,admission)
    actual,_=a.read_capture(folder,admission);c.check_capture(actual,inputs,matrix);tests.append('all83_raw_wire_positive')
    badmeta=copy.deepcopy(meta);badmeta['operations'].pop(4)
    tests.append(negative(lambda:a.check_operations(badmeta),'missing_operation_rejected'))
    badmeta=copy.deepcopy(meta);badmeta['events'][5]['host_elapsed_seconds']=-1
    tests.append(negative(lambda:a.check_operations(badmeta),'event_time_regression_rejected'))
    badadmission=copy.deepcopy(admission);badadmission['compile_ack_sha256']='2'*64
    tests.append(negative(lambda:a.read_capture(folder,badadmission),'admission_provenance_mismatch'))
    original=c.read;target=folder/'raw'/'final_row_input_bits.npz';badraw=bytearray(original(target));badraw[-1]^=1
    def read_bad(path,*args,**kwargs):return bytes(badraw) if Path(path)==target else original(path,*args,**kwargs)
    with patch.object(c,'read',side_effect=read_bad):
        tests.append(negative(lambda:a.read_capture(folder,admission),'raw_file_hash_mutation'))
    # Coherent raw file+record hash mutation with unchanged aggregate still fails
    # the independently decoded raw-to-aggregate join.
    pair=c.arrays(original(target));pair['wire_u32'][0]^=1;pair['values']=c.decode(pair['wire_u32'],next(r for r in c.plan() if r['key']=='final_row_input_bits'))
    buffer=io.BytesIO();np.savez_compressed(buffer,**pair);badbytes=buffer.getvalue();metabad=copy.deepcopy(meta)
    record=next(r for r in metabad['records'] if r['key']=='final_row_input_bits');record.update(c.identity(badbytes))
    metabytes=json.dumps(metabad,allow_nan=False).encode()
    def read_coherent(path,*args,**kwargs):
        if Path(path)==target:return badbytes
        if Path(path)==folder/'capture.json':return metabytes
        return original(path,*args,**kwargs)
    with patch.object(c,'read',side_effect=read_coherent):
        tests.append(negative(lambda:a.read_capture(folder,admission),'coherent_raw_mutation_aggregate_mismatch'))
    value=dict(status='PASS_HOST_ONLY_CHO105_AUDITOR_SYNTHETIC_TESTS',tests=tests,count=len(tests),
               solver_executed=False,native_execution=False,synthetic_outputs_not_native_evidence=True,
               audit_source=c.identity(c.read(a.__file__)),test_source=c.identity(c.read(__file__)))
    write_json(args.output/'result.json',value);print(json.dumps(value))


if __name__=='__main__':main()
