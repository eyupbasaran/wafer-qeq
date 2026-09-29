"""Audit saved FP32 FSAI actions, stopping/counts and endpoints; no solver run."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
from scipy import sparse

START=time.perf_counter()
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
S=ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1'
E=S/'evidence-v1'
F=S.parent/'fsai_screen_v1/evidence-v1/factors.npz'
B=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997'
OUT=HERE/'fsai-fp32-review-v1.json'


def need(ok,label):
    if not bool(ok):raise AssertionError(label)
    if time.perf_counter()-START>110:raise TimeoutError('110-second saved-evidence budget')


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):return json.loads(path.read_bytes())


def bits(a,b,label):
    need(a.dtype==b.dtype==np.float32 and a.shape==b.shape and
         np.array_equal(a.view(np.uint32),b.view(np.uint32)),label)


def row_products(A,X):
    # Independent scalar-column traversal, batching already saved input vectors.
    # It does not advance PCG and does not import the candidate's SerialRows.
    need(X.dtype==np.float32 and X.ndim==2 and X.shape[1]==A.shape[1],'FP32 saved factor inputs')
    Y=np.zeros((len(X),A.shape[0]),dtype=np.float32)
    for row in range(A.shape[0]):
        acc=np.zeros(len(X),dtype=np.float32)
        for at in range(A.indptr[row],A.indptr[row+1]):
            product=np.multiply(X[:,A.indices[at]],A.data[at],dtype=np.float32)
            acc=np.add(acc,product,dtype=np.float32)
        Y[:,row]=acc
    return Y


def quality(H,chi,q,ref):
    hq=np.array([math.fsum(float(H.data[k])*float(q[H.indices[k]])
                          for k in range(H.indptr[i],H.indptr[i+1])) for i in range(H.shape[0])])
    g=hq+chi;r=g-math.fsum(g)/len(g);c=chi-math.fsum(chi)/len(chi)
    eta=math.sqrt(math.fsum(x*x for x in r)/math.fsum(x*x for x in c))
    xi=abs(math.fsum(q))/math.fsum(abs(x) for x in q)
    error=float(np.max(np.abs(q-ref)))
    return dict(eta=eta,max_charge_error=error,scaled_neutrality=xi,
                joint_pass=bool(eta<=1e-6 and error<=1e-6 and xi<=2**-24))


def p2(x):
    for _ in range(2):
        mean=np.divide(np.sum(x,dtype=np.float32),np.float32(x.size),dtype=np.float32)
        x=np.subtract(x,mean,dtype=np.float32)
    return x


def main():
    need(not OUT.exists(),'Fresh output')
    need(sha(E/'result.json')=='6e9310490d12f6109da1a8287bb8e04619e704598f73e594e6d41035e9a662d8','Exact result')
    need(sha(S/'FREEZE.json')=='085e24a06c289dee65b83a0d4834646433d5b75a66ad9fc7fa0c9d031a1c88cc','Root reviewed freeze')
    freeze=read(S/'FREEZE.json')
    for path,pin in freeze['files'].items():need(sha(ROOT/path)==pin,'Frozen '+path)
    need(all('reference-vectors.npz' not in p for p in freeze['files']),'No reference NPZ in prelaunch freeze')
    result=read(E/'result.json');terminal=read(E/'candidates-terminal.json')
    need(result['status']=='COMPLETE_FIXED_FP32_PAIR' and terminal['reference_reads']==0,'Terminal pair and declared reference boundary')
    need(not result['native_result'] and not result['native_admission'] and not result['novelty_claim'],'Claim boundaries')
    need(result['new_factor_constructions']==0 and result['reused_frozen_G32'],'No new factor tuning')
    with np.load(F,allow_pickle=False) as f:
        p=f['permutation'].copy();inverse=f['inverse'].copy()
        G=sparse.csr_matrix((f['G32_data'].copy(),f['G_indices'].copy(),f['G_indptr'].copy()),shape=(3000,3000))
    GT=G.T.tocsr();GT.sort_indices()
    need(G.nnz==GT.nnz==46397 and np.max(np.diff(G.indptr))<=32 and np.max(np.diff(GT.indptr))<=32,'Fixed factor size/degree')
    H=sparse.load_npz(B/'solver-only/h32_csr.npz').astype(np.float64)
    with np.load(B/'solver-only/solver-inputs.npz',allow_pickle=False) as f:
        chi=f['chi'].copy();jacobi_B=f['B'].copy()[p]
    refpath=B/'reference/reference-vectors.npz'
    need(sha(refpath)==result['reference_sha256'],'Posthoc reference identity')
    with np.load(refpath,allow_pickle=False) as f:ref=f['q_kkt'].copy()
    refcheck=quality(H,chi.astype(np.float64),ref,ref)
    need(refcheck['eta']<=1e-11 and refcheck['scaled_neutrality']<=1e-11,'Reference equations')
    summaries=[]
    for r in result['arms']:
        kind=r['kind'];candidate=read(E/(kind+'-candidate.json'))
        need(candidate==next(v for v in terminal['arms'] if v['kind']==kind),'Durable candidate equality')
        for key,value in candidate.items():need(r[key]==value,'Posthoc did not change candidate field '+key)
        need(candidate['reference_reads']==0 and r['stop']['status']=='ONLINE_CANDIDATE_RETURNED','Independent online candidate')
        tracepath=E/(kind+'-trace.npz');need(sha(tracepath)==r['trace_sha256'],'Trace hash')
        with np.load(tracepath,allow_pickle=False) as f:t={k:f[k].copy() for k in f.files}
        need(t['initial_q_input'].shape==(1,3000) and np.all(t['initial_q_input']==0),'Actual cold input')
        bits(t['initial_projected_rhs'][0],np.negative(p2(chi[p]),dtype=np.float32),'Exact initial RHS')
        den=np.sqrt(np.sum(np.multiply(t['initial_projected_rhs'][0],t['initial_projected_rhs'][0],dtype=np.float32),dtype=np.float32),dtype=np.float32)
        bits(t['denominator'],np.asarray(den),'Exact denominator')
        n=r['updates'];cp=r['checkpoints'];count=r['counts'];prec=r['preconditioners']
        need(len(r['steps'])==n and all(s['step']==i+1 and s['completed'] for i,s in enumerate(r['steps'])),'Completed step census')
        need(count['H32_krylov']==n and count['H32_checkpoint']==len(cp) and r['total_H']==n+len(cp),'All actual H including startup/checkpoints')
        need(count['coefficient_multiplications_krylov']==n*1259670 and count['coefficient_multiplications_checkpoint']==len(cp)*1259670,'H coefficient accounting')
        need(count['base_inverse_actions']==count['constrained_inverse_actions']==len(prec),'Preconditioner action census')
        need(count.get('restarts',0)==sum(c['restart'] for c in cp)==count.get('residual_replacements',0),'Every restart charged')
        need(len(prec)==t['prec_r'].shape[0]==t['prec_z'].shape[0] and t['prec_r'].shape[1]==3000,'Complete saved actions')
        if kind=='fsai':
            k=len(prec)
            need(t['factor_input'].shape==(k+1,3000) and list(t['factor_purpose'])==['SETUP_W']+['PRECONDITION']*k,'Setup plus all inverse actions saved')
            bits(t['factor_input'][0],np.ones(3000,dtype=np.float32),'w computed from ones')
            bits(t['factor_input'][1:],t['prec_r'],'Every factor action binds actual recurrence residual')
            middle=row_products(G,t['factor_input']);output=row_products(GT,middle)
            bits(middle,t['factor_middle'],'Every G action exact independent replay')
            bits(output,t['factor_output'],'Every GT action exact independent replay')
            bits(t['actual_w'],output[0],'Actual w equals rounded GT(G1)')
            bits(t['prec_y'],output[1:],'Every preconditioner y equals saved factor output')
            w=t['actual_w'];need(count['factor_products']==2*k+2 and count['factor_setup_products']==2 and count['factor_iteration_products']==2*k,'Exact2P+2 factor costs')
            need(count['factor_coefficient_multiplications']==count['factor_scalar_additions']==(k+1)*(G.nnz+GT.nnz),'All factor arithmetic charged')
        else:
            w=jacobi_B
            bits(t['prec_y'],np.multiply(t['prec_r'],w,dtype=np.float32),'Every Jacobi action')
        bits(t['d'],np.asarray(np.sum(w,dtype=np.float32)),'Denominator uses actual w')
        need(float(t['d'])>0,'Positive constrained denominator')
        for j in range(len(prec)):
            ratio=np.divide(np.sum(t['prec_y'][j],dtype=np.float32),t['d'],dtype=np.float32)
            z=np.subtract(t['prec_y'][j],np.multiply(w,ratio,dtype=np.float32),dtype=np.float32)
            bits(z,t['prec_z'][j],'Every constrained action z')
            rho=np.sum(np.multiply(t['prec_r'][j],z,dtype=np.float32),dtype=np.float32)
            bits(np.asarray(rho),t['prec_rho'][j],'Every rho');need(rho>0,'Positive rho')
        for j,c in enumerate(cp):
            bits(p2(t['checkpoint_q_before'][j]),t['checkpoint_q_after'][j],'Checkpoint P2')
            online=bool(t['checkpoint_eta32'][j]<=np.float32(5e-7) and t['checkpoint_xi32'][j]<=np.float32(2**-24))
            need(c['online_candidate']==online and online==(j==len(cp)-1),'First passing checkpoint')
            need(c['eta_online']==float(t['checkpoint_eta32'][j]) and c['xi_online']==float(t['checkpoint_xi32'][j]),'Saved online scalar binding')
            if j==0:need(c['step']==0 and c['reasons']==['INITIAL_PAID_CHECKPOINT'],'Paid initial checkpoint')
            else:
                expected=[]
                if c['step']%16==0:expected.append('PERIOD16')
                if c['recursive_eta']<=np.float32(5e-7):expected.append('RECURSIVE_CANDIDATE')
                if c['step']==200:expected.append('CAP')
                need(c['reasons']==expected,'Unchanged prospective trigger')
        bits(t['final_q'],t['checkpoint_q_after'][-1],'Returned endpoint equals accepted checkpoint')
        q=t['final_q'][inverse].astype(np.float64);qcheck=quality(H,chi.astype(np.float64),q,ref)
        need(qcheck['joint_pass'] and r['accepted'],'Independent true endpoint')
        summaries.append(dict(kind=kind,updates=n,total_H=r['total_H'],restarts=count.get('restarts',0),
                              factor_products=count.get('factor_products',0),endpoint=qcheck))
    a,b=result['arms']
    need(b['accepted_total_H_gate']==(b['accepted'] and b['total_H']<=12),'Strict12H gate')
    need(b['matched_50percent_H_reduction_gate']==(a['accepted'] and b['accepted'] and 2*b['total_H']<=a['total_H']),'Matched50percent gate')
    need(b['necessary_follow_on_gate']==(b['accepted_total_H_gate'] and b['matched_50percent_H_reduction_gate']),'Follow-on gate conjunction')
    for path,pin in freeze['files'].items():need(sha(ROOT/path)==pin,'Unchanged frozen source '+path)
    answer=dict(status='PASS_INDEPENDENT_FP32_FSAI_SAVED_ACTION_ENDPOINT_AUDIT',arms=summaries,
                result_sha256=sha(E/'result.json'),freeze_sha256=sha(S/'FREEZE.json'),
                all24_factor_products_bitwise_replayed=True,actual_w_bitwise_verified=True,
                all66_constrained_actions_bitwise_replayed=True,
                full_PCG_recurrence_replayed=False,H_checkpoint_product_bitwise_replayed=False,
                source_reference_order_reviewed=True,OS_reference_access_trace=False,
                solver_rerun=False,native_admission=False,reference_quality=refcheck,
                update_reduction_fraction=1-summaries[1]['updates']/summaries[0]['updates'],
                H_reduction_fraction=1-summaries[1]['total_H']/summaries[0]['total_H'],
                accepted_total_H_gate=b['accepted_total_H_gate'],
                script_sha256=sha(Path(__file__)),wall_seconds=time.perf_counter()-START)
    with OUT.open('x',encoding='utf-8') as f:json.dump(answer,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(answer))


if __name__=='__main__':main()
