"""Partition validation, not science: preserve the original 150-second cap.

The original all-water audit reached its final bound guard after 162 seconds;
it is failed, not accepted. Two disjoint 10-frame checks retain every scalar,
endpoint and exact-trace check, full history checks and custody verification.
Only the reconciled union can authorize a full-case statement.
"""
import argparse
from common import *
p=HERE/'audit.py';raw=p.read_bytes()
need(sha(p)==read(HERE/'FREEZE.json')['files']['library_controls_20261001_v1/audit.py'],'Frozen original auditor')
source=raw.decode();changes=[
 ('def run(case):','def run(case,part):'),
 ("out=HERE/f'audit-{case}-v1'", "out=HERE/f'audit-{case}-v2-p{part}'"),
 ('    info=case_info(case)\n', "    info=dict(case_info(case));all_rows=rows.copy();info['steps']=info['steps'][part*10:(part+1)*10]\n    need(case=='water' and len(info['steps'])==10,'Closed disjoint audit part')\n    rows=[r for r in rows if r['step'] in info['steps']]\n"),
 ("        H,z,reference,rc=a.load_frame(f['step'],f['manifest_sha256'])", "        if f['step'] not in info['steps']:continue\n        H,z,reference,rc=a.load_frame(f['step'],f['manifest_sha256'])"),
 ("for r in sorted((r for r in rows if r['repeat']==rep and r['arm']==arm)", "for r in sorted((r for r in all_rows if r['repeat']==rep and r['arm']==arm)"),
 ("result=dict(status='PASS_ALL_ENDPOINTS'", "result=dict(audit_part=part,selected_steps=info['steps'],status='PASS_ALL_ENDPOINTS'"),
 ("p.add_argument('case',choices=['water','cho']);run(p.parse_args().case)", "p.add_argument('case',choices=['water']);p.add_argument('part',type=int,choices=[0,1]);args=p.parse_args();run(args.case,args.part)")]
for before,after in changes:
    need(source.count(before)==1,'Unique partition anchor '+before);source=source.replace(before,after)
exec(compile(source,str(p)+'-disjoint-parts-v2','exec'))
