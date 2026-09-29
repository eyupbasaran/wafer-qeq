"""Independent saved-array reductions and custody audit; zero new H products."""
import time
START=time.perf_counter()
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
P=HERE.parent/'r1_1000_policy_v1'
R=HERE.parent/'r1_1000_qeq_v1/reference'
F=np.float32
U=2.**-24
METHODS=('csr','pairwise','blocked','kahan_hq','kahan_gradient','rounded_f64_hq')
PINS={
 'csr':('71de0b8cd91fbef17b3f469c2fe8147132578f06b0e47141f771734fcfc7d001','92cf5b1119e9ebea60e16333a4804883a0f51749c6b28317c9ef9f54afa2cc8a','0cf16c5660effbcf5b312f419114806c8e145e942d401485a821c422532daa00',40),
 'pairwise':('4a9c07f31500b60d5e18fbdee24a945f2f96fe56b6b262b06a2cdb57621a2d8f','b8c8176b5ab7855da890fec1ae87437ee307ed2b9c49d8bc4b42b0b306aaef60','8e05dd02878e74d83ef4f17b38eaab7a9a7af9ee58365d6850fa9f6c32016603',7),
 'blocked':('00d6720deb5ad465a4fd0d38bf592d13839e1828b671e9d7c781832094c2a8b6','87fac227f53ebd6e21b61c9d0558652271d66a32ca17d1efe7085166c2619c73','7ab9d0cd1289523ec112576be1c1ccec0f429dd6e827c0230b8c356fd32e2516',7)}
RESULT='a105fa301356c1ef71d6e545db80f15f6336e1fe8efcc1a4acda1e80870308dc'
PLAN='f275cc002678557bbbaeec2b73456f32a616cc8599a1abf20225b83fe4551491'
PRODUCER='3fa978732d4547b90be9d79c18ba4d769c3ef53836bdb7a52d73555510a7b44f'
BUNDLE='2075f20d2e319856d97a676a228f39acbf4c258348b06b97add1f5bd147683b5'
REFERENCE='a1c382a15e23d73825af844ef17a5319402ebc11c663065342cbe8cbfff682b2'
REF_AUDIT='f920df78b2e22d5b504a74b2eb624cc4a1a9076ae6e7a8d9ff1f54532594522f'
ARRAYS='e7bcee0c62e58cbf75eaf9541edcafefdb0ae608d6d5de72a77e0f3f8fb1de19'

def need(ok,label):
    if not bool(ok):raise AssertionError(label)

def guard():need(time.perf_counter()-START<9 and time.process_time()<9,'Nine-second inner audit allowance')

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def bind(path,digest):
    need(Path(path).is_file() and not Path(path).is_symlink() and sha(path)==digest,'Input identity '+str(path))

def read(path,pin=None):
    if pin:bind(path,pin)
    return json.loads(Path(path).read_bytes())

def same(a,b,label):
    a,b=np.asarray(a),np.asarray(b)
    need(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),label)

def near(a,b,label):need(math.isclose(float(a),float(b),rel_tol=2e-14,abs_tol=1e-18),label)

def norm(v):return math.sqrt(math.fsum(float(x)*float(x) for x in v))

def center(v):return v-math.fsum(v)/len(v)

def online(g,q,den):
    v=g.copy()
    for _ in range(2):v=(v-F(np.sum(v,dtype=F)/F(v.size))).astype(F)
    fresh=-v
    eta=F(np.sqrt(np.sum((fresh*fresh).astype(F),dtype=F))/den)
    total=F(np.sum(q,dtype=F));l1=F(np.sum(np.abs(q),dtype=F))
    xi=F(abs(total)/l1) if l1 else F(0)
    return fresh,eta,total,l1,xi,bool(eta<=F(5e-7) and xi<=F(U))

def concentration(v):
    energies=sorted((float(x)*float(x) for x in v),reverse=True)
    total=math.fsum(energies)
    return {str(p):math.fsum(energies[:max(1,math.ceil(len(v)*p/100))])/total if total else 0.
            for p in (1,5,10,25)}

def audit():
    need(all(os.environ.get(k)=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS')),'Single thread')
    result=read(HERE/'evidence-v1/result.json',RESULT)
    bind(HERE/'PLAN.md',PLAN);bind(HERE/'diagnose.py',PRODUCER)
    bind(HERE/'evidence-v1/arrays.npz',ARRAYS)
    need(result['status']=='PASS_COUNTERFACTUAL_DIAGNOSTIC' and result['plan_sha256']==PLAN and
         result['script_sha256']==PRODUCER and result['arrays_sha256']==ARRAYS,'Diagnostic identity/status')
    outer=read(HERE/'run-v1/result.json')
    need(outer['passed'] is True and outer['processes']==1 and outer['known_terminated'] is True and
         outer['returncode']==0 and outer['failure'] is None,'One clean producer child')
    need(outer['command'][1]=='-B' and Path(outer['command'][2]).resolve()==(HERE/'diagnose.py').resolve() and
         outer['command'][-2:]==['--plan-sha256',PLAN],'Bound producer command')
    need(result['wall_seconds']<=outer['wall_seconds']<=120 and result['cpu_seconds']<=outer['cpu_seconds']<=120,'Producer bound')
    for path,digest in result['inputs'].items():bind(path,digest)
    manifest=read(R/'evidence-v1/solver-only/manifest.json',BUNDLE)
    reference=read(R/'evidence-v1/result.json',REFERENCE)
    reference_audit=read(R/'review/actual-v1/result.json',REF_AUDIT)
    need(reference_audit['status']=='PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE' and
         reference_audit['result_sha256']==REFERENCE,'Qualified reference')
    for rel,spec in reference['outputs'].items():
        bind(R/'evidence-v1'/rel,spec['sha256'])
        need((R/'evidence-v1'/rel).stat().st_size==spec['bytes'],'Reference bytes')
    for name,pin in manifest['files'].items():bind(R/'evidence-v1/solver-only'/name,pin)
    with np.load(R/'evidence-v1/solver-only/solver-inputs.npz',allow_pickle=False) as z:chi=z['chi'].copy()
    with np.load(R/'evidence-v1/reference/reference-vectors.npz',allow_pickle=False) as z:qref=z['q_kkt'].copy()
    den64=norm(center(chi.astype(np.float64)))
    with np.load(HERE/'evidence-v1/arrays.npz',allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
    expected={'q','truth_gradient','truth_fresh'}|{m+'_'+f for m in METHODS for f in ('gradient','fresh')}
    need(set(a)==expected,'Exact15-array output ABI')
    for key,v in a.items():
        need(v.shape==(54,3000) and v.dtype==(np.float64 if key.startswith('truth_') else F) and np.isfinite(v).all(),'Raw shape/dtype/finite '+key)
    need(len(result['states'])==54 and set(result['summary'])==set(METHODS),'Complete state/method population')
    metrics={m:[] for m in METHODS};quality=[];accepted_rows=[];i=0;original_checks=0;quality_crosschecks=0
    for arm,(rp,vp,ap,count) in PINS.items():
        case=read(P/f'case-{arm}-v1/result.json',rp)
        bind(P/f'case-{arm}-v1/vectors.npz',vp)
        old=read(P/f'audit-{arm}-v1/result.json',ap)
        need(old['status']=='PASS_INDEPENDENT_POLICY_TRACE_AUDIT' and old['case_result_sha256']==rp and
             old['vectors_sha256']==vp and old['reference_result_sha256']==REFERENCE,'Prior independent case audit')
        with np.load(P/f'case-{arm}-v1/vectors.npz',allow_pickle=False) as z:
            saved={k:z[k].copy() for k in z.files if k.startswith('checkpoint_') and k!='checkpoint_block_partials'}
            den=z['denominator'].copy()
        need(len(case['checkpoints'])==len(saved['checkpoint_q_after'])==count,'Every original state retained')
        for j,cp in enumerate(case['checkpoints']):
            guard();row=result['states'][i];q=a['q'][i];g64=a['truth_gradient'][i]
            need(row['source_arm']==arm and row['checkpoint_index']==j and row['step']==cp['step'] and
                 row['original_online_candidate'] is cp['online_candidate'],'State order/metadata')
            same(q,saved['checkpoint_q_after'][j],'Exact original charge')
            f64=-center(g64);same(a['truth_fresh'][i],f64,'Saved FP64 projected truth')
            qe=float(np.max(np.abs(q.astype(np.float64)-qref)));eta=norm(f64)/den64
            total=math.fsum(q.astype(np.float64));l1=math.fsum(np.abs(q.astype(np.float64)));xi=abs(total)/l1 if l1 else 0.
            good=bool(eta<=1e-6 and qe<=1e-6 and xi<=U);quality.append(good)
            for key,val in [('true_eta',eta),('charge_error',qe),('charge_sum',total),('scaled_neutrality',xi)]:near(row[key],val,'Saved quality '+key)
            need(row['quality_pass'] is good,'Saved quality decision')
            prior=old['trace']['checkpoint_quality'][j]
            for key,val in [('eta_true',eta),('max_charge_error',qe),('charge_sum',total),('xi_true',xi)]:near(prior[key],val,'Prior independently evaluated H-based quality '+key)
            need(prior['joint_pass'] is good,'Prior quality decision');quality_crosschecks+=1
            if good:accepted_rows.append({'source_arm':arm,'step':cp['step'],'true_eta':eta,'charge_error':qe,
                'passes_stricter_true_eta_5e_7':bool(eta<=5e-7),'old_absolute_neutrality_pass':abs(total)<=1e-10})
            for method in METHODS:
                gradient=a[method+'_gradient'][i]
                fresh,e,s,l,x,decision=online(gradient,q,den)
                same(a[method+'_fresh'][i],fresh,'Independent FP32 projection '+method)
                values=row['methods'][method]
                near(values['eta_online'],e,'Online eta');need(values['decision'] is decision,'Online decision')
                gap=fresh.astype(np.float64)-f64;conc=concentration(gap)
                computed={'decision':decision,'gradient_gap_l2':norm(gradient.astype(np.float64)-g64),
                    'fresh_gap_l2':norm(gap),'fresh_gap_normalized':norm(gap)/den64,'concentration':conc}
                for key in ('gradient_gap_l2','fresh_gap_l2','fresh_gap_normalized'):near(values[key],computed[key],key)
                need(set(values['error_energy_top_percent'])==set(conc),'Concentration keys')
                for key,val in conc.items():near(values['error_energy_top_percent'][key],val,'Concentration '+key)
                metrics[method].append(computed)
                if method==arm:
                    same(gradient,saved['checkpoint_g32'][j],'Original gradient bits')
                    same(gradient,np.add(saved['checkpoint_Hq32'][j],chi,dtype=F),'Original Hq plus chi bits')
                    same(fresh,saved['checkpoint_r_fresh32'][j],'Original fresh bits')
                    for value,key in ((e,'eta32'),(s,'charge_sum32'),(l,'charge_l1_32'),(x,'xi32')):same(np.asarray(value),saved['checkpoint_'+key][j],'Original metric '+key)
                    need(decision is cp['online_candidate'],'Original decision');original_checks+=1
            i+=1
    need(i==original_checks==quality_crosschecks==54 and sum(quality)==result['source_quality_pass_states'],'All original and quality checks')
    rebuilt={}
    for method,data in metrics.items():
        rebuilt[method]={'states':54,'would_accept':sum(v['decision'] for v in data),
            'false_acceptance_at_saved_state':sum(v['decision'] and not q for v,q in zip(data,quality)),
            'would_reject_qualified_state':sum(not v['decision'] and q for v,q in zip(data,quality)),
            'fresh_gap_normalized_median':float(np.median([v['fresh_gap_normalized'] for v in data])),
            'fresh_gap_normalized_max':max(v['fresh_gap_normalized'] for v in data),
            'error_energy_top10_percent_median':float(np.median([v['concentration']['10'] for v in data]))}
        need(set(rebuilt[method])==set(result['summary'][method]),'Summary keys')
        for key,val in rebuilt[method].items():near(result['summary'][method][key],val,'Summary '+method+' '+key)
    expected_counts=dict(states=54,truth_FP64_H_products=54,absolute_product_FP64_H_products=54,
        csr_FP32_H_products=54,pairwise_FP32_H_products=54,blocked_FP32_H_products=54,
        kahan_FP32_product_passes=108,rounded_FP64_results_reused=54)
    need(result['counts']==expected_counts and result['original_states_bit_exact']==54,'Producer count ledger/source assertions')
    need(result['solver_runs']==result['reference_solves']==0,'No producer solves')
    for path,digest in result['inputs'].items():bind(path,digest)
    bind(HERE/'evidence-v1/result.json',RESULT);bind(HERE/'evidence-v1/arrays.npz',ARRAYS);guard()
    return {'status':'PASS_INDEPENDENT_SAVED_DIAGNOSTIC_AUDIT','result_sha256':RESULT,
        'arrays_sha256':ARRAYS,'raw_array_count':15,'states':54,'methods_per_state':6,
        'original_gradient_fresh_metric_bit_checks':original_checks,'prior_H_based_quality_crosschecks':quality_crosschecks,
        'source_quality_pass_states':sum(quality),'qualified_states_also_passing_strict_true_eta':sum(r['passes_stricter_true_eta_5e_7'] for r in accepted_rows),
        'qualified_state_details':accepted_rows,'summary':rebuilt,'audit_H_products':0,'audit_solver_runs':0,
        'audit_reference_solves':0,'input_hashes_verified':len(result['inputs']),
        'limitations':['Saved truth-gradient H products were not recomputed; scalar quality cross-matched to separately pinned prior H-based audits.',
            'The new Hq bit equality was asserted by the pinned producer; this audit independently checks original Hq+chi, saved gradients, fresh residuals and all online scalars.',
            'No recomputation of product proxies/range or Kahan/other Hq products; synthetic kernel review and producer custody support those fields.',
            'Offline eta1e-6 plus charge error1e-6 differs from online eta5e-7; eight rejected qualified states need not indicate residual-evaluation failure.',
            'Correlated saved states retain duplicates; no new trajectories, device timing, force or general certification claim.']}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir()
    try:result=audit()
    except Exception as exc:result={'status':'FAIL_INDEPENDENT_SAVED_DIAGNOSTIC_AUDIT','error':repr(exc),'traceback':traceback.format_exc()}
    result.update(auditor_sha256=sha(__file__),active_wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time())
    with (args.output/'result.json').open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result));raise SystemExit(0 if result['status']=='PASS_INDEPENDENT_SAVED_DIAGNOSTIC_AUDIT' else 2)
