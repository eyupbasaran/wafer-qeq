"""Freeze the remaining three source-precision frames and all nine saved endpoints."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[2]
COHORT=BASE/'arithmetic_generality_design_v1'
FRAMES=(1004,1010,1016)
LABELS=('ordinary','pairwise','neumaier')
IDS=tuple(f'frame-{f}-{a}' for f in FRAMES for a in LABELS)
REF=ROOT/'continuation_research_20260911/warm_start_v1/inputs/reference_math.py'
QUALITY=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/audit_control.py')
PINS={COHORT/'plan.json':'5095b164039e62b13dbbdd34ae2f719c74065251f73162107c607fe870043dd8',
 COHORT/'audit-inputs.json':'a484b510ccfa77f2ed584740b20110bd2d7ae64504c091e167d54872efb90aec',
 COHORT/'audit-result-v1.json':'5e8a6126d78746c67fc839000d5ca24a029619223984c007ecab3e4b5fdbec7d',
 BASE/'source_precision_diagnostic_v1/output-v1/result.json':'57374d82cbebe82eea74a759fd9adb4afc0fb9d267faa375a2ada8cbabf8e4e0',
 REF:'cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9',
 QUALITY:'0cb71b84c63f840d5e08c9b86eb22ea6f9de01985237e9638e2a32ed6f268085'}

def need(ok,label):
 if not bool(ok):raise ValueError(label)
def identity(path):
 path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular input')
 raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def record(path,expected=None):
 value=identity(path);need(expected is None or value==expected or value['sha256']==expected,'Pinned input '+str(path))
 return dict(path=str(Path(path).resolve()),**value)
def read(path):return json.loads(Path(path).read_bytes())

def prospective():
 pins=[record(path,sha) for path,sha in PINS.items()]
 old=read(COHORT/'plan.json');audit=read(COHORT/'audit-result-v1.json');refs=read(COHORT/'audit-inputs.json')
 need(audit['status']=='PASS_ALL_TWELVE_ARITHMETIC_OUTCOMES_AUDITED','Complete canonical cohort audit')
 frames={};cases=[]
 for f in FRAMES:
  frame=old['frames'][str(f)];rp=refs['frames'][str(f)]['preparation_result'];record(rp['path'],{k:rp[k] for k in ('bytes','sha256')})
  prep=read(rp['path']);validation=record(prep['source_validation_path'],prep['source_validation_sha256']);sv=read(validation['path'])
  need(prep['status']=='PASS_REPRESENTED_H32_REFERENCE' and prep['timestep']==f and sv['status']=='PASS_SOURCE_FRAME'
       and sv['timestep']==f and prep['source_outputs']==sv['outputs'],'Exact per-frame source/preparation join')
  folder=Path(validation['path']).parent
  inputs={n:record(folder/n,v) for n,v in prep['source_outputs'].items()}
  for short,name in [('h32_csr.npz','solver-only/h32_csr.npz'),('solver-inputs.npz','solver-only/solver-inputs.npz')]:
   r=frame['inputs'][short];inputs[name]=record(r['path'],prep['outputs'][name]);need(inputs[name]==r,'Canonical frame solver input')
  r=refs['frames'][str(f)]['reference_vectors'];inputs['reference/reference-vectors.npz']=record(r['path'],prep['outputs']['reference/reference-vectors.npz'])
  frames[str(f)]=dict(frame=f,n=3000,nnz=frame['nnz'],inputs=inputs,preparation=rp,validation=validation)
  permutation=frame['inputs']['permutation.npz'];record(permutation['path'],{k:permutation[k] for k in ('bytes','sha256')})
  for label in LABELS:
   case_id=f'frame-{f}-{label}';found=[c for c in audit['cases'] if c['case_id']==case_id];need(len(found)==1,'Unique canonical outcome');c=found[0]
   need(c['completed_scientific_outcome'] is True and c['full_replay_performed'] is True and c['scientific_attempts']==1,'Complete endpoint including cap')
   files={n:record(COHORT/'cases'/case_id/n,c['source_case_files'][n]) for n in ('intent.json','result.json','vectors.npz')}
   watchdog={n:record(COHORT/('capture-'+case_id+'-v1')/n,v) for n,v in c['watchdog_files'].items()}
   cases.append(dict(case_id=case_id,frame=f,arithmetic=label,files=files,watchdog=watchdog,permutation=permutation,
       prior_status=c['status'],prior_qualified=c['qualified'],prior_endpoint=c['endpoint'],prior_counts=c['actual_reported_counts']))
 need([c['case_id'] for c in cases]==list(IDS),'All nine fixed remaining outcomes')
 return dict(schema='remaining-three-source-precision-posthoc-v1',frames=frames,frame_order=list(FRAMES),cases=cases,case_order=list(IDS),
  source_records=pins,reference_module=record(REF,PINS[REF]),quality_module=record(QUALITY,PINS[QUALITY]),
  local_files={n:identity(HERE/n) for n in ('prepare.py','run.py','test_control.py','PROTOCOL.md')},
  residual_limit=1e-6,charge_limit=1e-6,neutrality_limit=2**-24,source_reference_factorizations=6,source_reference_solve_calls=6,source_reference_rhs=9,
  retained_frame998=record(BASE/'source_precision_diagnostic_v1/output-v1/result.json',PINS[BASE/'source_precision_diagnostic_v1/output-v1/result.json']),
  source_frame998_recomputed=False,new_solver_trajectories=0,outer_seconds=180,cooperative_seconds=160,attempts=1,automatic_retry=False,
  admission_deadline_utc='2026-09-23T06:56:00+00:00',hard_end_utc='2026-09-23T07:00:00+00:00',
  posthoc_exploratory=True,old_acceptances_modified=False,native_execution=False,performance_claimed=False)

def main():
 need(not(HERE/'plan.json').exists() and not(HERE/'output-v1').exists(),'Exclusive plan freeze')
 cap=read(HERE/'tests-v1/result.json');need(cap['passed'] is True and cap['known_terminated'] is True and cap['returncode']==0 and cap['failure'] is None,'Toy/source tests pass')
 plan=prospective()
 with (HERE/'plan.json').open('x',encoding='utf8') as stream:json.dump(plan,stream,indent=2,allow_nan=False)
 print(json.dumps(dict(status='PASS_THREE_FRAME_NINE_ENDPOINT_PLAN_FROZEN',plan=identity(HERE/'plan.json'))))
if __name__=='__main__':main()
