"""One compiler-free simulator session for a frozen192-row source-matrix slice.

Paired SpMV correctness only: no physical endpoint, PCG, timing analysis or
retry. Every output is captured before validation. All transfers are32-bit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

FIXTURE_SHA='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766'
POISON=np.uint32(0xdeadbeef)
FIELDS=('local_history','remote_history','combined_history','csr_order_history')

def require(ok,message):
    if not ok:raise ValueError(message)

def contract(fixture):
    g=fixture['geometry'];c=fixture['capacities']
    w,h,p,f=map(int,(g['width'],g['height'],g['owners'],g['phases']))
    require((w,h,p,g['rows_per_pe'],f)==(8,8,64,3,12),'Frozen geometry mismatch')
    require(set(c)=={'K_MAX','H_MAX','SEND_GROUP_MAX','SEND_ENTRY_MAX','RECV_GROUP_MAX'},'Capacity keys')
    require(all(isinstance(x,int) and 1<=x<32767 for x in c.values()),'Capacity range')
    k,halo,sg,se,rg=(c[x] for x in ('K_MAX','H_MAX','SEND_GROUP_MAX','SEND_ENTRY_MAX','RECV_GROUP_MAX'))
    uploads={'config':5,'epoch':1,'owned_bits':6,'csr_rowptr':4,'csr_value_bits':k,
             'csr_slot_packed':(k+1)//2,'send_peer_packed':(sg+1)//2,
             'send_group_ptr':sg+1,'send_entry':se,'send_phase_ptr':f+1,
             'recv_group_owner_packed':(rg+1)//2,'recv_group_start_packed':(rg+2)//2,
             'recv_phase_batches':f}
    outputs={'staged_bits':(2*(3+halo),'u4'),'halo_seen':((halo+31)//32,'u4'),
             'recv_group_seen':((rg+31)//32,'u4'),'phase_counters':(4*f,'u4'),
             'status':(8,'u4'),'error_history':(8,'u4'),'spmv_counts':(3,'u4'),
             **{name:(6,'f4') for name in FIELDS},
             'config_result':(3,'f4'),'final_collective':(3,'f4')}
    return w,h,p,f,uploads,outputs

def to_wire(owners,width,height):
    a=np.asarray(owners)
    require(a.ndim==2 and a.shape[0]==width*height,'Owner array geometry')
    return a.reshape(height,width,-1).ravel(order='F').copy()

def from_wire(wire,extent,width,height):
    return np.asarray(wire).reshape((height,width,extent),order='F').copy().reshape(width*height,extent)

def uploads(fixture):
    w,h,p,_,h2d,_=contract(fixture)
    require([o['owner'] for o in fixture['owners']]==list(range(p)),'Owner ordering')
    result={}
    for name,extent in h2d.items():
        values=[o['device_arrays'][name] for o in fixture['owners']]
        require(all(len(row)==extent for row in values),'Upload extent: '+name)
        require(all(isinstance(v,int) and 0<=v<=0xffffffff for row in values for v in row),
                'Upload unsigned32 range: '+name)
        result[name]=to_wire(np.asarray(values,dtype=np.uint32),w,h)
    return result

def complete_bitmap(active,capacity):
    return np.asarray([(1<<min(32,max(0,active-32*i)))-1 for i in range((capacity+31)//32)],dtype=np.uint32)

def validate(fixture,raw):
    w,h,p,f,_,d2h=contract(fixture)
    require(set(raw)==set(d2h),'Output symbol set')
    for name,(extent,kind) in d2h.items():
        require(raw[name].shape==(p,extent) and raw[name].dtype==np.dtype(kind),'Output shape/dtype: '+name)
    checks={}
    def check(name,actual,expected):checks[name]=bool(np.array_equal(actual,expected))
    cap=fixture['capacities'];staged=np.full((p,d2h['staged_bits'][0]),POISON,dtype=np.uint32)
    status=[];halo_masks=[];group_masks=[];phase=np.zeros((p,f,4),dtype=np.uint32)
    source_vectors=[np.asarray(fixture['global_rhs_s_bits'],dtype=np.uint32),
                    np.asarray(fixture['global_rhs_t_bits'],dtype=np.uint32)]
    require(all(a.shape==(3*p,) for a in source_vectors),'Global vector length')
    for owner in fixture['owners']:
        i=owner['owner'];a=owner['device_arrays'];nnz,halo,sg,se,rg=a['config']
        require(a['epoch']==[1],'Exactly one fixed epoch')
        columns=owner['owned_columns']+owner['halo_columns']
        require(len(columns)==3+halo and len(set(columns))==len(columns),'Unique staged columns')
        for rhs,vector in enumerate(source_vectors):staged[i,1*rhs:2*len(columns):2]=vector[columns]
        status.append([1,1,f,sg,rg,se,halo,0])
        halo_masks.append(complete_bitmap(halo,cap['H_MAX']))
        group_masks.append(complete_bitmap(rg,cap['RECV_GROUP_MAX']))
        for step in range(f):
            send=a['send_phase_ptr'][step+1]-a['send_phase_ptr'][step]
            receive=a['recv_phase_batches'][step]
            require(not(send and receive),'Mixed phase role')
            phase[i,step]=[1 if send else 2 if receive else 0,send,receive,receive]
    check('direct_global_gather_all_bits',raw['staged_bits'],staged)
    check('complete_halo_bitmap',raw['halo_seen'],np.asarray(halo_masks,dtype=np.uint32))
    check('complete_receive_group_bitmap',raw['recv_group_seen'],np.asarray(group_masks,dtype=np.uint32))
    check('all_errors_zero',raw['error_history'],np.zeros((p,8),dtype=np.uint32))
    check('status_exact',raw['status'],np.asarray(status,dtype=np.uint32))
    check('phase_roles_and_completion',raw['phase_counters'],phase.reshape(p,4*f))
    check('config_collective',raw['config_result'],np.tile(np.asarray([p,0,0],dtype=np.float32),(p,1)))
    check('final_collective',raw['final_collective'],np.tile(np.asarray([p,p*f,0],dtype=np.float32),(p,1)))
    # Readback-fed arithmetic cross-check. Matrix coefficients are the frozen
    # FP32 quantization, not the original FP64 chemical-source values.
    host_original=np.zeros((p,6),dtype=np.float32)
    for owner in fixture['owners']:
        i=owner['owner'];values=np.asarray(owner['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
        vectors=raw['staged_bits'][i].view(np.float32).reshape(-1,2)
        for row in range(3):
            accum=np.zeros(2,dtype=np.float32)
            for entry in range(owner['csr_rowptr'][row],owner['csr_rowptr'][row+1]):
                product=np.asarray(values[entry]*vectors[owner['csr_combined_slots'][entry]],dtype=np.float32)
                accum=np.asarray(accum+product,dtype=np.float32)
            host_original[i,2*row:2*row+2]=accum
    check('actual_halo_feeds_host_original_order_spmv',raw['csr_order_history'].view(np.uint32),host_original.view(np.uint32))
    reference=fixture['spmv_reference'];numerical=[]
    for name in FIELDS:
        actual=raw[name];expected=np.asarray(reference['expected_bits'][name],dtype=np.uint32)
        ref64=np.asarray(reference['fp64_reference'][name],dtype=np.float64)
        bound=np.asarray(reference['absolute_error_bound'][name],dtype=np.float64)
        require(expected.shape==ref64.shape==bound.shape==(p,6),'Reference shape')
        require(bool(np.all(np.isfinite(ref64)) and np.all(np.isfinite(bound)) and np.all(bound>=0)),
                'Invalid reference or bound')
        check(name+'_matching_fp32_bits',actual.view(np.uint32),expected)
        error=np.abs(actual.astype(np.float64)-ref64)
        checks[name+'_finite_fp64_bound']=bool(np.all(np.isfinite(actual)) and np.all(error<=bound))
        numerical.append(dict(field=name,scalars=int(actual.size),
                              fp32_bit_mismatches=int(np.count_nonzero(actual.view(np.uint32)!=expected)),
                              bound_violations=int(np.count_nonzero(~np.isfinite(error)|(error>bound)))))
    check('spmv_entry_visit_counts',raw['spmv_counts'],np.asarray(reference['counts'],dtype=np.uint32))
    return dict(status='PASS_GENERIC_PAIRED_SPMV' if all(checks.values()) else 'FAIL_OUTPUT_CHECKS',
                checks=checks,device_spmv_checks=numerical,
                combined_vs_original_order_differing_words=int(np.count_nonzero(
                    raw['combined_history'].view(np.uint32)!=raw['csr_order_history'].view(np.uint32))),
                scope='One paired SpMV ofFP32 representation of192-row exact-source principal slice on64simulatedPEs. No fullQEq, PCG, performance or physicalhardware claim.')

def run_session(build,fixture,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    w,h,p,f,h2d,d2h=contract(fixture)
    runner=SdkRuntime(str(build),suppress_simfab_trace=True)
    raw={};primary=None
    try:
        runner.load();runner.run()
        params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
        for name,wire in uploads(fixture).items():
            runner.memcpy_h2d(runner.get_id(name),wire,0,0,w,h,h2d[name],**params)
        runner.launch('start',nonblock=False)
        for name,(extent,kind) in d2h.items():
            wire=np.full(p*extent,0xa5a5a5a5,dtype=np.uint32)
            if kind=='f4':wire=wire.view(np.float32)
            runner.memcpy_d2h(wire,runner.get_id(name),0,0,w,h,extent,**params)
            raw[name]=from_wire(wire,extent,w,h)
        with (output/'raw.npz').open('xb') as handle:np.savez_compressed(handle,**raw)
    except BaseException as exc:
        primary=exc
        if raw and not (output/'raw.npz').exists():
            with (output/'partial-raw.npz').open('xb') as handle:np.savez_compressed(handle,**raw)
            with (output/'partial-capture.json').open('x') as handle:
                json.dump(dict(status='INCOMPLETE_READBACK',completed_symbols=list(raw),error=repr(exc)),handle,indent=2)
        raise
    finally:
        try:runner.stop()
        except BaseException as stop_error:
            if primary is not None:raise RuntimeError(f'Session error:{primary!r}; stop error:{stop_error!r}') from primary
            raise
    return raw

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--fixture',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir()
    result=dict(status='FAIL_BEFORE_OR_DURING_SESSION')
    try:
        blob=args.fixture.read_bytes()
        require(hashlib.sha256(blob).hexdigest()==FIXTURE_SHA,'Fixture digest mismatch')
        require(args.build.is_dir(),'Missing compiled tree')
        fixture=json.loads(blob);uploads(fixture)
        result=validate(fixture,run_session(args.build,fixture,args.output))
    except BaseException as exc:result['error']=repr(exc)
    with (args.output/'result.json').open('x') as handle:json.dump(result,handle,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_GENERIC_PAIRED_SPMV' else 2

if __name__=='__main__':raise SystemExit(main())
