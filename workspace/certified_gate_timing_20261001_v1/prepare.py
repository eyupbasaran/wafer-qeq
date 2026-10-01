"""Extract solver-only fixed starts and freeze before any integration outcomes."""
import numpy as np
from common import *
def main():
    q=read(HERE/'QUALIFICATION.json');need(q['status']=='PASS_SYNTHETIC_FIXED_GATE_INTEGRATION','Synthetic qualification')
    for n,pin in q['files'].items():need(sha(HERE/n)==pin,'Qualified source unchanged')
    old=read(PARENT/'FREEZE.json');files=dict(old['files']);references=dict(old['references']);parents={};starts=[]
    for name,pin in {**files,**references}.items():need(sha(ROOT/name)==pin,'Preserved parent identity')
    need(read(PARENT/'SUMMARY.json')['status']=='PASS_ALL_420_ENDPOINTS','Complete accepted parent')
    for case in CASES:
        root=PARENT/'evidence-v1';tp=root/f'{case}-r0/terminal.json';term=read(tp);parents[tp.relative_to(ROOT).as_posix()]=sha(tp)
        for entry in term['frames']:
            rp=root/entry['result_path'];need(sha(rp)==entry['result_sha256'],'Parent record identity');r=read(rp)
            tr=root/r['trace_path'];need(sha(tr)==r['trace_sha256'],'Parent trace identity')
            for p in (rp,tr):parents[p.relative_to(ROOT).as_posix()]=sha(p)
            dst=HERE/'starts-v1'/case/r['arm']/f"frame-{r['step']}.npz";dst.parent.mkdir(parents=True,exist_ok=True)
            with np.load(tr,allow_pickle=False) as z,dst.open('xb') as f:
                np.savez_compressed(f,q_initial=z['q_initial'],history_incoming=z['history_incoming'],history_steps=np.asarray(r['history_steps'],dtype=np.int64))
            files[dst.relative_to(ROOT).as_posix()]=sha(dst);starts.append(dict(case=case,arm=r['arm'],step=r['step'],path=dst.relative_to(ROOT).as_posix(),source_trace=tr.relative_to(ROOT).as_posix()))
    need(len(starts)==420,'All fixed starts, none selected by outcome')
    save(HERE/'STARTS.json',dict(starts=starts,parents=parents,exposed=True))
    for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.md',HERE/'QUALIFICATION.json',HERE/'STARTS.json',HERE/'GENERATION.json',HERE/'TIMING_PLAN.json',PARENT/'FREEZE.json',ROOT/'certified_neutrality_filter_20261001_v1/candidate.py',ROOT/'certified_neutrality_filter_20261001_v1/checker.py']:
        files[p.relative_to(ROOT).as_posix()]=sha(p)
    save(HERE/'FREEZE.json',dict(schema='certified-fixed-start-integration-v1',files=files,references=references,parent_evidence=parents,schedule=schedule(),planned_endpoints=2520,utc=datetime.now(timezone.utc).isoformat(),real_candidate_solves=0,exposure='All chemistry inputs and parent starts previously exposed; no holdout'))
    print('FROZEN',sha(HERE/'FREEZE.json'))
if __name__=='__main__':main()
