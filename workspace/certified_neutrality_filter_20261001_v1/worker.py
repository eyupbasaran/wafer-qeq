"""Bounded unchanged-vector filter evaluation with full interval traces."""
import argparse,shutil,traceback
from common import *
from candidate import evaluate
def run(case,part):
    verify();out=HERE/f'evidence-{case}-p{part}-v1';out.mkdir();start=time.monotonic();records=[];written=0;failure=None
    save(out/'intent.json',dict(case=case,part=part,attempts=1,freeze_sha256=sha(HERE/'FREEZE.json')))
    try:
        for entry in inputs(case,part):
            need(time.monotonic()-start<150 and written<128*1024**2 and shutil.disk_usage(HERE).free>8*1024**3,'Worker bounds')
            q=vector(entry);before=q.tobytes();w=time.perf_counter_ns();c=time.process_time_ns();result,trace=evaluate(q)
            costs=dict(wall_ns=time.perf_counter_ns()-w,cpu_ns=time.process_time_ns()-c)
            need(q.tobytes()==before,'No mutation');d=out/entry['id'];d.mkdir();packed(d/'arrays.npz',q=q,**trace);written+=(d/'arrays.npz').stat().st_size
            r=dict(input=entry,result=result,bookkeeping=costs,arrays_sha256=sha(d/'arrays.npz'));save(d/'result.json',r)
            records.append(dict(path=(d/'result.json').relative_to(HERE).as_posix(),sha256=sha(d/'result.json')))
        need(len(records)==len(inputs(case,part)),'Complete shard')
    except BaseException as e:failure=dict(error=repr(e),traceback=traceback.format_exc())
    result=dict(status='COMPLETE' if failure is None else 'FAILED_OR_PARTIAL',records=records,failure=failure,wall_seconds=time.monotonic()-start,evidence_bytes=written,new_H_products=0,reference_reads=0,freeze_sha256=sha(HERE/'FREEZE.json'))
    save(out/'terminal.json',result);print(result['status'],case,part,len(records),flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('part',type=int);a=p.parse_args();raise SystemExit(run(a.case,a.part))
