"""Post-terminal descriptive per-control paid-component view, not a new gate."""
import statistics
from common import *
need(read(HERE/'SUMMARY.json')['status']=='PASS_ALL2520_REPEATED_FIXED_START_ENDPOINTS','Completed independently accepted study')
rows=[];sources={}
for case in CASES:
    for arm in ARMS:
        pairs=[]
        for rep in range(REPEATS):
            p={}
            for policy in POLICIES:
                root=HERE/policy/'evidence-v1';term=read(root/f'{case}-r{rep}/terminal.json');records=[]
                for e in term['frames']:
                    path=root/e['result_path'];need(sha(path)==e['result_sha256'],'Record identity');r=read(path)
                    if r['arm']==arm:records.append(r);sources[path.relative_to(ROOT).as_posix()]=sha(path)
                need(len(records)==(20 if case=='water' else 16),'Complete arm sequence')
                p[policy]=dict(paid_method_ns=sum(sum(r['components_wall_ns'].values()) for r in records),solve_ns=sum(r['components_wall_ns']['solve'] for r in records),evidence_ns=sum(round(r['evidence_seconds']*1e9) for r in records),certificate_calls=sum(len(r['neutrality_certificates']) for r in records),certificate_evaluate_ns=sum(c['whole_call_wall_ns'] for r in records for c in r['neutrality_certificates']),H=sum(r['total_H'] for r in records),corrections=sum(r['neutrality_corrections'] for r in records))
            pairs.append(dict(repeat=rep,**p,paid_method_ratio=p['certified']['paid_method_ns']/p['legacy']['paid_method_ns']))
        rows.append(dict(case=case,arm=arm,pairs=pairs,legacy_median_paid_seconds=statistics.median(p['legacy']['paid_method_ns'] for p in pairs)/1e9,certified_median_paid_seconds=statistics.median(p['certified']['paid_method_ns'] for p in pairs)/1e9,median_paired_method_ratio=statistics.median(p['paid_method_ratio'] for p in pairs)))
fastest=[]
for case in CASES:
    selected=[r for r in rows if r['case']==case];l=min(selected,key=lambda r:r['legacy_median_paid_seconds']);c=min(selected,key=lambda r:r['certified_median_paid_seconds'])
    fastest.append(dict(case=case,legacy_fastest_observed_arm=l['arm'],legacy_median_paid_seconds=l['legacy_median_paid_seconds'],certified_same_arm_median_paid_seconds=l['certified_median_paid_seconds'],same_arm_median_paired_ratio=l['median_paired_method_ratio'],certified_fastest_observed_arm=c['arm'],certified_fastest_median_paid_seconds=c['certified_median_paid_seconds']))
save(HERE/'METHOD_COSTS.json',dict(status='DESCRIPTIVE_POST_TERMINAL_PAID_COMPONENT_VIEW',rows=rows,fastest_observed=fastest,sources=sources,scope='Paid method components include setup, solve and controller release; exclude evidence, terminal cleanup, orchestration and interpreter overhead. Fastest observed is descriptive and selected from these measurements, not an independently prescribed performance winner. Certificate evaluate timing excludes dictionary bookkeeping outside that call; whole solve/shard includes it.',no_new_solves=True))
print(json.dumps(fastest,indent=2))
