import argparse,subprocess,sys
from common import *
def main(mode):
    verify();need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>(3000 if mode=='science' else 2280),'All remaining bounds fit')
    out=HERE/f'{mode}-driver-v1';out.mkdir();start=time.monotonic();rows=[];failure=None
    save(out/'intent.json',dict(mode=mode,parts=list(SHARDS),limit_seconds=180,retry=False))
    try:
        for part in SHARDS:
            cap=HERE/f'{"capture" if mode=="science" else "audit-capture"}-p{part}-v1';script='worker.py' if mode=='science' else 'audit.py'
            cmd=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit','180',str(HERE/script),str(part)]
            child=subprocess.run(cmd,check=False);r=read(cap/'result.json');rows.append(dict(part=part,**r));need(child.returncode==0 and r['passed'] and r['known_terminated'],'No automatic retry after failed or uncertain child');print('TERMINAL',mode,part,flush=True)
    except BaseException as exc:failure=repr(exc)
    save(out/'result.json',dict(status='COMPLETE' if failure is None else 'FAILED_OR_PARTIAL',rows=rows,failure=failure,wall_seconds=time.monotonic()-start));return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('science','audit'));raise SystemExit(main(p.parse_args().mode))
