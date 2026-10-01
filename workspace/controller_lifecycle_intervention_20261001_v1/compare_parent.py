"""Exact per-policy comparison with every corresponding qualified parent array."""
import argparse,numpy as np,time
from common import *
def main(policy):
    need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','All science terminal')
    start=time.perf_counter();arrays=factors=records=0;sources={};out=HERE/policy/'evidence-v1'
    fields=('case','arm','step','status','stop','updates','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','checkpoints','input_sha256','reference_reads')
    for case in CASES:
        pt=read(PARENT/f'evidence-v1/{case}-r0/terminal.json');old={}
        for entry in pt['frames']:
            path=PARENT/'evidence-v1'/entry['result_path'];need(sha(path)==entry['result_sha256'],'Parent record custody');r=read(path);old[(r['arm'],r['step'])]=r
        for rep in range(REPEATS):
            for entry in read(out/f'{case}-r{rep}/terminal.json')['frames']:
                need(time.perf_counter()-start<150,'Comparison bound')
                path=out/entry['result_path'];need(sha(path)==entry['result_sha256'],'New record custody');r=read(path);p=old[(r['arm'],r['step'])]
                for field in fields:need(r[field]==p[field],'Same numeric '+field)
                for key,pin in (('trace_path','trace_sha256'),('factor_path','factor_sha256')):
                    if r[key] is None:need(p[key] is None,'Absent factor');continue
                    npth=out/r[key];ppth=PARENT/'evidence-v1'/p[key]
                    need(sha(npth)==r[pin] and sha(ppth)==p[pin],'Raw array custody')
                    with np.load(npth,allow_pickle=False) as a,np.load(ppth,allow_pickle=False) as b:
                        need(set(a.files)==set(b.files),'Identical schema')
                        for k in a.files:
                            need(a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and a[k].tobytes()==b[k].tobytes(),'Bitwise original trace '+k)
                            if key=='trace_path':arrays+=1
                            else:factors+=1
                records+=1;sources[path.relative_to(ROOT).as_posix()]=sha(path)
    need(records==1800,'Full policy scope')
    save(HERE/policy/'PARENT_COMPARISON.json',dict(status='PASS_1800_EXACT_NUMERICAL_TRACES',records=records,trace_arrays=arrays,factor_array_comparisons=factors,
        reused_factor_comparisons_not_unique=True,records_sha256=sources,parent_freeze_sha256=sha(PARENT/'FREEZE.json'),freeze_sha256=sha(HERE/'FREEZE.json'),wall_seconds=time.perf_counter()-start))
    print('EXACT_PARENT',policy,records,arrays)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('policy',choices=POLICIES);main(p.parse_args().policy)
