"""Complete paired custody, count and unchanged-trace reconciliation; no solve."""
import time
from fractions import Fraction
from collections import Counter
import numpy as np
from common import *
from io_contract import verify
def same(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
def exact(a,b,label):need(same(a,b),label)
def main():
    start=time.monotonic();freeze=verify();need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE' and read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','All workers terminal')
    quality=[];auditchecks=0
    for policy in POLICIES:
        for case in CASES:
            for part in (range(2) if case=='water' else range(1)):
                a=read(HERE/f'audit-{policy}-{case}-p{part}-v1/result.json');need(a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints'],'Every independent endpoint passes')
                quality.extend(dict(policy=policy,**e) for e in a['endpoints']);auditchecks+=a['checkpoint_arithmetic_checks']
    keys={(e['policy'],e['case'],e['arm'],e['step']) for e in quality};need(len(keys)==len(quality)==840,'Exact quality census')
    allrows={};terms={};sources={};legacy_arrays=0;paired_arrays=0;divergences=[];changes=[];branches=Counter();exact_final=0;comparison=[]
    for policy in POLICIES:
        for case in CASES:
            root=HERE/policy/'evidence-v1';tp=root/f'{case}-r0/terminal.json';t=read(tp);terms[(policy,case)]=t;sources[tp.relative_to(ROOT).as_posix()]=sha(tp)
            need(t['status']=='COMPLETE' and t['freeze_sha256']==freeze['identity'],'Complete frozen terminal')
            for suffix in ('wall','cpu'):
                need(t[f'shard_{suffix}_ns']==t[f'phase_{suffix}_ns']+t[f'evidence_{suffix}_ns']+t[f'terminal_cleanup_{suffix}_ns']+t[f'orchestration_{suffix}_ns'],'Complete disjoint shard ledger')
                need(t[f'complete_paid_{suffix}_ns']==t[f'phase_{suffix}_ns']+t[f'terminal_cleanup_{suffix}_ns'],'Preserved narrower aggregate')
            phase=Counter();evidence=Counter()
            for row in t['frames']:
                rp=root/row['result_path'];r=read(rp);need(sha(rp)==row['result_sha256'],'Record custody');sources[rp.relative_to(ROOT).as_posix()]=sha(rp)
                tr=root/r['trace_path'];need(sha(tr)==r['trace_sha256'],'Trace custody');key=(policy,case,r['arm'],r['step']);need(key not in allrows,'No duplicate record');allrows[key]=(r,tr)
                for suffix in ('wall','cpu'):
                    ns=r[f'components_{suffix}_ns'];need(set(ns)==set(COMPONENTS) and all(isinstance(x,int) and x>=0 for x in ns.values()),'Full nonnegative integer ledger');phase[suffix]+=sum(ns.values())
                need(sum(r['components_wall_ns'].values())/1e9==r['method_seconds'] and sum(r['components_cpu_ns'].values())/1e9==r['method_cpu_seconds'],'Exact recorded method totals')
                evidence['wall']+=round(r['evidence_seconds']*1e9);evidence['cpu']+=round(r['evidence_cpu_seconds']*1e9)
                need(r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'Equal released lifetime')
                with np.load(tr,allow_pickle=False) as z:
                    vals=[Fraction(float(v)) for v in z['final_q']];need(abs(sum(vals,Fraction()))*2**24<=sum(map(abs,vals),Fraction()),'Exact final neutrality, both policies');exact_final+=1
                for c in r['neutrality_certificates']:branches[c['decision']['branch']]+=1
            for suffix in ('wall','cpu'):need(phase[suffix]==t[f'phase_{suffix}_ns'] and evidence[suffix]==t[f'evidence_{suffix}_ns'],'Rows reconcile to complete shard')
            tel=read(root/f'{case}-r0/telemetry.json');need(sha(root/f'{case}-r0/telemetry.json')==t['telemetry_sha256'],'Telemetry custody')
            need(not any(any(row['alive'].values()) for row in tel['terminal_alive']),'All tracked objects absent after paid cleanup')
    need(set(allrows)==keys,'Science and independent quality sets identical')
    oldroot=PARENT/'evidence-v1'
    fields=('case','arm','step','status','updates','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','input_sha256','reference_reads')
    for case in CASES:
        for entry in read(oldroot/f'{case}-r0/terminal.json')['frames']:
            oldpath=oldroot/entry['result_path'];need(sha(oldpath)==entry['result_sha256'],'Parent record custody');old=read(oldpath)
            r,tr=allrows[('legacy',case,old['arm'],old['step'])];s,st=allrows[('certified',case,old['arm'],old['step'])]
            for f in fields:need(r[f]==old[f],'Complete unchanged legacy field '+f)
            for a,b in zip(r['checkpoints'],old['checkpoints']):need({k:v for k,v in a.items() if k not in ('legacy_accepted','neutrality_policy','certificate_index')}==b,'Unchanged legacy checkpoint')
            with np.load(tr,allow_pickle=False) as a,np.load(oldroot/old['trace_path'],allow_pickle=False) as b,np.load(st,allow_pickle=False) as c:
                need(set(a.files)==set(b.files),'Complete legacy trace schema')
                for name in b.files:exact(a[name],b[name],'Bitwise original legacy '+name);legacy_arrays+=1
                exact(a['q_initial'],c['q_initial'],'Paired fixed initial state');exact(a['history_incoming'],c['history_incoming'],'Paired fixed predictor inputs')
                shared=[]
                for name in a.files:
                    if name=='final_q':continue
                    left=a[name];right=c[name]
                    if name.startswith('checkpoint_'):left=left[:min(2,len(left))];right=right[:min(2,len(right))]
                    if same(left,right):paired_arrays+=1
                    else:shared.append(name)
                if shared:divergences.append(dict(case=case,arm=r['arm'],step=r['step'],arrays=shared))
                if not same(a['final_q'],c['final_q']):changes.append(dict(case=case,arm=r['arm'],step=r['step'],max_abs_change=float(np.max(abs(a['final_q'].astype(np.float64)-c['final_q'].astype(np.float64))))))
            comparison.append(dict(case=case,arm=r['arm'],step=r['step'],legacy_H=r['total_H'],certified_H=s['total_H'],legacy_updates=r['updates'],certified_updates=s['updates'],legacy_corrections=r['neutrality_corrections'],certified_corrections=s['neutrality_corrections']))
    percase=[]
    for case in CASES:
        rows=[r for r in comparison if r['case']==case];l=terms[('legacy',case)];c=terms[('certified',case)]
        percase.append(dict(case=case,paired_endpoints=len(rows),legacy_H=sum(r['legacy_H'] for r in rows),certified_H=sum(r['certified_H'] for r in rows),legacy_corrections=sum(r['legacy_corrections'] for r in rows),certified_corrections=sum(r['certified_corrections'] for r in rows),legacy_whole_shard_seconds=l['wall_seconds'],certified_whole_shard_seconds=c['wall_seconds']))
    save(HERE/'SUMMARY.json',dict(status='PASS_ALL840_FIXED_START_INTEGRATION',independently_accepted=840,exact_neutrality_final_checks=exact_final,checkpoint_scalar_checks=auditchecks,legacy_exact_arrays=legacy_arrays,paired_shared_exact_arrays=paired_arrays,shared_trace_divergences=divergences,changed_endpoints=changes,certificate_branches=dict(branches),cases=percase,paired_records=comparison,quality=quality,sources=sources,freeze_sha256=freeze['identity'],wall_seconds=time.monotonic()-start,performance_claim=False,holdout=False,full_library_recurrence_replayed=False))
    print('PASS_ALL840_FIXED_START_INTEGRATION',dict(branches),len(changes),'shared divergence',len(divergences));print(json.dumps(percase,indent=2))
if __name__=='__main__':main()
