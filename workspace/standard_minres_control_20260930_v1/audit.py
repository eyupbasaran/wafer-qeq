import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import time,statistics
from datetime import datetime,timezone
from decimal import Decimal
import numpy as np
from common import *

def run():
    start=time.perf_counter();verify();sources={};campaign=OUT/'evidence-v1';out=OUT/'audit-v1';out.mkdir()
    def guard():need(time.perf_counter()-start<150 and datetime.now(timezone.utc)<datetime(2026,9,30,4,41,tzinfo=timezone.utc),'Audit bound')
    def pin(p,h=None):
        guard();v=sha(p);need(h is None or v==h,'Identity '+str(p));sources[str(p)]=v
    def exact(a,b):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),'Exact stored array')
    cap=read(OUT/'campaign-capture-v1/result.json');pin(OUT/'campaign-capture-v1/result.json');need(cap['passed'] and cap['known_terminated'],'Terminal child')
    term=read(campaign/'terminal.json');pin(campaign/'terminal.json');need(term['status']=='COMPLETE' and term['record_count']==216 and term['freeze_sha256']==sha(HERE/'FREEZE.json'),'Complete campaign')
    pin(PRIOR/'candidates-terminal.json','6e7a3806d33f965ee944081620ae745cc68af55919fe9315b3528cfb605c66aa')
    prior_index={r['result_path']:r['result_sha256'] for r in read(PRIOR/'candidates-terminal.json')['frames']}
    rows=[]
    for entry in term['frames']:
        p=campaign/entry['result_path'];pin(p,entry['result_sha256']);r=read(p);pin(campaign/r['trace_path'],r['trace_sha256'])
        if r['factor_path']:pin(campaign/r['factor_path'],r['factor_sha256'])
        need(set(r['components_seconds'])==set(COMPONENTS),'Disjoint ledger')
        total=sum(Decimal(str(v)) for v in r['components_seconds'].values())
        need(abs(total-Decimal(str(r['method_seconds'])))<Decimal('1e-12') and all(v>=0 and np.isfinite(v) for v in r['components_seconds'].values()),'Ledger sum')
        need(r['status']=='ONLINE_CANDIDATE_RETURNED' and r['total_H']<=400 and r['updates']<=200 and r['reference_reads']==0,'Caps/acceptance')
        rows.append(r)
    expected={(case,rep,arm,s) for case in ('water','cho') for rep in range(3) for arm in ARMS for s in case_info(case)['steps']}
    need(len(rows)==len({(r['case'],r['repeat'],r['arm'],r['step']) for r in rows})==216 and {(r['case'],r['repeat'],r['arm'],r['step']) for r in rows}==expected,'Closed216')
    endpoints=[];refs=[]
    for case in ('water','cho'):
        info=case_info(case);a=load('reference_'+case,info['base']/'audit.py');a.guard=guard
        if case=='cho':a.REFERENCE_METADATA=read(info['base']/'reference-v1/result.json')
        with np.load(info['init'],allow_pickle=False) as z:inv=z['permutation_old_to_new'].copy()
        for frame in read(info['inputs']/'solver-sequence.json')['frames']:
            H,z,reference,check=a.load_frame(frame['step'],frame['manifest_sha256']);refs.append(dict(case=case,**check))
            for r in rows:
                if r['case']!=case or r['step']!=frame['step']:continue
                with np.load(campaign/r['trace_path'],allow_pickle=False) as t:
                    q=t['final_q'];quality=a.quality(H,z['chi'].astype(np.float64),q[inv].astype(np.float64),reference);need(quality['joint_pass'],'Independent original equations')
                    exact(t['q_initial'],a.predictor(list(t['history_incoming']),info['n']))
                    if r['arm']=='dense-fixed-cubic':
                        old=PRIOR/case/f"r{r['repeat']}"/r['arm']/f"frame-{r['step']}"/'result.json';pin(old,prior_index[old.relative_to(PRIOR).as_posix()]);oldrec=read(old)
                        pin(PRIOR/oldrec['trace_path'],oldrec['trace_sha256'])
                        with np.load(PRIOR/oldrec['trace_path'],allow_pickle=False) as ot:
                            need(set(t.files)==set(ot.files),'All dense fields')
                            for name in t.files:exact(t[name],ot[name])
                        if r['factor_path']:
                            pin(PRIOR/oldrec['factor_path'],oldrec['factor_sha256'])
                            with np.load(campaign/r['factor_path'],allow_pickle=False) as nf,np.load(PRIOR/oldrec['factor_path'],allow_pickle=False) as of:
                                need(set(nf.files)==set(of.files),'Factor fields')
                                for name in nf.files:exact(nf[name],of[name])
                    else:
                        need(t['callback_kkt'].shape==(r['updates'],info['n']+1),'All library callbacks')
                        exact(q,t['checkpoint_q'][-1]);c=r['checkpoints'][-1];need(c['accepted'] and c['eta']<=5e-7 and c['xi']<=2**-24,'Frozen final gate')
                        chi=z['chi'][np.argsort(inv)];den=a.norm32(-a.p2(chi))
                        need(len(r['checkpoints'])==len(t['checkpoint_q']),'All checkpoint records')
                        for j,c in enumerate(r['checkpoints']):
                            cq=t['checkpoint_q'][j];raw=t['checkpoint_raw'][j];cr=t['checkpoint_r'][j]
                            exact(raw,np.add(t['checkpoint_Hq'][j],chi,dtype=np.float32));exact(cr,-a.p2(raw))
                            eta=np.divide(a.norm32(cr),den,dtype=np.float32) if den!=0 else a.norm32(cr)
                            charge=np.sum(cq,dtype=np.float32);l1=np.sum(np.abs(cq),dtype=np.float32)
                            xi=np.divide(abs(charge),l1,dtype=np.float32) if l1!=0 else np.float32(0)
                            need(float(eta)==c['eta'] and float(xi)==c['xi'] and bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))==c['accepted'],'Independent saved-checkpoint gate arithmetic')
                            source=t['q_initial'] if c['label']=='initial' else t['callback_kkt'][c['updates']-1,:-1].astype(np.float32)
                            exact(cq,a.p2(source))
                    endpoints.append(dict(case=case,repeat=r['repeat'],arm=r['arm'],step=r['step'],**quality))
        for rep in range(3):
            for arm in ARMS:
                history=[];steps=[]
                for r in sorted([r for r in rows if r['case']==case and r['repeat']==rep and r['arm']==arm],key=lambda r:r['step']):
                    with np.load(campaign/r['trace_path'],allow_pickle=False) as t:
                        exact(t['history_incoming'],np.stack(history) if history else np.empty((0,info['n']),dtype=np.float32));need(r['history_steps']==steps,'History provenance')
                        history=(history+[t['final_q'].copy()])[-4:];steps=(steps+[r['step']])[-4:]
    totals={};comparisons=[]
    for case in ('water','cho'):
        totals[case]={arm:[sum(r['method_seconds'] for r in rows if r['case']==case and r['arm']==arm and r['repeat']==rep) for rep in range(3)] for arm in ARMS}
        for candidate,baseline in (ARMS,ARMS[::-1]):
            c=totals[case][candidate];b=totals[case][baseline];saving=100*(1-statistics.median(c)/statistics.median(b))
            comparisons.append(dict(case=case,candidate=candidate,baseline=baseline,paired_savings_percent=[100*(1-x/y) for x,y in zip(c,b)],reduction_of_medians_percent=saving,
                robust_gate=all(x<y for x,y in zip(c,b)) and max(c)<min(b) and saving>=10))
    for p,h in sources.items():need(sha(p)==h,'Unchanged evidence')
    method=sum(r['method_seconds'] for r in rows);ev=sum(r['evidence_seconds'] for r in rows);need(term['wall_seconds']>=method+ev,'Accounting')
    verify();guard();save(out/'result.json',dict(status='PASS_ALL_216_ENDPOINTS',endpoints=endpoints,reference_checks=refs,totals=totals,comparisons=comparisons,sources=sources,
        independent_checks=216,full_minres_replay=False,all_dense_traces_equal=True,native_result=False,production_throughput=False,novelty_claim=False,
        method_seconds=method,evidence_seconds=ev,orchestration_seconds=term['wall_seconds']-method-ev,wall_seconds=time.perf_counter()-start,utc=datetime.now(timezone.utc).isoformat()))
    print(totals,comparisons,flush=True)
if __name__=='__main__':run()
