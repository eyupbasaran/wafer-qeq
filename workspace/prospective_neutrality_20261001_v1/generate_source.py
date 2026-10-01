"""Create a new prescribed source namespace; never modify historical inputs."""
import hashlib,json,shutil
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'new_chemistry_sources_20261001_v1';NEW=ROOT/'prospective_chemistry_sources_20261001_v1'
deadline=datetime(2026,10,1,9,tzinfo=timezone.utc)
assert (deadline-datetime.now(timezone.utc)).total_seconds()>7800
NEW.mkdir()
def put(name,data):
    with (NEW/name).open('xb') as f:f.write(data)
for name in ('remote_run.py','remote_custody.py','qualify.py','validate_source.py','summarize.py','SOURCE_RECEIPT.json'):
    put(name,(OLD/name).read_bytes())
shutil.copytree(OLD/'original-source',NEW/'original-source')
s=(OLD/'prepare.py').read_text();assert s.count('500.0 20261001')==1
put('prepare.py',s.replace('500.0 20261001','500.0 20261002').encode())
s=(OLD/'control.py').read_text();assert s.count("'qeq-newchem-'")==1
put('control.py',s.replace("'qeq-newchem-'","'qeq-prospective-neutrality-'").encode())
p=json.loads((OLD/'PROTOCOL.json').read_bytes())
p.update(schema='prospective-three-chemistry-seed-20261002-v1',purpose='Prescribed unseen source sequences for own-history legacy versus certified neutrality gate comparison; same chemistry families are exposed, this seed is not.',comparison_before_candidate_outputs='All five preserved solver controls; legacy and certified neutrality policies; each policy has its own accepted-charge predictor history; same residual and quality gates, 200 updates and 400 H caps; 16 frames per chemistry. No source selection or parameter tuning after outcomes. All results and failures retained. One paired run is diagnostic, not replicated speed evidence.')
p['recipe']['seed']=20261002
p['limits']['local_validation_reserve_seconds']=180
p['limits']['all_case_and_closure_admission_seconds']=7800
p['full_workflow_bounds_seconds']={'three_source_launch_retrieval_ack_validation':3450,'preparation_and_synthetic_qualification':600,'six_solver_shards':1080,'six_audit_shards':1080,'publication':600,'closure':600,'slack':390,'total':7800}
p['scope']='Three original chemical families, a new prescribed velocity seed; not independent chemistry or external replication. No water/CHO source generation in this bounded extension.'
put('PROTOCOL.json',json.dumps(p,indent=2).encode())
lineage={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in OLD.glob('*.py')}
put('LINEAGE.json',json.dumps({'parent':str(OLD),'source_code':lineage,'utc':datetime.now(timezone.utc).isoformat(),'changes':['Fresh source namespace','Prescribed seed 20261002','Bounded local validation 180s already enforced by local_once and internal 150s guard','Own-history comparison protocol; no previous source rerun']},indent=2).encode())
print('CREATED',NEW)
