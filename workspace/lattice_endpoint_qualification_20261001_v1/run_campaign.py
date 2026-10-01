"""Five serial correctness-coverage shards, no retries after known or uncertain failure."""
import subprocess,sys,time
from common import *
from io_contract import verify
def main():
    verify();need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>3600,'All science, audits and closure bounds fit')
    need(datetime.now(timezone.utc)<datetime(2026,10,1,6,tzinfo=timezone.utc),'Latest full-campaign admission')
    capture=HERE/'campaign-driver-v1';capture.mkdir();results=[];start=time.perf_counter();failure=None
    save(capture/'intent.json',dict(shards=5,planned_endpoints=420,outer_seconds_each=180,full_admission_seconds=3600,automatic_retry=False,freeze_sha256=sha(HERE/'FREEZE.json')))
    try:
        for case in CASES:
            for rep in range(REPEATS):
                out=HERE/f'capture-{case}-r{rep}'
                command=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(out),'--limit','180',str(HERE/'campaign.py'),case,str(rep)]
                child=subprocess.run(command,check=False);r=read(out/'result.json');results.append(dict(case=case,repeat=rep,**r))
                need(child.returncode==0 and r['passed'] and r['known_terminated'],'Shard failed: no fallback/retry or later timing shard')
                print('SHARD_COMPLETE',case,rep,flush=True)
    except BaseException as exc:failure=repr(exc)
    save(capture/'result.json',dict(status='COMPLETE' if len(results)==5 and failure is None else 'FAILED_OR_PARTIAL',shards=results,failure=failure,wall_seconds=time.perf_counter()-start))
    return 0 if failure is None and len(results)==5 else 2
if __name__=='__main__':raise SystemExit(main())
