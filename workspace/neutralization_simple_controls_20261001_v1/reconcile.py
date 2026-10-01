"""Exact full-census aggregation; rejected controls remain in all denominators."""
from collections import Counter
from common import *
def main():
    verify();need(read(HERE/'science-driver-v1/result.json')['status']==read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','Both complete drivers')
    rows=[];sources={};Hcount=0
    for case,part in SHARDS:
        p=HERE/f'audit-{case}-p{part}-v1/result.json';v=read(p);need(v['status']=='PASS_RECONSTRUCTION_AND_CLASSIFICATION','Completed independent audit');rows+=v['endpoints'];sources[p.relative_to(ROOT).as_posix()]=sha(p)
        for entry in read(HERE/f'evidence-{case}-p{part}-v1/terminal.json')['records']:
            r=read(HERE/entry['path']);Hcount+=r['H_products']
    keys={(x['case'],x['arm'],x['step']) for x in rows};expected={(c,a,f['step']) for c,p in SHARDS for f in frames(c,p) for a in ARMS}
    need(len(rows)==len(keys)==len(expected)==420 and keys==expected,'Exact420 endpoint union')
    totals={};details={}
    for rule in RULES:
        pairs=[(e,next(x for x in e['rules'] if x['rule']==rule)) for e in rows]
        totals[rule]=dict(endpoints=len(pairs),online=sum(x['online_accepted'] for e,x in pairs),joint=sum(x['joint_pass'] for e,x in pairs),eligible=sum(e['eligible'] for e,x in pairs),eligible_joint=sum(e['eligible'] and x['joint_pass'] for e,x in pairs))
        details[rule]=[dict(case=e['case'],arm=e['arm'],step=e['step'],**x) for e,x in pairs if not x['joint_pass']]
    need(Hcount<=2520,'Finite prescribed H cap')
    eligible=[e for e in rows if e['eligible']]
    save(HERE/'SUMMARY.json',dict(status='COMPLETE_FIXED_CONTROL_CLASSIFICATION',endpoints=420,rule_endpoints=2100,H_products=Hcount,
        eligible_endpoints=len(eligible),eligible_geometries=sorted({(e['case'],e['step']) for e in eligible}),
        totals=totals,failures=details,audit_sources=sources,freeze_sha256=sha(HERE/'FREEZE.json'),
        no_solver_speedup_claim=True,unseen_validation=False,publication_ready=False))
    print('COMPLETE_FIXED_CONTROL_CLASSIFICATION',json.dumps(totals),flush=True)
if __name__=='__main__':main()
