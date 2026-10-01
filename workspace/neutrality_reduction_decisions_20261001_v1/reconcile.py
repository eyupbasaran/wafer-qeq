"""All-case classification denominators, no selective dropping or speedup test."""
from common import *
def census(rows):
    ans={}
    for p in POLICIES:
        a={k:0 for k in ('TP','TN','FP','FN','invalid')}
        for r in rows:
            c=r['classifications'][p];a[c['label']]+=1;a['invalid']+=c['invalid']
        a.update(endpoints=len(rows),exact_positive=a['TP']+a['FN'],exact_negative=a['TN']+a['FP'])
        a['false_accept_rate']=a['FP']/a['exact_negative'] if a['exact_negative'] else None
        a['false_reject_rate']=a['FN']/a['exact_positive'] if a['exact_positive'] else None
        ans[p]=a
    return ans
def main():
    f=verify();need(read(HERE/'science-driver-v1/result.json')['status']==read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','Complete both drivers')
    rows=[];sources={}
    for c,p in SHARDS:
        path=HERE/f'audit-{c}-p{p}-v1/result.json';r=read(path);need(r['status']=='PASS_INTEGER_REDUCTION_REPLAY','Audited shard');rows+=r['records'];sources[path.relative_to(ROOT).as_posix()]=sha(path)
    keys={(r['case'],r['arm'],r['step']) for r in rows};expected={(r['case'],r['arm'],r['step']) for r in f['endpoints']}
    need(len(rows)==len(keys)==420 and keys==expected,'Complete420union')
    synthetic=[]
    for r in read(HERE/'QUALIFICATION.json')['vectors']:
        if r['truth'] is None:continue
        cs={}
        for p,v in r['policies'].items():
            cs[p]=dict(label=('TP' if v['accepted'] else 'FN') if r['truth']['accepted'] else ('FP' if v['accepted'] else 'TN'),invalid=v['status']=='INVALID')
        synthetic.append(dict(name=r['name'],classifications=cs))
    save(HERE/'SUMMARY.json',dict(status='COMPLETE_UNCHANGED_VECTOR_DECISIONS',endpoints=420,policy_endpoints=2520,unique_vectors=len({r['q_sha256'] for r in rows}),totals=census(rows),
        by_case={c:census([r for r in rows if r['case']==c]) for c in CASES},disagreements=[r for r in rows if any(x['label'] in ('FP','FN') for x in r['classifications'].values())],
        synthetic_census=census(synthetic),synthetic_disagreements=[r for r in synthetic if any(x['label'] in ('FP','FN') for x in r['classifications'].values())],
        audit_sources=sources,freeze_sha256=sha(HERE/'FREEZE.json'),new_H_products=0,new_charge_vectors=0,prospective_unseen_validation=False,publication_ready=False))
    print('COMPLETE_UNCHANGED_VECTOR_DECISIONS',json.dumps(census(rows)),flush=True)
if __name__=='__main__':main()
