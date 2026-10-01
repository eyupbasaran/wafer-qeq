"""Freeze fresh common-policy science without changing any parent evidence."""
from common import *
q=read(HERE/'PIPELINE_QUALIFICATION.json');need(q['status']=='PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE','Qualified common policy')
for name,pin in q['files'].items():need(sha(HERE/name)==pin,'Qualified source unchanged')
old=read(INPUT_ROOT/'FREEZE.json');files=dict(old['files']);references=dict(old['references'])
for path,pin in files.items():need(sha(ROOT/path)==pin,'Original source/input unchanged')
for path,pin in references.items():need(sha(ROOT/path)==pin,'Original separate reference unchanged')
for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'PIPELINE_QUALIFICATION.json',HERE/'engine-qualification-v1.json',HERE/'exposed-return-qualification.npz',INPUT_ROOT/'FREEZE.json',ROOT/'endpoint_neutralization_20261001_v1/PROTOCOL.json',ROOT/'endpoint_neutralization_20261001_v1/replay_saved.py',ROOT/'endpoint_neutralization_20261001_v1/saved-full-gate-v1/RESULT.json']:
    files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='common-bounded-neutrality-full-campaign-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=references,
    parent_freeze_sha256=sha(INPUT_ROOT/'FREEZE.json'),real_candidate_solves=0,
    exposure='Existing water/CHO performance and AuO first seven projected-Jacobi returns, including saved correction qualification; not an untouched holdout',
    reference_access_policy='Separate references authenticated here and opened only after terminal timing science by auditors'))
print('FROZEN_COMMON_POLICY',sha(HERE/'FREEZE.json'),len(files),len(references))
