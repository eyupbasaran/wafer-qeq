"""Independent complete saved auxiliary-seeded correction audit; no solver imports."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter()
import argparse
from collections import Counter
import hashlib
import importlib.util
import math
from pathlib import Path
import sys
import traceback
import numpy as np
import scipy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OLD=ROOT.parent/'source_dual_history_v1/review'
WARM=ROOT.parent/'warm_start_v1/review'
SOURCE_AUDIT_SHA='06d0b563392f4f896f3f903dd9eaa65ca26342913e92fddd77243abe0c03f37a'
TRACE_SHA='4be62ce0bfef5aeb6b9c10d6c8a4b5f6dd51a8dec82d6226250086cdaacbb5cf'
CONTRACT_SHA='2ccd84c4ad560679a13426d6326cb0db35aa736c811755eeec1ea0692944dfcc'

def load_pinned(name,path,pin):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=pin:raise ValueError('Pinned independent module '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

source=load_pinned('independent_source_dual',OLD/'audit.py',SOURCE_AUDIT_SHA)
sys.path.insert(0,str(WARM))
trace=load_pinned('audit_trace',WARM/'audit_trace.py',TRACE_SHA)
contract=load_pinned('trace_contract',WARM/'trace_contract.py',CONTRACT_SHA)
from audit_common import Custody,archive,identity,need,outer_receipt,rss_bytes,save

F=np.float32
KERNEL_SHA='43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8'
SCOPE='Initial checkpoint primitive delta only; excludes earlier denominator/d setup and the initial_paid_checkpoints marker, all of which remain included in counts.'

class Guard:
    """Same cooperative guard, prospective230s/128MiB limits for this audit."""
    def __init__(self,path,allowance):
        need(math.isfinite(allowance) and 0<allowance<=230,'Audit allowance<=230')
        self.path=path;self.limit=allowance;self.last=-math.inf;self.rss=self.output=0
    def __call__(self):
        now=time.perf_counter()
        if now-START>=self.limit or time.process_time()>=self.limit:raise TimeoutError('Audit inclusive CPU/wall bound')
        if now-self.last>=1:
            self.rss=max(self.rss,rss_bytes());self.output=max(self.output,sum(p.stat().st_size for p in self.path.rglob('*') if p.is_file()))
            self.last=now
            if self.rss>2*1024**3 or self.output>128*1024**2:raise TimeoutError('Audit sampled RSS/output bound')
    def report(self):return dict(active_wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time(),
        allowance_seconds=self.limit,peak_sampled_rss_bytes=self.rss,peak_sampled_output_bytes=self.output,outer240_required=True)

def audit_seed(s,t,a):
    need(set(a)=={'qraw','u','sum_s','sum_t'},'Closed raw seed inventory')
    for name,v in a.items():need(v.dtype==F and v.shape==((len(s),) if name=='qraw' else ()) and np.isfinite(v).all(),'Seed shape/dtype/finite '+name)
    ss,ts=source.sum32(s),source.sum32(t);need(ts!=0,'Nonzero t sum')
    u=source.div(ss,ts);raw=source.sub(s,source.mul(u,t))
    for name,value in [('sum_s',ss),('sum_t',ts),('u',u),('qraw',raw)]:source.same(a[name],value,'Raw auxiliary reconstruction '+name)
    return raw

def correction_check(H,z,seed,a,rec,qref,guard=lambda:None):
    need(rec['status']=='ONLINE_CANDIDATE_RETURNED','Complete returned correction only')
    need(rec['arm']=='kahan_hq','Fixed correction arm')
    need(rec['initialization_counts_scope']==SCOPE,'Initial cost scope')
    need(rec['array_inventory']=={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in a.items()},'Saved correction inventory')
    contract.trace_inventory(a,rec,H.shape[0],'kahan_hq')
    source.same(a['initial_q_input'],seed[None,:],'Raw seed to core, no prior projection/check')
    source.model_setup(rec['checkpoint_model_setup'],H)
    result=trace.audit_trace(H,z['chi'],z['B'],z['w'],'kahan_hq',a,rec,maxiter=200,qref=qref,guard=guard,q_initial=seed)
    need(rec['stop']==dict(status='ONLINE_CANDIDATE_RETURNED',reason=
        'INITIAL_FP32_ONLINE_GATE' if result['initial_checkpoint_accepted'] else 'FP32_ONLINE_GATE'),'Correction stop metadata')
    need(rec['endpoint_online']=={key:rec['checkpoints'][-1][key] for key in
        ('eta_online','charge_sum_online','charge_l1_online','xi_online')},'Endpoint online metadata')
    return result

def expected_extra(n,step):
    return dict(source.expected_extra(n,step),seed_to_core_copy_elements=n,seed_to_core_copy_bytes=4*n)

def aggregate(frames):
    groups={}
    for name,selected in [('all',frames),('bootstrap',[f for f in frames if f['step']<=1000]),('evaluation',[f for f in frames if f['step']>=1001])]:
        aux=Counter();correction=Counter();extra=Counter()
        for f in selected:
            for a in f['auxiliary'].values():aux.update(a['counts'])
            correction.update(f['correction']['counts']);extra.update({k:v for k,v in f['extra_counts'].items() if k!='history_persistent_bytes'})
        groups[name]=dict(auxiliary=dict(aux),correction=dict(correction),extra=dict(extra),frames=len(selected),complete_cost_ledger=True)
    return groups

def perform(args,guard):
    c=Custody()
    selfpins={'audit.py':args.audit_sha256,'AUDIT_PLAN.md':args.audit_plan_sha256}
    for name,pin in selfpins.items():c.bind(HERE/name,pin)
    c.bind(OLD/'audit.py',SOURCE_AUDIT_SHA);c.bind(WARM/'audit_trace.py',TRACE_SHA);c.bind(WARM/'trace_contract.py',CONTRACT_SHA)
    for name,pin in source.HELPERS.items():c.bind(WARM/name,pin)
    c.bind(ROOT/'PLAN.md',args.plan_sha256);c.bind(ROOT/'driver.py',args.driver_sha256)
    need(args.kernel_sha256==KERNEL_SHA,'Frozen source auxiliary kernel argument')
    c.bind(ROOT.parent/'source_dual_history_v1/kernel.py',KERNEL_SHA);c.bind(source.STOCK,source.STOCK_SHA)
    for name,pin in source.SHARED_PINS.items():c.bind(ROOT.parent/'linear_q_v1/candidate'/name,pin)
    candidate=c.read(args.candidate,args.candidate_sha256);outer=c.read(args.candidate_outer,args.candidate_outer_sha256);run=args.candidate.parent
    outer_receipt(outer,240,ROOT/'driver.py',{'--output':run,'--plan-sha256':args.plan_sha256,
        '--kernel-sha256':KERNEL_SHA,'--driver-sha256':args.driver_sha256})
    need(candidate['runtime']['numpy']==np.__version__ and candidate['runtime']['scipy']==scipy.__version__,'Same host NumPy/SciPy arithmetic versions')
    need(candidate['source_sha256']==source.STOCK_SHA and candidate['shared_pins']==source.SHARED_PINS and
         candidate['sequence_sha256']==source.SEQ_SHA and candidate['plan_sha256']==args.plan_sha256 and
         candidate['driver_sha256']==args.driver_sha256 and candidate['kernel_sha256']==KERNEL_SHA,'Candidate code/source bindings')
    need(candidate['reference_reads']==candidate['child_processes']==candidate['standalone_charge_check_invocations']==0 and
         candidate['performance_result'] is None and candidate['accepted_quality_claim'] is False and
         candidate['candidate_charges_drive_source_MD'] is False,'No duplicate check/reference/MD/performance claims')
    need(candidate['expected_steps']==source.STEPS and candidate['bootstrap_steps']==source.STEPS[:4] and
         candidate['evaluation_steps']==source.STEPS[4:],'Fixed twenty-frame roles')
    for key in ('wall_seconds','cpu_seconds'):need(0<=candidate[key]<=230 and candidate[key]<=outer[key]+1e-6,'Candidate resource '+key)
    for key in ('sampled_rss_bytes','sampled_output_bytes'):need(type(candidate[key]) is int and 0<=candidate[key]<=2*1024**3,'Candidate bounded '+key)
    intent=c.read(run/'intent.json')
    need(intent['status']=='STARTED' and intent['frames']==[] and intent['auxiliary_invocations_started']==intent['correction_invocations_started']==0,'Prospective zero-call intent')
    for key in ('plan_sha256','kernel_sha256','driver_sha256','source_sha256','sequence_sha256','shared_pins','reference_reads',
                'child_processes','standalone_charge_check_invocations','expected_steps','bootstrap_steps','evaluation_steps',
                'accepted_quality_claim','candidate_charges_drive_source_MD','seed_copy_scope','history_scope'):
        need(intent[key]==candidate[key],'Intent identity '+key)
    if candidate['status']!='COMPLETE_AUXILIARY_SEEDED_SEQUENCE':
        raise source.UnsupportedPartialAudit('Only twenty complete source pairs and corrections supported; partial outcome preserved without numerical success proof')
    need(candidate['auxiliary_invocations_started']==40 and candidate['correction_invocations_started']==20 and
         candidate['uncompleted_steps']==[] and [f['step'] for f in candidate['frames']]==source.STEPS and
         all(f['status']=='ONLINE_CANDIDATE_RETURNED' and f['partial_costs_not_certified'] is False for f in candidate['frames']),
         'Complete invocation coverage and cost status')
    need({p.name for p in run.iterdir()}=={'intent.json','result.json',*[f'frame-{s}' for s in source.STEPS]},'Closed candidate tree')
    prep=c.read(source.INPUTS/'result.json',source.PREP_SHA)
    need(prep['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and [f['step'] for f in prep['frames']]==source.STEPS and
         prep['solver_sequence_sha256']==source.SEQ_SHA and prep['counts']=={k:20*v for k,v in source.REF_COUNTS.items()},'Qualified preparation')
    seq=c.read(source.INPUTS/'solver-sequence.json',source.SEQ_SHA)
    need(seq==dict(schema='temporal-previous-charge-inputs-v1',frames=[dict(step=f['step'],manifest_sha256=f['manifest_sha256']) for f in prep['frames']]),'Exact isolated sequence')
    save(args.output/'intent.json',dict(candidate=args.candidate_sha256,candidate_outer=args.candidate_outer_sha256,
        auditor=selfpins,preparation=source.PREP_SHA,sequence=source.SEQ_SHA,candidate_calls=0,reference_solves=0,
        audit_H_scope='Saved auxiliary products + correction updates/checkpoints + canonical checkpoint quality +4 reference and1 raw-seed product/frame'))
    sh=np.zeros((4,3000),F);th=np.zeros_like(sh);frames=[];records=[];audit_H=Counter();first_invalid=None
    for item,brief in zip(prep['frames'],candidate['frames']):
        guard();step=item['step'];path=run/f'frame-{step}'
        need({p.name for p in path.iterdir()}=={'result.json','incoming.npz','s.npz','t.npz','seed.npz','correction','history-after.npz'},'Closed frame with no standalone check')
        rec=c.read(path/'result.json',brief['result_sha256'])
        need(rec['step']==step and rec['case_id']==f'R1_{step}' and rec['phase']==('bootstrap' if step<=1000 else 'evaluation') and
             rec['status']=='ONLINE_CANDIDATE_RETURNED' and rec['failure_stage'] is None and rec['history_committed'] is True and
             rec['active_rhs']=='t' and set(rec['auxiliary'])=={'s','t'} and
             rec['own_history_steps']==list(range(max(997,step-4),step))[::-1],'Frame/source-history contract')
        for key in ('step','status','auxiliary','correction','extra_counts'):need(brief[key]==rec[key],'Top/per-frame '+key)
        need(not rec.get('partial_costs_not_certified',False),'Complete frame cost ledger')
        H,z,m,refs=source.load_frame(c,item);n=H.shape[0]
        need(rec['bundle_sha256']==item['manifest_sha256'] and rec['bundle_manifest']==m,'Candidate isolated input identity')
        ref_report=source.saved_equations(H,z['chi'],refs,guard);audit_H['reference_equation_H64']+=4
        c.bind(path/'incoming.npz',rec['incoming_sha256']);incoming=archive(path/'incoming.npz',{'sh','th','s0','t0'})
        source.same(incoming['sh'],sh,'Own committed raw s history');source.same(incoming['th'],th,'Own committed raw t history')
        s0,t0=source.predict(sh,th);source.same(incoming['s0'],s0,'Source s predictor');source.same(incoming['t0'],t0,'Source t predictor')
        endpoints={};auxreports={}
        for label,b,x0 in [('s',np.negative(z['chi'],dtype=F),s0),('t',np.full(n,-1,F),t0)]:
            ar=rec['auxiliary'][label];need(ar['status']=='SOURCE_TARGET','Source auxiliary target')
            c.bind(path/(label+'.npz'),ar['vectors_sha256']);a=archive(path/(label+'.npz'),source.TRACE_KEYS)
            auxreports[label]=source.audit_auxiliary(H,b,z['B'],x0,a,ar,guard)
            endpoints[label]=a['x'][-1].copy();audit_H['auxiliary_trace_CSR_H32']+=auxreports[label]['audit_trace_H_products']
        c.bind(path/'seed.npz',rec['seed_sha256']);seed=archive(path/'seed.npz',{'qraw','u','sum_s','sum_t'})
        raw=audit_seed(endpoints['s'],endpoints['t'],seed);rawsha=hashlib.sha256(raw.tobytes()).hexdigest()
        need(rec['raw_seed_bits_sha256']==rawsha,'Raw seed byte digest')
        cp=path/'correction';need({p.name for p in cp.iterdir()}=={'result.json','vectors.npz'},'Closed correction')
        corr=c.read(cp/'result.json',rec['correction']['result_sha256'])
        need(corr['step']==step and corr['case_id']==f'R1_{step}' and corr['seed_sha256']==rec['seed_sha256'] and
             corr['initial_charge_sha256']==rawsha and corr['status']==rec['correction']['status'] and
             corr['counts']==rec['correction']['counts'],'Correction/seed identity')
        c.bind(cp/'vectors.npz',corr['vectors_sha256']);a=archive(cp/'vectors.npz',set(corr['array_inventory']))
        corrected=correction_check(H,z,raw,a,corr,refs['q_kkt'],guard)
        audit_H['correction_trace_CSR_H32']+=corrected['audit_krylov_H_applications']
        audit_H['correction_checkpoint_Kahan_H32']+=corrected['audit_kahan_H_equivalents']
        audit_H['correction_checkpoint_quality_H64']+=corrected['audit_canonical_H_products']
        guard();raw_quality=trace.true_quality(H,z['chi'],raw,refs['q_kkt']);audit_H['raw_seed_quality_H64']+=1
        source.counters(rec['extra_counts'],expected_extra(n,step),'Whole pipeline extra work')
        for j in range(3,0,-1):sh[j]=sh[j-1];th[j]=th[j-1]
        sh[0]=endpoints['s'];th[0]=endpoints['t']
        c.bind(path/'history-after.npz',rec['history_after_sha256']);after=archive(path/'history-after.npz',{'sh','th'})
        source.same(after['sh'],sh,'Raw solved s committed after online correction');source.same(after['th'],th,'Raw solved t committed after online correction')
        quality_pass=corrected['endpoint_quality']['joint_pass']
        if not quality_pass and first_invalid is None:first_invalid=step
        frame=dict(step=step,auxiliary=auxreports,correction=corrected,reference_equations=ref_report,
            raw_seed_quality=raw_quality,initial_checkpoint_quality=corrected['checkpoint_quality'][0],
            endpoint_quality=corrected['endpoint_quality'],pointwise_joint_pass=quality_pass,
            dependent_sequence_valid=first_invalid is None,false_online_acceptance=not quality_pass,
            raw_seed_handoff_bit_exact=True,raw_auxiliary_histories_verified=True)
        frames.append(frame);records.append(rec);save(args.output/f'frame-{step}.json',frame)
    costs=aggregate(records);need(candidate['aggregate']==costs,'Whole pipeline independent aggregate')
    groups={}
    for name,selected in [('all',frames),('bootstrap',frames[:4]),('evaluation',frames[4:])]:
        cc=costs[name];ac=cc['auxiliary'];pc=cc['correction'];ex=cc['extra']
        groups[name]=dict(candidate_counts=cc,source_auxiliary_H=ac['source_returned_matvecs'],
            correction_H=pc.get('H32_krylov',0)+pc['H32_checkpoint'],
            total_candidate_H=ac['source_returned_matvecs']+pc.get('H32_krylov',0)+pc['H32_checkpoint'],
            total_logical_reductions=ac['logical_sum_reductions']+pc['global_scalar_reductions_fp32']+ex['reconstruction_reductions'],
            pointwise_joint_passes=sum(f['pointwise_joint_pass'] for f in selected),
            dependent_valid_frames=sum(f['dependent_sequence_valid'] for f in selected),
            raw_seed_passes=sum(f['raw_seed_quality']['joint_pass'] for f in selected),
            initial_checkpoint_acceptances=sum(f['correction']['initial_checkpoint_accepted'] for f in selected),
            correction_updates=[f['correction']['updates'] for f in selected],
            false_online_acceptances=sum(f['false_online_acceptance'] for f in selected))
    c.postcheck(guard)
    return dict(status='PASS_INDEPENDENT_AUXILIARY_SEEDED_PROJECTION_AUDIT',audit_correctness_pass=True,
        scientific_sequence_quality_pass=first_invalid is None,first_invalid_quality_step=first_invalid,frames=frames,groups=groups,
        audit_H_products=dict(audit_H),audit_H_total=sum(audit_H.values()),auditor=selfpins,inputs=c.files,
        candidate_imports=0,candidate_or_reference_solves=0,
        limitations=['All source auxiliary work and correction work paid, with no separate source charge check.',
            'Raw auxiliary histories, not corrected charge, seed subsequent frames.',
            'Host FP32 algebraic feasibility on one prescribed sequence; no chemical validity, native latency or novelty claim.',
            'Quality failures invalidate dependent comparisons but do not invalidate a correct saved-trace audit.'])

def main():
    p=argparse.ArgumentParser()
    for name in ('candidate','candidate-outer','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('candidate','candidate-outer','plan','kernel','driver','audit','audit-plan'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--allowance',type=float,default=230)
    args=p.parse_args();args.output.mkdir(exist_ok=False);guard=Guard(args.output,args.allowance)
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):result=perform(args,guard)
        rc=0
    except BaseException as exc:
        result=dict(status='UNSUPPORTED_PARTIAL_EVIDENCE' if isinstance(exc,source.UnsupportedPartialAudit) else 'FAIL_INDEPENDENT_AUDIT',
            audit_correctness_pass=False,scientific_sequence_quality_pass=False,error=repr(exc),traceback=traceback.format_exc());rc=2
    result['resources']=guard.report();result['runtime']=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__)
    save(args.output/'result.json',result)
    try:guard.last=-math.inf;guard()
    except BaseException as exc:save(args.output/'final_resource_failure.json',dict(error=repr(exc)));return 2
    return rc

if __name__=='__main__':raise SystemExit(main())
