"""Explicit prospective adaptations; no original source or outcome is edited."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'matched_projected_controls_20261001_v1'
def emit(name,changes):
    text=(OLD/name).read_text()
    for before,after,count in changes:
        assert text.count(before)==count,(name,before,text.count(before),count)
        text=text.replace(before,after)
    compile(text,name,'exec')
    with (HERE/name).open('x',newline='\n') as f:f.write(text)
emit('common.py',[("DEADLINE=datetime", "INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'\nDEADLINE=datetime",1)])
emit('io_contract.py',[
    ('from common import HERE,ROOT,','from common import HERE,ROOT,INPUT_ROOT,',1),
    ("read(HERE/'inputs-v1'", "read(INPUT_ROOT/'inputs-v1'",1),
    ("path=HERE/frame['path']","path=INPUT_ROOT/frame['path']",1)])
emit('campaign.py',[
    ("geometry=HERE/'inputs-v1'","geometry=INPUT_ROOT/'inputs-v1'",1),
    ("counts=dict(op.count),inverse_calls=delta", "counts=dict(op.count),neutrality_corrections=control.correction_attempts,inverse_calls=delta",1)])
for name in ('run_campaign.py','run_audits.py','reconcile.py','qualify.py'):emit(name,[])
emit('audit.py',[
    ("r['counts']['H32_krylov']==0","r['counts'].get('H32_krylov',0)==0",1),
    ("HERE/'inputs-v1'","INPUT_ROOT/'inputs-v1'",1),
    ("HERE/'references-v1'","INPUT_ROOT/'references-v1'",2),
    ("rp=HERE/rf['path']","rp=INPUT_ROOT/rf['path']",1),
    ("need(labels in (['initial'],['initial','direct_return' if direct else 'library_return']),'Exact common gate opportunities')", """base_label='direct_return' if direct else 'library_return'
                expected=['initial'] if len(labels)==1 else ['initial',base_label]+[base_label+'_neutrality_'+str(i) for i in range(1,len(labels)-1)]
                need(labels==expected and 1<=len(labels)<=4,'Exact common bounded gate opportunities')
                need(r['neutrality_corrections']==max(0,len(labels)-2),'All extra corrections recorded')
                for j in range(2,len(labels)):
                    previous=r['checkpoints'][j-1]
                    need(not previous['accepted'] and previous['eta']<=float(np.float32(5e-7)) and previous['xi']>2**-24,'Only neutrality-only return failure can trigger correction')""",1),
    ("source=t['q_initial'] if j==0 else (t['direct_q64'] if direct else t['library_x'][:n]).astype(np.float32)", "source=t['q_initial'] if j==0 else ((t['direct_q64'] if direct else t['library_x'][:n]).astype(np.float32) if j==1 else cq[j-1])",1)])
p=json.loads((OLD/'PROTOCOL.json').read_bytes())
p.update(schema='prospective-common-bounded-neutralization-v1',status='PREQUALIFICATION_NOT_LAUNCHED',
 question='Does a common reference-free bounded endpoint correction preserve the unchanged gates and permit complete accepted-cost comparison on all five prescribed cases?',
 exposed_data='Water and CHO fully exposed; AuO first seven projected-Jacobi records and post-hoc ten-state qualification exposed. FeOH3/ZnOH2 source references qualified but candidate performance unobserved. This is not untouched holdout validation.',
 endpoint_policy='At library/direct return only, when residual passes but neutrality fails, apply at most two extra P2 plus full Kahan-H gates, stopping at first full pass. If residual fails, do not retry correction. Initial gate and library-info rejection unchanged. Same policy for all five arms.',
 paid_extra_work='Each correction is inside solve cost; all projections, scalar reductions and additional full H products charged. Every intermediate checked vector and scalar retained. No retry of the old failed campaign.',
 old_failure='matched_projected_controls_20261001_v1 remains FAILED_OR_PARTIAL and its original AuO rejection unchanged',
 hypothesis_origin='endpoint_neutralization_20261001_v1 exact full-gate saved-vector replay; one additional P2 passed the exposed frame. No general effectiveness inferred.',
 source_preparation='Reuse exact frozen common inputs, geometry and separate references from the matched parent without modifying or recreating them.',
 not_claimed=['unseen water/CHO performance','unseen AuO frame6 correction','new projection or FSAI theory','native speedup','publication readiness','full library recurrence replay'])
with (HERE/'PROTOCOL.json').open('x') as f:json.dump(p,f,indent=2)
print('GENERATED_PROSPECTIVE_COMMON_POLICY')
