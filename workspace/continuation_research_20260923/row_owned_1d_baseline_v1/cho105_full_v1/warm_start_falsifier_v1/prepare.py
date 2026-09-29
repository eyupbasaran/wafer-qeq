"""Freeze two frame1 cases and method-owned prior-state seeds; no solves."""
import io,json
from pathlib import Path
import numpy as np
import adapter
HERE=Path(__file__).resolve().parent;CHO=HERE.parent;OLD=CHO/'additional_frames_v1'
need=adapter.need;identity=adapter.identity
CASES=(dict(case_id='frame-1-residual_update-warm',frame=1,policy='residual_update'),dict(case_id='frame-1-reliable_auxiliary-warm',frame=1,policy='reliable_auxiliary'))
POLICIES=('strict_p2','residual_update','reliable_auxiliary') # existing projected loader dispatch
FILES=('adapter.py','prepare.py','run_case.py','audit_saved.py','test_source.py','test_audit.py','PROTOCOL.md')
PINNED={
 'old_plan':(OLD/'plan.json','9f1d80ad58cace9a1cbfe4d104ca58938178d716c56b8bf7763f55c8f3ae81a0'),
 'old_audit_inputs':(OLD/'audit-inputs.json','3e2a8abee0fdb53369540f604fdc93b720feeb704f17aa38607b02607afd7402'),
 'old_audit':(OLD/'audit-result-v1.json','cfa944cc4f09d9bbc3db0ff830af91334ffff2b19f6f70e3cef64a646f7137ac'),
 'q_seed_audit':(CHO/'audit_tools/result-v1.json','e08dc2684ae3500ee6dae41647db126140e116d423ad76a1b16147f4bc4499d8'),
 'st_seed_audit':(CHO/'auxiliary_baseline_v1/audit-result-v1.json','534a0e9be9967c0373ad8f5bab44660dd12424217afaffbdeb9f8bacb8d70976'),
 'data':(OLD/'data.py','4b118b1a5e2bc33308d980555bab5aa111e34e5a74d01f3987924b0c6994550b'),
 'additional_auditor':(OLD/'audit_saved.py','0a90f752f59673c8d9f91827f8fc2117148366a596b23e58e0548c1f35ac04bb'),
}
def pin(p,sha=None):
 v=identity(p);need(sha is None or v['sha256']==sha,'Exact source '+str(p));return dict(path=str(p),**v)
def checked(r):
 p=Path(r['path']);need(identity(p)=={k:r[k] for k in ('bytes','sha256')},'Bound file '+str(p));return p
def read(p):return json.loads(Path(p).read_bytes())
def archive(p):
 with np.load(p,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def helpers():
 adapter.load(*PINNED['data'],'data')
 return adapter.load(*adapter.PINS['additional_prepare'],'warm_preserved_input_prepare')

def seed_inputs():
 q_a=read(checked(pin(*PINNED['q_seed_audit'])));st_a=read(checked(pin(*PINNED['st_seed_audit'])))
 need(q_a['status']=='PASS_BOTH_CHO105_OUTCOMES_AUDITED','Qualified projected seed audit');qrow=next(x for x in q_a['cases'] if x['case_id']=='residual_update')
 need(qrow['qualified'] is True and qrow['complete_path_qualified'] is True,'Own residual-update seed accepted')
 qdir=CHO/'host_tools/cases/residual_update'
 for n,w in qrow['source_case_files'].items():need(identity(qdir/n)==w,'Own projected captured file')
 q=archive(qdir/'vectors.npz')['last_q'];need(np.array_equal(q.view('u4'),archive(qdir/'vectors.npz')['checkpoint_q_after'][-1].view('u4')),'Seed is terminal paid checkpoint')
 need(st_a['status']=='PASS_COMPLETE_CHO_AUXILIARY_SAVED_REPLAY' and st_a['qualified'] is True and st_a['all_saved_H_and_event_arithmetic_replayed'] is True,'Own auxiliary seed accepted')
 sdir=CHO/'auxiliary_baseline_v1/cases/reliable_auxiliary_cold';r=read(sdir/'result.json')
 need(identity(sdir/'result.json')==st_a['result'] and r['endpoint_arrays']['arrays_sha256']==identity(sdir/'endpoint.npz')['sha256'],'Own auxiliary captured endpoint')
 st=archive(sdir/'endpoint.npz');need(set(st)=={'s','t','q'},'Complete prior auxiliary endpoint')
 seeds=dict(q=adapter.regular(q),s=adapter.regular(st['s']),t=adapter.regular(st['t']))
 sources=dict(residual_update=dict(method='residual_update',frame=0,audit=pin(*PINNED['q_seed_audit']),files={n:pin(qdir/n) for n in qrow['source_case_files']}),
  reliable_auxiliary=dict(method='reliable_auxiliary',frame=0,audit=pin(*PINNED['st_seed_audit']),files={n:pin(sdir/n) for n in ('result.json','endpoint.npz')}))
 return seeds,sources

def prospective():
 old=helpers();p0=old.verify(PINNED['old_plan'][1]);cold=read(checked(pin(*PINNED['old_audit'])));need(cold['qualified_cases']==cold['case_denominator']==9,'All retained cold controls audited')
 seeds,sources=seed_inputs();b=io.BytesIO();np.savez_compressed(b,**seeds);payload=b.getvalue()
 deps={n:pin(p,s) for n,(p,s) in adapter.PINS.items()};deps.update(p0['dependencies'])
 der=adapter.load(*adapter.PINS['residual_derive'],'warm_prospective_core_deriver');cores=dict(projected=old.ident(adapter.projected_source(der.source())),auxiliary=old.ident(adapter.auxiliary_source()))
 a=dict(schema='cho105-warm-falsifier-reference-contract-v1',old_plan=pin(*PINNED['old_plan']),old_audit_inputs=pin(*PINNED['old_audit_inputs']),old_audit=pin(*PINNED['old_audit']),
  reference_result=pin(OLD/'reference-v1/result.json'),reference_capture=pin(OLD/'reference-capture-v1/result.json'),references={n:pin(OLD/'reference-v1/frame-1'/(n+'-reference.npz')) for n in ('represented','source')},
  reference_read_by_solver=False,cold_case_ids=['frame-1-residual_update','frame-1-reliable_auxiliary'])
 p=dict(schema='cho105-two-method-owned-warm-cases-v1',cases=list(CASES),frames={'1':p0['frames']['1']},dependencies=deps,projected_sources=p0['projected_sources'],
  local_files={n:identity(HERE/n) for n in FILES},seeds=dict(path=str(HERE/'seeds-v1.npz'),**old.ident(payload)),seed_sources=sources,derived_cores=cores,
  history_policy='one previous accepted state from the same method; no extrapolation',initial_charge_check_paid=True,nonzero_auxiliary_Hx_paid=True,
  target_frame=1,source_frame=0,online_tolerance=5e-7,offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24,period=16,projected_max_updates=200,
  auxiliary_max_updates_per_rhs=400,auxiliary_max_refinement_rounds=8,auxiliary_source_tolerance=1e-6,auxiliary_rho_fraction=.01,
  scientific_attempts_total=2,scientific_attempts_per_case=1,outer_seconds=120,cooperative_seconds=110,automatic_retry=False,held_out=False,native_execution=False,performance_claimed=False,
  audit_inputs_identity=old.ident(json.dumps(a,indent=2,allow_nan=False).encode()))
 return p,a,payload

def verify(expected):
 need(identity(HERE/'plan.json')['sha256']==expected,'Explicit two-case plan');p=read(HERE/'plan.json')
 need(p['cases']==list(CASES) and p['target_frame']==1 and p['source_frame']==0 and p['scientific_attempts_total']==2 and p['scientific_attempts_per_case']==1,'Fixed owned-history experiment')
 need(p['online_tolerance']==5e-7 and p['offline_residual_tolerance']==p['offline_charge_tolerance']==1e-6 and p['neutrality_tolerance']==2**-24 and p['period']==16 and p['projected_max_updates']==200 and p['auxiliary_max_updates_per_rhs']==400 and p['auxiliary_max_refinement_rounds']==8 and p['auxiliary_source_tolerance']==1e-6 and p['auxiliary_rho_fraction']==.01,'Unchanged gates and caps')
 need(p['outer_seconds']==120 and p['cooperative_seconds']==110 and p['automatic_retry'] is False,'Fixed bounds')
 for n,w in p['local_files'].items():need(identity(HERE/n)==w,'Exact local source')
 for rec in p['dependencies'].values():checked(rec)
 for group in ('core_modules','dependencies'):
  for rec in p['projected_sources'][group].values():checked(rec)
 for rec in p['frames']['1']['inputs'].values():checked(rec)
 checked(p['seeds'])
 for method,row in p['seed_sources'].items():
  need(row['method']==method and row['frame']==0,'Same-method prior frame');checked(row['audit'])
  for rec in row['files'].values():checked(rec)
 return p
def freeze():
 for n in ('plan.json','audit-inputs.json','seeds-v1.npz','cases'):need(not(HERE/n).exists(),'Exclusive warm experiment')
 p,a,b=prospective();p['tests']={}
 for n in ('source-tests-v2','audit-tests-v2'):
  f=HERE/n/'result.json';r=read(f);need(r['passed'] and r['known_terminated'] and r['returncode']==0 and r['failure'] is None,'Tiny tests');p['tests'][n]=pin(f)
 with(HERE/'seeds-v1.npz').open('xb') as f:f.write(b)
 for n,v in [('audit-inputs.json',a),('plan.json',p)]:
  with(HERE/n).open('xb') as f:f.write(json.dumps(v,indent=2,allow_nan=False).encode())
 print(json.dumps(dict(status='PASS_TWO_WARM_CASES_FROZEN_NO_SOLVES',plan=identity(HERE/'plan.json'))))
if __name__=='__main__':freeze()
