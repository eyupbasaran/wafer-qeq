"""One-attempt serial science/audit drivers with whole-window admission."""
import sys,subprocess,time,argparse
from common import *
from io_contract import verify
def main(mode):
    verify();need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>(6060 if mode=='science' else 3360),'Full remaining bounds and closure fit')
    out=HERE/('campaign-driver-v1' if mode=='science' else 'audit-driver-v1');out.mkdir();start=time.monotonic();rows=[];failure=None
    jobs=schedule() if mode=='science' else [dict(case=c,part=part,policy=p) for p in POLICIES for c in CASES for part in (range(2) if c=='water' else range(1))]
    save(out/'intent.json',dict(mode=mode,jobs=jobs,limit_seconds=90 if mode=='science' else 180,retry=False,freeze_sha256=sha(HERE/'FREEZE.json')))
    try:
        for j in jobs:
            if mode=='science':cap=HERE/f"capture-{j['policy']}-{j['case']}-r{j['repeat']}";args=['campaign.py',j['case'],str(j['repeat']),j['policy']]
            else:cap=HERE/f"audit-capture-{j['policy']}-{j['case']}-p{j['part']}";args=['audit.py',j['case'],str(j['part']),j['policy']]
            cmd=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit',('90' if mode=='science' else '180'),str(HERE/args[0]),*args[1:]]
            child=subprocess.run(cmd,check=False);r=read(cap/'result.json');rows.append(dict(job=j,capture=cap.relative_to(HERE).as_posix(),**r))
            need(child.returncode==0 and r['passed'] and r['known_terminated'],'Terminal successful shard required; never retry')
            print('COMPLETE',mode,j,flush=True)
    except BaseException as exc:failure=repr(exc)
    save(out/'result.json',dict(status='COMPLETE' if failure is None and len(rows)==len(jobs) else 'FAILED_OR_PARTIAL',shards=rows,failure=failure,wall_seconds=time.monotonic()-start))
    return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('science','audit'));raise SystemExit(main(p.parse_args().mode))
