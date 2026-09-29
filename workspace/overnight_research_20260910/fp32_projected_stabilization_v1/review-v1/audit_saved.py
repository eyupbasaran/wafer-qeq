"""Independent frozen maintenance/restart trace audit; never runs a solver."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from collections import Counter
import importlib.util
import json
import math
from pathlib import Path
import numpy as np
from scipy.sparse import load_npz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SHARED=ROOT.parent/'fp32_projected_stability_v1'

def main():
    helperpath=SHARED/'review-v1/audit_saved.py'
    import hashlib
    def sha(path):
        h=hashlib.sha256()
        with Path(path).open('rb') as f:
            for b in iter(lambda:f.read(1048576),b''):h.update(b)
        return h.hexdigest()
    def require(ok,msg):
        if not bool(ok):raise ValueError(msg)
    require(sha(helperpath)=='7e59a49eeed0f046c8f96f3e84a898ac0cd7d99421c27b7d0ac99fd4feb072a5','Independent prior helper')
    spec=importlib.util.spec_from_file_location('stable_audit_independent_primitives',helperpath)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    equal,base,center=helper.bit_equal,helper.base_action,helper.center64
    require(sha(SHARED/'review-v1/result.json')=='32cac97dabbbe0024cfe352268fdceb9c5e027f6ccbfbf82c0126ac496ad9d70','Prior source/preconditioner/reference audit')
    prior=json.loads((SHARED/'review-v1/result.json').read_text())
    for path,pin in prior['pins'].items():require(sha(path)==pin,'Shared immutable source')
    pins={ROOT/'stabilize.py':'c99f0169d5852b356b63d91e2b2a59386fb6aeade3fa0fe948e270699d17efa8',
          ROOT/'PLAN.md':'6dc3ff98b1123ea43a2bc634ec7dc7604ba29e3084dab69e1ec59582263e3e56',
          ROOT/'evidence-v1/batch.json':'fe1226cbfd21a9a943bcdf1073ef9687823bb4ee91012aa07ddc6bf9bdb34522'}
    for p,s in pins.items():require(sha(p)==s,'Frozen batch/source/plan')
    H=load_npz(SHARED/'preparation-v1/h32_csr.npz').tocsr();A=H.astype('f8')
    with np.load(SHARED/'preparation-v1/arrays.npz',allow_pickle=False) as z:prep=dict(z)
    chi=prep['chi32'];den64=float(np.linalg.norm(center(chi)))
    batch=json.loads((ROOT/'evidence-v1/batch.json').read_text())
    require(batch['status']=='FIXED_12_CASE_BATCH_COMPLETE' and len(batch['cases'])==12,'Exact completed batch')
    expected_names=[f'{p}_{m}_eta{t}' for p in ('jacobi','strength6') for m in ('M','R32','R64') for t in ('1em06','1em08')]
    require(batch['case_sequence']==expected_names and [x['name'] for x in batch['cases']]==expected_names,'Prespecified order')
    require(batch['maxiter']==500 and batch['case_timeout_seconds']==120 and batch['batch_timeout_seconds']==900,'Fixed caps')
    def total(v):return np.sum(np.ascontiguousarray(v,dtype='f4'),dtype='f4')
    def mul(a,b):return np.multiply(a,b,dtype='f4')
    def add(a,b):return np.add(a,b,dtype='f4')
    def sub(a,b):return np.subtract(a,b,dtype='f4')
    def neg(a):return np.negative(a,dtype='f4')
    def div(a,b):return np.divide(np.float32(a),np.float32(b),dtype='f4')
    def dot(a,b):return total(mul(a,b))
    def norm(a):return np.sqrt(dot(a,a),dtype='f4')
    def P(v,n=1):
        for _ in range(n):v=sub(v,div(total(v),len(v)))
        return v
    def neutrality(v):
        v=v.astype('f8');s=math.fsum(v);l1=math.fsum(np.abs(v))
        return dict(sum=s,sum_abs=abs(s),l1=l1,scaled=abs(s)/l1 if l1 else 0.)
    def metrics(q,raw,g):
        neutral=neutrality(q);err=q.astype('f8')-prep['q_reference_h32']
        return dict(true_eta=float(np.linalg.norm(g)/den64),charge_sum_abs=neutral['sum_abs'],
                    charge_sum_scaled_l1=neutral['scaled'],charge_l1=neutral['l1'],
                    charge_error_max_abs=float(np.max(np.abs(err))),charge_error_rms=float(np.sqrt(np.mean(err*err))),
                    charge_error_vs_h64_reference_max_abs=float(np.max(np.abs(q.astype('f8')-prep['q_reference_h64']))))
    cases=[];checkpoints=[];status_counts=Counter();audit_H=Counter()
    for entry in batch['cases']:
        folder=ROOT/'evidence-v1'/entry['name']
        require(sha(folder/'result.json')==entry['result_sha256'],'Case record hash')
        rec=json.loads((folder/'result.json').read_text())
        require(sha(folder/'vectors.npz')==rec['vectors_sha256'],'Actual trace hash')
        require(rec['source_sha256']==pins[ROOT/'stabilize.py'] and rec['plan_sha256']==pins[ROOT/'PLAN.md'],'Per-case ancestry')
        with np.load(folder/'vectors.npz',allow_pickle=False) as z:v=dict(z)
        kind,policy,tol=rec['preconditioner'],rec['policy'],rec['eta_target'];k=rec['updates'];counts=Counter()
        B=prep['B_'+kind];w=prep['w_'+kind];perm=prep['identity' if kind=='jacobi' else 'strength6_permutation']
        def inc(key,n=1):counts[key]+=n
        def csum32(p,n=1):inc('sum32_'+p,n);inc('global_scalar_reductions_fp32',n)
        def csum64(p,n=1):inc('sum64_'+p,n);inc('global_scalar_reductions_fp64',n)
        def cdot(p,n=1):inc('dot32_'+p,n);inc('vector32_multiply_dot_products',n);csum32(p,n)
        def cproj(p,n):
            inc('projection32_'+p,n);csum32('projection_'+p,n)
            inc('division32_projection_'+p,n);inc('vector32_subtract_projection_'+p,n)
        def cprec():
            inc('base_inverse_actions');inc('base_inverse_vector32_multiplications',1 if B.ndim==1 else 6)
            inc('base_inverse_vector32_additions',0 if B.ndim==1 else 6)
            csum32('constraint');inc('division32_constraint');inc('vector32_multiply_constraint');inc('vector32_subtract_constraint')
            cdot('rho');inc('constrained_inverse_actions')
        def ccertificate():
            cproj('charge_checkpoint',2);inc('H64_certificate');inc('vector64_add_certificate');inc('projection64_certificate')
            inc('division64_certificate',3);inc('vector64_subtract_certificate');csum64('projection_certificate')
            inc('norm64_certificate');inc('global_scalar_reductions_fp64')
            csum64('certificate_charge');csum64('certificate_abs')
            inc('audit_reference_max_reductions',2);inc('audit_reference_rms_reductions')
            for p in ('checkpoint_r_audit','checkpoint_p_audit'):
                csum64(p+'_charge');csum64(p+'_abs');inc('division64_'+p)
        def verify_counter(observed,label):
            require(dict(counts)==observed,label+':'+str({key:(counts.get(key),observed.get(key)) for key in set(counts)|set(observed) if counts.get(key)!=observed.get(key)}))
        inc('projection64_setup');inc('division64_setup');inc('vector64_subtract_setup');csum64('projection_setup')
        inc('norm64_setup');inc('global_scalar_reductions_fp64')
        cproj('initial',2);inc('vector32_negate_initial');cdot('recursive_denominator');inc('sqrt32_recursive_denominator');csum32('constraint_setup')
        initial=neg(P(chi,2));den=norm(initial);d=total(w)
        equal(v['initial_r'][0],initial,'Initial maintained residual');equal(v['denominator'],np.asarray(den),'FP32 denominator');equal(v['d'],np.asarray(d),'Fixed d32')
        require(np.isfinite(den) and den>0 and d>0,'Finite positive setup')
        for name in ('step_q_before','step_r_before','step_p_candidate','step_p','step_Hp','step_PHp','step_q_after','step_r_after'):
            require(v[name].shape==(k,3000) and v[name].dtype==np.dtype('f4'),'Complete step vectors:'+name)
        require(len(rec['steps'])==k and all(s['completed'] for s in rec['steps']),'Every attempted source step completed')
        require(len(rec['preconditioner_events'])==len(v['prec_r'])==k,'Exactly one preconditioner per initial/nonterminal step')
        pi=0;ci=0;ri=0;bi=0
        def verify_prec(r,origin,step):
            nonlocal pi
            require(rec['preconditioner_events'][pi]==dict(origin=origin,step=step),'Preconditioner event provenance')
            equal(v['prec_r'][pi],r,'Preconditioner actual residual')
            y=base(B,perm,r);z=sub(y,mul(w,div(total(y),d)));rho=dot(r,z)
            equal(v['prec_y'][pi],y,'Unchanged B32 action');equal(v['prec_z'][pi],z,'Unchanged Cc action')
            equal(v['prec_rho'][pi],np.asarray(rho),'Actual rho');require(np.isfinite(rho) and rho>0 and np.isfinite(z).all(),'Strict rho gate')
            cprec();pi+=1
            return z,rho
        z,rho=verify_prec(initial,'INITIAL',0)
        equal(v['step_q_before'][0],np.zeros(3000,dtype='f4'),'Zero q start')
        equal(v['step_r_before'][0],initial,'Zero-start residual')
        equal(v['step_p_candidate'][0],z,'Initial candidate direction')
        equal(v['step_rho'][0],np.asarray(rho),'Initial rho')
        for i in range(k):
            step=i+1;s=rec['steps'][i];require(s['step']==step,'Consecutive global update number')
            p=P(v['step_p_candidate'][i],2);equal(v['step_p'][i],p,'Exactly P2(p) before H')
            hp=H@p;audit_H['H32_saved_direction']+=1;equal(v['step_Hp'][i],hp,'Saved H32*p')
            php=dot(p,hp);pv=P(hp);pvp=dot(p,pv)
            equal(v['step_pHp'][i],np.asarray(php),'pHp');equal(v['step_PHp'][i],pv,'One P(Hp) only')
            equal(v['step_pPHp'][i],np.asarray(pvp),'pPHp');require(php>0 and pvp>0 and np.isfinite(php) and np.isfinite(pvp),'Both strict curvature gates')
            alpha=div(v['step_rho'][i],pvp);equal(v['step_alpha'][i],np.asarray(alpha),'Alpha32')
            q=add(v['step_q_before'][i],mul(alpha,p));r=P(sub(v['step_r_before'][i],mul(alpha,pv)),2)
            equal(v['step_q_after'][i],q,'Unprojected q update');equal(v['step_r_after'][i],r,'Exactly P2(r) update')
            eta=div(norm(r),den);equal(v['step_recursive_eta'][i],np.asarray(eta),'Recursive ratio32')
            cproj('search',2);inc('H32_krylov');cdot('pHp');cproj('operator',1);cdot('pPHp');inc('division32_alpha')
            inc('vector32_multiply_q_update');inc('vector32_add_q_update');inc('vector32_multiply_r_update');inc('vector32_subtract_r_update')
            cproj('residual',2);inc('completed_updates');cdot('recursive_norm');inc('sqrt32_recursive_norm');inc('division32_recursive_ratio')
            why=[]
            if policy!='M' and step%16==0:why.append('PERIOD16')
            if eta<=tol:why.append('RECURSIVE_CANDIDATE')
            if step==500:why.append('CAP')
            if why:
                cp=rec['checkpoints'][ci];require(cp['step']==step and cp['reasons']==why and cp['recursive_eta']==float(eta),'Prospective coalesced checkpoint trigger')
                verify_counter(cp['counts_before'],'Precheckpoint exact primitive ledger')
                equal(v['checkpoint_q_before'][ci],q,'Checkpoint q_before');equal(v['checkpoint_r_before'][ci],r,'Checkpoint r_before')
                qa=P(q,2);equal(v['checkpoint_q_after'][ci],qa,'Checkpoint actual P2(q)')
                raw=A@qa.astype('f8')+chi.astype('f8');g=center(raw);audit_H['H64_checkpoint_after']+=1
                equal(v['checkpoint_raw64'][ci],raw,'Checkpoint raw gradient');equal(v['checkpoint_g64'][ci],g,'Centered canonical gradient')
                m=metrics(qa,raw,g)
                for key,value in m.items():require(cp[key]==value,'Canonical checkpoint metric:'+key)
                stat=m['true_eta']<=tol;neutral=m['charge_sum_scaled_l1']<=2**-24;joint=stat and neutral
                require(cp['stationarity_pass']==stat and cp['neutrality_pass']==neutral and cp['joint_pass']==joint,'Same joint gate all policies')
                require(cp['r_neutrality']==neutrality(r) and cp['p_neutrality']==neutrality(p),'Checkpoint input diagnostics')
                ccertificate();verify_counter(cp['counts_after_certificate'],'Certificate and audit exact primitive ledger')
                # Separate audit-only source product at unmodified precheckpoint q.
                before_raw=A@q.astype('f8')+chi.astype('f8');before_g=center(before_raw);audit_H['H64_checkpoint_before_audit_only']+=1
                gap=r.astype('f8')+before_g
                checkpoints.append(dict(case=entry['name'],step=step,reasons=why,joint_pass=joint,
                    true_eta_before=float(np.linalg.norm(before_g)/den64),true_eta_after=m['true_eta'],recursive_eta=float(eta),
                    precheckpoint_residual_gap_relative=float(np.linalg.norm(gap)/den64),
                    precheckpoint_residual_gap_max_abs=float(np.max(np.abs(gap))),
                    q_projection_max_abs=float(np.max(np.abs(qa.astype('f8')-q.astype('f8')))),
                    charge_sum_abs=m['charge_sum_abs'],scaled_charge_sum=m['charge_sum_scaled_l1']))
                if joint or policy=='M' or step==500:
                    require(i==k-1 and not cp['restart'],'First qualifying/terminal checkpoint stops')
                    expected_status='VERIFIED_JOINT_NUMERICAL_TARGET' if joint else 'ITERATION_CAP' if step==500 else 'MAINTAINED_CANDIDATE_TRUE_CHECK_FAIL'
                    require(rec['status']==expected_status and s['transition']==('RETURN_VERIFIED' if joint else 'RETURN_FAILED_CHECK'),'Honest terminal classification')
                    equal(v['last_q'],qa,'Returned actual final q');equal(v['endpoint_g'],g,'Returned endpoint gradient');equal(v['endpoint_raw'],raw,'Returned endpoint raw gradient')
                    require(rec['endpoint']==m,'Returned metrics')
                else:
                    require(cp['restart'] and s['transition']=='RESTART','Required checkpoint restart')
                    if policy=='R32':
                        fresh=add(H@qa,chi);audit_H['H32_checkpoint_replacement']+=1
                        equal(v['replacement_g32'][ri],fresh,'Extra H32*q replacement gradient')
                        fresh_r=neg(P(fresh,2));inc('H32_replacement');inc('vector32_add_replacement_gradient')
                        cproj('replacement',2);inc('vector32_negate_replacement')
                    else:
                        require(policy=='R64','Known policy');fresh_r=P(np.asarray(-g,dtype='f4'),2)
                        inc('vector64_negate_replacement');inc('vector64_to32_replacement');cproj('replacement',2)
                    equal(v['replacement_r32'][ri],fresh_r,'Actual replacement residual');ri+=1
                    inc('residual_replacements');inc('restarts');z,newrho=verify_prec(fresh_r,'RESTART',step)
                    verify_counter(cp['counts_after_restart'],'Restart exact primitive ledger')
                    require(i+1<k,'Restart has a following step')
                    equal(v['step_q_before'][i+1],qa,'Next step uses postprojection q')
                    equal(v['step_r_before'][i+1],fresh_r,'Never reuse old residual after changing q')
                    equal(v['step_p_candidate'][i+1],z,'Restart discards old direction and beta')
                    equal(v['step_rho'][i+1],np.asarray(newrho),'Restart rho')
                ci+=1
            else:
                require(i+1<k and s['transition']=='BETA','Noncheckpoint continues exactly once')
                z,newrho=verify_prec(r,'RECURRENCE',step);beta=div(newrho,v['step_rho'][i])
                require(int(v['ordinary_beta_step'][bi])==step,'Beta only at ordinary step')
                equal(v['ordinary_beta'][bi],np.asarray(beta),'Ordinary beta32');bi+=1
                nextp=add(z,mul(beta,p));inc('division32_beta');inc('vector32_multiply_p_update');inc('vector32_add_p_update')
                equal(v['step_p_candidate'][i+1],nextp,'Beta uses same projected search direction')
                equal(v['step_q_before'][i+1],q,'No hidden q projection between checkpoints')
                equal(v['step_r_before'][i+1],r,'Maintained recursive residual')
                equal(v['step_rho'][i+1],np.asarray(newrho),'Ordinary next rho')
        require(ci==len(rec['checkpoints'])==len(v['checkpoint_q_before'])==len(v['checkpoint_q_after']),'All checkpoint arrays/records')
        require(pi==len(rec['preconditioner_events']) and bi==len(v['ordinary_beta'])==len(v['ordinary_beta_step']),'All preconditioners/betas')
        require(ri==len(v.get('replacement_r32',[])) and (policy!='R32' or ri==len(v.get('replacement_g32',[]))),'All replacement arrays')
        verify_counter(rec['counts'],'Complete actual operation ledger')
        require(rec['status']==entry['status'] and rec['stop']['status']==rec['status'],'Batch keeps failure status')
        require(rec['performance_result'] is None and rec['host_certification_required'] is True,'No device performance claim')
        status_counts[rec['status']]+=1
        cases.append(dict(name=entry['name'],status=rec['status'],updates=k,checkpoints=ci,restarts=ri,
                          H32_krylov=counts['H32_krylov'],H32_replacement=counts['H32_replacement'],H64_certificate=counts['H64_certificate'],
                          fp32_scalar_reductions=counts['global_scalar_reductions_fp32'],fp64_scalar_reductions=counts['global_scalar_reductions_fp64'],
                          endpoint=rec['endpoint'],case_result_sha256=sha(folder/'result.json'),vectors_sha256=sha(folder/'vectors.npz')))
    require(len(checkpoints)==261,'All261 checkpoints')
    require(dict(status_counts)=={'MAINTAINED_CANDIDATE_TRUE_CHECK_FAIL':4,'VERIFIED_JOINT_NUMERICAL_TARGET':4,'ITERATION_CAP':4},'Unchanged adverse status inventory')
    for p,pin in pins.items():require(sha(p)==pin,'Immutable post-audit pins')
    result=dict(status='PASS_INDEPENDENT_STABILIZATION_SAVED_TRACE_AUDIT',cases=cases,status_counts=dict(status_counts),
                checkpoint_count=len(checkpoints),audit_only_H_products=dict(audit_H),
                all_checkpoint_neutrality_pass=all(c['scaled_charge_sum']<=2**-24 for c in checkpoints),
                maximum_precheckpoint_gap_relative=max(c['precheckpoint_residual_gap_relative'] for c in checkpoints),
                pins={str(p):s for p,s in pins.items()},script_sha256=sha(Path(__file__)),
                scope='Saved trace/checkpoint reconstruction only; no solver rerun. H32 and FP64 H32 products here are audit costs, not original operation counts or device performance.')
    with (HERE/'checkpoint-gaps.json').open('x') as f:json.dump(checkpoints,f,indent=2)
    result['checkpoint_gaps_sha256']=sha(HERE/'checkpoint-gaps.json')
    with (HERE/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
