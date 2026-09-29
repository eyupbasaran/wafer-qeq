"""Two fixed local FP32 trajectories. Loads only the solver-only bundle."""
from pathlib import Path
import argparse, ctypes, datetime, hashlib, json, math, os, subprocess, sys, time, traceback
import numpy as np
from scipy import sparse
import core

HERE=Path(__file__).resolve().parent
CASES={'jacobi_csr_checkpoint':'csr','jacobi_pairwise_checkpoint':'pairwise'}
CAP=2*1024**3
REMAINING=757.0021424980223
CUTOFF=datetime.datetime(2026,9,10,4,30,tzinfo=datetime.timezone.utc)
SCIENTIFIC={'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}

def require(x,msg):
    if not bool(x):raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def write_json(p,x):
    with Path(p).open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False)
def write_npz(p,x):
    with Path(p).open('xb') as f:np.savez_compressed(f,**x)
def source_pins():return {n:sha(HERE/n) for n in ('core.py','screen.py')}
def tree_bytes(root):return sum(p.stat().st_size for p in Path(root).rglob('*') if p.is_file())
def rss():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
           'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=wintypes.HANDLE
    p=ctypes.WinDLL('psapi',use_last_error=True);p.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
    p.GetProcessMemoryInfo.restype=wintypes.BOOL;i=PMC();i.cb=ctypes.sizeof(i)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(),ctypes.byref(i),i.cb):raise OSError(ctypes.get_last_error())
    return int(i.WorkingSetSize)
def process_cpu(handle):
    from ctypes import wintypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    k.GetProcessTimes.restype=wintypes.BOOL
    values=[wintypes.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(int(handle),*[ctypes.byref(v) for v in values]):raise OSError(ctypes.get_last_error())
    return sum((v.dwHighDateTime<<32)+v.dwLowDateTime for v in values[2:])*1e-7
def load_bundle(path,digest):
    path=Path(path);require(sha(path)==digest,'Reviewed bundle manifest')
    m=json.loads(path.read_bytes());root=path.parent
    require(set(m)=={'schema','files','scripts','cases','maxiter','online_tol','period','neutrality_scaled'},'Exact manifest schema')
    require(m['schema']=='resident-fp32-solver-only-v1' and m['scripts']==source_pins(),'Frozen solver code')
    require(list(m['cases'])==list(CASES) and m['maxiter']==200 and m['online_tol']==5e-7 and m['period']==16 and m['neutrality_scaled']==2**-24,'Fixed controls')
    require(set(m['files'])=={'h32_csr.npz','solver-inputs.npz'},'No oracle or high-precision bundle files')
    require({p.name for p in root.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'},'Exclusive bundle inventory')
    for n,h in m['files'].items():require(sha(root/n)==h,'Bundle custody')
    H=sparse.load_npz(root/'h32_csr.npz')
    with np.load(root/'solver-inputs.npz',allow_pickle=False) as z:
        require(set(z.files)=={'chi','B','w'},'Exact solver input keys')
        arrays={n:z[n].copy() for n in z.files}
    require(H.shape==(3000,3000) and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'Canonical source H32')
    require(H.nnz==1259866 and np.isfinite(H.data).all(),'Finite represented source')
    for a in arrays.values():require(a.shape==(3000,) and a.dtype==np.float32 and np.isfinite(a).all(),'FP32-only vector ABI')
    require(np.all(arrays['B']>0) and np.array_equal(arrays['B'],arrays['w']),'Local positive Jacobi w=B1')
    return m,H,arrays

def run_case(a):
    out=a.output;out.mkdir();t=time.perf_counter();state={};peak=0
    record=dict(status='FAIL_PREFLIGHT',case_id=a.case_id,bundle_sha256=a.bundle_sha256)
    try:
        require(a.case_id in CASES and math.isfinite(a.allowance) and 0<a.allowance<=90,'Case allowance/identity')
        require(datetime.datetime.now(datetime.timezone.utc)<CUTOFF,'No late source start')
        for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):require(os.environ.get(n)=='1','Single-thread numerical environment')
        m,H,z=load_bundle(a.bundle,a.bundle_sha256)
        write_json(out/'intent.json',dict(record,scripts=source_pins(),allowance_seconds=a.allowance,no_reference_inputs=True))
        def guard():
            nonlocal peak
            if time.perf_counter()-t>=a.allowance or time.process_time()>=a.allowance:raise TimeoutError('Case CPU/wall limit')
            peak=max(peak,rss())
            if peak>CAP or tree_bytes(a.batch_output)>CAP:raise TimeoutError('Sampled RSS/output limit')
        guard()
        try:
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                q,stop,state=core.iterate(H,z['chi'],z['B'],z['w'],CASES[a.case_id],maxiter=200,state=state,guard=guard)
            record.update(status=stop['status'],stop=stop)
        except (core.NumericalBreakdown,FloatingPointError) as exc:
            record.update(status='NUMERICAL_BREAKDOWN',error=repr(exc),traceback=traceback.format_exc())
        require(record['status'] in SCIENTIFIC,'Known terminal numerical status')
        guard()
        write_npz(out/'vectors.npz',core.arrays(state))
        record.update(vectors_sha256=sha(out/'vectors.npz'),counts=dict(state['counts']),steps=state['steps'],
                      checkpoints=state['checkpoints'],preconditioner_events=state['preconditioners'])
        # Recheck only the same reference-free bundle. No post-run oracle call.
        load_bundle(a.bundle,a.bundle_sha256)
        guard()
    except BaseException as exc:
        record.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        if state and not (out/'vectors.npz').exists():
            try:
                write_npz(out/'vectors.npz',core.arrays(state));record['vectors_sha256']=sha(out/'vectors.npz')
                record.update(counts=dict(state['counts']),steps=state['steps'],checkpoints=state['checkpoints'],preconditioner_events=state['preconditioners'])
            except BaseException as inner:record['partial_capture_error']=repr(inner)
    record.update(case_wall_seconds=time.perf_counter()-t,case_cpu_seconds=time.process_time(),peak_sampled_rss_bytes=peak,
                  no_reference_inputs=True,performance_result=None)
    write_json(out/'result.json',record);print(json.dumps({k:record.get(k) for k in ('case_id','status','counts')}))
    return 0 if record['status'] in SCIENTIFIC else 2

def run_batch(a):
    out=a.output;out.mkdir();t=time.perf_counter();records=[];source_wall=source_cpu=0.
    try:
        require(all(math.isfinite(v) and v>=0 for v in (a.prior_wall,a.prior_cpu)),'Prior active-test/prep ledger')
        m,_,_=load_bundle(a.bundle,a.bundle_sha256)
        require(a.prior_wall<240 and a.prior_cpu<240,'No replacement allowance')
    except BaseException as exc:
        write_json(out/'batch.json',dict(status='FAIL_BATCH_PREFLIGHT',error=repr(exc),traceback=traceback.format_exc(),cases=[]));return 2
    intent=dict(cases=list(CASES),bundle_sha256=a.bundle_sha256,prior_active_wall_seconds=a.prior_wall,
        prior_cpu_seconds=a.prior_cpu,old_source_remaining=REMAINING,limit_seconds=240,case_limit=90,no_retries=True,
        start_cutoff_utc=CUTOFF.isoformat(),scripts=source_pins())
    write_json(out/'intent.json',intent);status='COMPLETE_TWO_RESIDENT_STOPPING_CONTROLS'
    for name in CASES:
        allowance=min(90.,240-a.prior_wall-(time.perf_counter()-t),240-a.prior_cpu-time.process_time()-source_cpu,REMAINING-source_wall)
        if allowance<=0 or datetime.datetime.now(datetime.timezone.utc)>=CUTOFF:
            status='STOPPED_BUDGET_OR_DEADLINE';break
        capture=out/(name+'-capture');capture.mkdir();rec=dict(case_id=name,allowance_seconds=allowance,accepted=False);begin=time.perf_counter()
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        argv=[sys.executable,'-B',str(HERE/'screen.py'),'case','--bundle',str(a.bundle.resolve()),'--bundle-sha256',a.bundle_sha256,
              '--case-id',name,'--allowance',str(allowance),'--batch-output',str(out.resolve()),'--output',str((out/name).resolve())]
        try:
            with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
                # Exactly one child process per fixed case; preserve its actual full CPU time.
                child=subprocess.Popen(argv,cwd=HERE,env=env,stdout=stdout,stderr=stderr)
                rec['child_pid']=child.pid
                try:
                    code=child.wait(timeout=allowance)
                except subprocess.TimeoutExpired:
                    try:child.kill()
                    except BaseException as exc:rec['kill_error']=repr(exc)
                    try:child.wait(timeout=10)
                    except BaseException as exc:rec['termination_error']=repr(exc)
                    raise
                finally:
                    rec['termination_ambiguous']=child.poll() is None
                    if not rec['termination_ambiguous']:
                        rec['process_cpu_seconds']=process_cpu(child._handle)
                require(not rec['termination_ambiguous'],'Child termination must be known')
            path=out/name/'result.json';require(path.is_file(),'Missing case result');r=json.loads(path.read_bytes())
            require(code==0 and r['status'] in SCIENTIFIC and r['case_id']==name and r['bundle_sha256']==a.bundle_sha256,'Exact returned status and identity')
            require(r['no_reference_inputs'] is True and r['performance_result'] is None,'No online oracle/performance claim')
            require(math.isfinite(r['case_cpu_seconds']) and 0<=r['case_cpu_seconds']<=allowance,'Returned CPU ledger')
            require(math.isfinite(rec['process_cpu_seconds']) and r['case_cpu_seconds']<=rec['process_cpu_seconds']+1e-6 and rec['process_cpu_seconds']<=allowance,'Complete child CPU ledger')
            require(sha(out/name/'vectors.npz')==r['vectors_sha256'],'Returned vectors custody')
            rec.update(accepted=True,status=r['status'],returncode=code,result_sha256=sha(path))
        except BaseException as exc:
            rec.update(status='FAIL_OR_TIMEOUT_EVIDENCE_PRESERVED',error=repr(exc),traceback=traceback.format_exc())
            # Conservatively charge the entire allowance when child CPU is unavailable.
            status='STOPPED_INFRASTRUCTURE_OR_EVIDENCE'
        source_cpu+=rec.get('process_cpu_seconds',allowance)
        duration=time.perf_counter()-begin;source_wall+=duration;rec['subprocess_wall_seconds']=duration;records.append(rec)
        write_json(capture/'result.json',rec)
        if not rec['accepted']:break
        if tree_bytes(out)>CAP:status='STOPPED_OUTPUT_LIMIT';break
    batch=dict(intent,status=status,cases=records,unrun_cases=[n for n in CASES if n not in [r['case_id'] for r in records]],
        source_case_wall_seconds=source_wall,source_case_cpu_seconds=source_cpu,old_source_remaining_after=REMAINING-source_wall,
        batch_wall_seconds=time.perf_counter()-t,batch_parent_cpu_seconds=time.process_time(),performance_result=None)
    batch['new_remaining_wall_seconds']=240-a.prior_wall-batch['batch_wall_seconds']
    batch['new_remaining_cpu_seconds']=240-a.prior_cpu-batch['batch_parent_cpu_seconds']-source_cpu
    if min(batch['new_remaining_wall_seconds'],batch['new_remaining_cpu_seconds'],batch['old_source_remaining_after'])<0:
        status='STOPPED_FINAL_BUDGET_EXCEEDED';batch['status']=status
    write_json(out/'batch.json',batch);print(json.dumps(dict(status=status,cases=[(r['case_id'],r['status']) for r in records])))
    return 0 if status=='COMPLETE_TWO_RESIDENT_STOPPING_CONTROLS' else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    for mode in ('case','batch'):
        a=sub.add_parser(mode);a.add_argument('--bundle',type=Path,required=True);a.add_argument('--bundle-sha256',required=True);a.add_argument('--output',type=Path,required=True)
        if mode=='case':
            a.add_argument('--case-id',required=True);a.add_argument('--allowance',type=float,required=True);a.add_argument('--batch-output',type=Path,required=True)
        else:a.add_argument('--prior-wall',type=float,required=True);a.add_argument('--prior-cpu',type=float,required=True)
    a=p.parse_args();return run_case(a) if a.mode=='case' else run_batch(a)
if __name__=='__main__':raise SystemExit(main())
