"""Independent saved endpoint, history, scalar-gate and cost audit; never solve."""
import argparse,time,math
from decimal import Decimal
import numpy as np
from scipy import sparse
from common import *
import io_contract as io
from repair_audit import replay
OUT=None
checker=load('integration_independent_tree_audit',ROOT/'certified_neutrality_filter_20261001_v1/checker.py')
def exact(a,b,label):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)
def run(case,part,policy):
    global OUT
    need(policy in POLICIES,'Closed audit policy');OUT=HERE/policy/'evidence-v1'
    start=time.perf_counter();freeze=io.verify();info=io.index(case);n=info['n']
    need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','All timing science terminal before references')
    selected=info['frames'][part*10:(part+1)*10] if case=='water' else info['frames']
    need((case=='water' and part in (0,1) and len(selected)==10) or (case!='water' and part==0),'Closed disjoint part')
    out=HERE/f'audit-{policy}-{case}-p{part}-v1';out.mkdir();rows=[];sources={}
    def guard():need(time.perf_counter()-start<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Audit bound')
    def pin(path,expected=None):
        guard();h=sha(path);need(expected is None or h==expected,'Frozen saved evidence');sources[str(path)]=h
    a=load('matched_independent_original_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=guard
    for rep in range(REPEATS):
        cap=HERE/f'capture-{policy}-{case}-r{rep}/result.json';pin(cap);capture=read(cap);need(capture['passed'] and capture['known_terminated'],'Known terminal bounded shard')
        tp=OUT/f'{case}-r{rep}/terminal.json';pin(tp);term=read(tp);need(term['status']=='COMPLETE' and term['freeze_sha256']==freeze['identity'],'Complete exact source shard')
        shard=[]
        for entry in term['frames']:
            path=OUT/entry['result_path'];pin(path,entry['result_sha256']);r=read(path)
            pin(OUT/r['trace_path'],r['trace_sha256'])
            if r['factor_path']:pin(OUT/r['factor_path'],r['factor_sha256'])
            costs=r['components_seconds'];need(set(costs)==set(COMPONENTS),'Every disjoint paid component')
            need(r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'Recorded owned-object release')
            need(all(math.isfinite(v) and v>=0 for v in costs.values()),'Finite nonnegative costs')
            need(abs(sum(Decimal(str(v)) for v in costs.values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12'),'Decimal cost reconciliation')
            need(r['status']=='ONLINE_CANDIDATE_RETURNED' and r['updates']<=200 and r['total_H']<=400 and r['reference_reads']==0,'Frozen online limits')
            need(r['total_H']==r['stop']['H64']+r['counts']['H32_checkpoint'] and r['counts'].get('H32_krylov',0)==0,'Actual charged H count')
            shard.append(r);rows.append(r)
        need(sum(r['method_seconds']+r['evidence_seconds'] for r in shard)<=term['wall_seconds'],'Nonoverlapping cost accounting')
    keys=[(r['repeat'],r['arm'],r['step']) for r in rows]
    need(len(keys)==REPEATS*len(ARMS)*len(info['frames']) and set(keys)=={(r,a,f['step']) for r in range(REPEATS) for a in ARMS for f in info['frames']},'Complete case census')
    with np.load(INPUT_ROOT/'inputs-v1'/case/'geometry.npz',allow_pickle=False) as z:p=z['permutation'];inv=z['inverse']
    references=read(INPUT_ROOT/'references-v1'/case/'INDEX.json');by_ref={f['step']:f for f in references['frames']}
    need(sha(INPUT_ROOT/'references-v1'/case/'INDEX.json')==freeze['references'][f'matched_projected_controls_20261001_v1/references-v1/{case}/INDEX.json'],'Frozen reference index')
    endpoints=[];checkpoints=0;factor_cache={}
    for frame in selected:
        guard();H,chi_original=io.load_frame(frame,n);chi=chi_original[p];den=a.norm32(-a.p2(chi));rf=by_ref[frame['step']]
        rp=INPUT_ROOT/rf['path'];pin(rp,rf['sha256'])
        need(sha(rp)==freeze['references'][rp.relative_to(ROOT).as_posix()],'Frozen separate reference')
        with np.load(rp,allow_pickle=False) as z:reference=z['q_reference']
        rq=a.quality(H,chi_original.astype(np.float64),reference,reference);need(rq['eta']<1e-11 and rq['scaled_neutrality']<1e-11,'Reference in exact original equations')
        for r in rows:
            if r['step']!=frame['step']:continue
            guard();need(r['input_sha256']==frame['sha256'],'Same exact input')
            with np.load(OUT/r['trace_path'],allow_pickle=False) as t:
                q=t['final_q'];quality=a.quality(H,chi_original.astype(np.float64),q[inv].astype(np.float64),reference)
                exact(t['q_initial'],a.predictor(list(t['history_incoming']),n),'Independent cubic predictor')
                cq,hq,raw,cr=t['checkpoint_q'],t['checkpoint_Hq'],t['checkpoint_raw'],t['checkpoint_r']
                exact(q,cq[-1],'Returned checked charge');need(len(cq)==len(r['checkpoints'])==r['counts']['H32_checkpoint'],'Every H checkpoint paid')
                labels=[x['label'] for x in r['checkpoints']];direct=r['arm']=='direct-cholesky'
                base_label='direct_return' if direct else 'library_return'
                expected=['initial'] if len(labels)==1 else ['initial',base_label]+[base_label+'_lattice']*(len(labels)-2)
                need(labels==expected and 1<=len(labels)<=3,'Exact common bounded gate opportunities')
                need(r['neutrality_corrections']==max(0,len(labels)-2),'All extra corrections recorded')
                for j in range(2,len(labels)):
                    previous=r['checkpoints'][j-1]
                    need(not previous['accepted'] and previous['eta']<=float(np.float32(5e-7)) and (previous['xi']>2**-24 if policy=='legacy' else not r['neutrality_certificates'][previous['certificate_index']]['decision']['accepted']),'Only neutrality-only return failure can trigger correction')
                if not direct:
                    need(r['stop']['library_info'] in (None,0) and (len(labels)==1)==(r['stop']['library_info'] is None),'Successful library return or accepted initial')
                    cb=t['callback_kkt'] if r['arm']=='minres-kkt' else t['callback_q64'];need(len(cb)==r['updates'],'All callback updates')
                    if len(cb):exact(cb[-1],t['library_x'],'Returned final library iterate')
                for j,c in enumerate(r['checkpoints']):
                    exact(raw[j],np.add(hq[j],chi,dtype=np.float32),'Independent saved gradient')
                    exact(cr[j],-a.p2(raw[j]),'Independent projected residual')
                    eta=np.divide(a.norm32(cr[j]),den,dtype=np.float32) if den else a.norm32(cr[j])
                    charge=np.sum(cq[j],dtype=np.float32);l1=np.sum(np.abs(cq[j]),dtype=np.float32);xi=np.divide(abs(charge),l1,dtype=np.float32) if l1 else np.float32(0)
                    accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
                    need(float(eta)==c['eta'] and float(xi)==c['xi'] and float(charge)==c['charge'] and float(l1)==c['l1'],'Exact scalar gates')
                    need(accepted==c['legacy_accepted'] and c['neutrality_policy']==policy,'Preserved original rounded decision')
                    if policy=='certified' and eta<=np.float32(5e-7):
                        ix=c['certificate_index'];ce=r['neutrality_certificates'][ix];need(ce['checkpoint']==j,'Certificate checkpoint identity')
                        pre=f'cert_{j}_';decision=checker.check(cq[j],ce['decision'],{k[len(pre):]:t[k] for k in t.files if k.startswith(pre)})
                        accepted=bool(decision['accepted'])
                    else:need(c['certificate_index'] is None,'No unneeded certificate')
                    need(accepted==c['accepted'] and accepted==(j==len(cq)-1),'First accepted policy gate')
                    source=t['q_initial'] if j==0 else ((t['direct_q64'] if direct else t['library_x'][:n]).astype(np.float32) if j==1 else cq[j-1])
                    if j<2:exact(cq[j],a.p2(source),'Projection comes from returned iterate')
                    else:
                        need(len(r['neutrality_repair'])==1,'One common correction search')
                        repaired=replay(cq[j-1],r['neutrality_repair'][0],guard)
                        need(repaired is not None,'Independent prefix proposal exists')
                        exact(cq[j],repaired,'Exact independently reconstructed prefix')
                        for key,value in r['neutrality_repair'][0]['counts'].items():need(r['counts']['lattice_'+key]==value,'Every lattice operation paid')
                    checkpoints+=1
                need(len(r['neutrality_repair'])==max(0,len(labels)-2),'No hidden successful-run correction searches')
                expected_cert=[j for j,c in enumerate(r['checkpoints']) if policy=='certified' and c['eta']<=float(np.float32(5e-7))]
                need([c['checkpoint'] for c in r['neutrality_certificates']]==expected_cert,'All and only needed certificates')
                need(all(k.startswith(tuple(f'cert_{i}_' for i in expected_cert)) for k in t.files if k.startswith('cert_')),'No unaccounted certificate trace')
                if not direct:
                    startq=cq[0].astype(np.float64)
                    if r['arm']=='minres-kkt':startq=np.r_[startq,-float(np.mean(raw[0].astype(np.float64)))]
                    else:startq=startq-np.mean(startq,dtype=np.float64)
                    exact(t['x_initial'],startq,'Actual checked initial state')
                counts=r['inverse_calls'];is_f=r['arm']=='constrained-fsai';is_j=r['arm']=='constrained-jacobi'
                initializations=int(is_j or (is_f and frame['step']==info['frames'][0]['step']))
                need(r['inverse_initializations']==initializations,'Exact reuse initialization count')
                need((r['components_seconds']['constraint_setup']>0)==bool(initializations),'Constraint setup paid at exact scope')
                if is_f or is_j:
                    need(counts['C']==r['stop']['M_products'] and counts['B']==counts['C']+initializations,'Every B and C application charged')
                    need(counts['G']==counts['GT']==(counts['B'] if is_f else 0),'Every G and GT charged')
                    if is_f:
                        fp=r['factor_path']
                        if fp not in factor_cache:
                            with np.load(OUT/fp,allow_pickle=False) as g:
                                G=sparse.csr_matrix((g['G_data'],g['G_indices'],g['G_indptr']),shape=(n,n))
                                exact(g['G_data'],g['G64_data'].astype(np.float32),'Exact qualified factor cast')
                                need(G.has_canonical_format and (G.diagonal()>0).all() and sparse.triu(G,k=1).nnz==0,'Lower nonsingular G')
                                need(max(np.diff(G.indptr))<=32 and max(np.diff(G.T.tocsr().indptr))<=32,'Both degree32 bounds')
                            G64=G.astype(np.float64);w=G64.T.tocsr()@(G64@np.ones(n));factor_cache[fp]=(w,r['factor_sha256'])
                        w,fh=factor_cache[fp];need(fh==r['factor_sha256'],'Same factor reused')
                    else:w=1/H.diagonal()[p].astype(np.float64)
                    exact(t['constraint_w'],w,'Represented constrained inverse w')
                    need(float(t['constraint_den'][0])==float(np.sum(w,dtype=np.float64)),'Constrained inverse denominator')
                else:need(counts==dict(B=0,G=0,GT=0,C=0),'No hidden constrained factor work')
                endpoints.append(dict(case=case,repeat=r['repeat'],arm=r['arm'],step=r['step'],**quality))
    for rep in range(REPEATS):
        for arm in ARMS:
            factor_ids=set()
            for r in sorted((r for r in rows if r['repeat']==rep and r['arm']==arm),key=lambda r:r['step']):
                with np.load(OUT/r['trace_path'],allow_pickle=False) as t:
                    fixed=HERE/'starts-v1'/case/arm/f"frame-{r['step']}.npz";pin(fixed,freeze['files'][fixed.relative_to(ROOT).as_posix()])
                    with np.load(fixed,allow_pickle=False) as f:
                        exact(t['history_incoming'],f['history_incoming'],'Fixed common parent history')
                        exact(t['q_initial'],f['q_initial'],'Fixed common parent start')
                        need(r['history_steps']==f['history_steps'].tolist(),'Fixed history provenance')
                factor_ids.add((r['factor_path'],r['factor_sha256']))
                need((r['components_seconds']['factor_build']>0)==(arm=='constrained-fsai' and r['step']==info['frames'][0]['step']),'Once paid factor construction')
            need(len(factor_ids)==1,'One fixed factor or no factor per arm sequence')
    for path,pin_value in sources.items():need(sha(Path(path))==pin_value,'Unchanged saved evidence')
    guard();failed=[e for e in endpoints if not e['joint_pass']]
    save(out/'result.json',dict(status='PASS_ALL_SELECTED_ENDPOINTS' if not failed else 'FAIL_INDEPENDENT_ACCEPTANCE',case=case,part=part,policy=policy,
        selected_steps=[f['step'] for f in selected],count=len(endpoints),endpoints=endpoints,failed_endpoints=failed,checkpoint_arithmetic_checks=checkpoints,
        sources=sources,full_case_custody_history_cost_verified=True,all_checkpoint_H_replayed=False,full_library_recurrence_replayed=False,
        wall_seconds=time.perf_counter()-start,utc=datetime.now(timezone.utc).isoformat()))
    print('AUDITED',case,part,len(endpoints),'failed',len(failed),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('part',type=int,choices=[0,1]);p.add_argument('policy',choices=POLICIES);v=p.parse_args();run(v.case,v.part,v.policy)
