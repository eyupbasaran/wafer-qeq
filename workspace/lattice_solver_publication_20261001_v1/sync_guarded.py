"""Bound and archive the existing one-attempt receipt synchronizer."""
from pathlib import Path
import json,time
HERE=Path(__file__).resolve().parent;end=json.loads((HERE/'PUBLICATION_CLOCK.json').read_bytes())['end_epoch']
def bounded_timeout(requested):
    remaining=end-time.time();assert remaining>10,'Shared publication bound reached; inspect, never blindly retry'
    return min(requested,remaining-5)
p=HERE/'sync_followup.py';s=p.read_text();assert s.count('timeout=90)')==1
s=s.replace('timeout=90)','timeout=bounded_timeout(90))')
a="'sync_followup.py','generate_tools.py','make_sources.py'"
assert s.count(a)==1
s=s.replace(a,a+",'publish_guarded.py','sync_guarded.py','PUBLICATION_CLOCK.json'")
exec(compile(s,str(p),'exec'))
