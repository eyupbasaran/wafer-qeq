"""Parent-gated two-case local screen. No network, SDK or nested source campaign."""
from pathlib import Path
import argparse,ctypes,hashlib,json,math,os,subprocess,sys,time,traceback
import numpy as np
import base_contract as base
import dual_core as core
from inputs import load_previous,CASE_IDS,MATRIX_SHA,PARTITION_SPENT,SAVED_SPENT,REMAINING

HERE=Path(__file__).resolve().parent;CAP=2*1024**3
SCRIPTS=('base_contract.py','dual_core.py','inputs.py','screen.py','PLAN.md')
def source_pins():return {name:base.sha(HERE/name) for name in SCRIPTS}
def tree_bytes(root):return sum(p.stat().st_size for p in Path(root).rglob('*') if p.is_file())
def current_rss():
    if os.name=='nt':
        from ctypes import wintypes
        class PMC(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
               ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi=ctypes.WinDLL('psapi',use_last_error=True);psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype=wintypes.BOOL;info=PMC();info.cb=ctypes.sizeof(info)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(info),info.cb):raise OSError(ctypes.get_last_error())
        return int(info.WorkingSetSize)
    fields=Path('/proc/self/statm').read_text().split();return int(fields[1])*os.sysconf('SC_PAGE_SIZE')

def prepare(args):
    out=args.output;out.mkdir();start=time.perf_counter();scripts=source_pins()
    base.write_json(out/'intent.json',dict(scope='Authenticate existing evidence for exactly two dual controls; no trajectory',scripts=scripts))
    _,chi,qref,groups,prior,pins=load_previous(False)
    base.require(tuple(groups)==CASE_IDS,'Exactly two frozen controls')
    base.write_npz(out/'groups.npz',groups);base.write_npz(out/'problem.npz',dict(chi=chi,q_reference=qref))
    for path,digest in pins.items():base.require(base.sha(path)==digest,'Preserved input changed in preparation')
    base.require(scripts==source_pins(),'Code changed in preparation')
    record=dict(schema='quality-matched-dual-fp64-preparation-v1',status='PASS_PREPARATION_NO_SOLVES',scripts=scripts,
        case_ids=list(CASE_IDS),groups_sha256=base.sha(out/'groups.npz'),problem_sha256=base.sha(out/'problem.npz'),
        source_inputs={str(p.resolve()):v for p,v in pins.items()},prior=prior,max_pair_rounds=500,freeze_tolerance=1e-12,
        maximum_new_case_seconds=120,maximum_new_solver_seconds=240,
        milestones=[dict(name=n,true_eta=e,max_charge_error=q,absolute_neutrality=1e-10) for n,e,q in base.MILESTONES],
        new_reference_H_calls=0,host_preparation_seconds=time.perf_counter()-start,
        reconstruction='u=sum(s)/sum(t), q=s-u*t, lambda=-u; Hs=-chi, Ht=-ones',standard_partition_comparison_complete=False)
    base.write_json(out/'preparation.json',record);print(json.dumps(dict(status=record['status'],sha256=base.sha(out/'preparation.json'))));return 0

def load_preparation(path,digest,with_matrix=False):
    base.require(base.sha(path)==digest,'Parent-reviewed preparation SHA');m=json.loads(Path(path).read_bytes());root=Path(path).parent
    base.require(m['schema']=='quality-matched-dual-fp64-preparation-v1' and m['status']=='PASS_PREPARATION_NO_SOLVES','Prepared schema/status')
    base.require(m['scripts']==source_pins(),'Frozen source/plan hashes')
    base.require(tuple(m['case_ids'])==CASE_IDS and m['freeze_tolerance']==1e-12 and m['max_pair_rounds']==500 and
        m['maximum_new_case_seconds']==120 and m['maximum_new_solver_seconds']==240,'Frozen two-case contract')
    base.require(m['milestones']==[dict(name=n,true_eta=e,max_charge_error=q,absolute_neutrality=1e-10) for n,e,q in base.MILESTONES],'Same joint-quality milestones')
    base.require(m['standard_partition_comparison_complete'] is False,'Incomplete METIS remains explicit')
    for p,dig in m['source_inputs'].items():base.require(base.sha(p)==dig,'Pinned preserved source')
    base.require(base.sha(root/'groups.npz')==m['groups_sha256'] and base.sha(root/'problem.npz')==m['problem_sha256'],'Fresh array identities')
    h,chi,qref,groups,prior,pins=load_previous(with_matrix);base.require(prior==m['prior'],'Prior ledger/custody unchanged')
    with np.load(root/'groups.npz',allow_pickle=False) as z:
        base.require(tuple(z.files)==CASE_IDS and all(np.array_equal(z[name],groups[name]) for name in CASE_IDS),'Exact copied membership bits')
    with np.load(root/'problem.npz',allow_pickle=False) as z:
        base.require(set(z.files)=={'chi','q_reference'} and np.array_equal(z['chi'],chi) and np.array_equal(z['q_reference'],qref),'Exact copied source/reference bits')
    return m,h,chi,qref,groups

def run_case(args):
    out=args.output;out.mkdir();started=time.perf_counter();deadline=started+min(120.,args.allowance_seconds)
    result=dict(status='FAIL_CASE_PREFLIGHT',case_id=args.case_id,preparation_sha256=args.preparation_sha256);inventory=[];peak=0
    try:
        base.require(math.isfinite(args.allowance_seconds) and 0<args.allowance_seconds<=120,'Case allowance')
        m,h,chi,qref,groups=load_preparation(args.preparation,args.preparation_sha256,True)
        base.require(args.case_id in CASE_IDS,'Fixed case ID')
        for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):base.require(os.environ.get(key)=='1','Single-thread scalar convention')
        (out/'trace').mkdir();base.write_json(out/'intent.json',dict(case_id=args.case_id,preparation_sha256=args.preparation_sha256,scripts=source_pins(),allowance_seconds=args.allowance_seconds))
        def guard():
            nonlocal peak
            if time.perf_counter()>=deadline:raise TimeoutError('Fixed source/shared allowance')
            peak=max(peak,current_rss())
            if peak>CAP:raise TimeoutError('Sampled process RSS limit')
            if tree_bytes(args.batch_output)>CAP:raise TimeoutError('Fresh aggregate output limit')
        def checkpoint(name,arrays,record):
            a=out/'trace'/(name+'.npz');j=out/'trace'/(name+'.json')
            base.write_npz(a,arrays);base.write_json(j,dict(record,arrays_sha256=base.sha(a)))
            inventory.append(dict(name=name,npz='trace/'+a.name,json='trace/'+j.name,npz_sha256=base.sha(a),json_sha256=base.sha(j)))
        guard();factor=base.CholeskyBlocks(h,groups[args.case_id],args.case_id=='jacobi')
        arrays=dict(groups=factor.groups,diagonal=factor.diagonal)
        if factor.lower is not None:arrays['cholesky_lower']=factor.lower
        base.write_npz(out/'preconditioner.npz',arrays)
        endpoint,summary,_=core.observe(h,chi,qref,factor,maxiter=500,checkpoint=checkpoint,guard=guard)
        result.update(summary,checkpoints=inventory,preconditioner_sha256=base.sha(out/'preconditioner.npz'),
            source_matrix_sha256=MATRIX_SHA,standard_partition_comparison_complete=False,new_reference_H_calls=0)
        base.write_npz(out/'endpoint.npz',dict(endpoint,q_error_last_certified=endpoint['q']-qref));result['endpoint_sha256']=base.sha(out/'endpoint.npz')
        for p,dig in m['source_inputs'].items():base.require(base.sha(p)==dig,'Preserved source changed after case')
        base.require(m['scripts']==source_pins(),'Source changed after case')
    except BaseException as exc:result.update(status='FAIL_CASE_PREFLIGHT_OR_IO',error=repr(exc),traceback=traceback.format_exc(),checkpoints=inventory)
    result.update(host_case_seconds=time.perf_counter()-started,peak_sampled_rss_bytes=peak)
    base.write_json(out/'result.json',result);print(json.dumps(dict(status=result['status'],case_id=args.case_id,counts=result.get('counts'))))
    return 0 if result['status'] in ('PASS_TIGHT_JOINT_GATE','CAP_WITHOUT_TIGHT_GATE','AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET') else 2

def run_batch(args):
    out=args.output;out.mkdir();records=[];elapsed_total=0.
    try:m,_,_,_,groups=load_preparation(args.preparation,args.preparation_sha256)
    except BaseException as exc:
        base.write_json(out/'batch.json',dict(status='FAIL_BATCH_PREFLIGHT',error=repr(exc),traceback=traceback.format_exc(),cases=[],
            shared_budget=None,standard_partition_comparison_complete=False));return 2
    def budget():return dict(partition_seconds=PARTITION_SPENT,prior_saved_control_seconds=SAVED_SPENT,new_dual_case_seconds=elapsed_total,
        shared_limit_seconds=900,remaining_seconds=max(0.,900-PARTITION_SPENT-SAVED_SPENT-elapsed_total),maximum_new_solver_seconds=240)
    base.write_json(out/'intent.json',dict(case_ids=list(groups),preparation_sha256=args.preparation_sha256,scripts=source_pins(),shared_budget=budget(),
        partition_cases=m['prior']['partition_cases'],standard_partition_comparison_complete=False,no_retries=True))
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1');status='COMPLETE_TWO_DUAL_CONTROL_SCREEN'
    for name in groups:
        allowance=min(120.,max(0.,REMAINING-elapsed_total),max(0.,240-elapsed_total))
        if allowance<=0:status='STOPPED_SHARED_OR_DUAL_BUDGET';break
        capture=out/(name+'-capture');begin=time.perf_counter();rec=dict(case_id=name,allowance_seconds=allowance,result_accepted=False,status='FAIL_OR_UNRETURNED')
        argv=[sys.executable,'-B',str(HERE/'screen.py'),'case','--preparation',str(args.preparation.resolve()),'--preparation-sha256',args.preparation_sha256,
            '--case-id',name,'--allowance-seconds',str(allowance),'--batch-output',str(out.resolve()),'--output',str((out/name).resolve())]
        try:
            capture.mkdir()
            with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
                done=subprocess.run(argv,cwd=HERE,env=env,stdout=stdout,stderr=stderr,timeout=allowance,check=False);rec['returncode']=done.returncode
            path=out/name/'result.json';base.require(path.is_file(),'Missing returned result');raw=path.read_bytes();rec['result_sha256']=hashlib.sha256(raw).hexdigest();answer=json.loads(raw)
            base.require(type(answer) is dict,'Result object');rec['reported_status']=answer.get('status')
            base.require(answer.get('status')=='PASS_TIGHT_JOINT_GATE','Joint sensitivity success required before next fixed case')
            base.require(answer.get('case_id')==name and answer.get('preparation_sha256')==args.preparation_sha256 and rec['returncode']==0,'Exact returned identity and exit')
            rec.update(status=answer['status'],result_accepted=True)
        except subprocess.TimeoutExpired:rec.update(status='TIMEOUT_PARTIAL_CHECKPOINTS_PRESERVED',returncode=124)
        except BaseException as exc:rec.update(status='FAIL_CASE_EXECUTION_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        duration=time.perf_counter()-begin;elapsed_total+=duration;rec['subprocess_wall_seconds']=duration;records.append(rec)
        try:
            base.write_json(capture/'result.json',rec)
            if tree_bytes(out)>CAP:status='STOPPED_OUTPUT_LIMIT';break
        except BaseException as exc:rec['capture_or_output_guard_error']=repr(exc);status='STOPPED_CAPTURE_OR_OUTPUT_GUARD_FAILURE';break
        if not rec['result_accepted']:status='STOPPED_CASE_FAILURE_OR_BOUND';break
    base.write_json(out/'batch.json',dict(status=status,cases=records,shared_budget=budget(),unrun_case_ids=[n for n in groups if n not in [r['case_id'] for r in records]],
        partition_cases=m['prior']['partition_cases'],standard_partition_comparison_complete=False,performance_result=None))
    return 0 if status=='COMPLETE_TWO_DUAL_CONTROL_SCREEN' else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--output',type=Path,required=True)
    for name in ('case','batch'):
        a=sub.add_parser(name);a.add_argument('--preparation',type=Path,required=True);a.add_argument('--preparation-sha256',required=True);a.add_argument('--output',type=Path,required=True)
        if name=='case':a.add_argument('--case-id',required=True);a.add_argument('--allowance-seconds',type=float,required=True);a.add_argument('--batch-output',type=Path,required=True)
    args=p.parse_args();return prepare(args) if args.mode=='prepare' else run_case(args) if args.mode=='case' else run_batch(args)
if __name__=='__main__':raise SystemExit(main())
