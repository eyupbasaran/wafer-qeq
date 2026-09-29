"""Parent-gated local preparation and fixed-case execution. No remote operations."""
from pathlib import Path
import argparse,ctypes,hashlib,json,math,os,subprocess,sys,time,traceback
import numpy as np
from scipy import sparse
import solver_core as core
from placement import place,traffic
from inputs import (authenticate_source,saved_controls,approved_partial_capture,SOURCE,MATRIX_SHA,
                    SAVED_CASE_IDS,PARTITION_CASE_IDS)

HERE=Path(__file__).resolve().parent
SCRIPTS=('solver_core.py','placement.py','inputs.py','screen.py')
CAP=2*1024**3

def source_pins():return {name:core.sha(HERE/name) for name in SCRIPTS}
def tree_bytes(root):return sum(p.stat().st_size for p in Path(root).rglob('*') if p.is_file())
def current_rss():
    if os.name=='nt':
        from ctypes import wintypes
        class PMC(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
               ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi=ctypes.WinDLL('psapi',use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype=wintypes.BOOL
        info=PMC();info.cb=ctypes.sizeof(info)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(info),info.cb):raise OSError(ctypes.get_last_error())
        return int(info.WorkingSetSize)
    fields=Path('/proc/self/statm').read_text().split();return int(fields[1])*os.sysconf('SC_PAGE_SIZE')

class BudgetLedger:
    def __init__(self,partition_spent):
        core.require(isinstance(partition_spent,(int,float)) and not isinstance(partition_spent,bool) and math.isfinite(partition_spent) and 0<=partition_spent<900,'Shared partition budget')
        self.partition_spent=float(partition_spent);self.solver_spent=0.;self.completed=[]
    @property
    def remaining(self):return max(0.,900-self.partition_spent-self.solver_spent)
    def allowance(self):return min(120.,self.remaining)
    def record(self,name,elapsed):
        core.require(name not in self.completed and math.isfinite(elapsed) and elapsed>=0,'Single finite case record')
        self.completed.append(name);self.solver_spent+=elapsed
    def json(self):return dict(partition_source_case_wall_seconds=self.partition_spent,local_solver_case_wall_seconds=self.solver_spent,
                              shared_limit_seconds=900,remaining_seconds=self.remaining,completed_case_ids=self.completed)

def prepare(args):
    out=args.output;out.mkdir();start=time.perf_counter();scripts=source_pins()
    core.write_json(out/'intent.json',dict(operation='Local source/capture preparation only; no iterative trajectory',
                    scripts=scripts,partition_custody_sha256=args.custody_sha256))
    cases,spent,cpins=approved_partial_capture(args.partition_root,args.custody,args.custody_sha256)
    h,chi,qref,v,pins,reference_check=authenticate_source();controls,opins=saved_controls();pins.update(cpins);pins.update(opins)
    memberships=dict(jacobi=controls['identity_r3'],**controls);arrays={};records=[]
    core.require(tuple(memberships)==SAVED_CASE_IDS,'Exactly four saved controls; no METIS groups')
    for name,groups in memberships.items():
        placed,geometry=place(groups,v['raw_atom_values'][:,3:6],v['cell'],v['box_origin'],40,25)
        report,details=traffic(h,placed,40,25)
        report['summary']['factor_contract']='Prospective dense FP32 Cholesky3x3 per owner; Jacobi control needs only three diagonal scalars'
        if name=='jacobi':
            # The general traffic routine's triangular-factor field is prospective
            # block3 storage. Keep it visibly distinct from this control's factor.
            report['summary']['active_preconditioner_factor_bytes_per_owner']=12
            report['summary']['partial_bytes_include_hypothetical_block3_factor']=True
        else:report['summary']['active_preconditioner_factor_bytes_per_owner']=24
        casedir=out/name;casedir.mkdir()
        core.write_npz(casedir/'ownership.npz',dict(original_groups=core.canonical_groups(groups,3000),**geometry,**details))
        core.write_json(casedir/'traffic.json',report)
        arrays[name]=placed
        records.append(dict(case_id=name,jacobi=name=='jacobi',ownership_file=name+'/ownership.npz',
                ownership_sha256=core.sha(casedir/'ownership.npz'),traffic_file=name+'/traffic.json',traffic_sha256=core.sha(casedir/'traffic.json')))
    core.write_npz(out/'groups.npz',arrays);core.write_npz(out/'problem.npz',dict(chi=chi,q_reference=qref))
    for path,digest in pins.items():core.require(core.sha(path)==digest,'Preserved input changed during preparation')
    core.require(scripts==source_pins(),'Source code changed during preparation')
    manifest=dict(schema='saved-control-accuracy-preparation-v1',status='PASS_PREPARATION_NO_SOLVES',scripts=scripts,
        cases=records,partition_cases=cases,partition_case_wall_seconds=spent,shared_budget=BudgetLedger(spent).json(),
        standard_partition_comparison_complete=False,maximum_saved_solver_seconds=480,
        groups_sha256=core.sha(out/'groups.npz'),problem_sha256=core.sha(out/'problem.npz'),
        source_inputs={str(p.resolve()):digest for p,digest in pins.items()},reference_check=reference_check,
        milestones=[dict(name=name,true_eta=eta,max_charge_error=qerror,absolute_neutrality=1e-10) for name,eta,qerror in core.MILESTONES],
        maxiter=500,source_case_seconds=120,host_preparation_seconds=time.perf_counter()-start,
        scope='Four saved controls on one canonical H64 source frame; METIS comparison incomplete; no device memory-fit, performance or chemical acceptance claim')
    core.write_json(out/'preparation.json',manifest);print(json.dumps(dict(status=manifest['status'],cases=len(records),sha256=core.sha(out/'preparation.json'))))
    return 0

def load_preparation(path,digest):
    core.require(core.sha(path)==digest,'Parent-reviewed preparation identity')
    m=json.loads(Path(path).read_bytes());root=Path(path).parent
    core.require(m['schema']=='saved-control-accuracy-preparation-v1' and m['status']=='PASS_PREPARATION_NO_SOLVES','Preparation status/schema')
    core.require(m['standard_partition_comparison_complete'] is False and m['maximum_saved_solver_seconds']==480,'Saved-only incomplete-comparison scope')
    core.require([r['case_id'] for r in m['partition_cases']]==list(PARTITION_CASE_IDS) and
                 [r['outcome'] for r in m['partition_cases']]==['CARDINALITY_INELIGIBLE','CARDINALITY_INELIGIBLE',
                 'TIMEOUT_NO_RETURNED_MEMBERSHIP','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT'] and
                 all(r['eligible_for_saved_control_screen'] is False and r['solver_status']=='NO_METIS_GROUP_SOLVE' for r in m['partition_cases']),
                 'Complete unchanged adverse partition ledger')
    core.require(m['scripts']==source_pins(),'Frozen solver source hashes')
    core.require(m['maxiter']==500 and m['source_case_seconds']==120,'Frozen case limits')
    core.require(m['milestones']==[dict(name=n,true_eta=e,max_charge_error=q,absolute_neutrality=1e-10) for n,e,q in core.MILESTONES],'Fixed joint thresholds')
    for path,digest in m['source_inputs'].items():core.require(core.sha(path)==digest,'Preserved authenticated input')
    core.require(core.sha(root/'groups.npz')==m['groups_sha256'] and core.sha(root/'problem.npz')==m['problem_sha256'],'Prepared array identities')
    with np.load(root/'groups.npz',allow_pickle=False) as z:groups={k:z[k].copy() for k in z.files}
    with np.load(root/'problem.npz',allow_pickle=False) as z:
        core.require(set(z.files)=={'chi','q_reference'},'Local problem array inventory');chi=z['chi'].copy();qref=z['q_reference'].copy()
    core.require(tuple(groups)==SAVED_CASE_IDS and list(groups)==[c['case_id'] for c in m['cases']],'Exactly four saved-control case inventory')
    for record in m['cases']:
        for field in ('ownership','traffic'):core.require(core.sha(root/record[field+'_file'])==record[field+'_sha256'],'Prepared ownership/count identity')
    return m,groups,chi,qref

def run_case(args):
    out=args.output;out.mkdir();start=time.perf_counter();deadline=start+min(120.,args.allowance_seconds)
    result=dict(status='FAIL_CASE_PREFLIGHT');inventory=[];peak_rss=0
    try:
        core.require(math.isfinite(args.allowance_seconds) and 0<args.allowance_seconds<=120,'Parent-provided bounded allowance')
        meta,groups,chi,qref=load_preparation(args.preparation,args.preparation_sha256)
        matches=[c for c in meta['cases'] if c['case_id']==args.case_id];core.require(len(matches)==1,'Frozen eligible case id')
        for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):core.require(os.environ.get(key)=='1','Single-thread host scalar convention')
        core.require(core.sha(SOURCE/'validation-v1/source_hessian_csr.npz')==MATRIX_SHA,'Canonical H source pin')
        h=sparse.load_npz(SOURCE/'validation-v1/source_hessian_csr.npz')
        core.require(h.has_canonical_format and h.has_sorted_indices,'Canonical H row order')
        (out/'trace').mkdir();core.write_json(out/'intent.json',dict(case=matches[0],preparation_sha256=args.preparation_sha256,
                    allowance_seconds=args.allowance_seconds,source_matrix_sha256=MATRIX_SHA,scripts=source_pins()))
        def guard():
            nonlocal peak_rss
            if time.perf_counter()>=deadline:raise TimeoutError('Fixed case/shared time allowance')
            peak_rss=max(peak_rss,current_rss())
            if peak_rss>CAP:raise TimeoutError('Sampled process RSS limit')
            if tree_bytes(args.batch_output)>CAP:raise TimeoutError('Fresh aggregate output limit')
        def checkpoint(name,arrays,record):
            npz=out/'trace'/(name+'.npz');recordpath=out/'trace'/(name+'.json')
            core.write_npz(npz,arrays);core.write_json(recordpath,dict(record,arrays_sha256=core.sha(npz)))
            inventory.append(dict(name=name,npz='trace/'+npz.name,json='trace/'+recordpath.name,
                                   npz_sha256=core.sha(npz),json_sha256=core.sha(recordpath)))
        guard();setup=time.perf_counter();base=core.CholeskyBlocks(h,groups[args.case_id],matches[0]['jacobi'])
        factor_seconds=time.perf_counter()-setup
        factor_arrays=dict(groups=base.groups,diagonal=base.diagonal)
        if base.lower is not None:factor_arrays['cholesky_lower']=base.lower
        core.write_npz(out/'preconditioner.npz',factor_arrays)
        q,observed,trace=core.observe(h,chi,qref,base,maxiter=500,checkpoint=checkpoint,guard=guard)
        result=dict(observed,case_id=args.case_id,preparation_sha256=args.preparation_sha256,
                    source_matrix_sha256=MATRIX_SHA,preconditioner_setup_host_seconds=factor_seconds,
                    preconditioner_sha256=core.sha(out/'preconditioner.npz'),checkpoints=inventory,
                    extra_reference_H_in_case=0,reference_preflight_location='preparation.json',peak_sampled_rss_bytes=peak_rss)
        core.write_npz(out/'endpoint.npz',dict(q=q,q_error=q-qref));result['endpoint_sha256']=core.sha(out/'endpoint.npz')
        for path,digest in meta['source_inputs'].items():core.require(core.sha(path)==digest,'Preserved input changed after case')
        core.require(meta['scripts']==source_pins(),'Frozen code changed after case')
    except BaseException as exc:result.update(status='FAIL_CASE_PREFLIGHT_OR_IO',error=repr(exc),checkpoints=inventory)
    result['host_case_seconds']=time.perf_counter()-start;result['peak_sampled_rss_bytes']=peak_rss
    core.write_json(out/'result.json',result);print(json.dumps(dict(status=result['status'],case_id=args.case_id,counts=result.get('counts'))))
    return 0 if result['status'] in ('PASS_TIGHT_JOINT_GATE','CAP_WITHOUT_TIGHT_GATE') else 2

def run_batch(args):
    out=args.output;out.mkdir();records=[]
    try:
        meta,groups,_,_=load_preparation(args.preparation,args.preparation_sha256)
        ledger=BudgetLedger(meta['partition_case_wall_seconds'])
    except BaseException as exc:
        core.write_json(out/'batch.json',dict(status='FAIL_BATCH_PREFLIGHT',error=repr(exc),traceback=traceback.format_exc(),
            cases=[],shared_budget=None,unrun_case_ids=None,performance_result=None,
            standard_partition_comparison_complete=False,partition_cases=None,
            scope='No case started; failed preparation prevents authentication of the case list and shared budget'))
        return 2
    core.write_json(out/'intent.json',dict(preparation_sha256=args.preparation_sha256,case_sequence=list(groups),
                    shared_budget=ledger.json(),scripts=source_pins(),no_retries=True,
                    maximum_saved_solver_seconds=480,partition_cases=meta['partition_cases'],standard_partition_comparison_complete=False))
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    status='COMPLETE_FOUR_SAVED_CONTROL_SCREEN'
    for name in groups:
        allowance=min(ledger.allowance(),max(0.,480-ledger.solver_spent))
        if allowance<=0:status='STOPPED_SHARED_OR_SAVED_CONTROL_BUDGET';break
        capture=out/(name+'-capture');start=time.perf_counter()
        argv=[sys.executable,'-B',str(HERE/'screen.py'),'case','--preparation',str(args.preparation.resolve()),
              '--preparation-sha256',args.preparation_sha256,'--case-id',name,'--allowance-seconds',str(allowance),
              '--batch-output',str(out.resolve()),'--output',str((out/name).resolve())]
        rec=dict(case_id=name,allowance_seconds=allowance,status='FAIL_OR_UNRETURNED',result_accepted=False)
        try:
            capture.mkdir()
            with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
                finished=subprocess.run(argv,cwd=HERE,env=env,stdout=stdout,stderr=stderr,timeout=allowance,check=False)
                rec['returncode']=finished.returncode
            resultpath=out/name/'result.json';core.require(resultpath.is_file(),'Required case result is missing')
            raw=resultpath.read_bytes();rec['result_sha256']=hashlib.sha256(raw).hexdigest();value=json.loads(raw)
            core.require(type(value) is dict,'Case result must be an object')
            rec['reported_status']=value.get('status')
            core.require(value.get('status') in ('PASS_TIGHT_JOINT_GATE','CAP_WITHOUT_TIGHT_GATE'),'Accepted completed case status required')
            core.require(value.get('case_id')==name and value.get('preparation_sha256')==args.preparation_sha256,'Exact case/preparation identity required')
            core.require(rec['returncode']==0,'Successful child return code required')
            rec.update(status=value['status'],result_accepted=True)
        except subprocess.TimeoutExpired:rec.update(status='TIMEOUT_PARTIAL_CHECKPOINTS_PRESERVED',returncode=124)
        except BaseException as exc:
            rec.update(status='FAIL_CASE_EXECUTION_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        elapsed=time.perf_counter()-start;ledger.record(name,elapsed);rec['subprocess_wall_seconds']=elapsed
        records.append(rec)
        try:
            core.write_json(capture/'result.json',rec)
            if tree_bytes(out)>CAP:status='STOPPED_OUTPUT_LIMIT';break
        except BaseException as exc:
            rec['capture_or_output_guard_error']=repr(exc);status='STOPPED_CAPTURE_OR_OUTPUT_GUARD_FAILURE';break
        if not rec['result_accepted']:status='STOPPED_CASE_FAILURE_OR_BOUND';break
    core.write_json(out/'batch.json',dict(status=status,cases=records,shared_budget=ledger.json(),
                    unrun_case_ids=[name for name in groups if name not in ledger.completed],performance_result=None,
                    maximum_saved_solver_seconds=480,partition_cases=meta['partition_cases'],standard_partition_comparison_complete=False,
                    scope='Saved controls only; no METIS-group solve and no completed standard-partition comparison'))
    return 0 if status=='COMPLETE_FOUR_SAVED_CONTROL_SCREEN' else 2

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--partition-root',type=Path,required=True)
    prep.add_argument('--custody',type=Path,required=True);prep.add_argument('--custody-sha256',required=True);prep.add_argument('--output',type=Path,required=True)
    for mode in ('case','batch'):
        q=sub.add_parser(mode);q.add_argument('--preparation',type=Path,required=True);q.add_argument('--preparation-sha256',required=True);q.add_argument('--output',type=Path,required=True)
        if mode=='case':
            q.add_argument('--case-id',required=True);q.add_argument('--allowance-seconds',type=float,required=True);q.add_argument('--batch-output',type=Path,required=True)
    args=p.parse_args();return prepare(args) if args.mode=='prepare' else run_case(args) if args.mode=='case' else run_batch(args)
if __name__=='__main__':raise SystemExit(main())
