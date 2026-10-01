"""Mechanical scope-limited adaptation of preserved complete harness."""
from common import *
def put(name,text):
    with (HERE/name).open('x',encoding='utf8') as f:f.write(text)
def replace(s,a,b):
    need(s.count(a)==1,'Unique transformation '+a[:70]);return s.replace(a,b)
source=ROOT/'controller_lifecycle_intervention_20261001_v1'
for name in ('telemetry.py','io_contract.py','repair_audit.py'):put(name,(source/name).read_text())
s=(source/'campaign.py').read_text()
s=replace(s,'active.builder.guard=guard;order=method_order(rep)','active.builder.guard=guard;order=method_order(case)')
s=s.replace('inverse,guard)','inverse,guard,policy=policy)').replace('op,H,chi,guard)','op,H,chi,guard,policy=policy)')
s=replace(s,"if policy=='release':control.A=None;control.M=None",'control.A=None;control.M=None')
s=replace(s,"if policy=='release':need(not any(alive.values()),'Released owned objects')","need(not any(alive.values()),'Released owned objects')")
s=replace(s,"incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32)\n                    q0=active.predict(history,n);used=steps.copy()", "if synthetic is None:\n                        fixed=HERE/'starts-v1'/case/arm/f'frame-{step}.npz'\n                        need(sha(fixed)==frozen['files'][fixed.relative_to(ROOT).as_posix()],'Fixed-start identity')\n                        with np.load(fixed,allow_pickle=False) as z:\n                            need(set(z.files)=={'history_incoming','q_initial','history_steps'},'Solver-only fixed-start schema')\n                            incoming=z['history_incoming'].copy();expected=z['q_initial'].copy();used=z['history_steps'].tolist()\n                        q0=active.predict(list(incoming),n)\n                        need(q0.tobytes()==expected.tobytes(),'Identical recomputed fixed predictor')\n                    else:\n                        incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32)\n                        q0=active.predict(history,n);used=steps.copy()")
s=replace(s,"neutrality_repair=control.repair_records,","neutrality_repair=control.repair_records,neutrality_certificates=control.certificates,")
put('campaign.py',s)
save(HERE/'GENERATION.json',dict(source={p.relative_to(ROOT).as_posix():sha(p) for p in source.glob('*.py') if p.name in ('campaign.py','telemetry.py','io_contract.py','repair_audit.py')},generated={p.name:sha(p) for p in HERE.glob('*.py')},real_solves=0))
print('GENERATED')
