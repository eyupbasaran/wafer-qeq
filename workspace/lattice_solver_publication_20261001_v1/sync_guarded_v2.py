"""First receipt-only sync, with its own 180 s bound after verified publication.

The original 480 s publication envelope has elapsed. Publication completed and
was verified within it; no receipt synchronizer was started. This is not an
upload retry and does not alter scientific data or the prior timing envelope.
"""
from pathlib import Path
import json,time
HERE=Path(__file__).resolve().parent
assert not list(HERE.glob('sync-*.txt')), 'Inspect prior sync state; never retry blindly'
assert not (HERE/'SYNC_PUSH_INTENT.json').exists()
receipt=json.loads((HERE/'GITHUB_RECEIPT.json').read_bytes())
assert receipt['status']=='VERIFIED_PRIVATE_BRANCH_RELEASE'
start=time.time();end=min(start+180,1790845200-600)
assert end-start>=170
clock=dict(start_epoch=start,end_epoch=end,limit_seconds=180,attempts=1,
           purpose='first receipt-only sync; publication already verified',
           original_upload_retried=False,science_launched=False)
with (HERE/'RECEIPT_SYNC_CLOCK.json').open('x') as f:json.dump(clock,f,indent=2)
def bounded_timeout(requested):
    remaining=end-time.time()
    assert remaining>10,'Receipt sync bound reached; inspect authoritative state'
    return min(requested,remaining-5)
p=HERE/'sync_followup.py';s=p.read_text();assert s.count('timeout=90)')==1
s=s.replace('timeout=90)','timeout=bounded_timeout(90))')
a="'sync_followup.py','generate_tools.py','make_sources.py'"
assert s.count(a)==1
s=s.replace(a,a+",'publish_guarded.py','sync_guarded.py','sync_guarded_v2.py','PUBLICATION_CLOCK.json','RECEIPT_SYNC_CLOCK.json'")
exec(compile(s,str(p),'exec'))
