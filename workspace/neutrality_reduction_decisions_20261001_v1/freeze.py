"""Seal complete real-vector inputs before new reduction outcomes."""
from common import *
def main():
    q=read(HERE/'QUALIFICATION.json');need(q['status']=='PASS_SYNTHETIC_INTEGER_AUDIT','Synthetic arithmetic qualified')
    for n,h in q['files'].items():need(sha(HERE/n)==h,'Qualified source unchanged')
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>4800,'Full campaign fits window')
    old=read(ROOT/'neutralization_simple_controls_20261001_v1/FREEZE.json');files={};entries=[]
    for case,part in SHARDS:
        for step in steps(case,part):
            for arm in ARMS:
                p,r,t,idx,a=record(case,arm,step)
                for x in (p,t):
                    rel=x.relative_to(ROOT).as_posix();need(sha(x)==old['files'][rel],'Already qualified preserved input');files[rel]=sha(x)
                entries.append(dict(case=case,part=part,arm=arm,step=step,baseline_index=idx,parent_record=p.relative_to(ROOT).as_posix(),parent_trace=t.relative_to(ROOT).as_posix(),q_sha256=hashlib.sha256(a.tobytes()).hexdigest(),n=len(a)))
    need(len(entries)==420,'Complete census')
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.json','.md'):files[p.relative_to(ROOT).as_posix()]=sha(p)
    for rel in ('continuation_research_20260910/r1_1000_qeq_v1/local_once.py','continuation_research_20260911/linear_q_v1/candidate/core.py','neutralization_simple_controls_20261001_v1/FREEZE.json'):
        files[rel]=sha(ROOT/rel)
    save(HERE/'FREEZE.json',dict(schema='unchanged-vector-neutrality-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,endpoints=entries,admission_seconds=4800,deadline=DEADLINE.isoformat(),real_policy_outcomes_observed=0,references={},new_H_products=0))
    print('FROZEN',len(entries),sha(HERE/'FREEZE.json'),flush=True)
if __name__=='__main__':main()
