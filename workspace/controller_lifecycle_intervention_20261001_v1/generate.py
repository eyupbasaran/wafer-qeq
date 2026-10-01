"""Mechanical byte copies and narrowly scoped auditor routing; no science."""
from common import *
for name in ('engines.py','candidate.py','repair_audit.py','io_contract.py','qualify.py'):
    with (HERE/name).open('xb') as f:f.write((PARENT/name).read_bytes())
s=(PARENT/'audit.py').read_text()
changes=[
    ("def run(case,part):", "def run(case,part,policy):\n    global OUT\n    need(policy in POLICIES,'Closed policy');OUT=HERE/policy/'evidence-v1'"),
    ("out=HERE/f'audit-{case}-p{part}-v1'", "out=HERE/policy/f'audit-{case}-p{part}-v1'"),
    ("cap=HERE/f'capture-{case}-r{rep}/result.json'", "cap=HERE/policy/f'capture-{case}-r{rep}/result.json'"),
    ("need(r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'Recorded owned-object release')", "need(set(r['lifetime_after_release'])=={'controller','H64','fp32_operator'} and all(type(v) is bool for v in r['lifetime_after_release'].values()),'Liveness schema')\n            if policy=='release':need(not any(r['lifetime_after_release'].values()),'Recorded owned-object release')"),
    ("case=case,part=part,", "case=case,part=part,policy=policy,"),
    ("v=p.parse_args();run(v.case,v.part)", "p.add_argument('policy',choices=POLICIES);v=p.parse_args();run(v.case,v.part,v.policy)")
]
for old,new in changes:
    need(s.count(old)==1,'Unique mechanical auditor replacement '+old);s=s.replace(old,new)
compile(s,str(HERE/'audit.py'),'exec')
with (HERE/'audit.py').open('x',encoding='utf8') as f:f.write(s)
save(HERE/'GENERATION.json',dict(status='PASS',parent_files={n:sha(PARENT/n) for n in ('engines.py','candidate.py','repair_audit.py','io_contract.py','qualify.py','audit.py')},auditor_replacements=changes))
