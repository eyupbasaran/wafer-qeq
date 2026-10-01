"""One fixed local reduction shard; no solver, H or reference access."""
import argparse,shutil,traceback
from common import *
from policies import evaluate,bits
def run(case,part):
    f=verify();out=HERE/f'evidence-{case}-p{part}-v1';out.mkdir();start=time.monotonic();rows=[];failure=None
    save(out/'intent.json',dict(case=case,part=part,freeze_sha256=sha(HERE/'FREEZE.json'),attempts=1,new_H_products=0))
    pins={(r['case'],r['arm'],r['step']):r for r in f['endpoints']}
    try:
        for step in steps(case,part):
            for arm in ARMS:
                need(time.monotonic()-start<150 and shutil.disk_usage(HERE).free>8*1024**3,'Worker bounds')
                p,r,t,idx,q=record(case,arm,step);before=q.tobytes();h=hashlib.sha256(before).hexdigest();need(h==pins[(case,arm,step)]['q_sha256'],'Frozen exact vector')
                outcomes={};costs={}
                for policy in POLICIES:
                    w=time.perf_counter_ns();c=time.process_time_ns();outcomes[policy]=evaluate(q,policy)
                    costs[policy]=dict(cpu_ns=time.process_time_ns()-c,wall_ns=time.perf_counter_ns()-w)
                old=r['checkpoints'][idx];orig=outcomes['numpy32'];need(orig['status']=='FINITE','Original finite gate')
                need([orig[k] for k in ('sum_bits','l1_bits','ratio_bits')]==[bits(old[k]) for k in ('charge','l1','xi')],'Exact preserved original scalar bits')
                need(before==q.tobytes(),'No mutation')
                rows.append(dict(case=case,arm=arm,step=step,n=len(q),q_sha256=h,baseline_index=idx,original_gate=old,policies=outcomes,bookkeeping=costs))
        need(len(rows)==len(steps(case,part))*5,'Complete shard')
    except BaseException as exc:failure=dict(error=repr(exc),traceback=traceback.format_exc())
    terminal=dict(status='COMPLETE' if failure is None else 'FAILED_OR_PARTIAL',records=rows,failure=failure,wall_seconds=time.monotonic()-start,freeze_sha256=sha(HERE/'FREEZE.json'),new_H_products=0,new_charge_vectors=0,reference_reads=0)
    need(len(json.dumps(terminal))<64*1024**2,'Evidence cap');save(out/'terminal.json',terminal)
    print(terminal['status'],case,part,len(rows),flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('part',type=int);a=p.parse_args();raise SystemExit(run(a.case,a.part))
