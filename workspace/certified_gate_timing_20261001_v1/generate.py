"""Prospectively prescribe repeated complete fixed-start measurements."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'certified_gate_integration_20261001_v1'
def put(name,s):
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)
def replace(s,a,b):
    assert s.count(a)==1,a[:90];return s.replace(a,b)
s=(OLD/'common.py').read_text().replace('REPEATS=1','REPEATS=3')
s=replace(s,'def method_order(case):\n    i=CASES.index(case);','def method_order(case,rep=0):\n    i=(CASES.index(case)+rep)%len(ARMS);')
s=replace(s,"return [dict(case=c,repeat=0,policy=p,order=list(method_order(c))) for i,c in enumerate(CASES) for p in (POLICIES if i%2==0 else POLICIES[::-1])]","return [dict(case=c,repeat=r,policy=p,order=list(method_order(c,r))) for r in range(REPEATS) for i,c in enumerate(CASES) for p in (POLICIES if (i+r)%2==0 else POLICIES[::-1])]")
put('common.py',s)
for name in ('engines.py','telemetry.py','io_contract.py','repair_audit.py','qualify.py','audit.py'):put(name,(OLD/name).read_text())
s=(OLD/'campaign.py').read_text()
s=replace(s,'active.builder.guard=guard;order=method_order(case)','active.builder.guard=guard;order=method_order(case,rep)')
s=replace(s,"need(elapsed<150 and", "need(elapsed<70 and")
s=replace(s,'Internal150s and closure margin','Internal70s and closure margin')
put('campaign.py',s)
s=(OLD/'prepare.py').read_text().replace('planned_endpoints=840','planned_endpoints=2520')
s=replace(s,"HERE/'AUDIT_GENERATION.json'","HERE/'TIMING_PLAN.json'")
put('prepare.py',s)
s=(OLD/'driver.py').read_text()
s=replace(s,"(5700 if mode=='science' else 3360)","(6060 if mode=='science' else 3360)")
s=replace(s,"f\"capture-{j['policy']}-{j['case']}-r0\";args=['campaign.py',j['case'],'0',j['policy']]","f\"capture-{j['policy']}-{j['case']}-r{j['repeat']}\";args=['campaign.py',j['case'],str(j['repeat']),j['policy']]")
s=replace(s,"'--limit','180'","'--limit',('90' if mode=='science' else '180')")
s=replace(s,'limit_seconds=180','limit_seconds=90 if mode==\'science\' else 180')
put('driver.py',s)
with (HERE/'GENERATION.json').open('x') as f:json.dump({'parent':str(OLD),'source':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OLD.glob('*.py')},'changes':['Three complete repeats, fresh process for every case and policy','Rotate method positions by case and repetition; alternate paired policy order','70s internal and 90s external science wall cap, numerical limits unchanged','No new chemistry claim; fixed shared starts remain historical'],'candidate_runs':0},f,indent=2)
with (HERE/'TIMING_PLAN.json').open('x') as f:json.dump({'repeats':3,'science_shards':30,'audit_shards':12,'science_external_seconds':90,'audit_external_seconds':180,'total_admission_seconds':6660,'preparation':600,'science':2700,'audit':2160,'publication':600,'closure':600,'scope':'All five original cases and five controls, two policies; no case selection','primary':'Whole case shard wall time, descriptive paired values for all three repetitions','secondary':['Whole child supervisor time','Paid method components','Actual H products and corrections'],'no_claims':['unseen chemistry validation','native wafer performance','general speedup','independent implementation or laboratory replication']},f,indent=2)
print('GENERATED_TIMING_REPLICATION')
