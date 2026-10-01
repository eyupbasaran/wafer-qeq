"""Read-only numerical diagnosis of all seven saved AuO endpoints; no solver."""
import time,math
import numpy as np
from common import *
import io_contract as io
START=time.monotonic();freeze=io.verify();out=HERE/'auo-rejection-diagnosis-v1';out.mkdir()
term=read(HERE/'evidence-v1/AuO-r0/terminal.json');need(term['status']=='FAILED_OR_PARTIAL' and term['record_count']==7,'Exact partial source')
cap=read(HERE/'capture-AuO-r0/result.json');need(cap['known_terminated'] and cap['returncode']==2,'Known rejected child')
a=load('rejection_independent_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=lambda:need(time.monotonic()-START<60,'Diagnosis budget')
index=io.index('AuO');frames={r['step']:r for r in index['frames']};refs={r['step']:r for r in read(HERE/'references-v1/AuO/INDEX.json')['frames']}
rows=[]
for entry in term['frames']:
    path=HERE/'evidence-v1'/entry['result_path'];need(sha(path)==entry['result_sha256'],'Record identity');r=read(path)
    trace=HERE/'evidence-v1'/r['trace_path'];need(sha(trace)==r['trace_sha256'],'Trace identity')
    H,chi=io.load_frame(frames[r['step']],index['n']);refpath=HERE/refs[r['step']]['path'];need(sha(refpath)==refs[r['step']]['sha256'],'Reference identity')
    with np.load(refpath,allow_pickle=False) as z:gold=z['q_reference']
    with np.load(trace,allow_pickle=False) as t:
        q=t['final_q'];x=t['library_x'];raw32=x.astype(np.float32)
        quality=a.quality(H,chi.astype(np.float64),q.astype(np.float64),gold)
        values=[];v=raw32.copy()
        for stage in range(3):
            s32=np.sum(v,dtype=np.float32);s64=math.fsum(float(y) for y in v);l1=math.fsum(abs(float(y)) for y in v)
            values.append(dict(stage='cast' if stage==0 else 'projection'+str(stage),sum32=float(s32),true_sum_of_represented_FP32=s64,
                sum32_rounding_error=float(s32)-s64,independent_scaled_neutrality=abs(s64)/l1,
                max_charge_error=float(np.max(np.abs(v.astype(np.float64)-gold)))))
            if stage<2:v=np.subtract(v,np.divide(s32,np.float32(len(v)),dtype=np.float32),dtype=np.float32)
        need(v.tobytes()==q.tobytes(),'Exact cast plus two projection reproduction')
        gradient=H.astype(np.float64)@x+chi.astype(np.float64);projected=gradient-np.mean(gradient)
        need(r['stop']['library_info']==0,'Library convergence')
        rows.append(dict(step=r['step'],original_online_status=r['status'],library_info=0,updates=r['updates'],
            saved_online_gate=r['checkpoints'][-1],independent_quality=quality,
            fp64_library_sum=math.fsum(x),fp64_library_projected_residual=float(np.linalg.norm(projected)/np.linalg.norm(chi.astype(np.float64)-np.mean(chi.astype(np.float64)))),
            postcast_projection_stages=values,trace_sha256=r['trace_sha256']))
save(out/'RESULT.json',dict(status='PASS_SAVED_REJECTION_DIAGNOSIS_ONLY',rows=rows,
    source_terminal_sha256=sha(HERE/'evidence-v1/AuO-r0/terminal.json'),no_solver_runs=True,
    original_online_rejection_unchanged=True,thresholds_unchanged=True,wall_seconds=time.monotonic()-START))
print('DIAGNOSIS',rows[-1])
