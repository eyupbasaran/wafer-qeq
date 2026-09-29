"""One fixed reference-free R1_1000 policy process; no retries or oracle reads."""
import time
START=time.perf_counter()
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import math
import os
import platform
import re
import stat
import sys
import traceback
import numpy as np
from scipy import sparse
import scipy
import core

HERE=Path(__file__).resolve().parent
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
KAHAN_SHA='a6d7c36e15cd46718dd8100aee9f692f97d032c291bc9bfe7e9859fdac90b0bc'
MODEL_SHA='743b7ceb692ad9705dd3108a663a3f3125a1bf845e6707bade36eb6b9ce25144'
CASE='R1_1000'
ARMS=('kahan_hq',)
CAP=2*1024**3
SCIENTIFIC={'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}
MANIFEST_KEYS={'schema','case_id','files','n','nnz','vector_names','vector_dtype'}
DATA_NAMES={'h32_csr.npz','solver-inputs.npz'}


def require(ok,message):
    if not bool(ok):raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def regular(path):
    path=Path(path);require(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Regular input file')
    return path


def write_json(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def write_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)


def source_pins():
    pins={name:sha(regular(HERE/name)) for name in ('core.py','blocked_model.py','kahan_model.py','driver.py')}
    require(pins['core.py']==CORE_SHA and pins['blocked_model.py']==MODEL_SHA and pins['kahan_model.py']==KAHAN_SHA,'Frozen core/model identity')
    require(core.ARMS==('csr','pairwise','blocked','kahan_hq') and core.PERIOD==16 and core.MAXITER==200 and core.ONLINE_TOL==np.float32(5e-7) and core.U32==np.float32(2**-24),'Frozen numerical constants')
    return pins


def tree_bytes(path):
    total=0
    for item in Path(path).rglob('*'):
        st=item.lstat()
        require(not item.is_symlink(),'Output symlink forbidden')
        if stat.S_ISREG(st.st_mode):total+=st.st_size
        else:require(stat.S_ISDIR(st.st_mode),'Output special file forbidden')
    return total


def rss():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
           'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=wintypes.HANDLE
    p=ctypes.WinDLL('psapi',use_last_error=True)
    p.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
    p.GetProcessMemoryInfo.restype=wintypes.BOOL
    info=PMC();info.cb=ctypes.sizeof(info)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(),ctypes.byref(info),info.cb):raise OSError(ctypes.get_last_error())
    return int(info.WorkingSetSize)


def verify_bundle(bundle,wanted):
    bundle=Path(bundle)
    require(re.fullmatch('[0-9a-f]{64}',wanted) is not None,'Explicit bundle SHA256')
    require(bundle.is_dir() and not bundle.is_symlink(),'Solver-only bundle directory')
    require({p.name for p in bundle.iterdir()}=={'manifest.json',*DATA_NAMES},'Closed three-file solver-only bundle')
    require(sha(regular(bundle/'manifest.json'))==wanted,'Frozen new bundle manifest')
    manifest=json.loads((bundle/'manifest.json').read_bytes())
    require(set(manifest)==MANIFEST_KEYS,'Exact new bundle schema')
    require(manifest['schema']=='r1-1000-fp32-solver-only-v1' and manifest['case_id']==CASE,'Fixed evolved case')
    require(type(manifest['n']) is int and manifest['n']==3000,'Fixed N3000')
    require(type(manifest['nnz']) is int and 3000<=manifest['nnz']<=3000**2,'Manifest nnz range')
    require(manifest['vector_names']==['chi','B','w'] and manifest['vector_dtype']=='float32','Only FP32 solver vector ABI')
    require(set(manifest['files'])==DATA_NAMES,'Only matrix and solver vectors')
    for name,value in manifest['files'].items():
        require(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None,'File SHA string')
        require(sha(regular(bundle/name))==value,'New bundle file identity')
    return manifest


def load_bundle(bundle,wanted):
    manifest=verify_bundle(bundle,wanted)
    H=sparse.load_npz(Path(bundle)/'h32_csr.npz')
    with np.load(Path(bundle)/'solver-inputs.npz',allow_pickle=False) as z:
        require(set(z.files)=={'chi','B','w'},'Solver-only vector keys')
        arrays={name:z[name].copy() for name in z.files}
    require(H.format=='csr' and H.shape==(3000,3000) and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'Canonical H32')
    require(H.nnz==manifest['nnz'] and np.isfinite(H.data).all(),'New finite matrix inventory')
    for value in arrays.values():
        require(value.shape==(3000,) and value.dtype==np.float32 and np.isfinite(value).all(),'FP32 vector ABI')
    require(np.all(arrays['B']>0) and np.array_equal(arrays['B'].view(np.uint32),arrays['w'].view(np.uint32)),'Positive frozen Jacobi B=w')
    return H,arrays,manifest


def run(args):
    output=args.output;output.mkdir();state={};peak=0;peak_output=0
    record=dict(status='FAIL_PREFLIGHT',case_id=CASE,arm=args.arm,bundle_sha256=args.bundle_sha256,
                plan_sha256=args.plan_sha256,no_reference_inputs=True,performance_result=None,
                candidate_invocations_started=0)
    def capture():
        arrays=core.arrays(state)
        write_npz(output/'vectors.npz',arrays)
        record.update(vectors_sha256=sha(output/'vectors.npz'),
            array_inventory={name:dict(shape=list(value.shape),dtype=str(value.dtype)) for name,value in arrays.items()},
            counts=dict(state.get('counts',{})),steps=state.get('steps',[]),
            checkpoints=state.get('checkpoints',[]),preconditioner_events=state.get('preconditioners',[]),
            endpoint_online=state.get('endpoint_online'))
    try:
        require(args.arm in ARMS,'One fixed policy arm')
        require(math.isfinite(args.allowance) and 0<args.allowance<=120,'One-case CPU/wall allowance')
        require(re.fullmatch('[0-9a-f]{64}',args.plan_sha256) is not None,'Explicit plan SHA256')
        require(sha(regular(args.plan))==args.plan_sha256,'Approved current plan')
        for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
            require(os.environ.get(name)=='1','Single-thread numerical environment')
        pins=source_pins()
        record['scripts']=pins
        write_json(output/'intent.json',dict(record,bundle=args.bundle.resolve().as_posix(),plan=args.plan.resolve().as_posix(),
            allowance_seconds=args.allowance,sampled_rss_and_output_limit_bytes=CAP,
            expected_arm_order=list(ARMS),root_enforces_cross_process_order=True,
            environment={name:os.environ[name] for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}))
        def guard():
            nonlocal peak,peak_output
            if time.perf_counter()-START>=args.allowance or time.process_time()>=args.allowance:
                raise TimeoutError('Inclusive candidate CPU/wall limit')
            peak=max(peak,rss());peak_output=max(peak_output,tree_bytes(output))
            if peak>CAP or peak_output>CAP:raise TimeoutError('Sampled RSS/output limit')
        guard();H,z,manifest=load_bundle(args.bundle,args.bundle_sha256);guard()
        record['bundle_manifest']=manifest
        try:
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                record['candidate_invocations_started']+=1
                _,stop,state=core.iterate(H,z['chi'],z['B'],z['w'],args.arm,maxiter=200,state=state,guard=guard)
            record.update(status=stop['status'],stop=stop)
        except (core.NumericalBreakdown,FloatingPointError) as exc:
            record.update(status='NUMERICAL_BREAKDOWN',error=repr(exc),traceback=traceback.format_exc())
        require(record['status'] in SCIENTIFIC,'Known scientific disposition')
        if state.get('op') is not None:
            record['checkpoint_model_setup'] = state['op'].kahan.stats
        guard();capture();verify_bundle(args.bundle,args.bundle_sha256)
        require(source_pins()==pins and sha(regular(args.plan))==args.plan_sha256,'Post-case code/plan custody')
        guard()
    except BaseException as exc:
        record.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        if state and not (output/'vectors.npz').exists():
            try:capture()
            except BaseException as inner:record['partial_capture_error']=repr(inner)
    record.update(case_wall_seconds=time.perf_counter()-START,case_cpu_seconds=time.process_time(),
        peak_sampled_rss_bytes=peak,peak_sampled_output_bytes=peak_output,
        runtime_versions=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
            executable=sys.executable,platform=platform.platform()),pid=os.getpid(),
        resource_measurement='Inner cooperative samples; parent one-child watchdog must cover stalls and whole-child termination',
        child_processes_launched=0)
    write_json(output/'result.json',record)
    print(json.dumps({key:record.get(key) for key in ('case_id','arm','status','counts')}))
    return 0 if record['status'] in SCIENTIFIC else 2


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bundle',type=Path,required=True);parser.add_argument('--bundle-sha256',required=True)
    parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--plan-sha256',required=True)
    parser.add_argument('--arm',choices=ARMS,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--allowance',type=float,required=True)
    return run(parser.parse_args())


if __name__=='__main__':raise SystemExit(main())
