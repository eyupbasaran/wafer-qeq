"""Compare every saved numerical field and raw trace to the qualified parent."""
from common import *
import numpy as np
PARENT=ROOT/'lattice_endpoint_qualification_20261001_v1'
def main():
    summary=read(HERE/'SUMMARY.json');need(summary['status']=='PASS_ALL_420_ENDPOINTS','All endpoints independently accepted')
    fields=('case','repeat','arm','step','status','stop','updates','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','checkpoints','input_sha256','reference_reads')
    records=0;arrays=0;factor_arrays=0;release_seconds=0.;source={}
    for case in CASES:
        for row in read(HERE/f'evidence-v1/{case}-r0/terminal.json')['frames']:
            new=HERE/'evidence-v1'/row['result_path'];old=PARENT/'evidence-v1'/row['result_path']
            n=read(new);p=read(old);need(sha(new)==row['result_sha256'],'New record custody')
            for field in fields:need(n[field]==p[field],'Same numerical field '+field)
            need(n['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'All three objects released')
            need(n['components_seconds']['controller_release']>=0,'Paid release')
            release_seconds+=n['components_seconds']['controller_release']
            for key,sha_key in (('trace_path','trace_sha256'),('factor_path','factor_sha256')):
                if n[key] is None:need(p[key] is None,'No added factor');continue
                npth=HERE/'evidence-v1'/n[key];ppth=PARENT/'evidence-v1'/p[key]
                need(sha(npth)==n[sha_key] and sha(ppth)==p[sha_key],'Raw array custody')
                with np.load(npth,allow_pickle=False) as a,np.load(ppth,allow_pickle=False) as b:
                    need(set(a.files)==set(b.files),'Same raw array schema')
                    for name in a.files:
                        need(a[name].dtype==b[name].dtype and a[name].shape==b[name].shape and a[name].tobytes()==b[name].tobytes(),'Bitwise original array '+name)
                        if key=='trace_path':arrays+=1
                        else:factor_arrays+=1
            records+=1;source[new.relative_to(ROOT).as_posix()]=sha(new)
    need(records==420,'Complete prescribed scope')
    save(HERE/'PARENT_COMPARISON.json',dict(status='PASS_ALL420_EXACT_NUMERICAL_TRACES_AND_RELEASE',records=records,trace_arrays=arrays,
        factor_array_comparisons=factor_arrays,factor_comparisons_include_reused_same_factor=True,release_seconds=release_seconds,
        parent_freeze_sha256=sha(PARENT/'FREEZE.json'),freeze_sha256=sha(HERE/'FREEZE.json'),records_sha256=source,
        performance_claim=False,old_timing_cause_established=False))
    print('PASS_ALL420_EXACT_NUMERICAL_TRACES_AND_RELEASE',records,arrays,release_seconds)
if __name__=='__main__':main()
