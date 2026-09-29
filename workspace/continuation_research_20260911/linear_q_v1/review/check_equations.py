"""Independent saved-reference equations; no factorization or solver."""
import math
import numpy as np
from scipy import sparse

REF_KEYS={'aux_s','aux_t','q_aux','q_kkt','lambda_kkt','u_aux'}


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def canonical(matrix,dtype):
    need(sparse.isspmatrix_csr(matrix) and matrix.dtype==np.dtype(dtype),'canonical CSR dtype')
    need(matrix.shape[0]==matrix.shape[1] and matrix.shape[0]>0,'square nonempty operator')
    need(matrix.has_canonical_format and matrix.has_sorted_indices,'canonical CSR structure')
    need(np.isfinite(matrix.data).all(),'finite matrix entries')
    need((matrix-matrix.T).nnz==0,'exact matrix symmetry')


def represented_inputs(h64,chi64,h32,solver):
    canonical(h64,np.float64);canonical(h32,np.float32)
    n=h64.shape[0]
    need(h32.shape==h64.shape and np.array_equal(h32.indptr,h64.indptr) and
         np.array_equal(h32.indices,h64.indices),'unchanged represented CSR pattern')
    need(np.array_equal(h32.data.view(np.uint32),h64.data.astype(np.float32).view(np.uint32)),
         'exact once-rounded FP32 coefficients')
    chi64=np.asarray(chi64)
    need(chi64.dtype==np.dtype(np.float64) and chi64.shape==(n,) and np.isfinite(chi64).all(),
         'source chi vector')
    need(set(solver)=={'chi','B','w'},'solver-only vector inventory')
    for name,value in solver.items():
        need(value.dtype==np.dtype(np.float32) and value.shape==(n,) and np.isfinite(value).all(),
             'solver vector dtype/shape/finite '+name)
    need(np.array_equal(solver['chi'].view(np.uint32),chi64.astype(np.float32).view(np.uint32)),
         'once-rounded chi32')
    diagonal=h32.diagonal().astype(np.float64)
    need((diagonal>0).all(),'positive represented diagonal')
    expected_B=(1./diagonal).astype(np.float32)
    need(np.array_equal(solver['B'].view(np.uint32),expected_B.view(np.uint32)),
         'Jacobi exact reciprocal construction')
    need(np.array_equal(solver['w'].view(np.uint32),solver['B'].view(np.uint32)),
         'w equals Jacobi B')
    return dict(n=n,nnz=h32.nnz,coefficient_cast_bit_exact=True,chi_cast_bit_exact=True,
                jacobi_cast_bit_exact=True,solver_only_arrays=3,
                matrix_max_absolute_quantization=float(np.max(np.abs(h64.data-h32.data.astype(np.float64)),initial=0.)),
                chi_max_absolute_quantization=float(np.max(np.abs(chi64-solver['chi'].astype(np.float64)),initial=0.)))


def saved_equations(h32,chi32,reference,guard=lambda:None):
    canonical(h32,np.float32);n=h32.shape[0]
    need(set(reference)==REF_KEYS,'reference array inventory')
    for name,value in reference.items():
        shape=() if name in ('lambda_kkt','u_aux') else (n,)
        need(value.dtype==np.dtype(np.float64) and value.shape==shape and np.isfinite(value).all(),
             'reference dtype/shape/finite '+name)
    need(chi32.dtype==np.dtype(np.float32) and chi32.shape==(n,) and np.isfinite(chi32).all(),'chi32 shape')
    matrix=h32.astype(np.float64);chi=chi32.astype(np.float64)
    s=reference['aux_s'];t=reference['aux_t'];qa=reference['q_aux'];qk=reference['q_kkt']
    denominator=math.fsum(float(v) for v in t);need(denominator!=0,'nonzero auxiliary t sum')
    expected_u=math.fsum(float(v) for v in s)/denominator
    need(float(reference['u_aux'])==expected_u,'saved auxiliary u exact fsum convention')
    need(np.array_equal(qa.view(np.uint64),(s-expected_u*t).view(np.uint64)),'exact q=s-u*t construction')
    products={}
    for name,vector in (('s',s),('t',t),('q_aux',qa),('q_kkt',qk)):
        guard();products[name]=matrix@vector
    guard()
    norm_chi=float(np.linalg.norm(chi));need(norm_chi>0,'nonzero source auxiliary RHS')
    auxiliary_s=float(np.linalg.norm(products['s']+chi)/norm_chi)
    auxiliary_t=float(np.linalg.norm(products['t']+1.)/math.sqrt(n))
    pchi=chi-math.fsum(float(v) for v in chi)/n
    norm_pchi=float(np.linalg.norm(pchi));need(norm_pchi>0,'nonconstant source chi for relative stationarity')
    quality={}
    for name,q in (('q_aux',qa),('q_kkt',qk)):
        g=products[name]+chi;pg=g-math.fsum(float(v) for v in g)/n
        quality[name]=dict(projected_eta=float(np.linalg.norm(pg)/norm_pchi),
                          charge_sum=float(math.fsum(float(v) for v in q)))
    kkt_residual=products['q_kkt']+chi+float(reference['lambda_kkt'])
    kkt_relative=float(np.linalg.norm(np.r_[kkt_residual,quality['q_kkt']['charge_sum']])/norm_chi)
    disagreement=float(np.max(np.abs(qa-qk),initial=0.))
    scale=max(1.,float(np.max(np.abs(qk),initial=0.)))
    gates=dict(auxiliary_s=auxiliary_s<=1e-11,auxiliary_t=auxiliary_t<=1e-11,
        q_aux_projected_eta=quality['q_aux']['projected_eta']<=1e-11,
        q_kkt_projected_eta=quality['q_kkt']['projected_eta']<=1e-11,
        q_aux_neutrality=abs(quality['q_aux']['charge_sum'])<=1e-10,
        q_kkt_neutrality=abs(quality['q_kkt']['charge_sum'])<=1e-10,
        cross_charge=disagreement<=1e-10*scale,kkt_equation=kkt_relative<=1e-11)
    need(all(gates.values()),'saved reference numerical gates failed: '+','.join(k for k,v in gates.items() if not v))
    return dict(gates=gates,auxiliary_s_relative=auxiliary_s,auxiliary_t_relative=auxiliary_t,
        quality=quality,kkt_equation_relative=kkt_relative,cross_charge_max_abs=disagreement,
        cross_charge_scale=scale,lambda_auxiliary=-expected_u,
        lambda_difference=float(reference['lambda_kkt'])+expected_u,
        kkt_equation_linf=float(np.max(np.abs(kkt_residual),initial=0.)),
        canonical_projected_rhs_l2=norm_pchi,
        audit_H32_products=4,audit_factorizations=0,audit_rhs_solves=0,
        positive_definiteness_certificate=False)
