"""Post-terminal descriptive comparison; never generate new solver output."""
from collections import Counter
import time
import numpy as np
from common import *
def same(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
def main():
    start=time.monotonic();own=read(HERE/'SUMMARY.json');need(own['status']=='PASS_ALL840_OWN_HISTORY_ENDPOINTS','Complete accepted study')
    fixed=ROOT/'certified_gate_integration_20261001_v1';need(read(fixed/'SUMMARY.json')['independently_accepted']==840,'Complete accepted fixed-start parent')
    pins={};data={}
    def pin(p,expected=None):
        need(time.monotonic()-start<150,'Analysis bound');h=sha(p);need(expected is None or expected==h,'Evidence identity');pins[p.relative_to(ROOT).as_posix()]=h
    for study,path in (('own',HERE),('fixed',fixed)):
        pin(path/'SUMMARY.json');pin(path/'FREEZE.json')
        for policy in POLICIES:
            root=path/policy/'evidence-v1'
            for case in CASES:
                tp=root/f'{case}-r0/terminal.json';pin(tp);term=read(tp);need(term['status']=='COMPLETE','Terminal evidence')
                for e in term['frames']:
                    rp=root/e['result_path'];pin(rp,e['result_sha256']);r=read(rp);tr=root/r['trace_path'];pin(tr,r['trace_sha256'])
                    data[study,policy,case,r['arm'],r['step']]=(r,tr)
    need(len(data)==1680,'Complete two-study census')
    rows=[];groups=[]
    for case in CASES:
        for arm in ARMS:
            records=[]
            for step in sorted(k[4] for k in data if k[:4]==('own','legacy',case,arm)):
                l,lp=data['own','legacy',case,arm,step];c,cp=data['own','certified',case,arm,step];f,fp=data['fixed','certified',case,arm,step]
                with np.load(lp,allow_pickle=False) as a,np.load(cp,allow_pickle=False) as b,np.load(fp,allow_pickle=False) as d:
                    row=dict(case=case,arm=arm,step=step,own_initial_differs_legacy=not same(a['q_initial'],b['q_initial']),own_history_differs_legacy=not same(a['history_incoming'],b['history_incoming']),own_final_differs_legacy=not same(a['final_q'],b['final_q']),own_initial_differs_fixed_certified=not same(b['q_initial'],d['q_initial']),own_final_differs_fixed_certified=not same(b['final_q'],d['final_q']),legacy_H=l['total_H'],own_certified_H=c['total_H'],fixed_certified_H=f['total_H'],legacy_updates=l['updates'],own_certified_updates=c['updates'],fixed_certified_updates=f['updates'],legacy_corrections=l['neutrality_corrections'],own_certified_corrections=c['neutrality_corrections'],fixed_certified_corrections=f['neutrality_corrections'])
                records.append(row);rows.append(row)
            numeric=('legacy_H','own_certified_H','fixed_certified_H','legacy_updates','own_certified_updates','fixed_certified_updates','legacy_corrections','own_certified_corrections','fixed_certified_corrections')
            flags=('own_initial_differs_legacy','own_history_differs_legacy','own_final_differs_legacy','own_initial_differs_fixed_certified','own_final_differs_fixed_certified')
            group=dict(case=case,arm=arm,frames=len(records),**{n:sum(r[n] for r in records) for n in numeric},**{n:sum(r[n] for r in records) for n in flags})
            group['first_different_initial']=next((r['step'] for r in records if r['own_initial_differs_legacy']),None)
            group['first_different_final']=next((r['step'] for r in records if r['own_final_differs_legacy']),None)
            groups.append(group)
    need(len(rows)==420 and len(groups)==25,'No selected outcomes')
    for rel,h in pins.items():need(sha(ROOT/rel)==h,'Unchanged compared evidence')
    result=dict(status='PASS_COMPLETE_DESCRIPTIVE_PROPAGATION_COMPARISON',paired_endpoints=420,groups=groups,rows=rows,sources=pins,posthoc=True,new_solves=0,MD_feedback=False,scope='Exact initial/history/final identities and actual paid counts; numerical quality and own-history provenance are separately audited; no causal timing inference',wall_seconds=time.monotonic()-start)
    save(HERE/'PROPAGATION.json',result);print(json.dumps(groups,indent=2))
if __name__=='__main__':main()
