"""Three serial completed-case audits only after all timing has stopped."""
import subprocess,sys,time
from common import *
START=time.perf_counter();records=[]
need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>1500,'Audit and closure bounds')
out=HERE/'completed-audit-driver-v2';out.mkdir()
save(out/'intent.json',dict(parts=[('water',0),('water',1),('cho',0)],scope='900 completed endpoints only; AuO remains partial/rejected',automatic_retry=False,wrapper_sha256=sha(HERE/'audit_completed_v2.py')))
error=None
try:
    for case,part in [('water',0),('water',1),('cho',0)]:
        cap=HERE/f'audit-capture-{case}-p{part}-v2'
        r=subprocess.run([sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit','180',str(HERE/'audit_completed_v2.py'),case,str(part)],check=False)
        value=read(cap/'result.json');records.append(dict(case=case,part=part,**value))
        need(r.returncode==0 and value['passed'],'Audit failed; no retry')
except BaseException as exc:error=repr(exc)
save(out/'result.json',dict(status='COMPLETE' if error is None else 'FAILED_OR_PARTIAL',parts=records,failure=error,wall_seconds=time.perf_counter()-START))
raise SystemExit(0 if error is None else 2)
