"""One tiny simulator session; capture raw bits before independent host checks.

No compiler, physical endpoint, solver, performance timing or retries. Exports
are all 32-bit. Host transfer order is explicitly converted to SDK COL_MAJOR.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

H2D = {'config':1,'send_count':4,'send_local_slot':12,
       'send_destination_slot':12,'recv_count':4,'expected_source':12,'owned_bits':18}
D2H = {'halo_bits_history':(72,'u4'),'seen_history':(3,'u4'),
       'error_history':(24,'u4'),'status':(8,'u4'),
       'barrier_history':(36,'f4'),'config_result':(3,'f4'),
       'tx_history':(108,'u4'),'rx_history':(108,'u4')}
FIXTURE_SHA='39eea19f09521fd0a6125caac5ffbe560b88a5ac7eb51a7efc4b5e2b2e58e1a2'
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


def validate(fixture,raw):
    """Compare captured output with direct global gather and saved packet traces."""
    checks={}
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
    return dict(status='PASS_TINY_SIMULATOR_HALO' if all(checks.values()) else 'FAIL_OUTPUT_CHECKS',
                checks=checks,host_post_readback_spmv=spmv,
                scope='12-row staged communication only; SpMV arithmetic here runs on host. No PCG or performance result.')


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
    return 0 if result['status']=='PASS_TINY_SIMULATOR_HALO' else 2


if __name__=='__main__':raise SystemExit(main())
