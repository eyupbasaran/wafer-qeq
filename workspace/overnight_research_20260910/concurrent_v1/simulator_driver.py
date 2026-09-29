"""One tiny bit-cut paired-SpMV simulator session; preserve raw bits before checks.

No compiler, physical endpoint, solver, performance timing or retries. Exports
are all 32-bit. Host transfer order is explicitly converted to SDK COL_MAJOR.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

H2D = {'config':1,'send_count':4,'send_local_slot':12,
       'send_destination_slot':12,'recv_count':4,'expected_source':12,'owned_bits':18,
       'csr_rowptr':4,'csr_slots':14,'csr_value_bits':14}
D2H = {'halo_bits_history':(72,'u4'),'seen_history':(3,'u4'),
       'error_history':(24,'u4'),'status':(8,'u4'),
       'barrier_history':(36,'f4'),'config_result':(3,'f4'),
       'tx_history':(108,'u4'),'rx_history':(108,'u4'),
       'local_history':(18,'f4'),'remote_history':(18,'f4'),
       'combined_history':(18,'f4'),'csr_order_history':(18,'f4'),
       'spmv_counts':(9,'u4'),
       'phase_history':(72,'u4'),'arrival_history':(216,'u4'),
       'arrival_source':(24,'u4')}
FIXTURE_SHA='88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db'
SPMV_FIELDS=('local_history','remote_history','combined_history','csr_order_history')
POISON=np.uint32(0xdeadbeef)


def require(ok,message):
    if not ok: raise ValueError(message)


def to_wire(owners):
    """Input owner rows are x+2*y; wire visits y, then x, then local word."""
    a=np.asarray(owners)
    require(a.ndim==2 and a.shape[0]==4,'Expected four owner arrays')
    return a.reshape(2,2,-1).ravel(order='F').copy()


def from_wire(wire,extent):
    return np.asarray(wire).reshape((2,2,extent),order='F').copy().reshape(4,extent)


def uploads(fixture):
    require([o['owner'] for o in fixture['owners']]==list(range(4)),'Owner order')
    result={}
    for name,extent in H2D.items():
        a=np.asarray([o['device_arrays'][name] for o in fixture['owners']],dtype=np.uint32)
        require(a.shape==(4,extent),'Upload shape: '+name)
        result[name]=to_wire(a)
    return result


def expected_histories(fixture):
    tx=np.full((4,3,4,9),POISON,dtype=np.uint32)
    rx=np.full_like(tx,POISON)
    for e,epoch in enumerate(fixture['epochs']):
        for packet in epoch['packets']:
            s,d=packet['source_owner'],packet['destination_owner']; w=packet['words']
            require(0<len(w)<=9 and len(w)%3==0,'Invalid packet length')
            tx[s,e,d,:len(w)]=w
            rx[d,e,s,:len(w)]=w
    return tx.reshape(4,108),rx.reshape(4,108)


def edge_phase(source,destination):
    require(source!=destination,'Self edge has no communication phase')
    delta=source^destination
    bit=(delta&-delta).bit_length()-1
    return 2*bit+((source>>bit)&1)


def validate_concurrent(fixture,raw):
    """Validate phase admission and any-order arrivals, not temporal overlap."""
    checks={}
    for name,extent in [('phase_history',72),('arrival_history',216),('arrival_source',24)]:
        require(raw[name].shape==(4,extent) and raw[name].dtype==np.dtype('uint32'),
                'Concurrent readback shape/dtype: '+name)
    history=raw['phase_history'].reshape(4,3,4,6)
    arrivals=raw['arrival_history'].reshape(4,3,4,2,9)
    sources=raw['arrival_source'].reshape(4,3,4,2)
    expected=np.zeros_like(history)
    for owner in range(4):
        for epoch_index,epoch in enumerate(fixture['epochs']):
            for phase in range(4):
                sent=[p for p in epoch['packets'] if p['source_owner']==owner and
                      edge_phase(owner,p['destination_owner'])==phase]
                received=[p for p in epoch['packets'] if p['destination_owner']==owner and
                          edge_phase(p['source_owner'],owner)==phase]
                require(not(sent and received),'Mixed sender/receiver role')
                sendmask=sum(1<<p['destination_owner'] for p in sent)
                recvmask=sum(1<<p['source_owner'] for p in received)
                role=1 if sent else 2 if received else 0
                expected[owner,epoch_index,phase]=[role,sendmask,recvmask,sendmask,recvmask,len(received)]
                require(len(received)<=2,'Tiny arrival capacity')
                observed_sources=sources[owner,epoch_index,phase]
                expected_sources={p['source_owner'] for p in received}
                live=observed_sources[:len(received)].tolist()
                checks[f'arrival_source_set_o{owner}_e{epoch_index}_p{phase}']=(
                    len(live)==len(set(live)) and set(live)==expected_sources and
                    bool(np.all(observed_sources[len(received):]==np.uint32(0xffffffff))))
                expected_packets={p['source_owner']:p['words'] for p in received}
                for slot in range(2):
                    target=np.full(9,POISON,dtype=np.uint32)
                    if slot<len(received):
                        source=int(observed_sources[slot])
                        if source not in expected_packets:
                            checks[f'arrival_payload_o{owner}_e{epoch_index}_p{phase}_s{slot}']=False
                            continue
                        words=expected_packets[source]
                        target[:len(words)]=words
                    checks[f'arrival_payload_o{owner}_e{epoch_index}_p{phase}_s{slot}']=bool(
                        np.array_equal(arrivals[owner,epoch_index,phase,slot],target))
    checks['phase_roles_masks_and_completion']=bool(np.array_equal(history,expected))
    return checks


def validate(fixture,raw):
    """Compare captured output with direct global gather and saved packet traces."""
    checks={}
    checks.update(validate_concurrent(fixture,raw))
    def check(name,actual,expected):
        checks[name]=bool(np.array_equal(actual,expected))
    # Direct gather deliberately does not use expected_staged_bits as the oracle.
    staged=np.full((4,3,12,2),POISON,dtype=np.uint32)
    masks=[]; statuses=[]
    for o in fixture['owners']:
        owner=o['owner']; cols=o['owned_columns']+o['halo_columns']; h=len(o['halo_columns'])
        for e,epoch in enumerate(fixture['epochs']):
            for rhs,key in enumerate(('global_rhs_s_bits','global_rhs_t_bits')):
                staged[owner,e,:len(cols),rhs]=np.asarray(epoch[key],dtype=np.uint32)[cols]
        masks.append([(1<<(3+h))-1]*3) # Device bitmap includes three owned slots.
        sc=o['device_arrays']['send_count'];rc=o['device_arrays']['recv_count']
        statuses.append([1,3,4,3*sum(c>0 for c in sc),3*sum(c>0 for c in rc),
                         3*sum(sc),3*sum(rc),0])
    check('direct_global_gather_all_bits',raw['halo_bits_history'],staged.reshape(4,72))
    check('complete_halo_bitmap',raw['seen_history'],np.asarray(masks,dtype=np.uint32))
    check('all_error_counters_zero',raw['error_history'],np.zeros((4,24),dtype=np.uint32))
    check('status_exact',raw['status'],np.asarray(statuses,dtype=np.uint32))
    barriers=np.asarray([[4,4*(e*4+s+1),0] for e in range(3) for s in range(4)],dtype=np.float32).ravel()
    check('all_phase_reductions',raw['barrier_history'],np.tile(barriers,(4,1)))
    check('config_reduction',raw['config_result'],np.tile(np.array([4,0,0],dtype=np.float32),(4,1)))
    tx,rx=expected_histories(fixture)
    check('all_send_buffers',raw['tx_history'],tx)
    check('all_receive_buffers',raw['rx_history'],rx)
    # Host arithmetic only, using actual device-returned bits and unchanged CSR.
    spmv=[]
    for o in fixture['owners']:
        owner=o['owner']; values=np.asarray(o['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
        returned=raw['halo_bits_history'][owner].reshape(3,12,2).view(np.float32)
        for e,epoch in enumerate(fixture['epochs']):
            eo=epoch['owners'][owner]
            for rhs,name in enumerate(('s','t')):
                got=[]
                for r in range(3):
                    acc=np.float32(0)
                    for j in range(o['csr_rowptr'][r],o['csr_rowptr'][r+1]):
                        acc=np.float32(acc+np.float32(values[j]*returned[e,o['csr_combined_slots'][j],rhs]))
                    got.append(acc)
                bits=np.asarray(got,dtype=np.float32).view(np.uint32)
                key=f'host_spmv_owner{owner}_epoch{e+1}_{name}'
                check(key,bits,np.asarray(eo[f'expected_spmv_{name}_fp32_bits'],dtype=np.uint32))
                spmv.append(dict(owner=owner,epoch=e+1,rhs=name,result_bits=bits.tolist()))
    reference=fixture['spmv_reference']
    numerical=[]
    for name in SPMV_FIELDS:
        observed=np.asarray(raw[name])
        require(observed.shape==(4,18) and observed.dtype==np.dtype('float32'),'SpMV output dtype/shape: '+name)
        expected=np.asarray(reference['expected_bits'][name],dtype=np.uint32)
        check(name+'_matching_fp32_order_bits',observed.view(np.uint32),expected)
        ref64=np.asarray(reference['fp64_reference'][name],dtype=np.float64)
        bounds=np.asarray(reference['absolute_error_bound'][name],dtype=np.float64)
        require(ref64.shape==bounds.shape==(4,18),'Numerical reference shape')
        require(bool(np.all(np.isfinite(ref64)) and np.all(np.isfinite(bounds)) and np.all(bounds>=0)),
                'Invalid FP64 reference or error bound')
        error=np.abs(observed.astype(np.float64)-ref64)
        checks[name+'_finite_fp64_error_bound']=bool(np.all(np.isfinite(observed)) and np.all(error<=bounds))
        numerical.append(dict(field=name,scalar_results=observed.size,
                              fp32_bit_mismatches=int(np.count_nonzero(observed.view(np.uint32)!=expected)),
                              bound_violations=int(np.count_nonzero(~np.isfinite(error)|(error>bounds)))))
    check('spmv_entry_visit_counts',raw['spmv_counts'],np.asarray(reference['counts'],dtype=np.uint32))
    differing=int(np.count_nonzero(raw['combined_history'].view(np.uint32)!=raw['csr_order_history'].view(np.uint32)))
    return dict(status='PASS_TINY_CONCURRENT_PAIRED_SPMV' if all(checks.values()) else 'FAIL_OUTPUT_CHECKS',
                checks=checks,host_post_readback_spmv=spmv,device_spmv_checks=numerical,
                combined_vs_original_order_differing_words=differing,
                scope='Actual 12-row device paired CSR SpMV and bit-cut concurrent-enabled transport. Independent host references; no PCG, proven temporal overlap or performance result.')


def run_session(build,fixture,output,sdk_loader=None):
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:
        SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    runner=SdkRuntime(str(build)) # No physical endpoint argument exists in this driver.
    raw={}; primary=None
    try:
        runner.load();runner.run()
        params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,
                    order=MemcpyOrder.COL_MAJOR,nonblock=False)
        for name,wire in uploads(fixture).items():
            runner.memcpy_h2d(runner.get_id(name),wire,0,0,2,2,H2D[name],**params)
        runner.launch('start',nonblock=False)
        for name,(extent,kind) in D2H.items():
            wire=np.full(4*extent,0xa5a5a5a5,dtype=np.uint32)
            if kind=='f4':wire=wire.view(np.float32)
            runner.memcpy_d2h(wire,runner.get_id(name),0,0,2,2,extent,**params)
            raw[name]=from_wire(wire,extent)
        # Preserve complete raw arrays before judging success, including failure bits.
        with (output/'raw.npz').open('xb') as f:np.savez_compressed(f,**raw)
    except BaseException as exc:
        primary=exc
        if raw and not (output/'raw.npz').exists():
            with (output/'partial-raw.npz').open('xb') as f:np.savez_compressed(f,**raw)
            with (output/'partial-capture.json').open('x') as f:
                json.dump(dict(completed_symbols=list(raw),status='INCOMPLETE_READBACK',error=repr(exc)),f,indent=2)
        raise
    finally:
        try:runner.stop()
        except BaseException as stop_error:
            if primary is not None:raise RuntimeError(f'Session error: {primary!r}; stop error: {stop_error!r}') from primary
            raise
    return raw


def main():
    p=argparse.ArgumentParser();p.add_argument('--build',required=True,type=Path)
    p.add_argument('--fixture',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();a.output.mkdir()
    result={'status':'FAIL_BEFORE_OR_DURING_SESSION'}
    try:
        wire=a.fixture.read_bytes();require(hashlib.sha256(wire).hexdigest()==FIXTURE_SHA,'Fixture digest mismatch')
        require(a.build.is_dir(),'Missing compiled tree')
        fixture=json.loads(wire);uploads(fixture)
        raw=run_session(a.build,fixture,a.output)
        result=validate(fixture,raw)
    except BaseException as exc:
        result['error']=repr(exc)
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='host_post_readback_spmv'},indent=2))
    return 0 if result['status']=='PASS_TINY_CONCURRENT_PAIRED_SPMV' else 2


if __name__=='__main__':raise SystemExit(main())
