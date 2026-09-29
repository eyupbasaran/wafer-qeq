"""One reference-free blocked-checkpoint case; no retries or oracle inputs."""
import time
START = time.perf_counter()
from pathlib import Path
import argparse, ctypes, datetime, hashlib, json, math, os, traceback
import numpy as np
from scipy import sparse
import core

HERE = Path(__file__).resolve().parent
BUNDLE = HERE.parents[1]/'overnight_research_20260910/resident_fp32_stopping_v1/preparation-v1/solver-only'
BUNDLE_SHA = '8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3'
OLD_SCRIPTS = {'core.py':'588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe',
               'screen.py':'45307ebc5eaaf885d764a7db8e2e9d934c887a038be0bae51ac082515e1da398'}
FILES = {'h32_csr.npz':'824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
         'solver-inputs.npz':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'}
CASE = 'jacobi_blocked_checkpoint'
CAP = 2*1024**3
CUTOFF = datetime.datetime(2026,9,10,12,0,tzinfo=datetime.timezone.utc)
SCIENTIFIC = {'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}

def require(x,msg):
    if not bool(x): raise ValueError(msg)

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def write_json(p,x):
    with Path(p).open('x',encoding='utf8') as f: json.dump(x,f,indent=2,allow_nan=False)

def write_npz(p,x):
    with Path(p).open('xb') as f: np.savez_compressed(f,**x)

def source_pins(): return {n:sha(HERE/n) for n in ('core.py','blocked_model.py','driver.py')}
def tree_bytes(p): return sum(x.stat().st_size for x in Path(p).rglob('*') if x.is_file())

def rss():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
           'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    k=ctypes.WinDLL('kernel32',use_last_error=True); k.GetCurrentProcess.restype=wintypes.HANDLE
    p=ctypes.WinDLL('psapi',use_last_error=True)
    p.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
    p.GetProcessMemoryInfo.restype=wintypes.BOOL
    info=PMC(); info.cb=ctypes.sizeof(info)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(),ctypes.byref(info),info.cb): raise OSError(ctypes.get_last_error())
    return int(info.WorkingSetSize)

def verify_bundle():
    require(sha(BUNDLE/'manifest.json')==BUNDLE_SHA,'Frozen original bundle manifest')
    m=json.loads((BUNDLE/'manifest.json').read_bytes())
    require(set(m)=={'schema','files','scripts','cases','maxiter','online_tol','period','neutrality_scaled'},'Exact manifest schema')
    require(m['schema']=='resident-fp32-solver-only-v1' and m['scripts']==OLD_SCRIPTS,'Original bundle code identity')
    require(m['cases']==['jacobi_csr_checkpoint','jacobi_pairwise_checkpoint'] and m['maxiter']==200 and m['online_tol']==5e-7 and m['period']==16 and m['neutrality_scaled']==2**-24,'Original controls')
    require(m['files']==FILES,'Only reference-free source files')
    require({p.name for p in BUNDLE.iterdir()}=={'manifest.json',*FILES},'Exact bundle inventory')
    for name,digest in FILES.items(): require(sha(BUNDLE/name)==digest,'Frozen source data')

def load_bundle():
    verify_bundle()
    H=sparse.load_npz(BUNDLE/'h32_csr.npz')
    with np.load(BUNDLE/'solver-inputs.npz',allow_pickle=False) as z:
        require(set(z.files)=={'chi','B','w'},'Solver-only vector keys')
        arrays={name:z[name].copy() for name in z.files}
    require(H.shape==(3000,3000) and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'Canonical H32')
    require(H.nnz==1259866 and np.isfinite(H.data).all(),'Finite source')
    for v in arrays.values(): require(v.shape==(3000,) and v.dtype==np.float32 and np.isfinite(v).all(),'FP32 vector ABI')
    require(np.all(arrays['B']>0) and np.array_equal(arrays['B'].view(np.uint32),arrays['w'].view(np.uint32)),'Positive Jacobi B=w')
    return H,arrays

def run(a):
    out=a.output; out.mkdir(); state={}; peak=0
    record=dict(status='FAIL_PREFLIGHT',case_id=CASE,bundle_sha256=BUNDLE_SHA)
    def capture():
        write_npz(out/'vectors.npz',core.arrays(state))
        record.update(vectors_sha256=sha(out/'vectors.npz'),counts=dict(state['counts']),steps=state['steps'],
                      checkpoints=state['checkpoints'],preconditioner_events=state['preconditioners'])
    try:
        require(math.isfinite(a.allowance) and 0<a.allowance<=30,'One-case allowance')
        require(all(math.isfinite(v) and 0<=v<180 for v in (a.prior_wall,a.prior_cpu)),'Inclusive prior ledger')
        require(datetime.datetime.now(datetime.timezone.utc)<CUTOFF,'No late source start')
        for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
            require(os.environ.get(name)=='1','Single-thread environment')
        pins=source_pins()
        write_json(out/'intent.json',dict(record,scripts=pins,allowance_seconds=a.allowance,
                   prior_wall_seconds=a.prior_wall,prior_cpu_seconds=a.prior_cpu,no_reference_inputs=True))
        def guard():
            nonlocal peak
            wall=time.perf_counter()-START; cpu=time.process_time()
            if wall>=a.allowance or cpu>=a.allowance or a.prior_wall+wall>=180 or a.prior_cpu+cpu>=180:
                raise TimeoutError('Inclusive case CPU/wall limit')
            peak=max(peak,rss())
            if peak>CAP or tree_bytes(out.parent)>CAP: raise TimeoutError('Sampled RSS/output limit')
        guard(); H,z=load_bundle(); guard()
        try:
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                _,stop,state=core.iterate(H,z['chi'],z['B'],z['w'],'blocked',maxiter=200,state=state,guard=guard)
            record.update(status=stop['status'],stop=stop)
        except (core.NumericalBreakdown,FloatingPointError) as exc:
            record.update(status='NUMERICAL_BREAKDOWN',error=repr(exc),traceback=traceback.format_exc())
        require(record['status'] in SCIENTIFIC,'Known numerical disposition')
        guard(); capture(); verify_bundle()
        require(source_pins()==pins,'Code custody after source')
        guard()
    except BaseException as exc:
        record.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        if state and not (out/'vectors.npz').exists():
            try: capture()
            except BaseException as inner: record['partial_capture_error']=repr(inner)
    record.update(case_wall_seconds=time.perf_counter()-START,case_cpu_seconds=time.process_time(),
                  peak_sampled_rss_bytes=peak,no_reference_inputs=True,performance_result=None)
    write_json(out/'result.json',record)
    print(json.dumps({k:record.get(k) for k in ('case_id','status','counts')}))
    return 0 if record['status'] in SCIENTIFIC else 2

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--allowance',type=float,required=True)
    p.add_argument('--prior-wall',type=float,required=True); p.add_argument('--prior-cpu',type=float,required=True)
    return run(p.parse_args())

if __name__=='__main__': raise SystemExit(main())
