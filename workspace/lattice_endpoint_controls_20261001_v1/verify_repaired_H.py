"""Post-timing independent correction-H replay and all repeat trace identities."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import time
import numpy as np
from collections import defaultdict
from common import *
import io_contract as io
def main():
    start=time.monotonic();QUAL=ROOT/'lattice_endpoint_qualification_20261001_v1'
    need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','All timing terminal first')
    need(read(HERE/'SUMMARY.json')['status']=='PASS_ALL_2100_ENDPOINTS','Primary independent audits first')
    def guard():need(time.monotonic()-start<120,'Replay bound')
    pairs=[];groups=defaultdict(list);correction_count=0
    for case in CASES:
        qt=read(QUAL/f'evidence-v1/{case}-r0/terminal.json')
        for entry in qt['frames']:
            qpath=QUAL/'evidence-v1'/entry['result_path'];need(sha(qpath)==entry['result_sha256'],'Qualifying record')
            q=read(qpath);source=QUAL/'evidence-v1'/q['trace_path'];need(sha(source)==q['trace_sha256'],'Qualifying trace')
            for rep in range(REPEATS):
                guard();p=HERE/f'evidence-v1/{case}-r{rep}/{q["arm"]}/frame-{q["step"]}/result.json';r=read(p)
                trace=HERE/'evidence-v1'/r['trace_path']
                need(sha(trace)==r['trace_sha256']==q['trace_sha256'],'Actual repeat trace identity')
                for key in ('status','stop','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','checkpoints','input_sha256','factor_sha256'):
                    need(r[key]==q[key],'Exact qualifying numerical record '+key)
                correction_count+=r['neutrality_corrections'];pairs.append(dict(case=case,repeat=rep,arm=q['arm'],step=q['step'],trace_sha256=r['trace_sha256']))
            if q['neutrality_corrections']:
                with np.load(source,allow_pickle=False) as z:
                    for index in (1,2):groups[(case,q['step'])].append((q['arm'],index,z['checkpoint_q'][index].copy(),z['checkpoint_Hq'][index].copy()))
    need(len(pairs)==2100,'Every repeated endpoint compared')
    checked=[];products=0
    for (case,step),items in groups.items():
        guard();info=io.index(case);frame=next(f for f in info['frames'] if f['step']==step);H,chi=io.load_frame(frame,info['n'])
        with np.load(INPUT_ROOT/'inputs-v1'/case/'geometry.npz',allow_pickle=False) as z:p=z['permutation']
        H=H[p,:][:,p].tocsr();H.sort_indices();values=np.stack([x[2] for x in items]);actual=np.zeros_like(values)
        # Independent CSR row traversal, batched over saved vectors; no timed-H helper.
        for row in range(H.shape[0]):
            if row%32==0:guard()
            total=np.zeros(len(items),dtype=np.float32);c=np.zeros_like(total)
            for j in range(H.indptr[row],H.indptr[row+1]):
                prod=np.multiply(H.data[j],values[:,H.indices[j]],dtype=np.float32)
                y=np.subtract(prod,c,dtype=np.float32);t=np.add(total,y,dtype=np.float32)
                c=np.subtract(np.subtract(t,total,dtype=np.float32),y,dtype=np.float32);total=t
            actual[:,row]=total
        for j,(arm,index,q,hp) in enumerate(items):
            need(actual[j].tobytes()==hp.tobytes(),'Every selected correction H replayed bitwise')
            products+=1;checked.append(dict(case=case,step=step,arm=arm,checkpoint=index))
    save(HERE/'REPAIRED_H_AUDIT.json',dict(status='PASS_ALL_REPEATED_TRACES_AND_CORRECTION_H',repeat_trace_count=len(pairs),pairs=pairs,
        qualifying_correction_H_products=products,products=checked,balanced_corrected_returns=correction_count,
        qualified_repaired_returns=products//2,scope='Every before/after H at qualifying corrected returns, and actual byte equality of every balanced repeat trace to qualification',
        all_other_checkpoint_H_replayed=False,full_library_recurrence_replayed=False,wall_seconds=time.monotonic()-start))
    print('PASS_ALL_REPEATED_TRACES_AND_CORRECTION_H',len(pairs),products,correction_count)
if __name__=='__main__':main()
