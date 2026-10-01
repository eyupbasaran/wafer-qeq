"""Freeze the complete prespecified intervention after synthetic qualification."""
from common import *
q=read(HERE/'PIPELINE_QUALIFICATION_V2.json');need(q['status']=='PASS_SYNTHETIC_LIFECYCLE_AND_NUMERICAL_EQUIVALENCE','Preparation passed')
for name,pin in q['files'].items():need(sha(HERE/name)==pin,'Qualified source unchanged')
old=read(PARENT/'FREEZE.json');files=dict(old['files']);references=dict(old['references'])
for path,pin in {**files,**references}.items():need(sha(ROOT/path)==pin,'Parent custody unchanged')
for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'CLOCK_QUALIFICATION.json',HERE/'PIPELINE_QUALIFICATION_V2.json',HERE/'PREPARATION_REPAIR.json',HERE/'GENERATION.json',PARENT/'FREEZE.json']:
    files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='frozen-lifecycle-intervention-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=references,
    schedule=schedule(),planned_endpoints=3600,parent_freeze_sha256=sha(PARENT/'FREEZE.json'),real_candidate_solves=0,
    reference_access_policy='Candidate has no reference loader. References audited only after all science terminal.'))
print('FROZEN',sha(HERE/'FREEZE.json'),len(files),len(references))
