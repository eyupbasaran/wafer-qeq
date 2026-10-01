import argparse,shutil,traceback
from common import *
from candidate import evaluate
def run(part):
    verify();out=HERE/f'evidence-p{part}-v1';out.mkdir();start=time.monotonic();rows=[];written=0;failure=None
    entries=[r for r in read(HERE/'INPUTS.json')['entries'] if r['shard']==part]
    save(out/'intent.json',dict(part=part,entries=len(entries),attempts=1,freeze_sha256=sha(HERE/'FREEZE.json')))
    try:
        for e in entries:
            need(time.monotonic()-start<150 and written<128*1024**2 and shutil.disk_usage(HERE).free>8*1024**3,'Worker bounds')
            q=vector(e);before=q.tobytes();w=time.perf_counter_ns();c=time.process_time_ns();r,t=evaluate(q);timing=dict(wall_ns=time.perf_counter_ns()-w,cpu_ns=time.process_time_ns()-c)
            need(q.tobytes()==before,'No mutation');d=out/e['id'];d.mkdir();packed(d/'arrays.npz',q=q,**t);written+=(d/'arrays.npz').stat().st_size
            save(d/'result.json',dict(input=e,result=r,arrays_sha256=sha(d/'arrays.npz'),bookkeeping=timing));rows.append(dict(path=(d/'result.json').relative_to(HERE).as_posix(),sha256=sha(d/'result.json')))
    except BaseException as exc:failure=dict(error=repr(exc),traceback=traceback.format_exc())
    save(out/'terminal.json',dict(status='COMPLETE' if failure is None and len(rows)==len(entries) else 'FAILED_OR_PARTIAL',records=rows,failure=failure,wall_seconds=time.monotonic()-start,freeze_sha256=sha(HERE/'FREEZE.json'),new_H=0,new_solves=0))
    print('WORKER',part,len(rows),failure,flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('part',type=int,choices=SHARDS);raise SystemExit(run(p.parse_args().part))
