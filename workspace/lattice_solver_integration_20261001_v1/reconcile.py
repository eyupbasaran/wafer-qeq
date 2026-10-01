"""Reconcile own-history propagation, exact historical legacy and paid ledgers."""
import time,statistics
from collections import Counter
from fractions import Fraction
import numpy as np
from common import *
from io_contract import verify
def same(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
def main():
    start=time.monotonic();f=verify();rows={};terms={};quality={};checks=exact_final=legacy_arrays=repeat_arrays=0;branches=Counter();differences=[]
    need(read(HERE/'campaign-driver-v1/result.json')['status']==read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','All workers terminal')
    for policy in POLICIES:
        for case in CASES:
            for part in (range(2) if case=='water' else range(1)):
                a=read(HERE/f'audit-{policy}-{case}-p{part}-v1/result.json');need(a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints'],'All independent endpoints accepted')
                cap=read(HERE/f'audit-capture-{policy}-{case}-p{part}/result.json');need(cap['passed'] and cap['known_terminated'],'Audit terminal')
                checks+=a['checkpoint_arithmetic_checks']
                for e in a['endpoints']:
                    key=(policy,case,e['repeat'],e['arm'],e['step']);need(key not in quality,'Unique audited endpoint');quality[key]=e
            root=HERE/policy/'evidence-v1'
            for rep in range(REPEATS):
                t=read(root/f'{case}-r{rep}/terminal.json');terms[policy,case,rep]=t
                cap=read(HERE/f'capture-{policy}-{case}-r{rep}/result.json');need(cap['passed'] and cap['known_terminated'],'Science terminal')
                need(t['status']=='COMPLETE' and t['freeze_sha256']==f['identity'],'Exact source terminal')
                phase=Counter();evidence=Counter()
                for suffix in ('wall','cpu'):
                    need(t[f'shard_{suffix}_ns']==t[f'phase_{suffix}_ns']+t[f'evidence_{suffix}_ns']+t[f'terminal_cleanup_{suffix}_ns']+t[f'orchestration_{suffix}_ns'],'Disjoint whole shard ledger')
                    need(t[f'complete_paid_{suffix}_ns']==t[f'phase_{suffix}_ns']+t[f'terminal_cleanup_{suffix}_ns'],'Narrower paid aggregate')
                for entry in t['frames']:
                    path=root/entry['result_path'];need(sha(path)==entry['result_sha256'],'Record custody');r=read(path);tr=root/r['trace_path']
                    need(sha(tr)==r['trace_sha256'],'Trace custody');key=(policy,case,rep,r['arm'],r['step']);need(key not in rows,'Unique science endpoint');rows[key]=(r,tr)
                    for suffix in ('wall','cpu'):
                        ns=r[f'components_{suffix}_ns'];need(set(ns)==set(COMPONENTS) and all(isinstance(v,int) and v>=0 for v in ns.values()),'Complete nonnegative components');phase[suffix]+=sum(ns.values())
                    need(sum(r['components_wall_ns'].values())/1e9==r['method_seconds'],'Paid method wall')
                    need(sum(r['components_cpu_ns'].values())/1e9==r['method_cpu_seconds'],'Paid method CPU')
                    evidence['wall']+=round(r['evidence_seconds']*1e9);evidence['cpu']+=round(r['evidence_cpu_seconds']*1e9)
                    with np.load(tr,allow_pickle=False) as z:
                        values=[Fraction(float(v)) for v in z['final_q']]
                        need(abs(sum(values,Fraction()))*2**24<=sum(map(abs,values),Fraction()),'Exact final neutrality both policies');exact_final+=1
                    for cert in r['neutrality_certificates']:branches[cert['decision']['branch']]+=1
                for suffix in ('wall','cpu'):need(phase[suffix]==t[f'phase_{suffix}_ns'] and evidence[suffix]==t[f'evidence_{suffix}_ns'],'All rows reconcile')
                tp=root/f'{case}-r{rep}/telemetry.json';need(sha(tp)==t['telemetry_sha256'],'Telemetry custody')
                need(not any(any(e['alive'].values()) for e in read(tp)['terminal_alive']),'No retained tracked objects after paid cleanup')
    need(len(rows)==len(quality)==840 and set(rows)==set(quality),'Complete 840 endpoint census')
    parent=PARENT/'evidence-v1';oldrows={}
    for case in CASES:
        for entry in read(parent/f'{case}-r0/terminal.json')['frames']:
            p=parent/entry['result_path'];need(sha(p)==entry['result_sha256'],'Historical record');r=read(p);oldrows[case,r['arm'],r['step']]=r
    count_fields=('updates','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','input_sha256','reference_reads')
    pairs=[]
    for case in CASES:
        for rep in range(REPEATS):
            for (c,arm,step),old in oldrows.items():
                if c!=case:continue
                l,lp=rows['legacy',case,rep,arm,step];r,rp=rows['certified',case,rep,arm,step]
                for name in count_fields:need(l[name]==old[name],'Unchanged historical legacy '+name)
                with np.load(lp,allow_pickle=False) as a,np.load(parent/old['trace_path'],allow_pickle=False) as b,np.load(rp,allow_pickle=False) as d:
                    need(set(a.files)==set(b.files),'Complete historical legacy schema')
                    for name in b.files:need(same(a[name],b[name]),'Bitwise historical legacy '+name);legacy_arrays+=1
                    divergent=[]
                    for name in a.files:
                        x=a[name];y=d[name]
                        if not same(x,y):divergent.append(name)
                    if divergent:differences.append(dict(case=case,repeat=rep,arm=arm,step=step,arrays=divergent))
                for policy,current in [('legacy',lp),('certified',rp)]:
                    if rep==0:continue
                    first,firstpath=rows[policy,case,0,arm,step];record=rows[policy,case,rep,arm,step][0]
                    for name in count_fields:need(record[name]==first[name],'Repeated numerical counts '+name)
                    with np.load(current,allow_pickle=False) as a,np.load(firstpath,allow_pickle=False) as b:
                        need(set(a.files)==set(b.files),'Repeated complete trace schema')
                        for name in a.files:need(same(a[name],b[name]),'Repeated exact numerical arrays '+name);repeat_arrays+=1
                pairs.append(dict(case=case,repeat=rep,arm=arm,step=step,legacy_H=l['total_H'],certified_H=r['total_H'],legacy_corrections=l['neutrality_corrections'],certified_corrections=r['neutrality_corrections'],legacy_updates=l['updates'],certified_updates=r['updates']))

    prior=ROOT/'certified_own_history_20261001_v1/certified/evidence-v1';interval_arrays=0;interval_endpoints=0
    for case in CASES:
        for e in read(prior/f'{case}-r0/terminal.json')['frames']:
            rp=prior/e['result_path'];need(sha(rp)==e['result_sha256'],'Preserved interval record');old=read(rp)
            cur,path=rows['certified',case,0,old['arm'],old['step']]
            for name in count_fields:need(cur[name]==old[name],'Unchanged certified recurrence '+name)
            need([c['decision']['accepted'] for c in cur['neutrality_certificates']]==[c['decision']['accepted'] for c in old['neutrality_certificates']],'Same exact gate decisions')
            with np.load(path,allow_pickle=False) as a,np.load(prior/old['trace_path'],allow_pickle=False) as b:
                ak={n for n in a.files if not n.startswith('cert_')};bk={n for n in b.files if not n.startswith('cert_')};need(ak==bk,'Same complete noncertificate schema')
                for name in ak:need(same(a[name],b[name]),'Bitwise unchanged certified recurrence '+name);interval_arrays+=1
            interval_endpoints+=1
    need(interval_endpoints==420,'Every certified endpoint compared to original interval policy')

    cases=[]
    for case in CASES:
        measured=[]
        for rep in range(REPEATS):
            l=terms['legacy',case,rep];c=terms['certified',case,rep];selected=[r for r in pairs if r['case']==case and r['repeat']==rep]
            lc=read(HERE/f'capture-legacy-{case}-r{rep}/result.json');cc=read(HERE/f'capture-certified-{case}-r{rep}/result.json')
            measured.append(dict(repeat=rep,order=list(method_order(case)),legacy_seconds=l['wall_seconds'],certified_seconds=c['wall_seconds'],certified_over_legacy=c['wall_seconds']/l['wall_seconds'],legacy_supervisor_seconds=lc['wall_seconds'],certified_supervisor_seconds=cc['wall_seconds'],legacy_H=sum(x['legacy_H'] for x in selected),certified_H=sum(x['certified_H'] for x in selected),legacy_corrections=sum(x['legacy_corrections'] for x in selected),certified_corrections=sum(x['certified_corrections'] for x in selected)))
        ratios=[r['certified_over_legacy'] for r in measured]
        cases.append(dict(case=case,repetitions=measured,median_ratio=statistics.median(ratios),minimum_ratio=min(ratios),maximum_ratio=max(ratios),every_observed_pair_faster=all(x<1 for x in ratios),every_observed_pair_slower=all(x>1 for x in ratios)))
    save(HERE/'SUMMARY.json',dict(status='PASS_ALL840_LATTICE_SOLVER_ENDPOINTS',independently_accepted=840,interval_equivalent_endpoints=interval_endpoints,interval_equivalent_arrays=interval_arrays,exact_neutrality_final_checks=exact_final,checkpoint_scalar_checks=checks,legacy_exact_arrays=legacy_arrays,repeated_exact_arrays=repeat_arrays,shared_trace_divergences=differences,certificate_branches=dict(branches),cases=cases,paired_records=pairs,quality=list(quality.values()),freeze_sha256=f['identity'],wall_seconds=time.monotonic()-start,performance_claim='One descriptive own-history pair per exposed case, all five methods aggregated; no replicated timing superiority or general speedup',unseen_chemistry=False,full_library_recurrence_replayed=False,source_MD_feedback=False,own_accepted_history=True))
    print('PASS_ALL840_LATTICE_SOLVER_ENDPOINTS',dict(branches),'divergences',len(differences));print(json.dumps(cases,indent=2))
if __name__=='__main__':main()
