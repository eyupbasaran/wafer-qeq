from common import *
from fixtures import generate,SEED
def main():
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>3000,'Complete remainder fits')
    q=read(HERE/'QUALIFICATION.json');need(q['status']=='PASS_LATTICE_FILTER_DEVELOPMENT','Qualified')
    for n,h in q['files'].items():need(sha(HERE/n)==h,'Qualified source unchanged')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in HERE.glob('*') if p.suffix in ('.py','.md','.json')}
    for name in ('candidate.py','checker.py','fixtures.py','INPUTS.json','FREEZE.json'):
        files[(OLD/name).relative_to(ROOT).as_posix()]=sha(OLD/name)
    supervisor=ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py';files[supervisor.relative_to(ROOT).as_posix()]=sha(supervisor)
    save(HERE/'CODE_FREEZE.json',dict(files=files,utc=datetime.now(timezone.utc).isoformat(),new_corpus_outcomes=0,seed=SEED))
    entries=[]
    for r in read(OLD/'INPUTS.json')['entries']:
        p=ROOT/r['path'];need(sha(p)==r['sha256'],'Old input identity');files[r['path']]=r['sha256']
        entries.append(dict(r,id='old-'+r['id'],population='exposed-real' if r['case']!='synthetic' else 'exposed-synthetic'))
    d=HERE/'inputs-v1';d.mkdir()
    for meta,q in generate():
        need(np.isfinite(q).all() and q.dtype==np.float32 and len(q)==meta['n'],'Prescribed generated input')
        p=d/(meta['id']+'.npz');packed(p,q=q);files[p.relative_to(ROOT).as_posix()]=sha(p)
        entries.append(dict(meta,population='prospective-synthetic',case='synthetic',path=p.relative_to(ROOT).as_posix(),sha256=sha(p),array='q',index=None,q_sha256=hashlib.sha256(q.tobytes()).hexdigest()))
    need(len(entries)==1828 and len({r['id'] for r in entries})==1828,'All 420+640+768 inputs')
    for i,r in enumerate(entries):r['shard']=i%4
    save(HERE/'INPUTS.json',dict(entries=entries,exposed_real=420,exposed_synthetic=640,prospective_synthetic=768))
    for p in (HERE/'CODE_FREEZE.json',HERE/'INPUTS.json'):files[p.relative_to(ROOT).as_posix()]=sha(p)
    save(HERE/'FREEZE.json',dict(files=files,utc=datetime.now(timezone.utc).isoformat(),planned_vectors=1828,shards=4,deadline=DEADLINE.isoformat(),new_outcomes=0))
    print('FROZEN1828',sha(HERE/'FREEZE.json'))
if __name__=='__main__':main()
