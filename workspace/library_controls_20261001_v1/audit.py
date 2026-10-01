"""Independent endpoint/original-equation and checkpoint arithmetic audit."""
import argparse,time,statistics
from datetime import datetime,timezone
from decimal import Decimal
import numpy as np
from common import *

def run(case):
    started=time.perf_counter();verify();rows=[];sources={};out=HERE/f'audit-{case}-v1';out.mkdir()
    def guard():need(time.perf_counter()-started<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Audit bounds')
    def pin(p,h=None):
        guard();v=sha(p);need(h is None or v==h,'Source identity');sources[str(p)]=v
    def exact(a,b,label):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)
    for rep in range(REPEATS):
        cap=HERE/f'capture-{case}-r{rep}'/'result.json';pin(cap);c=read(cap);need(c['passed'] and c['known_terminated'],'Known terminal child')
        terminal=OUT/f'{case}-r{rep}'/'terminal.json';pin(terminal);term=read(terminal)
        need(term['status']=='COMPLETE' and term['freeze_sha256']==sha(HERE/'FREEZE.json'),'Complete frozen shard')
        shard_rows=[]
        for entry in term['frames']:
            p=OUT/entry['result_path'];pin(p,entry['result_sha256']);r=read(p)
            pin(OUT/r['trace_path'],r['trace_sha256'])
            if r['factor_path']:pin(OUT/r['factor_path'],r['factor_sha256'])
            need(set(r['components_seconds'])==set(COMPONENTS),'Disjoint timing components')
            total=sum(Decimal(str(v)) for v in r['components_seconds'].values())
            need(abs(total-Decimal(str(r['method_seconds'])))<Decimal('1e-12') and all(v>=0 and np.isfinite(v) for v in r['components_seconds'].values()),'Exact timing ledger')
            need(r['status']=='ONLINE_CANDIDATE_RETURNED' and r['updates']<=200 and r['total_H']<=400 and r['reference_reads']==0,'Actual gates/caps')
            rows.append(r);shard_rows.append(r)
        need(sum(r['method_seconds']+r['evidence_seconds'] for r in shard_rows)<=term['wall_seconds'],'Orchestration accounting')
    info=case_info(case)
    expect={(case,rep,arm,step) for rep in range(REPEATS) for arm in ARMS for step in info['steps']}
    keys=[(r['case'],r['repeat'],r['arm'],r['step']) for r in rows]
    need(len(keys)==len(expect) and set(keys)==expect,'Closed endpoint census')
    a=load('independent_'+case,info['base']/'audit.py');a.guard=guard
    if case=='cho':a.REFERENCE_METADATA=read(info['base']/'reference-v1/result.json')
    with np.load(info['init'],allow_pickle=False) as z:inv=z['permutation_old_to_new'].copy();perm=z['permutation_new_to_old'].copy()
    endpoints=[];references=[];checkpoints=0
    for f in read(info['inputs']/'solver-sequence.json')['frames']:
        H,z,reference,rc=a.load_frame(f['step'],f['manifest_sha256']);references.append(rc)
        chi=z['chi'][perm];den=a.norm32(-a.p2(chi))
        for r in rows:
            if r['step']!=f['step']:continue
            guard()
            with np.load(OUT/r['trace_path'],allow_pickle=False) as t:
                q=t['final_q'];quality=a.quality(H,z['chi'].astype(np.float64),q[inv].astype(np.float64),reference)
                r['independent_joint_pass']=bool(quality['joint_pass'])
                exact(t['q_initial'],a.predictor(list(t['history_incoming']),info['n']),'Predictor arithmetic')
                iterative=r['arm']!='direct-cholesky';ispcg=r['arm'].endswith('pcg')
                if ispcg:
                    steps=[x['step' if ispcg else 'updates'] for x in r['checkpoints']]
                    need(steps==list(range(r['updates']+1)),'Exactly every iterative update gate')
                need(r['counts']['H32_checkpoint']==len(r['checkpoints']),'Every checkpoint H charged')
                if r['arm'] in ('minres-kkt','projected-cg'):
                    labels=[c['label'] for c in r['checkpoints']]
                    need(labels in (['initial'],['initial','library_return']),'Initial/return gate opportunities')
                    need(r['stop']['library_info'] in (None,0),'Successful library return')
                    need((labels==['initial'])==(r['stop']['library_info'] is None),'No hidden library invocation')
                    callbacks=t['callback_kkt'] if r['arm']=='minres-kkt' else t['callback_q64']
                    need(len(callbacks)==r['updates'],'All completed callback iterates')
                    if len(callbacks):exact(callbacks[-1],t['library_x'],'Library endpoint is last completed iterate')
                if ispcg:
                    oldpath=ROOT/'equal_stop_controls_20261001_v1/evidence-v1'/f'{case}-r0'/r['arm']/f"frame-{r['step']}"
                    oldrecord=read(oldpath/'result.json');pin(oldpath/'result.json')
                    pin(oldpath/'trace.npz',oldrecord['trace_sha256'])
                    with np.load(oldpath/'trace.npz',allow_pickle=False) as oldtrace:
                        need(set(t.files)==set(oldtrace.files),'Hoisted real-frame same fields')
                        for name in t.files:exact(t[name],oldtrace[name],'Hoisted real-frame bitwise '+name)
                    need(r['counts']==oldrecord['counts'],'Hoisted real-frame counters')
                if ispcg:
                    cqs=t['checkpoint_q_after'];hqs=t['checkpoint_Hq32'];raws=t['checkpoint_g32'];rs=t['checkpoint_r_fresh32']
                else:cqs=t['checkpoint_q'];hqs=t['checkpoint_Hq'];raws=t['checkpoint_raw'];rs=t['checkpoint_r']
                need(len(cqs)==len(r['checkpoints']),'All check vectors')
                exact(q,cqs[-1],'Returned checked vector')
                for j,c in enumerate(r['checkpoints']):
                    cq=cqs[j];raw=raws[j];cr=rs[j]
                    exact(raw,np.add(hqs[j],chi,dtype=np.float32),'Gradient arithmetic')
                    exact(cr,-a.p2(raw),'Projected residual arithmetic')
                    eta=np.divide(a.norm32(cr),den,dtype=np.float32) if den else a.norm32(cr)
                    charge=np.sum(cq,dtype=np.float32);l1=np.sum(np.abs(cq),dtype=np.float32)
                    xi=np.divide(abs(charge),l1,dtype=np.float32) if l1 else np.float32(0)
                    accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
                    need(float(eta)==c['eta_online' if ispcg else 'eta'] and float(xi)==c['xi_online' if ispcg else 'xi'],'Exact saved scalar gate')
                    need(accepted==c['online_candidate' if ispcg else 'accepted'] and accepted==(j==len(cqs)-1),'First accepted recorded gate')
                    if ispcg:source=t['checkpoint_q_before'][j]
                    elif j==0:source=t['q_initial']
                    elif r['arm'] in ('minres-kkt','projected-cg'):source=t['library_x'][:info['n']].astype(np.float32)
                    else:source=t['direct_q64'].astype(np.float32)
                    exact(cq,a.p2(source),'Checked q comes from this iterate')
                    checkpoints+=1
                if r['arm']=='minres-kkt':
                    need(t['callback_kkt'].shape==(r['updates'],info['n']+1),'All callback iterates')
                    lam=-float(np.mean(raws[0].astype(np.float64)))
                    exact(t['x_initial'],np.r_[cqs[0].astype(np.float64),lam],'Defensible paid KKT start')
                    need(lam==r['stop']['lambda_initial'],'Multiplier provenance')
                if r['arm']=='projected-cg':
                    source=cqs[0].astype(np.float64)
                    exact(t['x_initial'],source-np.mean(source,dtype=np.float64),'Projected CG start from checked q')
                endpoints.append(dict(case=case,repeat=r['repeat'],arm=r['arm'],step=r['step'],**quality))
    for rep in range(REPEATS):
        for arm in ARMS:
            history=[];steps=[];preparations=0
            for r in sorted((r for r in rows if r['repeat']==rep and r['arm']==arm),key=lambda x:x['step']):
                preparations+=int(r['components_seconds']['solver_prepare']>0)
                need((r['components_seconds']['solver_prepare']>0)==(arm.endswith('pcg') and not steps),'Exactly once paid preparation')
                with np.load(OUT/r['trace_path'],allow_pickle=False) as t:
                    exact(t['history_incoming'],np.stack(history) if history else np.empty((0,info['n']),dtype=np.float32),'Own accepted history')
                    need(r['history_steps']==steps,'Own history steps')
                    history=(history+[t['final_q'].copy()])[-4:];steps=(steps+[r['step']])[-4:]
    totals={arm:[sum(r['method_seconds'] for r in rows if r['arm']==arm and r['repeat']==rep) for rep in range(REPEATS)] for arm in ARMS}
    comparisons=[]
    for candidate in ARMS:
        for baseline in ARMS:
            if candidate==baseline:continue
            c,b=totals[candidate],totals[baseline];saving=100*(1-statistics.median(c)/statistics.median(b))
            comparisons.append(dict(candidate=candidate,baseline=baseline,eligible_accepted_solution_comparison=all(r['independent_joint_pass'] for r in rows if r['arm'] in (candidate,baseline)),reduction_of_medians_percent=saving,
                paired_savings_percent=[100*(1-x/y) for x,y in zip(c,b)],robust_gate=all(x<y for x,y in zip(c,b)) and max(c)<min(b) and saving>=10))
    for p,h in sources.items():need(sha(p)==h,'Unchanged evidence')
    verify();guard()
    result=dict(status='PASS_ALL_ENDPOINTS' if all(e['joint_pass'] for e in endpoints) else 'FAIL_INDEPENDENT_ACCEPTANCE',case=case,count=len(rows),failed_endpoints=[e for e in endpoints if not e['joint_pass']],checkpoint_arithmetic_checks=checkpoints,
        endpoints=endpoints,references=references,sources=sources,totals=totals,comparisons=comparisons,
        counters={arm:[dict(repeat=rep,H=sum(r['total_H'] for r in rows if r['arm']==arm and r['repeat']==rep),
          updates=sum(r['updates'] for r in rows if r['arm']==arm and r['repeat']==rep)) for rep in range(REPEATS)] for arm in ARMS},
        all_checkpoint_H_replayed=False,full_minres_recurrence_replayed=False,full_cg_recurrence_replayed=False,all_pcg_traces_bitwise_equal_to_preserved_r0=True,native_result=False,unseen_evaluation=False,
        wall_seconds=time.perf_counter()-started,utc=datetime.now(timezone.utc).isoformat())
    save(out/'result.json',result);print(result['status'],case,len(rows),'failures',len(result['failed_endpoints']),totals,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=['water','cho']);run(p.parse_args().case)
