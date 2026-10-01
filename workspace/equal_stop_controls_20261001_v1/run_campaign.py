"""Eight serial bounded shards. Known failure stops; uncertain jobs never repeat."""
import subprocess,sys,time
from datetime import datetime,timezone
from common import *

def main():
    verify()
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>3000,'All hard bounds including audit/archive/closure fit')
    launcher=ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'
    capture=HERE/'campaign-driver-v1';capture.mkdir()
    save(capture/'intent.json',dict(shards=8,outer_seconds_each=180,automatic_retry=False,freeze_sha256=sha(HERE/'FREEZE.json')))
    started=time.perf_counter();results=[]
    for case in ('water','cho'):
        for rep in range(REPEATS):
            output=HERE/f'capture-{case}-r{rep}'
            command=[sys.executable,'-B',str(launcher),'--output',str(output),'--limit','180',str(HERE/'campaign.py'),case,str(rep)]
            # The reviewed launcher owns the only numerical child and enforces
            # termination itself; this parent does not spawn competing science.
            result=subprocess.run(command,check=False)
            r=read(output/'result.json');results.append(dict(case=case,repeat=rep,**r))
            need(result.returncode==0 and r['passed'] and r['known_terminated'],'Shard failed: stop, no retry')
            print('SHARD_COMPLETE',case,rep,flush=True)
    save(capture/'result.json',dict(status='COMPLETE',shards=results,wall_seconds=time.perf_counter()-started))
    return 0
if __name__=='__main__':raise SystemExit(main())
