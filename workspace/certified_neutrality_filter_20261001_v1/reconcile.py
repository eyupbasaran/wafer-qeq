"""Complete branch census; separate synthetic fixtures and exposed chemistry."""
from common import *
def count(rows):
    ans={k:0 for k in ('endpoints','exact_positive','exact_negative','fast_accept','fast_reject','exact_fallback','zero','false_accept','false_reject','enclosure_checks')}
    for r in rows:
        a=r['audit'];need(a['valid'],'Finite input census');ans['endpoints']+=1;ans['exact_positive' if a['accepted'] else 'exact_negative']+=1;ans[r['branch']]+=1
        ans['false_accept']+=r['accepted'] and not a['accepted'];ans['false_reject']+=not r['accepted'] and a['accepted'];ans['enclosure_checks']+=a.get('enclosure_checks',0)
    ans['unique_vectors']=len({r['q_sha256'] for r in rows});ans['fallback_rate']=ans['exact_fallback']/len(rows) if rows else None
    return ans
def main():
    verify();need(read(HERE/'science-driver-v1/result.json')['status']==read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','Both full phases completed')
    rows=[];sources={}
    for case,part in SHARDS:
        p=HERE/f'audit-{case}-p{part}-v1/result.json';r=read(p);need(r['status']=='PASS_RATIONAL_INTERVAL_REPLAY','Every independent audit passed');rows+=r['records'];sources[p.relative_to(ROOT).as_posix()]=sha(p)
    need(len(rows)==1060 and len({r['id'] for r in rows})==1060 and {r['id'] for r in rows}=={r['id'] for r in read(HERE/'INPUTS.json')['entries']},'Exact1060census')
    real=[r for r in rows if r['case']!='synthetic'];synthetic=[r for r in rows if r['case']=='synthetic']
    save(HERE/'SUMMARY.json',dict(status='COMPLETE_CERTIFIED_FILTER_QUALIFICATION',real=count(real),synthetic=count(synthetic),
        by_case={c:count([r for r in real if r['case']==c]) for c in ('water','cho','AuO','FeOH3','ZnOH2')},
        by_family={c:count([r for r in synthetic if r['family']==c]) for c in ('arbitrary','cancellation','nonnegative','subnormal','boundary')},
        fallbacks=[r for r in rows if r['branch']=='exact_fallback'],audit_sources=sources,freeze_sha256=sha(HERE/'FREEZE.json'),new_H_products=0,new_solver_runs=0,
        native_qualified=False,unseen_chemical_validation=False,publication_ready=False))
    print('COMPLETE_CERTIFIED_FILTER_QUALIFICATION',json.dumps(dict(real=count(real),synthetic=count(synthetic))),flush=True)
if __name__=='__main__':main()
