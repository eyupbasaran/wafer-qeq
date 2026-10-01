"""Preserved publisher, with one shared480s wall envelope across all modes."""
from pathlib import Path
from datetime import datetime,timezone
import json,time,sys
HERE=Path(__file__).resolve().parent;clock=HERE/'PUBLICATION_CLOCK.json'
if sys.argv[1]=='prepare':
    now=time.time();end=min(now+480,datetime(2026,10,1,8,50,tzinfo=timezone.utc).timestamp())
    assert end-now>400,'Complete publication and final closure must fit'
    with clock.open('x') as f:json.dump(dict(start_epoch=now,end_epoch=end,limit_seconds=480,retry=False),f,indent=2)
end=json.loads(clock.read_bytes())['end_epoch']
def bounded_timeout(requested):
    remaining=end-time.time();assert remaining>10,'Shared publication bound reached; inspect, never blindly retry'
    return min(requested,remaining-5)
p=HERE/'publish.py';s=p.read_text();assert s.count('timeout=timeout)')==1
exec(compile(s.replace('timeout=timeout)','timeout=bounded_timeout(timeout))'),str(p),'exec'))
