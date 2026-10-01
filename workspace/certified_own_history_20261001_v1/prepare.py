"""Pin existing inputs and parent evidence before any own-history outcomes."""
import numpy as np
from common import *
def main():
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>4440,'All science, audits, publication and closure fit')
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
    need(len(parents)==845,'Five parent terminals and 420 record/trace pairs')
    for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.md',HERE/'QUALIFICATION.json',HERE/'GENERATION.json',PARENT/'FREEZE.json',ROOT/'certified_neutrality_filter_20261001_v1/candidate.py',ROOT/'certified_neutrality_filter_20261001_v1/checker.py']:
        files[p.relative_to(ROOT).as_posix()]=sha(p)
    save(HERE/'FREEZE.json',dict(schema='certified-own-history-integration-v1',files=files,references=references,parent_evidence=parents,schedule=schedule(),planned_endpoints=840,utc=datetime.now(timezone.utc).isoformat(),real_candidate_solves=0,exposure='All 84 source frames previously exposed; each policy commits only its own accepted last-four charge history; no new MD feedback or holdout'))
    print('FROZEN',sha(HERE/'FREEZE.json'))
if __name__=='__main__':main()
