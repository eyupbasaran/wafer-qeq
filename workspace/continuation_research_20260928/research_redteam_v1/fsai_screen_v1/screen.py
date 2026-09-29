"""One fixed, reference-withheld, FP64 cold Jacobi/FSAI feasibility screen."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS',
             'BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter()
import hashlib
import json
import math
from pathlib import Path
import sys
import traceback
import numpy as np
import scipy
from scipy import sparse,linalg

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BUNDLE=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997'
INIT=ROOT/'continuation_research_20260926/resident_integration_v1/portable-v1/fixture/initialization.npz'
OUT=HERE/'evidence-v1'
MAX_H=400
MAX_UPDATES=200
TOL=5e-7

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,data):
    with path.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')

def arrays(path,**values):
    with path.open('xb') as f:np.savez_compressed(f,**values)

def need(condition,label):
    if not bool(condition):raise ValueError(label)

def guard():
    if time.perf_counter()-START>150:raise TimeoutError('150-second internal operation allowance')

def project(x):
    return x-float(np.sum(x,dtype=np.float64))/x.size

def norm(x):return float(np.linalg.norm(x))

def mutual_pattern(H,original_ids,k=31):
    diagonal=H.diagonal()
    need(np.all(diagonal>0),'Positive represented diagonal')
    choices=[]
    for i in range(H.shape[0]):
        guard()
        lo,hi=H.indptr[i:i+2];j=H.indices[lo:hi];a=H.data[lo:hi]
        off=j!=i;j=j[off];a=a[off]
        score=np.abs(a)/np.sqrt(diagonal[i]*diagonal[j])
        order=np.lexsort((original_ids[j],-score))[:k]
        choices.append(set(int(v) for v in j[order]))
    edges=[(i,j) for i,selected in enumerate(choices) for j in sorted(selected)
           if j<i and i in choices[j]]
    rows=np.asarray([i for i,j in edges]+[j for i,j in edges],dtype=np.int32)
    cols=np.asarray([j for i,j in edges]+[i for i,j in edges],dtype=np.int32)
    graph=sparse.csr_matrix((np.ones(len(rows),dtype=np.int8),(rows,cols)),shape=H.shape)
    graph.sort_indices()
    need(np.max(np.diff(graph.indptr),initial=0)<=k,'Mutual degree bound')
    need((graph-graph.T).nnz==0,'Mutual symmetry')
    return graph

def build_factor(H,graph):
    data=[];indices=[];indptr=[0];errors=[];normalization=[]
    for i in range(H.shape[0]):
        guard()
        nb=graph.indices[graph.indptr[i]:graph.indptr[i+1]]
        si=np.r_[nb[nb<i],i]
        A=H[si,:][:,si].toarray()
        need(np.array_equal(A,A.T),'Exact local symmetry')
        L=linalg.cholesky(A,lower=True,check_finite=True)
        rhs=np.zeros(si.size);rhs[-1]=1
        y=linalg.cho_solve((L,True),rhs,check_finite=True)
        need(np.isfinite(y).all() and y[-1]>0,'Finite positive local normalization')
        g=y/math.sqrt(y[-1]);err=norm(A@y-rhs)
        need(err<=1e-10,'Local solve residual')
        nrm=float(g@A@g)
        need(abs(nrm-1)<=1e-10,'Unit local GHGt diagonal')
        data.extend(g);indices.extend(si);indptr.append(len(data))
        errors.append(err);normalization.append(nrm)
    G=sparse.csr_matrix((np.asarray(data,dtype=np.float64),np.asarray(indices,dtype=np.int32),
                        np.asarray(indptr,dtype=np.int32)),shape=H.shape)
    G.sort_indices();GT=G.T.tocsr();GT.sort_indices();G32=G.astype(np.float32)
    need(np.isfinite(G32.data).all() and np.all(G32.diagonal()>0),'FP32 factor cast/diagonal')
    need(np.max(np.diff(G.indptr))<=32 and np.max(np.diff(GT.indptr))<=32,'Both degree bounds')
    return G,GT,G32,np.asarray(errors),np.asarray(normalization)

class Preconditioner:
    def __init__(self,H,kind,G=None,GT=None):
        self.kind=kind;self.G=G;self.GT=GT;self.calls=0;self.factor_products=0
        self.coefficient_products=0;self.reductions=0;self.diagonal_products=0
        self.inv=1/H.diagonal() if kind=='jacobi' else None
        self.w=self.inverse(np.ones(H.shape[0]))
        self.d=float(np.sum(self.w));self.reductions+=1
        need(math.isfinite(self.d) and self.d>0,'Positive preconditioner denominator')
    def inverse(self,r):
        if self.kind=='jacobi':
            self.diagonal_products+=r.size
            return self.inv*r
        self.factor_products+=2;self.coefficient_products+=self.G.nnz+self.GT.nnz
        return self.GT@(self.G@r)
    def apply(self,r):
        self.calls+=1;y=self.inverse(r);self.reductions+=1
        z=y-self.w*(float(np.sum(y))/self.d)
        need(np.isfinite(z).all(),'Finite projected preconditioner')
        return z
    def record(self):
        if self.kind=='fsai':need(self.factor_products==2*self.calls+2,'Charged factor identity')
        return dict(actions=self.calls,factor_products=self.factor_products,
                    factor_coefficient_products=self.coefficient_products,
                    diagonal_coefficient_products=self.diagonal_products,
                    scalar_sum_reductions=self.reductions,d=self.d)

def solve(H,chi,kind,G=None,GT=None):
    began=time.perf_counter();pre=Preconditioner(H,kind,G,GT)
    q=np.zeros(H.shape[0]);denom=norm(project(chi));need(denom>0,'Nonzero RHS')
    counts=dict(Hp=0,true_Hq=0,projections=1,dot_reductions=0,norm_reductions=1)
    trace=[];history=dict(q=[q.copy()],r=[],p=[],z=[],Hp=[])
    def apply_H(x,label):
        guard()
        if counts['Hp']+counts['true_Hq']>=MAX_H:raise RuntimeError('H_CAP')
        counts[label]+=1;y=H@x;need(np.isfinite(y).all(),'Finite H product');return y
    def check():
        raw=apply_H(q,'true_Hq')+chi;rtrue=-project(raw);counts['projections']+=1
        counts['norm_reductions']+=1
        eta=norm(rtrue)/denom
        need(math.isfinite(eta),'Finite true residual')
        return rtrue,eta
    status='UPDATE_CAP';updates=0;breakdown=None
    r,eta=check();trace.append(dict(update=0,true_eta=eta));history['r'].append(r.copy())
    if eta<=TOL:status='ONLINE_CANDIDATE_RETURNED'
    else:
        try:
            z=pre.apply(r);p=z.copy();rho=float(r@z);counts['dot_reductions']+=1
            history['z'].append(z.copy())
            for update in range(1,MAX_UPDATES+1):
                guard()
                if counts['Hp']+counts['true_Hq']+2>MAX_H:status='H_CAP';break
                need(math.isfinite(rho) and rho>0,'Positive finite rho')
                hp=project(apply_H(p,'Hp'));counts['projections']+=1
                curv=float(p@hp);counts['dot_reductions']+=1
                need(math.isfinite(curv) and curv>0,'Observed positive finite curvature')
                alpha=rho/curv
                history['p'].append(p.copy());history['Hp'].append(hp.copy())
                q=project(q+alpha*p);r=project(r-alpha*hp);counts['projections']+=2
                need(np.isfinite(q).all() and np.isfinite(r).all(),'Finite state')
                updates=update;_,eta=check()
                row=dict(update=update,true_eta=eta,rho=rho,curvature=curv,alpha=alpha)
                trace.append(row);history['q'].append(q.copy());history['r'].append(r.copy())
                if eta<=TOL:status='ONLINE_CANDIDATE_RETURNED';break
                z=pre.apply(r);rho_new=float(r@z);counts['dot_reductions']+=1
                need(math.isfinite(rho_new) and rho_new>0,'Positive finite new rho')
                beta=rho_new/rho;row['beta']=beta
                p=project(z+beta*p);counts['projections']+=1;rho=rho_new
                history['z'].append(z.copy())
        except (ValueError,ArithmeticError) as exc:
            status='NUMERICAL_BREAKDOWN';breakdown=repr(exc)
    counts['H_total']=counts['Hp']+counts['true_Hq']
    record=dict(status=status,breakdown=breakdown,updates=updates,counts=counts,preconditioner=pre.record(),
                trace=trace,solve_wall_seconds=time.perf_counter()-began,
                total_H_gate=bool(status=='ONLINE_CANDIDATE_RETURNED' and counts['H_total']<=12),
                optimistic_Hp_only_gate=bool(status=='ONLINE_CANDIDATE_RETURNED' and counts['Hp']<=12))
    packed={name:np.stack(values) if values else np.empty((0,H.shape[0])) for name,values in history.items()}
    packed.update(final_q=q,preconditioner_w=pre.w)
    return record,packed

def tests():
    A=np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]])
    H=sparse.csr_matrix(A);graph=sparse.csr_matrix(np.ones((3,3),dtype=np.int8)-np.eye(3,dtype=np.int8))
    G,GT,_,_,_=build_factor(H,graph)
    np.testing.assert_allclose((G@H@GT).toarray(),np.eye(3),rtol=0,atol=2e-14)
    pre=Preconditioner(H,'fsai',G,GT);C=np.column_stack([pre.apply(np.eye(3)[:,j]) for j in range(3)])
    np.testing.assert_allclose(C,C.T,rtol=0,atol=2e-14)
    np.testing.assert_allclose(np.ones(3)@C,0,rtol=0,atol=2e-14)
    need(float(np.array([1.,-1.,0.])@C@np.array([1.,-1.,0.]))>0,'Positive neutral synthetic action')
    tie=sparse.csr_matrix(np.full((4,4),1.)+np.eye(4)*3)
    g=mutual_pattern(tie,np.array([3,0,2,1]),1)
    need(set(zip(*g.nonzero()))=={(1,3),(3,1)},'Original-ID tie and mutual rule')
    chi=np.array([1.,-2.,3.]);K=np.block([[A,np.ones((3,1))],[np.ones((1,3)),np.zeros((1,1))]])
    ref=np.linalg.solve(K,np.r_[-chi,0])[:3]
    for kind in ('jacobi','fsai'):
        rec,out=solve(H,chi,kind,G,GT)
        need(rec['status']=='ONLINE_CANDIDATE_RETURNED','Synthetic solver return')
        np.testing.assert_allclose(out['final_q'],ref,rtol=0,atol=1e-12)
    return dict(groups=6,status='PASS_SYNTHETIC_ONLY')

def quality(H,chi,q,qref):
    g=H@q+chi;r=g-math.fsum(g)/len(g);c=chi-math.fsum(chi)/len(chi)
    eta=math.sqrt(math.fsum(float(x)*float(x) for x in r))/math.sqrt(math.fsum(float(x)*float(x) for x in c))
    l1=math.fsum(abs(float(x)) for x in q);xi=abs(math.fsum(q))/l1 if l1 else 0.
    err=float(np.max(np.abs(q-qref)))
    return dict(eta=eta,max_charge_error=err,scaled_neutrality=xi,
                joint_pass=bool(eta<=1e-6 and err<=1e-6 and xi<=2**-24))

def main():
    OUT.mkdir();freeze=json.loads((HERE/'FREEZE.json').read_bytes())
    for rel,pin in freeze['files'].items():need(sha(ROOT/rel)==pin,'Frozen identity '+rel)
    save(OUT/'intent.json',dict(freeze=freeze,internal_seconds=150,reference_reads=0,
         python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
         threads={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')}))
    test_result=tests();save(OUT/'tests.json',test_result);guard()
    t=time.perf_counter();H32=sparse.load_npz(BUNDLE/'solver-only/h32_csr.npz')
    with np.load(BUNDLE/'solver-only/solver-inputs.npz',allow_pickle=False) as f:chi32=f['chi'].copy()
    need(H32.shape==(3000,3000) and H32.dtype==np.float32 and H32.nnz==1259670,'Exact matrix geometry')
    need(H32.has_canonical_format and H32.has_sorted_indices and np.isfinite(H32.data).all(),'Finite canonical H32')
    need(chi32.shape==(3000,) and chi32.dtype==np.float32 and np.isfinite(chi32).all(),'Exact chi32')
    need((H32-H32.T).nnz==0,'Exact represented symmetry')
    with np.load(INIT,allow_pickle=False) as f:
        p=f['permutation_new_to_old'].copy();inverse=f['permutation_old_to_new'].copy()
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Fixed bijection')
    Horiginal=H32.astype(np.float64);chioriginal=chi32.astype(np.float64)
    H=Horiginal[p,:][:,p].tocsr();H.sort_indices();chi=chioriginal[p]
    input_wall=time.perf_counter()-t
    t=time.perf_counter();graph=mutual_pattern(H,p,31);pattern_wall=time.perf_counter()-t
    t=time.perf_counter();G,GT,G32,errors,normalization=build_factor(H,graph);factor_wall=time.perf_counter()-t
    factors=dict(G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,
                 GT_data=GT.data,GT_indices=GT.indices,GT_indptr=GT.indptr,
                 G32_data=G32.data,graph_indices=graph.indices,graph_indptr=graph.indptr,
                 permutation=p,inverse=inverse,local_solve_error=errors,local_normalization=normalization)
    arrays(OUT/'factors.npz',**factors)
    combined=np.diff(G.indptr)+np.diff(GT.indptr);pe_combined=combined.reshape(-1,3).sum(axis=1)
    stats=dict(pattern_wall_seconds=pattern_wall,factor_wall_seconds=factor_wall,
         input_conversion_permutation_wall_seconds=input_wall,graph_undirected_edges=graph.nnz//2,
         graph_max_degree=int(np.max(np.diff(graph.indptr))),G_nnz=G.nnz,GT_nnz=GT.nnz,
         G_max_row_nnz=int(np.max(np.diff(G.indptr))),GT_max_row_nnz=int(np.max(np.diff(GT.indptr))),
         max_combined_pairs_per_PE=int(np.max(pe_combined)),
         prospective_packed_factor_bytes_per_PE=int(np.max(pe_combined))*6+16,
         max_local_equation_error=float(np.max(errors)),max_local_normalization_error=float(np.max(np.abs(normalization-1))),
         factors_sha256=sha(OUT/'factors.npz'),global_SPD_certificate=False,
         stored_float64_factor_bytes=int(G.data.nbytes+G.indices.nbytes+G.indptr.nbytes+GT.data.nbytes+GT.indices.nbytes+GT.indptr.nbytes))
    save(OUT/'factor-stats.json',stats)
    records=[]
    for kind in ('jacobi','fsai'):
        guard();rec,packed=solve(H,chi,kind,G,GT)
        arrays(OUT/(kind+'-trace.npz'),**packed)
        rec.update(kind=kind,trace_sha256=sha(OUT/(kind+'-trace.npz')))
        save(OUT/(kind+'-candidate.json'),rec);records.append(rec)
        print(json.dumps(dict(kind=kind,status=rec['status'],updates=rec['updates'],H=rec['counts']['H_total'],factor_products=rec['preconditioner']['factor_products'])),flush=True)
    save(OUT/'candidates-terminal.json',dict(reference_reads=0,candidates=records))
    # Candidate states are terminal and durable before any water reference access.
    meta=json.loads((BUNDLE/'result.json').read_bytes());ref=BUNDLE/'reference/reference-vectors.npz'
    need(sha(ref)==meta['outputs']['reference/reference-vectors.npz']['sha256'],'Pinned posthoc reference')
    with np.load(ref,allow_pickle=False) as f:qref=f['q_kkt'].copy()
    ref_quality=quality(Horiginal,chioriginal,qref,qref)
    need(ref_quality['eta']<=1e-11 and ref_quality['scaled_neutrality']<=1e-11,'Reference equation/neutrality')
    for rec in records:
        with np.load(OUT/(rec['kind']+'-trace.npz'),allow_pickle=False) as f:q=f['final_q'].copy()[inverse]
        rec['quality']=quality(Horiginal,chioriginal,q,qref)
        rec['accepted_total_H_gate']=bool(rec['total_H_gate'] and rec['quality']['joint_pass'])
    for rel,pin in freeze['files'].items():need(sha(ROOT/rel)==pin,'Final frozen identity '+rel)
    guard();save(OUT/'result.json',dict(status='COMPLETE_FIXED_FP64_HOST_SCREEN',arms=records,
         factor_stats=stats,reference_sha256=sha(ref),reference_quality=ref_quality,
         wall_seconds=time.perf_counter()-START,global_SPD_certificate=False,
         native_result=False,novelty_claim=False,independent_full_recurrence_replay=False))
    print(json.dumps([dict(kind=r['kind'],updates=r['updates'],H=r['counts']['H_total'],quality=r['quality'],total_H_gate=r['total_H_gate']) for r in records]),flush=True)

if __name__=='__main__':
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):main()
    except BaseException as exc:
        if OUT.exists() and not (OUT/'failure.json').exists():save(OUT/'failure.json',dict(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.perf_counter()-START))
        raise
