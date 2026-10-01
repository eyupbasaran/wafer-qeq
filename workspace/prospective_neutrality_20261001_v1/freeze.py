"""Freeze fresh inputs and qualified code before any new-seed solver execution."""
from common import *
def main():
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>3360,'All solver, audit, publication and closure bounds fit')
    q=read(HERE/'QUALIFICATION.json');need(q['status']=='PASS_SYNTHETIC_FIXED_GATE_INTEGRATION','Synthetic exact regression')
    for name,pin in q['files'].items():need(sha(HERE/name)==pin,'Qualified code unchanged')
    source=ROOT/'prospective_chemistry_sources_20261001_v1'
    need(read(source/'SUMMARY.json')['status']=='PASS_ALL_THREE_PRESCRIBED_SOURCES','Every prescribed source qualified')
    need(read(source/'PROTOCOL.json')['recipe']['seed']==20261002,'Prescribed seed')
    old=read(ROOT/'certified_gate_integration_20261001_v1/FREEZE.json');files={};references={}
    for name,pin in old['files'].items():
        if name.endswith('.py'):
            need(sha(ROOT/name)==pin,'Preserved dependency');files[name]=pin
    for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.md',HERE/'QUALIFICATION.json',HERE/'GENERATION.json',*sorted((HERE/'inputs-v1').rglob('*')),source/'PROTOCOL.json',source/'PREPARATION.json',source/'SUMMARY.json']:
        if p.is_file():files[p.relative_to(ROOT).as_posix()]=sha(p)
    for p in sorted((HERE/'references-v1').rglob('*')):
        if p.is_file():references[p.relative_to(ROOT).as_posix()]=sha(p)
    need(sum(len(read(HERE/'inputs-v1'/c/'INDEX.json')['frames']) for c in CASES)==48,'All 48 prescribed frames')
    save(HERE/'FREEZE.json',dict(schema='prospective-own-history-neutrality-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=references,schedule=schedule(),planned_endpoints=480,real_candidate_solves=0,exposure='New prescribed velocity seed within three previously exposed chemical families; not new chemical diversity',reference_access_policy='Separated references opened by post-terminal auditors only; campaign sees exact solver-only schema'))
    print('FROZEN',sha(HERE/'FREEZE.json'))
if __name__=='__main__':main()
