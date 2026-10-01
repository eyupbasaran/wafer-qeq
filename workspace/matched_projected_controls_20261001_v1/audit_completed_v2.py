"""Audit only completed cases after an explicitly terminal partial campaign.

No solver rerun, no numerical gate change and no reclassification of the AuO
online rejection. The original complete-campaign audit remains unchanged.
"""
from common import *
f=read(HERE/'FREEZE.json');p=HERE/'audit.py';need(sha(p)==f['files'][p.relative_to(ROOT).as_posix()],'Frozen original numerical audit')
terminal=read(HERE/'campaign-driver-v1/result.json')
need(terminal['status']=='FAILED_OR_PARTIAL' and len(terminal['shards'])==11,'Exact stopped campaign')
need(all(r['known_terminated'] and r['failure'] is None for r in terminal['shards']),'All requested children terminal')
need(all(r['passed'] for r in terminal['shards'][:10]) and terminal['shards'][-1]['case']=='AuO' and terminal['shards'][-1]['repeat']==0 and terminal['shards'][-1]['returncode']==2,'Ten completed shards then known AuO rejection')
need({p.name for p in (HERE/'evidence-v1').iterdir()}=={f"{r['case']}-r{r['repeat']}" for r in terminal['shards']},'No later evidence shard')
source=p.read_text()
changes=[
 ("need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','All timing science terminal before references')", "need(case in ('water','cho'),'Completed-case audit only; failed AuO excluded from success claims')"),
 ("out=HERE/f'audit-{case}-p{part}-v1'", "out=HERE/f'audit-{case}-p{part}-v2'"),
 ("full_case_custody_history_cost_verified=True,all_checkpoint_H_replayed=False", "parent_campaign_status='FAILED_OR_PARTIAL',completed_case_only=True,full_case_custody_history_cost_verified=True,all_checkpoint_H_replayed=False")]
for old,new in changes:
    need(source.count(old)==1,'Exact scope-only audit adaptation');source=source.replace(old,new)
exec(compile(source,'frozen-audit-completed-cases-v2','exec'))
