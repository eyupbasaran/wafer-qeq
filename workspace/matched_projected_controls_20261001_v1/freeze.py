"""Freeze full campaign, all solver inputs, and separately authenticated references."""
import inspect
from scipy.sparse.linalg import cg,minres
from common import *
need(read(HERE/'PIPELINE_QUALIFICATION.json')['status']=='PASS_SYNTHETIC_PIPELINE_AND_CLOSED_INPUT_SCHEMA','Pipeline qualified')
for name,pin in read(HERE/'PIPELINE_QUALIFICATION.json')['files'].items():need(sha(HERE/name)==pin,'Pipeline source remained qualified')
old=read(ROOT/'library_controls_20261001_v1/FREEZE.json');files={};references={}
for name,pin in old['files'].items():
    if name.endswith('.py'):
        need(sha(ROOT/name)==pin,'Preserved dependency');files[name]=pin
for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'PIPELINE_QUALIFICATION.json',HERE/'engine-qualification-v2.json',
          *sorted((HERE/'inputs-v1').rglob('*')),Path(inspect.getsourcefile(cg)),Path(inspect.getsourcefile(minres))]:
    if p.is_file():files[p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()]=sha(p)
for p in (HERE/'references-v1').rglob('*'):
    if p.is_file():references[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='matched-projected-full-campaign-v1',utc=datetime.now(timezone.utc).isoformat(),
    files=files,references=references,real_candidate_solves=0,reference_access_policy='Separate refs hashed here before science and opened only by post-terminal auditors, never by campaign'))
print('FROZEN',sha(HERE/'FREEZE.json'),len(files),len(references))
