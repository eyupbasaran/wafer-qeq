"""Freeze all source, baseline trace and separate reference identities once."""
from common import *
q=read(HERE/'PIPELINE_QUALIFICATION_V2.json');need(q['status']=='PASS_SYNTHETIC_GATE_PIPELINE' and q['injected_numeric_failure_checks']==5,'All synthetic branches qualified')
for n,h in q['files'].items():need(sha(HERE/n)==h,'Pipeline-qualified code unchanged')
need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>4800,'Full bounded campaign and closure admission')
parent=read(PARENT/'FREEZE.json');files=dict(parent['files']);refs=dict(parent['references'])
for rel,h in files.items():need(sha(ROOT/rel)==h,'Frozen parent dependencies')
for rel,h in refs.items():need(sha(ROOT/rel)==h,'Frozen separate reference identity')
for case in CASES:
    tp=PARENT/f'evidence-v1/{case}-r0/terminal.json';t=read(tp);need(t['status']=='COMPLETE','Complete parent')
    files[tp.relative_to(ROOT).as_posix()]=sha(tp)
    for e in t['frames']:
        rp=PARENT/'evidence-v1'/e['result_path'];need(sha(rp)==e['result_sha256'],'Parent record identity');r=read(rp)
        xp=PARENT/'evidence-v1'/r['trace_path'];need(sha(xp)==r['trace_sha256'],'Parent trace identity')
        for p in (rp,xp):files[p.relative_to(ROOT).as_posix()]=sha(p)
for p in HERE.glob('*'):
    if p.suffix in ('.py','.json','.md'):files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='fixed-simple-control-saved-endpoint-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=refs,
    parent_freeze_sha256=sha(PARENT/'FREEZE.json'),real_case_proposals=0,deadline=DEADLINE.isoformat(),full_admission_seconds=4800))
print('FROZEN_SAVED_ENDPOINT_CONTROLS',sha(HERE/'FREEZE.json'),len(files),len(refs))
