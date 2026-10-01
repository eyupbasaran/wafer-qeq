"""Six bounded independent audit shards, then one exact union reconciliation."""
import subprocess,sys,time
from common import *
def main():
    need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','Timing must be terminal')
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>2200,'All audit and preservation bounds fit')
    out=HERE/'audit-driver-v1';out.mkdir();start=time.perf_counter();records=[];error=None
    save(out/'intent.json',dict(parts=[(c,p) for c in CASES for p in range(2 if c=='water' else 1)],
        auditor_sha256=sha(HERE/'audit.py'),reconciler_sha256=sha(HERE/'reconcile.py'),outer_seconds_per_audit=180,automatic_retry=False))
    launcher=ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'
    try:
        for case in CASES:
            for part in range(2 if case=='water' else 1):
                cap=HERE/f'audit-capture-{case}-p{part}-v1'
                cmd=[sys.executable,'-B',str(launcher),'--output',str(cap),'--limit','180',str(HERE/'audit.py'),case,str(part)]
                child=subprocess.run(cmd,check=False);r=read(cap/'result.json');records.append(dict(case=case,part=part,**r))
                need(child.returncode==0 and r['passed'] and r['known_terminated'],'Known failed audit; stop without retry')
        cap=HERE/'reconcile-capture-v1'
        child=subprocess.run([sys.executable,'-B',str(launcher),'--output',str(cap),'--limit','90',str(HERE/'reconcile.py')],check=False)
        need(child.returncode==0 and read(cap/'result.json')['passed'],'Union reconciliation')
    except BaseException as exc:error=repr(exc)
    save(out/'result.json',dict(status='COMPLETE' if error is None else 'FAILED_OR_PARTIAL',parts=records,failure=error,wall_seconds=time.perf_counter()-start))
    return 0 if error is None else 2
if __name__=='__main__':raise SystemExit(main())
