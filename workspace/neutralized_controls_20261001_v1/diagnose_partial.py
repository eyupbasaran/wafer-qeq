"""Independent diagnosis of all 14 partial AuO records, no solver or repair."""
import time,math
from fractions import Fraction
import numpy as np
from common import *
import io_contract as io
START=time.monotonic();freeze=io.verify();out=HERE/'partial-diagnosis-v1';out.mkdir()
need(read(HERE/'campaign-driver-v1/result.json')['status']=='FAILED_OR_PARTIAL','Science terminal')
t=read(HERE/'evidence-v1/AuO-r0/terminal.json');need(t['record_count']==14,'All partial records')
a=load('neutralized_partial_independent',ROOT/'fsai_reuse_decision_20260929_v1/audit.py')
a.guard=lambda:need(time.monotonic()-START<90,'Diagnosis bound')
idx=io.index('AuO');frames={f['step']:f for f in idx['frames']}
refs={f['step']:f for f in read(INPUT_ROOT/'references-v1/AuO/INDEX.json')['frames']};rows=[]
for entry in t['frames']:
    path=HERE/'evidence-v1'/entry['result_path'];need(sha(path)==entry['result_sha256'],'Exact record');r=read(path)
    tp=HERE/'evidence-v1'/r['trace_path'];need(sha(tp)==r['trace_sha256'],'Exact saved arrays')
    H,chi=io.load_frame(frames[r['step']],idx['n']);rp=INPUT_ROOT/refs[r['step']]['path'];need(sha(rp)==refs[r['step']]['sha256'],'Separate reference')
    with np.load(rp,allow_pickle=False) as z:gold=z['q_reference']
    with np.load(tp,allow_pickle=False) as z:
        q=z['final_q'];cq=z['checkpoint_q'];x=z['library_x'];raw=x.astype(np.float32);stages=[];v=raw.copy()
        need(r['stop']['library_info']==0,'Converged recurrence')
        for j in range(1,len(cq)):
            v=a.p2(v);need(v.tobytes()==cq[j].tobytes(),'Every prescribed endpoint P2 reproduced')
            exact_sum=sum((Fraction(float(y)) for y in v),Fraction());l1=sum((abs(Fraction(float(y))) for y in v),Fraction())
            stages.append(dict(checkpoint=j,exact_sum_numerator=exact_sum.numerator,exact_sum_denominator=exact_sum.denominator,
                exact_neutrality=float(abs(exact_sum)/l1),exact_neutrality_pass=bool(abs(exact_sum)*2**24<=l1),
                full_online=r['checkpoints'][j],same_as_previous_return=bool(j>1 and cq[j].tobytes()==cq[j-1].tobytes())))
        need(v.tobytes()==q.tobytes(),'Returned last checked vector')
        quality=a.quality(H,chi.astype(np.float64),q.astype(np.float64),gold)
        fixed=a.p2(q).tobytes()==q.tobytes()
        rows.append(dict(step=r['step'],original_status=r['status'],corrections=r['neutrality_corrections'],quality=quality,
            stages=stages,P2_fixed_point=fixed,trace_sha256=r['trace_sha256']))
save(out/'RESULT.json',dict(status='PASS_PARTIAL_SAVED_EVIDENCE_DIAGNOSIS',rows=rows,original_statuses_unchanged=True,candidate_solves=0,
    all_terminal_records_included=True,wall_seconds=time.monotonic()-START,
    limitation='Independent equation and exact sum checks of saved outputs; no full original H replay or new accepted-solver claim'))
print('ALL_PARTIAL',len(rows),'independent_pass',sum(x['quality']['joint_pass'] for x in rows),'corrections',sum(x['corrections'] for x in rows))
print('LAST',rows[-1])
