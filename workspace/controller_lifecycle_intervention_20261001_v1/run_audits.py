"""Bounded terminal-only audit sequence; no automatic retry."""
import subprocess,sys,time
from common import *
def main():
    need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','All science terminal')
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>3300,'Remaining audit plus custody reserve')
    out=HERE/'audit-driver-v1';out.mkdir();start=time.perf_counter();results=[];error=None
    jobs=[]
    for p in POLICIES:
        for c in CASES:
            for part in range(2 if c=='water' else 1):jobs.append((HERE/p/f'audit-capture-{c}-p{part}-v1',180,'audit.py',[c,str(part),p]))
        jobs.append((HERE/p/'comparison-capture-v1',180,'compare_parent.py',[p]))
    jobs.extend([(HERE/'ledger-capture-v1',180,'check_ledger.py',[]),(HERE/'reconcile-capture-v1',90,'reconcile.py',[])])
    save(out/'intent.json',dict(jobs=[dict(output=str(a),limit=b,script=c,args=d) for a,b,c,d in jobs],automatic_retry=False))
    try:
        for cap,limit,script,args in jobs:
            command=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit',str(limit),str(HERE/script),*args]
            child=subprocess.run(command,check=False);r=read(cap/'result.json');results.append(dict(script=script,args=args,**r))
            need(child.returncode==0 and r['passed'] and r['known_terminated'],'Known audit failure; stop')
    except BaseException as exc:error=repr(exc)
    save(out/'result.json',dict(status='COMPLETE' if error is None else 'FAILED_OR_PARTIAL',jobs=results,error=error,wall_seconds=time.perf_counter()-start))
    return 0 if error is None else 2
if __name__=='__main__':raise SystemExit(main())
