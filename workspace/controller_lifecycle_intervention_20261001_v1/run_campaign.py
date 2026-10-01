"""One admission, forty serial fresh processes, no retry."""
import subprocess,sys,time,shutil
from common import *
from io_contract import verify
def main():
    verify();remaining=(DEADLINE-datetime.now(timezone.utc)).total_seconds()
    need(remaining>10800,'Full process, audit, publication and closure bounds fit')
    need(shutil.disk_usage(HERE).free>60*1024**3,'Full evidence plus archive reserve')
    out=HERE/'campaign-driver-v1';out.mkdir();start=time.perf_counter();results=[];error=None
    save(out/'intent.json',dict(schedule=schedule(),planned_endpoints=3600,outer_seconds_each=180,full_reserve_seconds=10800,
        remaining_seconds=remaining,freeze_sha256=sha(HERE/'FREEZE.json'),automatic_retry=False,utc=datetime.now(timezone.utc).isoformat()))
    for policy in POLICIES:(HERE/policy).mkdir(exist_ok=True)
    try:
        for row in schedule():
            c,r,p=row['case'],row['repeat'],row['policy'];cap=HERE/p/f'capture-{c}-r{r}'
            cmd=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit','180',str(HERE/'campaign.py'),c,str(r),p]
            child=subprocess.run(cmd,check=False);result=read(cap/'result.json');results.append(dict(**row,**result))
            need(child.returncode==0 and result['passed'] and result['known_terminated'],'Failed/uncertain shard; no later launch')
            need(read(HERE/p/f'evidence-v1/{c}-r{r}/terminal.json')['status']=='COMPLETE','Complete terminal record')
            print('SHARD_COMPLETE',len(results),c,r,p,flush=True)
    except BaseException as exc:error=repr(exc)
    save(out/'result.json',dict(status='COMPLETE' if error is None and len(results)==40 else 'FAILED_OR_PARTIAL',shards=results,failure=error,wall_seconds=time.perf_counter()-start))
    return 0 if error is None and len(results)==40 else 2
if __name__=='__main__':raise SystemExit(main())
