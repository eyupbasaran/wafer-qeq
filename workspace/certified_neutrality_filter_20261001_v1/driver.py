"""Sixteen supervised serial shards per phase, no automatic retry."""
import argparse,subprocess,sys
from common import *
def main(mode):
    verify();out=HERE/f'{mode}-driver-v1';out.mkdir();start=time.monotonic();results=[];failure=None
    if mode=='science':need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>7800,'All bounds admitted')
    else:need(read(HERE/'science-driver-v1/result.json')['status']=='COMPLETE','All science terminal')
    save(out/'intent.json',dict(mode=mode,shards=SHARDS,attempts_per_shard=1))
    for case,part in SHARDS:
        capture=HERE/f"{'capture' if mode=='science' else 'audit-capture'}-{case}-p{part}-v1"
        args=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(capture),'--limit','180',str(HERE/('worker.py' if mode=='science' else 'audit.py')),case,str(part)]
        try:
            p=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=190)
            for suffix,raw in (('stdout',p.stdout),('stderr',p.stderr)):
                with (out/f'{case}-p{part}-{suffix}.txt').open('xb') as f:f.write(raw)
            r=read(capture/'result.json');results.append(r);need(p.returncode==0 and r['passed'] and r['known_terminated'],'Known successful bounded child')
            print(mode,case,part,'COMPLETE',flush=True)
        except BaseException as e:failure=repr(e);break
    save(out/'result.json',dict(status='COMPLETE' if failure is None and len(results)==16 else 'FAILED_OR_PARTIAL',shards=results,failure=failure,wall_seconds=time.monotonic()-start))
    return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['science','audit']);a=p.parse_args();raise SystemExit(main(a.mode))
