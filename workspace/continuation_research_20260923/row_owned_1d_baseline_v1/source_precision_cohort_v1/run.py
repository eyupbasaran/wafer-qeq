"""Three source-reference cross-checks; saved endpoints only, no new trajectory."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse,importlib.util,json,math,time
from datetime import datetime,timezone
import numpy as np
from scipy import sparse
import prepare as p

def load(record,name):
 p.record(record['path'],{k:record[k] for k in ('bytes','sha256')});spec=importlib.util.spec_from_file_location(name,record['path'])
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def archive(record):
 p.record(record['path'],{k:record[k] for k in ('bytes','sha256')})
 with np.load(record['path'],allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def cast_check(h64,raw,h32,vectors,ref):
 h,v,q=ref.represented_inputs(h64,raw,expected_n=h64.shape[0])
 p.need(h32.dtype==np.float32 and h32.has_canonical_format and h32.shape==h.shape
  and np.array_equal(h32.indptr,h.indptr) and np.array_equal(h32.indices,h.indices)
  and np.array_equal(h32.data.view('u4'),h.data.view('u4')),'Every represented coefficient exact source cast')
 p.need(set(vectors)==set(v) and all(vectors[k].dtype==np.float32 and vectors[k].shape==v[k].shape
  and np.array_equal(vectors[k].view('u4'),v[k].view('u4')) for k in v),'Exact chi/B/w preparation')
 return q
def endpoint(case,n):
 a=archive(case['files']['vectors.npz']);perm=archive(case['permutation']);q=a['last_q'];ids=np.arange(n,dtype='i8')
 p.need(q.dtype==np.float32 and q.shape==(n,) and np.isfinite(q).all() and a['checkpoint_q_after'].dtype==np.float32
  and a['checkpoint_q_after'].shape[1:]==(n,) and np.array_equal(q.view('u4'),a['checkpoint_q_after'][-1].view('u4')),'Final checkpoint without selection')
 p.need(set(perm)=={'new_to_old','old_to_new'},'Closed permutation');at,inv=perm['new_to_old'],perm['old_to_new']
 p.need(at.dtype==inv.dtype==np.int64 and at.shape==inv.shape==(n,) and np.array_equal(inv[at],ids)
  and np.array_equal(at,np.random.Generator(np.random.PCG64(0)).permutation(n)),'Exact seed0 inverse')
 return q[inv].astype('f8')
def input_problem(frame,ref):
 i=frame['inputs'];h64=sparse.load_npz(i['source_hessian_csr.npz']['path']);h32=sparse.load_npz(i['solver-only/h32_csr.npz']['path'])
 raw=archive(i['source_vectors.npz'])['raw_atom_values'];v=archive(i['solver-only/solver-inputs.npz']);saved=archive(i['reference/reference-vectors.npz'])
 quant=cast_check(h64,raw,h32,v,ref);metrics,gates=ref.reference_metrics(h32,v['chi'],saved)
 p.need(all(gates.values()),'Existing represented reference qualified')
 return dict(h64=h64,chi64=raw[:,0],h32=h32.astype('f8'),chi32=v['chi'].astype('f8'),saved=saved,
  quantization=quant,represented_reference_metrics=metrics,represented_reference_gates=gates)

def run(expected):
 started=time.monotonic();p.need(datetime.now(timezone.utc)<datetime.fromisoformat('2026-09-23T06:56:00+00:00'),'Start before explicit admission deadline')
 p.need(p.identity(p.HERE/'plan.json')['sha256']==expected,'Explicit frozen plan');plan=p.read(p.HERE/'plan.json');p.need(plan==p.prospective(),'All frozen source/endpoints')
 out=p.HERE/'output-v1';out.mkdir(exist_ok=False)
 with (out/'intent.json').open('x',encoding='utf8') as s:json.dump(dict(plan=p.identity(p.HERE/'plan.json'),attempt=1,automatic_retry=False),s,indent=2)
 result=dict(status='FAIL_SOURCE_PRECISION_COHORT',plan=p.identity(p.HERE/'plan.json'),posthoc_exploratory=True,
  old_acceptances_modified=False,native_execution=False,performance_claimed=False,new_solver_trajectories=0,frames={},cases=[],planned_case_count=9,source_reference_counts={})
 def guard():p.need(time.monotonic()-started<160 and datetime.now(timezone.utc)<datetime.fromisoformat(plan['hard_end_utc']),'Bounded diagnostic deadline')
 try:
  ref=load(plan['reference_module'],'cohort_source_reference');quality=load(plan['quality_module'],'cohort_source_quality')
  problems={};qs={};represented={}
  # Authenticate and replay all nine endpoints before any new factorization.
  for f in p.FRAMES:
   guard();problems[f]=input_problem(plan['frames'][str(f)],ref);v=problems[f]
   for case in [c for c in plan['cases'] if c['frame']==f]:
    q=endpoint(case,3000);qs[case['case_id']]=q
    m=quality.quality(v['h32'],v['chi32'],q,v['saved']['q_kkt']);p.need(m==case['prior_endpoint'],'Exact prior endpoint replay')
    represented[case['case_id']]=m
  for f in p.FRAMES:
   guard();v=problems[f];counts={};result['source_reference_counts'][str(f)]=counts
   arrays,metrics,gates=ref.compute_reference(v['h64'],v['chi64'],counts=counts,guard=guard)
   p.need(all(gates.values()),'Source auxiliary/KKT agreement and residual gates')
   p.need(counts==dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,solve_calls_completed=2,
    scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4),'Per-frame twoLU/threeRHS count')
   name=f'source-reference-{f}.npz'
   with (out/name).open('xb') as s:np.savez_compressed(s,**arrays)
   selected=[c for c in plan['cases'] if c['frame']==f];q=np.stack([qs[c['case_id']] for c in selected])
   delta=v['saved']['q_kkt']-arrays['q_kkt'];er=q-v['saved']['q_kkt'];total=q-arrays['q_kkt'];closure=er+delta-total
   p.need(np.all(np.abs(closure)<=4*np.finfo('f8').eps*np.maximum(1,np.abs(q))),'Signed decomposition FP64 closure')
   ename=f'signed-errors-{f}.npz'
   with (out/ename).open('xb') as s:np.savez_compressed(s,case_ids=np.asarray([c['case_id'] for c in selected]),q_original=q,
    e_represented=er,e_quantization=delta,e_total=total,represented_reference=v['saved']['q_kkt'],source_reference=arrays['q_kkt'])
   result['frames'][str(f)]=dict(source_reference_metrics=metrics,source_reference_gates=gates,source_reference_counts=counts,
    represented_reference_metrics=v['represented_reference_metrics'],represented_reference_gates=v['represented_reference_gates'],
    cast_validation=v['quantization'],reference_charge_difference=dict(max_abs=float(np.max(np.abs(delta))),l2=quality.norm(delta)),
    source_reference=p.identity(out/name),signed_errors=p.identity(out/ename),decomposition_max_abs_closure=float(np.max(np.abs(closure))))
   for case in selected:
    result['cases'].append(dict(case_id=case['case_id'],frame=f,prior_status=case['prior_status'],prior_qualified=case['prior_qualified'],
     prior_counts=case['prior_counts'],represented_H32=represented[case['case_id']],source_H64=quality.quality(v['h64'],v['chi64'],qs[case['case_id']],arrays['q_kkt'])))
  p.need([c['case_id'] for c in result['cases']]==list(p.IDS),'All fixed outcomes retained');p.need(plan==p.prospective(),'Inputs unchanged')
  result.update(status='PASS_SOURCE_PRECISION_COHORT_DIAGNOSTIC',no_case_omitted=True,source_frame998_recomputed=False,
   total_factorizations=6,total_solve_calls=6,total_rhs=9,retained_frame998=plan['retained_frame998'])
 except BaseException as exc:result['error']=repr(exc)
 result['elapsed_seconds_operational']=time.monotonic()-started
 with (out/'result.json').open('x',encoding='utf8') as s:json.dump(result,s,indent=2,allow_nan=False)
 print(json.dumps(result,indent=2,allow_nan=False));return 0 if result['status']=='PASS_SOURCE_PRECISION_COHORT_DIAGNOSTIC' else 2
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--plan-sha256',required=True);raise SystemExit(run(ap.parse_args().plan_sha256))
