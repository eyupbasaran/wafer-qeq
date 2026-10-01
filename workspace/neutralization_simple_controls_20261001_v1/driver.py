"""Serial bounded workers; never retries failed or uncertain execution."""
import argparse,subprocess,sys
from common import *
def main(mode):
    verify();out=HERE/f'{mode}-driver-v1';out.mkdir();start=time.monotonic();results=[];failure=None
    if mode=='science':need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>4800,'Entire remaining campaign admitted')
    else:need(read(HERE/'science-driver-v1/result.json')['status']=='COMPLETE','Science completed before audit')
    save(out/'intent.json',dict(mode=mode,shards=SHARDS,attempts_per_shard=1,utc=datetime.now(timezone.utc).isoformat()))
    for case,part in SHARDS:
        capture=HERE/f"{'capture' if mode=='science' else 'audit-capture'}-{case}-p{part}-v1"
        args=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(capture),'--limit','180',str(HERE/('worker.py' if mode=='science' else 'audit.py')),case,str(part)]
        try:
            proc=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=190)
            with (out/f'{case}-p{part}-stdout.txt').open('xb') as f:f.write(proc.stdout)
            with (out/f'{case}-p{part}-stderr.txt').open('xb') as f:f.write(proc.stderr)
            receipt=read(capture/'result.json');results.append(receipt)
            need(proc.returncode==0 and receipt['passed'] and receipt['known_terminated'],'Known successful bounded child')
            print(mode,case,part,'COMPLETE',flush=True)
        except BaseException as exc:failure=repr(exc);break
    save(out/'result.json',dict(status='COMPLETE' if failure is None and len(results)==8 else 'FAILED_OR_PARTIAL',shards=results,failure=failure,wall_seconds=time.monotonic()-start))
    return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['science','audit']);a=p.parse_args();raise SystemExit(main(a.mode))
