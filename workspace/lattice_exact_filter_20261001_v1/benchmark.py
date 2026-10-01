"""Five paired component-only repetitions; all cases/families retained."""
import gc,platform,sys
from collections import defaultdict
from common import *
from candidate import evaluate,old
def main():
    verify();need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>1560,'Reconciliation publication and closure fit');need(read(HERE/'audit-driver-v1/result.json')['status']=='COMPLETE','All qualification audits terminal')
    start=time.monotonic();groups=defaultdict(list);expected={}
    for part in SHARDS:
        for r in read(HERE/f'audit-p{part}-v1/result.json')['vectors']:expected[r['id']]=r['accepted']
    for e in read(HERE/'INPUTS.json')['entries']:
        q=vector(e);groups[(e['population'],e['case'] if e['population']=='exposed-real' else e['family'])].append((e,q))
    need(len(groups)==16 and len(expected)==1828,'All16 prescribed groups and1828 vectors')
    rows=[]
    for rep in range(5):
        for gi,(key,inputs) in enumerate(groups.items()):
            order=('interval','lattice') if (rep+gi)%2==0 else ('lattice','interval');results={}
            for method in order:
                fun=old.evaluate if method=='interval' else evaluate;wall=cpu=0;branches={}
                for e,q in inputs:
                    need(time.monotonic()-start<150,'Benchmark bound');before=q.tobytes();w=time.perf_counter_ns();c=time.process_time_ns();r,t=fun(q);cpu+=time.process_time_ns()-c;wall+=time.perf_counter_ns()-w
                    need(r['accepted']==expected[e['id']] and q.tobytes()==before,'Same independently accepted exact decision and unchanged q');branches[r['branch']]=branches.get(r['branch'],0)+1
                    del r,t
                results[method]=dict(wall_ns=wall,cpu_ns=cpu,branches=branches)
            rows.append(dict(repeat=rep,population=key[0],group=key[1],vectors=len(inputs),order=order,results=results))
    save(HERE/'BENCHMARK.json',dict(status='PASS_FIVE_PAIRED_COMPONENT_REPETITIONS',pairs=rows,methods=['interval','lattice'],repeats=5,vectors=1828,function_calls=18280,numpy=np.__version__,python=sys.version,platform=platform.platform(),gc_enabled=gc.isenabled(),scope='Loaded q to decision plus full per-candidate certificate construction; excludes input loading, post-call checking, serialization and destruction of returned trace; not solver latency or deployment timing',wall_seconds=time.monotonic()-start,new_solves=0))
    print('BENCHMARK_PASSED80_PAIRS')
if __name__=='__main__':main()
