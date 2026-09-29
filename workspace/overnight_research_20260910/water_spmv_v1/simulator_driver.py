"""One frozen full-source paired SpMV using a compact binary fixture.

No compiler, physical endpoint, complete solver, timing analysis or retries.
Expected outputs are never uploaded or used to prefill readback buffers.
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

FIXTURE_SHA='21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c'
SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
FIELDS=('local_history','remote_history','combined_history','csr_order_history')

def require(ok,message):
    if not ok:raise ValueError(message)

def stage(name,field=None):
    # Flushed host progress survives a bounded-runtime termination. These
    # timestamps describe blocking host calls, not simulated device cycles.
    print(json.dumps(dict(host_stage=name,field=field,
                          utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          scope='orchestration progress only')),
          file=sys.stderr,flush=True)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def contract(meta):
    require(meta['geometry']==dict(width=40,height=25,owners=1000,rows_per_pe=3,phases=20,epoch=1),
            'Frozen full-water geometry')
    require(meta['capacities']==dict(K_MAX=1324,H_MAX=1101,SEND_GROUP_MAX=454,SEND_ENTRY_MAX=586,RECV_GROUP_MAX=454),
            'Frozen full-water capacities')
    h2d={'config':5,'epoch':1,'owned_bits':6,'csr_rowptr':4,'csr_value_bits':1324,
         'csr_slot_packed':662,'send_peer_packed':227,'send_group_ptr':455,
         'send_entry':586,'send_phase_ptr':21,'recv_group_owner_packed':227,
         'recv_group_start_packed':228,'recv_phase_batches':20}
    d2h={'staged_bits':(2208,'u4'),'halo_seen':(35,'u4'),'recv_group_seen':(15,'u4'),
         'phase_counters':(80,'u4'),'status':(8,'u4'),'error_history':(8,'u4'),
         'spmv_counts':(3,'u4'),**{name:(6,'f4') for name in FIELDS},
         'config_result':(3,'f4'),'final_collective':(3,'f4')}
    require(meta['h2d_extents']==h2d,'H2D ABI differs')
    require({k:tuple(v) for k,v in meta['d2h_spec'].items()}==d2h,'D2H ABI differs')
    return h2d,d2h

def to_wire(owners,width=40,height=25):
    a=np.asarray(owners)
    require(a.ndim==2 and a.shape[0]==width*height,'Owner array geometry')
    return a.reshape(height,width,-1).ravel(order='F').copy()

def from_wire(wire,extent,width=40,height=25):
    return np.asarray(wire).reshape((height,width,extent),order='F').copy().reshape(width*height,extent)

def validate_fixture_arrays(meta,arrays):
    h2d,d2h=contract(meta)
    for name,extent in h2d.items():
        a=arrays['input_'+name]
        require(a.shape==(1000,extent) and a.dtype==np.dtype('u4'),'Input shape/dtype:'+name)
    for name,(extent,kind) in d2h.items():
        a=arrays['expected_'+name]
        require(a.shape==(1000,extent) and a.dtype==np.dtype('u4'),'Expected bits shape/dtype:'+name)
    for name in FIELDS:
        reference=arrays['reference64_'+name];bound=arrays['bound64_'+name]
        require(reference.shape==bound.shape==(1000,6) and reference.dtype==bound.dtype==np.dtype('f8'),
                'Numerical reference shape/dtype:'+name)
        require(bool(np.all(np.isfinite(reference)) and np.all(np.isfinite(bound)) and np.all(bound>=0)),
                'Invalid numerical reference:'+name)
    require(bool(np.all(arrays['input_epoch']==1)),'One epoch only')
    return h2d,d2h

def load_fixture(manifest_path,array_path):
    blob=Path(manifest_path).read_bytes()
    require(hashlib.sha256(blob).hexdigest()==FIXTURE_SHA,'Manifest digest mismatch')
    meta=json.loads(blob);contract(meta)
    require(meta['source']['source_matrix_sha256']==SOURCE_SHA,'Source matrix identity')
    require(Path(array_path).stat().st_size==meta['arrays_bytes'],'Array bundle bytes')
    require(digest(array_path)==meta['arrays_sha256'],'Array bundle digest mismatch')
    with np.load(array_path,allow_pickle=False) as bundle:
        require(set(bundle.files)==set(meta['arrays']),'Array bundle key set')
        arrays={name:bundle[name].copy() for name in bundle.files}
    for name,a in arrays.items():
        spec=meta['arrays'][name]
        require(list(a.shape)==spec['shape'] and a.dtype==np.dtype(spec['dtype']),'Array schema:'+name)
    validate_fixture_arrays(meta,arrays)
    return meta,arrays

def validate(meta,arrays,raw):
    _,d2h=validate_fixture_arrays(meta,arrays)
    require(set(raw)==set(d2h),'Readback symbol set')
    checks={};numerical=[]
    for name,(extent,kind) in d2h.items():
        actual=raw[name]
        require(actual.shape==(1000,extent) and actual.dtype==np.dtype(kind),'Readback shape/dtype:'+name)
        checks[name+'_exact_bits']=bool(np.array_equal(actual.view(np.uint32),arrays['expected_'+name]))
    for name in FIELDS:
        actual=raw[name];reference=arrays['reference64_'+name];bound=arrays['bound64_'+name]
        error=np.abs(actual.astype(np.float64)-reference)
        checks[name+'_finite_fp64_bound']=bool(np.all(np.isfinite(actual)) and np.all(error<=bound))
        numerical.append(dict(field=name,scalars=int(actual.size),
                              fp32_bit_mismatches=int(np.count_nonzero(actual.view(np.uint32)!=arrays['expected_'+name])),
                              bound_violations=int(np.count_nonzero(~np.isfinite(error)|(error>bound)))))
    return dict(status='PASS_WATER_PAIRED_SPMV' if all(checks.values()) else 'FAIL_OUTPUT_CHECKS',
                checks=checks,device_spmv_checks=numerical,
                output_words=sum(a.size for a in raw.values()),
                combined_vs_original_order_differing_words=int(np.count_nonzero(
                    raw['combined_history'].view(np.uint32)!=raw['csr_order_history'].view(np.uint32))),
                scope='One paired SpMV ofFP32 representation of full exact-source3000-row water matrix on1000simulatedPEs. No completeQEq/PCG, performance, physicalhardware ornoveltyclaim.')

def run_session(build,meta,arrays,output,sdk_loader=None):
    h2d,d2h=validate_fixture_arrays(meta,arrays)
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    stage('constructor_begin')
    runner=SdkRuntime(str(build),suppress_simfab_trace=True);raw={};primary=None
    stage('constructor_end')
    try:
        stage('load_begin');runner.load();stage('load_end')
        stage('run_begin');runner.run();stage('run_end')
        params=dict(streaming=False,data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
        for name,extent in h2d.items():
            stage('h2d_begin',name)
            wire=to_wire(arrays['input_'+name])
            runner.memcpy_h2d(runner.get_id(name),wire,0,0,40,25,extent,**params)
            stage('h2d_end',name)
        stage('entrypoint_begin');runner.launch('start',nonblock=False);stage('entrypoint_end')
        for name,(extent,kind) in d2h.items():
            stage('d2h_begin',name)
            wire=np.full(1000*extent,0xa5a5a5a5,dtype=np.uint32)
            if kind=='f4':wire=wire.view(np.float32)
            runner.memcpy_d2h(wire,runner.get_id(name),0,0,40,25,extent,**params)
            raw[name]=from_wire(wire,extent)
            stage('d2h_end',name)
        with (output/'raw.npz').open('xb') as handle:np.savez_compressed(handle,**raw)
    except BaseException as exc:
        primary=exc
        if raw and not (output/'raw.npz').exists():
            with (output/'partial-raw.npz').open('xb') as handle:np.savez_compressed(handle,**raw)
            with (output/'partial-capture.json').open('x') as handle:
                json.dump(dict(status='INCOMPLETE_READBACK',completed_symbols=list(raw),error=repr(exc)),handle,indent=2)
        raise
    finally:
        try:stage('stop_begin');runner.stop();stage('stop_end')
        except BaseException as stop_error:
            if primary is not None:raise RuntimeError(f'Session error:{primary!r}; stop error:{stop_error!r}') from primary
            raise
    return raw

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--fixture',type=Path,required=True);parser.add_argument('--arrays',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();args.output.mkdir()
    result=dict(status='FAIL_BEFORE_OR_DURING_SESSION')
    try:
        require(args.build.is_dir(),'Missing compiled tree')
        meta,arrays=load_fixture(args.fixture,args.arrays)
        result=validate(meta,arrays,run_session(args.build,meta,arrays,args.output))
    except BaseException as exc:result['error']=repr(exc)
    with (args.output/'result.json').open('x') as handle:json.dump(result,handle,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_WATER_PAIRED_SPMV' else 2

if __name__=='__main__':raise SystemExit(main())
