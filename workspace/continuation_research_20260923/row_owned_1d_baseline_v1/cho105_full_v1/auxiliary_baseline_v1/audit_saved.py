"""Independent saved auxiliary event/H replay, ledger and FP64 endpoint gates.

No solver import, trajectory generation, factorization, or native execution.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,ast,hashlib,importlib.util,json,time,types
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PARENT=ROOT/'continuation_research_20260911/reliable_auxiliary_v1/review/audit.py'
PARENT_SHA='7e8cda856d7ff6183eaf76df0f517d701a5abc1473c4c25dd4cee5e9a5ef61e0'
QUALITY=HERE.parent/'audit_tools/audit_saved.py'
QUALITY_SHA='bdcd21af0fd61b324e3927aa6aa7170796b587ae5fff967d55188d22b3b5d926'
F=np.float32
def need(x,label):
    if not bool(x):raise ValueError(label)
def identity(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular preserved file');b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(path,sha,name):
    need(identity(path)['sha256']==sha,'Pinned independent source '+str(path));s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def regular(a):
    a=np.asarray(a);need(a.dtype==np.dtype('f4'),'Explicit FP32 arithmetic');b=a.view('u4')&np.uint32(0x7fffffff)
    need(np.all((b==0)|((b>=0x00800000)&(b<0x7f800000))),'Normal finite or zero FP32');return a
def same(a,b,label):
    a=regular(a);b=regular(b);need(a.shape==b.shape and np.array_equal(a.view('u4'),b.view('u4')),label)
def mul(a,b):return regular(np.multiply(a,b,dtype='f4'))
def add(a,b):return regular(np.add(a,b,dtype='f4'))
def sub(a,b):return regular(np.subtract(a,b,dtype='f4'))
def div(a,b):return regular(np.divide(a,b,dtype='f4'))
def sum32(v):
    v=regular(v);need(v.shape==(105,),'105 owned lanes');a=v.reshape(35,3)
    grid=add(add(a[:,0],a[:,1]),a[:,2]).reshape(5,7);r=grid[:,6].copy()
    for x in range(6):r=add(r,grid[:,x])
    out=r[4].copy()
    for y in range(4):out=add(out,r[y])
    return F(out)
def dot(a,b):return sum32(mul(a,b))
def norm(a):return regular(np.sqrt(dot(a,a),dtype='f4'))
def project(a):
    a=regular(a.copy())
    for _ in range(2):a=sub(a,div(sum32(a),F(105)))
    return a
def online(h,chi,q,den):
    g=add(h,chi);fresh=regular(np.negative(project(g),dtype='f4'));eta=div(norm(fresh),den) if den else norm(fresh)
    total=sum32(q);l1=sum32(np.abs(q));xi=div(np.abs(total),l1) if l1 else F(0)
    return dict(Hq32=h,g32=g,r_fresh32=fresh,eta32=eta,charge_sum32=total,charge_l1_32=l1,xi32=xi),bool(eta<=F(5e-7) and xi<=F(2**-24))
def product(H,v,arm):
    """Independent scalar, canonical-forward row replay of stored inputs."""
    regular(H.data);regular(v);need(H.has_canonical_format and H.has_sorted_indices,'Canonical rows')
    out=np.zeros(H.shape[0],dtype='f4')
    for row in range(H.shape[0]):
        s=F(0);c=F(0)
        for i in range(H.indptr[row],H.indptr[row+1]):
            p=mul(H.data[i],v[H.indices[i]]);t=add(s,p)
            if arm=='neumaier':c=add(c,add(sub(s,t),p) if abs(s)>=abs(p) else add(sub(p,t),s))
            s=F(t)
        out[row]=add(s,c) if arm=='neumaier' else s
    return out
def function(raw,name):
    tree=ast.parse(raw);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name);return ast.get_source_segment(raw,node)
def once(s,a,b):need(s.count(a)==1,'Exact independent replay anchor '+a[:60]);return s.replace(a,b,1)
def helpers():
    m=load(PARENT,PARENT_SHA,'independent_cho_auxiliary_replay');source=PARENT.read_text();calls=[]
    def rows(H,v,arm,purpose):
        out=product(H,v,arm);calls.append(dict(index=len(calls)+1,purpose=purpose,arm=arm,completed=True,rows_completed=105,
            coefficient_terms=int(H.nnz),owner_merge=False,accumulation_order='increasing_column',
            input_bits_sha256=hashlib.sha256(v.tobytes()).hexdigest(),output_bits_sha256=hashlib.sha256(out.tobytes()).hexdigest()));return out
    for obj in (m,m.old):
        for key,value in dict(mul=mul,add=add,sub=sub,div=div,dot=dot,norm=norm,same=same,sum32=sum32,projector=project,online=online).items():setattr(obj,key,value)
    m.rows=rows
    s=function(source,'audit_solve')
    s=once(s,"guard();hx=H@x0;same(a['Hx0'],hx,'Paid initial CSR Hx')","guard();need(np.all(x0.view(np.uint32)==0),'Only proven positive-zero initial H elided');hx=np.zeros(n,dtype=F);same(a['Hx0'],hx,'Elided exact zero Hx')")
    s=once(s,"hd=H@a['d'][i]","hd=rows(H,a['d'][i],'naive','krylov_H_products')")
    s=once(s,"beta=div(rho,oldrho);direction=add(z,mul(beta,a['d'][i]))\n        eta=div(np.sqrt(rho,dtype=F),bnorm)",
        "eta=div(np.sqrt(rho,dtype=F),bnorm)\n        terminal=(bool(eta<=F(1e-6)) if mode=='source' else bool(rho<=F(fresh_target))) or i+1>=remaining\n        beta=F(0) if terminal else div(rho,oldrho)\n        direction=a['d'][i].copy() if terminal else add(z,mul(beta,a['d'][i]))")
    s=s.replace('audit_CSR_H32=k+1','audit_CSR_H32=k').replace('terminal_beta_direction_verified=True','terminal_unused_beta_direction_elision_verified=True')
    exec(s,m.__dict__)
    for name,old,new in [('audit_residual','old.kahan_rows(H,x)',"rows(H,x,'neumaier','fresh_residual')"),('audit_check','old.kahan_rows(H,q)',"rows(H,q,'neumaier','checkpoint')")]:exec(once(function(source,name),old,new),m.__dict__)
    s=function(source,'audit_frame_events').replace("audit_H['saved_CSR_H32']+=k+1","audit_H['saved_CSR_H32']+=k").replace('charge_Kahan_H32','charge_Neumaier_H32').replace('fresh_auxiliary_Kahan_H32','fresh_auxiliary_Neumaier_H32')
    exec(s,m.__dict__)
    original=m.Ledger
    class Ledger(original):
        def result(self):
            r=super().result();lanes=r['charge'].get('global_scalar_reductions_fp32',0)
            if lanes:r['charge'].update(source_associated_scalar_lanes=lanes,source_associated_local_FP32_additions=70*lanes,source_associated_global_FP32_additions=34*lanes)
            return r
        def solve(self,k,role,bnorm):
            super().solve(k,role,bnorm);a=self.c['auxiliary']
            a.pop('source_initial_H_products' if role=='initial' else 'correction_initial_H_products')
            a['source_initializations' if role=='initial' else 'correction_initializations']+=1
            a['elided_positive_zero_initial_H_products']+=1
            for n,v in [('initial_H_products',1),('source_returned_matvecs',1),('H_coefficient_multiplies',self.nnz)]:
                a[n]-=v
                if a[n]==0:del a[n]
            if k:
                a['elided_terminal_direction_updates']+=1;a['scalar_divisions']-=1;a['vector_multiplies']-=self.n;a['vector_add_sub']-=self.n
        def residual(self):
            super().residual();a=self.c['auxiliary'];a.pop('kahan_residual_add_sub_operations');a['neumaier_fresh_residual_products']+=1
        def check(self,den,l1):
            super().check(den,l1);a=self.c['charge'];a.pop('kahan_products_checkpoint');a.pop('kahan_add_sub_operations_checkpoint');a['neumaier_products_checkpoint']+=1
    m.Ledger=Ledger
    base=m.arrays_contract
    def contract(a,shapes,label):
        base(a,shapes,label)
        for v in a.values():regular(v)
    m.arrays_contract=contract
    return m,calls
def checked(row):
    p=Path(row['path']);need(identity(p)=={k:row[k] for k in ('bytes','sha256')},'Exact bound file');return p
def audit(expected,audit_expected):
    begin=time.monotonic()
    def guard():need(time.monotonic()-begin<110,'110s independent saved audit limit')
    need(identity(HERE/'plan.json')['sha256']==expected and identity(HERE/'audit-inputs.json')['sha256']==audit_expected,'Explicit frozen contracts')
    p=json.loads((HERE/'plan.json').read_bytes());a=json.loads((HERE/'audit-inputs.json').read_bytes())
    need(p['cases']==['reliable_auxiliary_cold'] and p['maximum_updates_per_rhs']==400 and p['maximum_refinement_rounds']==8
        and p['initial_inner_tolerance']==1e-6 and p['rho_correction_fraction']==.01 and p['online_tolerance']==5e-7
        and p['offline_residual_tolerance']==p['offline_charge_tolerance']==1e-6 and p['neutrality_tolerance']==2**-24
        and p['cold_start'] and p['identity_order'] and not p['automatic_retry'],'Fixed auxiliary policy')
    for group in ('dependencies','inputs'):
        for r in p[group].values():checked(r)
    checked(p['candidate']);checked(p['kernel'])
    for n,w in p['local_files'].items():need(identity(HERE/n)==w,'Frozen local source '+n)
    need(p['audit_inputs_identity']==identity(HERE/'audit-inputs.json'),'Separate prospective reference contract')
    q=load(QUALITY,QUALITY_SHA,'independent_cho_quality');h,v,src,refs,rm=q.problem(p,a)
    out=HERE/'cases/reliable_auxiliary_cold';r=json.loads((out/'result.json').read_bytes());capture=json.loads((HERE/'capture-v1/result.json').read_bytes())
    need(r['plan']==identity(HERE/'plan.json') and r['runner']==identity(HERE/'run_case.py'),'Exact result/source joins')
    need(json.loads((out/'intent.json').read_bytes())==dict(plan=identity(HERE/'plan.json'),runner=identity(HERE/'run_case.py'),case_id='reliable_auxiliary_cold',attempts=1),'Single case intent')
    need(capture['known_terminated'] and capture['processes']==1 and capture['limit_seconds']==120,'Bounded process custody')
    cmd=capture['command'];need(len(cmd)==5 and cmd[1]=='-B' and Path(cmd[2]).resolve()==(HERE/'run_case.py').resolve() and cmd[3:]==['--plan-sha256',expected],'Exact one-case command')
    need(r['scientific_attempts']==1 and r['reference_read_by_solver'] is False and r['native_execution'] is False,'Reference-free single host trajectory')
    report=dict(status='AUDITED_INCOMPLETE_OR_FAILED_OUTCOME_RETAINED',qualified=False,candidate_status=r['status'],case='reliable_auxiliary_cold',
        reference_validation=rm,native_execution=False,native_prediction=False,performance_claimed=False,solver_calls=0,factorizations=0,
        plan=identity(HERE/'plan.json'),result=identity(out/'result.json'),capture=identity(HERE/'capture-v1/result.json'))
    if r.get('error') or r.get('traceback') or capture['failure'] is not None or r['status'] not in ('FIRST_ACCEPTED','BOTH_UPDATE_CAP','ROUND_CAP','STAGNATION'):return report
    need(capture['returncode']==(0 if r['status']=='FIRST_ACCEPTED' else 2),'Outcome process returncode')
    m,calls=helpers();custody=m.Custody();events=m.load_events(custody,out,r['event_receipts'])
    replay=m.audit_frame_events(h,v,np.zeros((4,105),dtype='f4'),np.zeros((4,105),dtype='f4'),events,r,None,guard)
    m.exact(r['counts'],replay['kernel_counts'],'Complete independently recounted work')
    need(calls==r['fullrow_model_calls'],'Ordered complete H arguments, outputs and purposes')
    endpoints=m.captured_arrays(custody,out,r['endpoint_arrays'],'endpoint.npz',{'s','t','q'})
    for n in endpoints:same(endpoints[n],replay['endpoint'][n],'Saved endpoint '+n)
    endpoint=q.quality(h.astype('f8'),v['chi'].astype('f8'),endpoints['q'].astype('f8'),refs['represented']['q_kkt'])
    from scipy import sparse
    source=q.quality(sparse.csr_matrix(src['h64']),src['chi64'],endpoints['q'].astype('f8'),refs['source']['q_kkt'])
    counts=r['counts'];aux,charge,extra=[counts[k] for k in ('auxiliary','charge','extra')]
    ordinary=aux.get('source_returned_matvecs',0);accurate=aux.get('fresh_residual_H_products',0)+charge.get('H32_checkpoint',0)
    lanes=aux.get('logical_sum_reductions',0)+charge.get('global_scalar_reductions_fp32',0)+extra.get('reconstruction_reductions',0)
    need(len(calls)==ordinary+accurate,'No hidden H work');need(ordinary==aux['completed_updates'],'Cold and correction zero H calls omitted')
    need(lanes==2*(aux['completed_updates']+aux['pcg_invocations'])+aux.get('fresh_residual_H_products',0)+3+9*charge['H32_checkpoint'],'Independent reduction formula')
    report.update(status='PASS_COMPLETE_CHO_AUXILIARY_SAVED_REPLAY',qualified=bool(r['status']=='FIRST_ACCEPTED' and endpoint['offline_joint_pass']),endpoint=endpoint,
        source_model_sensitivity=source,counts=dict(updates=aux['completed_updates'],per_rhs_updates=r['updates'],ordinary_H=ordinary,accurate_H=accurate,total_H=ordinary+accurate,
        logical_SUM_lanes=lanes,pcg_invocations=aux['pcg_invocations'],checks=charge['H32_checkpoint'],refinement_rounds=r['refinement_rounds'],
        elided_zero_H=aux['elided_positive_zero_initial_H_products'],elided_terminal_direction_updates=aux.get('elided_terminal_direction_updates',0)),
        all_saved_H_and_event_arithmetic_replayed=True,all_complete_cost_grammar_replayed=True,first_online_return_verified=True,
        audit_product_replays=len(calls),native_rounding_predicted=False,source_auditor=identity(__file__))
    guard();return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--audit-inputs-sha256',required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args()
    need(not x.output.exists(),'Exclusive saved audit output');r=audit(x.plan_sha256,x.audit_inputs_sha256)
    with x.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(r,indent=2))
