"""Freeze qualified code before generating held-out synthetic policy outcomes."""
from common import *
from fixtures import generate,SEED
def main():
    qual=read(HERE/'QUALIFICATION.json');need(qual['status']=='PASS_FILTER_DEVELOPMENT_QUALIFICATION','Development qualified')
    for n,h in qual['files'].items():need(sha(HERE/n)==h,'Qualified code unchanged')
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>7800,'Complete bounded study fits')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in HERE.glob('*') if p.suffix in ('.py','.json','.md')}
    save(HERE/'CODE_FREEZE.json',dict(files=files,utc=datetime.now(timezone.utc).isoformat(),new_synthetic_outcomes=0,seed=SEED))
    entries=[];base=read(OLD/'FREEZE.json');need(len(base['endpoints'])==420,'All real inputs')
    for r in base['endpoints']:
        t=ROOT/r['parent_trace'];p=ROOT/r['parent_record']
        for v in (t,p):need(sha(v)==base['files'][v.relative_to(ROOT).as_posix()],'Old frozen input identity');files[v.relative_to(ROOT).as_posix()]=sha(v)
        entries.append(dict(id=f"{r['case']}-{r['arm']}-s{r['step']}",case=r['case'],part=r['part'],arm=r['arm'],step=r['step'],family=None,n=r['n'],path=r['parent_trace'],sha256=sha(t),array='checkpoint_q',index=r['baseline_index'],q_sha256=r['q_sha256']))
    d=HERE/'inputs-v1';d.mkdir()
    for meta,q in generate():
        need(q.dtype==np.float32 and np.isfinite(q).all() and len(q)==meta['n'],'Closed generated input')
        p=d/(meta['id']+'.npz');packed(p,q=q);files[p.relative_to(ROOT).as_posix()]=sha(p)
        entries.append(dict(meta,case='synthetic',part=meta['rep'],path=p.relative_to(ROOT).as_posix(),sha256=sha(p),array='q',index=None,q_sha256=hashlib.sha256(q.tobytes()).hexdigest()))
    need(len(entries)==1060 and len({r['id'] for r in entries})==1060,'Closed complete census')
    save(HERE/'INPUTS.json',dict(entries=entries,new_synthetic=640,exposed_real=420))
    for p in (HERE/'CODE_FREEZE.json',HERE/'INPUTS.json',OLD/'FREEZE.json',ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'):
        files[p.relative_to(ROOT).as_posix()]=sha(p)
    save(HERE/'FREEZE.json',dict(schema='certified-neutrality-filter-v1',files=files,references={},utc=datetime.now(timezone.utc).isoformat(),admission_seconds=7800,deadline=DEADLINE.isoformat(),new_policy_outcomes=0,new_H_products=0))
    print('FROZEN_FILTER',len(entries),sha(HERE/'FREEZE.json'),flush=True)
if __name__=='__main__':main()
