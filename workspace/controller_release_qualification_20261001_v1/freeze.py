"""Freeze correctness coverage after exact and synthetic qualification."""
from common import *
q=read(HERE/'PIPELINE_QUALIFICATION.json');need(q['status']=='PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE','Qualified common lattice policy')
for name,pin in q['files'].items():need(sha(HERE/name)==pin,'Qualified code unchanged')
old=read(INPUT_ROOT/'FREEZE.json');files=dict(old['files']);references=dict(old['references'])
for path,pin in files.items():need(sha(ROOT/path)==pin,'Original solver sources and inputs unchanged')
for path,pin in references.items():need(sha(ROOT/path)==pin,'Original separate references unchanged')
probe=ROOT/'neutrality_lattice_prefix_20261001_v1'
for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'PIPELINE_QUALIFICATION.json',HERE/'engine-qualification-v1.json',HERE/'exposed-return-qualification.npz',INPUT_ROOT/'FREEZE.json',probe/'PROTOCOL.json',probe/'candidate.py',probe/'FREEZE.json',probe/'evidence-v1/RESULT.json',probe/'evidence-v1/arrays.npz']:
    files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='paid-controller-release-correctness-coverage-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=references,
    parent_freeze_sha256=sha(INPUT_ROOT/'FREEZE.json'),real_candidate_solves=0,
    exposure='All84 source frames and420 original endpoints exposed; exact lifecycle qualification, no holdout or performance claim',
    reference_access_policy='Separate references opened by auditors only after science terminal; candidate has no reference interface'))
print('FROZEN_CORRECTNESS_ONLY',sha(HERE/'FREEZE.json'),len(files),len(references))
