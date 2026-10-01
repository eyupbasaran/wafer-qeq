"""Exact union of 900 completed-case audits; not a complete 2100-endpoint study."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE/'reconcile.py').read_text()
changes=[
 ("need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','Timing campaign complete')", "need(read(HERE/'campaign-driver-v1/result.json')['status']=='FAILED_OR_PARTIAL','Preserved known partial campaign')"),
 ('for case in CASES:',"for case in ('water','cho'):"),
 ('audit-capture-{case}-p{part}-v1','audit-capture-{case}-p{part}-v2'),
 ('audit-{case}-p{part}-v1','audit-{case}-p{part}-v2'),
 ("HERE/'SUMMARY.json'","HERE/'COMPLETED_CASE_SUMMARY.json'"),
 ('2100','900'),
 ("status='PASS_ALL_900_ENDPOINTS'", "status='PASS_ALL_900_COMPLETED_CASE_ENDPOINTS'"),
 ('total_endpoints=900,',"planned_campaign_endpoints=2100,parent_campaign_status='FAILED_OR_PARTIAL',partial_AuO_records=14,unrecorded_planned_endpoints=1186,total_endpoints=900,")]
for old,new in changes:
    assert source.count(old)>=1,old;source=source.replace(old,new)
exec(compile(source,'completed-case-only-reconciliation','exec'))
