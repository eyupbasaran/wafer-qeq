"""Bounded saved-output audit; no production imports or solver execution."""
import time
START=time.perf_counter()
import argparse
import ctypes
import hashlib
import json
import math
import platform
import sys
from pathlib import Path
import traceback
import numpy as np
import scipy
from scipy import sparse
from audit_trace import audit_trace,check,same

HERE=Path(__file__).resolve().parents[1]
OVERNIGHT=HERE.parents[1]/'overnight_research_20260910'
RESIDENT=OVERNIGHT/'resident_fp32_stopping_v1'
OLD=OVERNIGHT/'fp32_projected_stability_v1/preparation-v1'
CORE_SHA='d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3'
MODEL_SHA='6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452'
PLAN_SHA='00791c2e1b4037185b3406159e4d96e847a3598d0388cf67fa0db1735acb58b1'
BUNDLE_SHA='8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3'
MATRIX_SHA='824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7'
INPUT_SHA='6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'
REF_SHA='fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36'
OLD_AUDIT_SHA='c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe'
OLD_TRACE_SHA='b936d8a23ebce9ed1a5bdd3d458a49c7fc38c3379706ed69e741f1b085578b62'
ASSOCIATION_SHA='998adc70627944954fd0ffe5930dfca68d831391df22a1903c57fa4aeb807a9f'
LEDGER_SHA='a5cc0a9f2838d15e6d2b3edb600503be7a36afdc1d112578daafc0f2dc4b4179'
DRIVER_SHA='be2b810317a0880d6ffbe6fb53e3cea574d07343b72c7d45da9866b88a8bb945'
SOURCE_LAUNCHER_SHA='f200ed5b908e8ffb7c2b297a7d09478b860e5e275f2f88670bc52ea208cb4b5a'
AGGREGATE_CAP=180.
AUDIT_CAP=60.
REVIEW_PINS={'audit_trace.py':'27babda1b50ba8bbb0d4c30b15b0f0e5ca0c4f60f7eaa96b70c37f06b4badd9c',
             'independent_association.py':'7cdaacf1cfa5dbf5cb9f5d5203afb1d22cdad88369a815eb25f47480eacf828c'}


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf8'))


def rss():
    from ctypes import wintypes
    class C(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    a=C();a.cb=ctypes.sizeof(a);fn=ctypes.windll.psapi.GetProcessMemoryInfo
    fn.argtypes=[wintypes.HANDLE,ctypes.POINTER(C),wintypes.DWORD]
    check(fn(wintypes.HANDLE(-1),ctypes.byref(a),a.cb)!=0,'audit RSS inspection')
    return int(a.WorkingSetSize)


def completed_child(child):
    check(child['accepted'] is True and child['termination_ambiguous'] is False and child['returncode']==0,'clean terminated source child')
    check(not any(k in child for k in ('error','kill_error','termination_error','termination_probe_error')),'no infrastructure error')
    check(0<child['allowance_seconds']<=30 and 0<=child['process_cpu_seconds']<=child['allowance_seconds'],'bounded child CPU')


def resource_check(prior_wall,prior_cpu,elapsed,cpu,allowance,rss_bytes,output_bytes):
    check(all(math.isfinite(v) and v>=0 for v in (prior_wall,prior_cpu,elapsed,cpu,allowance)),'finite budget operands')
    check(0<allowance<=AUDIT_CAP,'bounded audit allowance')
    check(elapsed<allowance and cpu<allowance,'individual audit CPU/wall allowance')
    check(prior_wall+elapsed<AGGREGATE_CAP and prior_cpu+cpu<AGGREGATE_CAP,'new-session aggregate CPU/wall')
    check(type(rss_bytes) is int and 0<=rss_bytes<2*1024**3,'sampled audit RSS below2GiB')
    check(type(output_bytes) is int and 0<=output_bytes<2*1024**3,'audit output below2GiB')


def trace_inventory(a,record,n=3000):
    k=len(record['steps']);c=len(record['checkpoints']);p=len(record['preconditioner_events'])
    b=sum(s['transition']=='BETA' for s in record['steps']);r=sum(cp['restart'] is True for cp in record['checkpoints'])
    expected={'initial_r':(1,n),'last_q':(n,),'denominator':(),'d':()}
    for name in ('q_before','r_before','p_candidate','p','Hp','PHp','q_after','r_after'):
        if k:expected['step_'+name]=(k,n)
    for name in ('rho','pHp','pPHp','alpha','recursive_eta'):
        if k:expected['step_'+name]=(k,)
    for name in ('r','y','z'):
        if p:expected['prec_'+name]=(p,n)
    if p:expected['prec_rho']=(p,)
    for name in ('q_before','r_before','q_after','Hq32','g32','r_fresh32'):
        if c:expected['checkpoint_'+name]=(c,n)
    for name in ('eta32','charge_sum32','charge_l1_32','xi32'):
        if c:expected['checkpoint_'+name]=(c,)
    expected['checkpoint_block_partials']=(c,n,40) if c else (0,)
    if r:expected['replacement_r32']=(r,n)
    if b:
        for name in ('beta','rho_next','beta_step'):expected['ordinary_'+name]=(b,)
    check(set(a)==set(expected),'exact complete-trace array inventory')
    for name,shape in expected.items():
        check(a[name].shape==shape,'exact trace shape '+name)
        check(a[name].dtype==(np.int64 if name=='ordinary_beta_step' else np.float32),'exact trace dtype '+name)


def prefix_check(current,previous):
    keys=[k for k in current if k.startswith('step_')]
    check(len(current['step_q_before'])>=16,'first checkpoint reached')
    for key in keys:same(current[key][:16],previous[key][:16],'unchanged prefix '+key)
    for key in ('initial_r','denominator','d'):same(current[key],previous[key],'unchanged setup '+key)
    for key in ('checkpoint_q_before','checkpoint_r_before','checkpoint_q_after'):
        same(current[key][0],previous[key][0],'same first-checkpoint charge '+key)
    return dict(completed_update_prefix=16,step_fields=len(keys),checkpoint_boundary_fields=3)


def audit(args):
    check(all(math.isfinite(v) and 0<=v<AGGREGATE_CAP for v in (args.prior_wall,args.prior_cpu)),'finite root-bound audit priors')
    peak=0
    def guard():
        nonlocal peak
        peak=max(peak,rss())
        output_bytes=sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file())
        resource_check(args.prior_wall,args.prior_cpu,time.perf_counter()-START,time.process_time(),args.allowance,peak,output_bytes)
    guard()
    for name,pin in REVIEW_PINS.items():check(sha(Path(__file__).with_name(name))==pin,'frozen independent helper '+name)
    pins={'core.py':CORE_SHA,'blocked_model.py':MODEL_SHA,'driver.py':args.driver_sha256}
    check(args.driver_sha256==DRIVER_SHA and args.launcher_sha256==SOURCE_LAUNCHER_SHA,'final producer/wrapper pins')
    for name,pin in {**pins,'launch_once.py':args.launcher_sha256}.items():check(sha(HERE/name)==pin,'frozen source '+name)
    check(sha(HERE/'PLAN.md')==PLAN_SHA,'fixed new-session plan')
    outer=read(args.run/'result.json');intent=read(args.run/'intent.json')
    check(sha(args.run/'result.json')==args.run_sha256,'parent-bound source receipt')
    check(outer['status']=='COMPLETE_ONE_BLOCKED_CHECKPOINT_CASE' and outer['no_retries'] is True,'sole completed source operation')
    completed_child(outer['child'])
    check(intent['sources']==pins and intent['cap_seconds']==AGGREGATE_CAP and intent['case_cap_seconds']==30,'source intent')
    check(intent['no_retries'] is True and intent['cutoff_utc']=='2026-09-10T12:00:00+00:00','scope and cutoff')
    ledger=read(intent['ledger_path']);check(sha(intent['ledger_path'])==intent['ledger_sha256']==LEDGER_SHA and ledger==intent['ledger'],'budget ledger custody')
    check(ledger['association_audit_sha256']==ASSOCIATION_SHA,'passing predecessor gate')
    association=OVERNIGHT/'native_checkpoint_association_v1/review/bounded-audit-v1/evidence/result.json'
    check(sha(association)==ASSOCIATION_SHA and read(association)['scientific_gate_pass'] is True,'preceding independent saved-state gate')
    check(outer['aggregate_wall_seconds']<AGGREGATE_CAP and outer['aggregate_cpu_seconds']<AGGREGATE_CAP,'source aggregate cap')
    check(outer['terminalization_charge_seconds']==1.,'explicit final source write charge')
    check(outer['aggregate_wall_seconds']==outer['prior_wall_seconds']+outer['launcher_and_child_wall_seconds']+1.,'source wall ledger')
    check(outer['aggregate_cpu_seconds']==outer['prior_cpu_seconds']+outer['launcher_process_cpu_seconds']+outer['child_charged_cpu_seconds']+1.,'source CPU ledger')
    check(outer['resident_remaining_wall_seconds']==ledger['resident_remaining_wall_seconds']-outer['prior_wall_seconds']-outer['launcher_and_child_wall_seconds']-1.,'resident wall balance')
    check(outer['resident_remaining_cpu_seconds']==ledger['resident_remaining_cpu_seconds']-outer['prior_cpu_seconds']-outer['launcher_process_cpu_seconds']-outer['child_charged_cpu_seconds']-1.,'resident CPU balance')
    check(args.prior_wall>=outer['aggregate_wall_seconds'] and args.prior_cpu>=outer['aggregate_cpu_seconds'],'audit prior covers completed source')
    case=args.run/'case';record=read(case/'result.json')
    check(sha(case/'result.json')==outer['producer_result_sha256'],'case identity')
    check(record['status']==outer['producer_status'] and record['case_id']=='jacobi_blocked_checkpoint','case disposition')
    check(record['bundle_sha256']==BUNDLE_SHA and record['no_reference_inputs'] is True and record['performance_result'] is None,'isolated numerical case')
    check(record['case_cpu_seconds']<=outer['child']['process_cpu_seconds']+1e-6 and record['peak_sampled_rss_bytes']<2*1024**3,'source resource evidence')
    check(sha(case/'vectors.npz')==record['vectors_sha256'],'full or partial trace custody')
    ci=read(case/'intent.json');check(ci['scripts']==pins and ci['bundle_sha256']==BUNDLE_SHA and ci['no_reference_inputs'] is True,'source child intent')
    check({p.name for p in case.iterdir()}=={'intent.json','result.json','vectors.npz'},'exact case output closure')
    bundle=RESIDENT/'preparation-v1/solver-only';check(sha(bundle/'manifest.json')==BUNDLE_SHA,'old solver-only manifest')
    manifest=read(bundle/'manifest.json')
    check(manifest['files']=={'h32_csr.npz':MATRIX_SHA,'solver-inputs.npz':INPUT_SHA},'exclusive unchanged numerical inputs')
    for name,pin in manifest['files'].items():check(sha(bundle/name)==pin,'source input '+name)
    check({p.name for p in bundle.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'},'no reference in solver bundle')
    oldauditpath=RESIDENT/'review/actual-audit-v1/result.json';check(sha(oldauditpath)==OLD_AUDIT_SHA,'old independent reference qualification')
    oldaudit=read(oldauditpath);check(oldaudit['status']=='PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT','old audit passed')
    check(sha(OLD/'arrays.npz')==REF_SHA,'frozen offline reference')
    guard()
    H=sparse.load_npz(bundle/'h32_csr.npz')
    check(H.dtype==np.float32 and H.shape==(3000,3000) and H.nnz==1259866,'fixed actual matrix')
    with np.load(bundle/'solver-inputs.npz',allow_pickle=False) as z:
        check(set(z.files)=={'chi','B','w'},'solver-only keys');v={k:z[k].copy() for k in z.files}
    with np.load(OLD/'arrays.npz',allow_pickle=False) as z:
        for key,oldkey in [('chi','chi32'),('B','B_jacobi'),('w','w_jacobi')]:same(v[key],z[oldkey],'unchanged '+key)
        qref=z['q_reference_h32'].copy()
    with np.load(case/'vectors.npz',allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
    trace_inventory(a,record)
    result=audit_trace(H,v['chi'],v['B'],v['w'],'blocked',a,record,200,qref,guard)
    guard()
    oldpair=RESIDENT/'batch-v1/jacobi_pairwise_checkpoint/vectors.npz'
    check(sha(oldpair)==OLD_TRACE_SHA,'preserved old pairwise trajectory')
    with np.load(oldpair,allow_pickle=False) as z:previous={k:z[k] for k in a if k.startswith('step_') or k in ('initial_r','denominator','d','checkpoint_q_before','checkpoint_r_before','checkpoint_q_after')}
    prefix=prefix_check(a,previous)
    for name,pin in manifest['files'].items():check(sha(bundle/name)==pin,'post-audit input '+name)
    for name,pin in pins.items():check(sha(HERE/name)==pin,'post-audit source '+name)
    guard()
    return dict(status='PASS_INDEPENDENT_BLOCKED_TRACE_AUDIT',source_status=record['status'],trace=result,
        scientific_gate_pass=bool(record['status']=='ONLINE_CANDIDATE_RETURNED' and result['endpoint_quality']['joint_pass']),
        false_online_candidate=bool(record['status']=='ONLINE_CANDIDATE_RETURNED' and not result['endpoint_quality']['joint_pass']),
        prefix=prefix,source_solver_calls_by_audit=0,source_trajectory_count=1,
        audit_H_equivalents=result['audit_only_H_applications'],extra_reference_H_products=0,
        reference_quality_reused=oldaudit['qualified_reference_quality'],
        old_controls=[{k:c[k] for k in ('case_id','updates','checkpoints','restarts','first_online_step','endpoint_quality','counts')} for c in oldaudit['cases']],
        source_outer_sha256=args.run_sha256,producer_result_sha256=outer['producer_result_sha256'],vectors_sha256=record['vectors_sha256'],
        association_audit_sha256=ASSOCIATION_SHA,source_pins=pins,
        audit_peak_sampled_rss_bytes=peak,
        runtime_versions=dict(python=platform.python_version(),executable=sys.executable,numpy=np.__version__,scipy=scipy.__version__,platform=platform.platform()),
        scope='One changed CPU trajectory; deterministic40-block association, not native arrival order or device speed evidence')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('run','output'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('run','driver','launcher'):p.add_argument('--'+k+'-sha256',required=True)
    p.add_argument('--prior-wall',type=float,required=True);p.add_argument('--prior-cpu',type=float,required=True)
    p.add_argument('--allowance',type=float,required=True)
    a=p.parse_args();a.output.mkdir()
    try:r=audit(a)
    except BaseException as exc:r=dict(status='FAIL_INDEPENDENT_BLOCKED_TRACE_AUDIT',error=repr(exc),traceback=traceback.format_exc())
    r.update(audit_wall_seconds=time.perf_counter()-START,audit_whole_process_cpu_seconds=time.process_time(),
        auditor_sha256=sha(__file__),trace_auditor_sha256=sha(Path(__file__).with_name('audit_trace.py')))
    r.update(aggregate_wall_seconds=a.prior_wall+r['audit_wall_seconds'],aggregate_cpu_seconds=a.prior_cpu+r['audit_whole_process_cpu_seconds'])
    if max(r['aggregate_wall_seconds'],r['aggregate_cpu_seconds'])>=AGGREGATE_CAP:r['status']='FAIL_AUDIT_BUDGET'
    with (a.output/'result.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in r.items() if k not in ('trace','old_controls')},indent=2))
    raise SystemExit(0 if r['status'].startswith('PASS_') else 2)
