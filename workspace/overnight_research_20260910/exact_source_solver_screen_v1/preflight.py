"""Read-only source/reconstruction/reference reconciliation; no iterative solves."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math

import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'water3000_source_qualification_20260909/v1'
CANDIDATE=ROOT/'research_question_20260909/workload_pilot/water3000_reconstruction_v1'
MATRIX_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
VECTORS_SHA='48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'
VALIDATION_SHA='2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97'
CANDIDATE_SHA='12b1c99034b8e9a6129cb8883f0bcc491c13878320d6df505b3aea21ff5d35bc'
CANDIDATE_VECTORS_SHA='53430ceb36604096cf7e85a0fc4bdbb6882074c550eabc59554f5c56b469ab91'
REF_AUDIT_SHA='d529b231a71791dee78223f343df3242a073d13cc4edd1a386bd45dc4a345050'
REF_VECTORS_SHA='2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed'
COUNTER_SHA='eeeb8a64f9d05df2a1aadc71222ef130c5cf89b035005fff202b8e42c323f485'


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda:handle.read(1048576),b''):h.update(chunk)
    return h.hexdigest()


def require(ok,message):
    if not bool(ok):raise ValueError(message)


def old_morton(positions,cell):
    # Exact old pilot arithmetic/quantization/stable tie-breaking, origin was zero.
    fractional=np.mod(positions/np.diag(cell),1.)
    q=np.minimum((fractional*1024).astype(np.uint64),1023)
    code=np.zeros(len(q),dtype=np.uint64)
    for bit in range(10):
        for axis in range(3):
            code|=((q[:,axis]>>np.uint64(bit))&np.uint64(1))<<np.uint64(3*bit+axis)
    return np.argsort(code,kind='stable').astype(np.int64)


def load_counter():
    path=ROOT/'water3000_memory_feasibility_20260909/v1/count_partitions.py'
    require(sha(path)==COUNTER_SHA,'Counter helper identity')
    spec=importlib.util.spec_from_file_location('source_count_helper',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def load_inputs():
    paths={SOURCE/'validation-v1/source_hessian_csr.npz':MATRIX_SHA,
        SOURCE/'validation-v1/source_vectors.npz':VECTORS_SHA,
        SOURCE/'validation-v1/validation.json':VALIDATION_SHA,
        CANDIDATE/'candidate_hessian_csr.npz':CANDIDATE_SHA,
        CANDIDATE/'candidate_vectors.npz':CANDIDATE_VECTORS_SHA,
        SOURCE/'reference-audit-v1/reference-audit.json':REF_AUDIT_SHA,
        SOURCE/'reference-audit-v1/reference_vectors.npz':REF_VECTORS_SHA}
    for path,expected in paths.items():require(sha(path)==expected,'Input identity: '+str(path))
    qualification=json.loads((SOURCE/'validation-v1/validation.json').read_bytes())
    require(qualification['status']=='PASS_SOURCE_FRAME' and not qualification['failed_gates'],'Source gate')
    h=sparse.load_npz(SOURCE/'validation-v1/source_hessian_csr.npz')
    old=sparse.load_npz(CANDIDATE/'candidate_hessian_csr.npz')
    with np.load(SOURCE/'validation-v1/source_vectors.npz',allow_pickle=False) as z:
        vectors={key:z[key] for key in ('atom_ids','atom_types','raw_atom_values','cell','box_origin','periodic')}
    with np.load(CANDIDATE/'candidate_vectors.npz',allow_pickle=False) as z:
        previous={key:z[key] for key in ('atom_ids','atom_types','positions','chi','b_s','b_t','cell')}
    with np.load(SOURCE/'reference-audit-v1/reference_vectors.npz',allow_pickle=False) as z:
        reference={key:z[key] for key in z.files}
    audit=json.loads((SOURCE/'reference-audit-v1/reference-audit.json').read_bytes())
    require(audit['status']=='PASS_REFERENCE_AUDIT' and all(audit['gates'].values()),'Reference gate')
    require(h.shape==(3000,3000) and h.dtype==np.float64 and h.has_canonical_format
            and h.nnz==1259866 and np.isfinite(h.data).all() and (h-h.T).nnz==0,'Exact source structure')
    a=vectors['raw_atom_values'];require(a.shape==(3000,13),'Source vector schema')
    require(np.array_equal(a[:,6],-a[:,0]) and np.array_equal(a[:,7],-np.ones(3000)),'Raw QEq RHS signs')
    require(np.all(a[:,8:10]==0),'Source starts are zero')
    return h,old,vectors,previous,reference,paths


def main():
    output=HERE/'preflight-v1';output.mkdir(exist_ok=False)
    h,old,v,previous,ref,paths=load_inputs()
    same_pattern=np.array_equal(h.indptr,old.indptr) and np.array_equal(h.indices,old.indices)
    require(same_pattern,'Unexpected structural change requires contract review')
    delta=h.data-old.data
    d=h-old
    a=v['raw_atom_values'];n=3000
    counter=load_counter()
    perm={'identity':np.arange(n,dtype=np.int64),'atom_morton':old_morton(a[:,3:6],v['cell']),
          'strength6_seed':counter.strength_permutation(h,6)}
    old_perm={'identity':np.arange(n,dtype=np.int64),'atom_morton':old_morton(previous['positions'],previous['cell']),
              'strength6_seed':counter.strength_permutation(old,6)}
    for name,p in perm.items():require(np.array_equal(np.sort(p),np.arange(n)),'Permutation cover')
    rhs=a[:,6:8]
    xs=np.column_stack((ref['s'],ref['t_raw']))
    rel=np.linalg.norm(rhs-h@xs,axis=0)/np.linalg.norm(rhs,axis=0)
    q=ref['q_kkt'];lam=float(ref['lambda_kkt'])
    kkt=h@q+a[:,0]+lam
    scale=float(abs(h).sum(axis=1).max())*float(np.max(np.abs(q)))+float(np.max(np.abs(a[:,0])))+abs(lam)
    u=math.fsum(ref['s'])/math.fsum(ref['t_raw'])
    q_aux=ref['s']-u*ref['t_raw']
    reference_check={'auxiliary_true_relative_residuals_s_t_raw':rel.tolist(),
        'stationarity_linf':float(np.max(np.abs(kkt))),'stationarity_scaled_backward_error':float(np.max(np.abs(kkt)))/scale,
        'q_aux_kkt_max_abs':float(np.max(np.abs(q_aux-q))),
        'neutrality_abs':abs(math.fsum(q)), 'lambda_difference':abs(lam+u)}
    require(np.all(rel<=1e-11) and reference_check['stationarity_scaled_backward_error']<=1e-12
            and reference_check['q_aux_kkt_max_abs']<=1e-10 and reference_check['neutrality_abs']<=1e-10,'Saved reference recheck')
    with (output/'permutations.npz').open('xb') as handle:np.savez_compressed(handle,**perm)
    record={'schema':'exact-source-solver-screen-preflight-v1','status':'PASS_PREFLIGHT_NO_SOLVES',
        'input_hashes':{str(path):digest for path,digest in paths.items()},'script_sha256':sha(Path(__file__)),
        'matrix_comparison':{'exact_pattern':same_pattern,'nnz':h.nnz,'changed_fp64_values':int(np.count_nonzero(delta)),
            'max_abs':float(np.max(np.abs(delta))),'frobenius':float(np.linalg.norm(delta)),
            'operator_linf':float(abs(d).sum(axis=1).max()),
            'relative_frobenius':float(np.linalg.norm(delta)/np.linalg.norm(h.data)),
            'changed_fp32_values':int(np.count_nonzero(h.data.astype(np.float32).view(np.uint32)!=old.data.astype(np.float32).view(np.uint32)))},
        'vectors_comparison':{'ids_equal':bool(np.array_equal(v['atom_ids'],previous['atom_ids'])),
            'types_equal':bool(np.array_equal(v['atom_types'],previous['atom_types'])),
            'b_s_equal':bool(np.array_equal(a[:,6],previous['b_s'])),
            'negative_b_t_raw_equals_old_b_t':bool(np.array_equal(-a[:,7],previous['b_t'])),
            'position_max_abs':float(np.max(np.abs(a[:,3:6]-previous['positions']))),
            'cell_exact':bool(np.array_equal(v['cell'],previous['cell']))},
        'permutations':{name:{'sha256':hashlib.sha256(p.astype('<i8').tobytes()).hexdigest(),
             'equal_reconstruction_permutation':bool(np.array_equal(p,old_perm[name])),
             'different_positions_from_reconstruction':int(np.count_nonzero(p!=old_perm[name]))} for name,p in perm.items()},
        'permutations_file_sha256':sha(output/'permutations.npz'),
        'reference_recheck':reference_check,
        'limits':['No iterative solve, parameter search, SDK or remote execution.',
            'Local residual and reference checks do not certify global positive definiteness or physical chemistry.']}
    for path,expected in paths.items():require(sha(path)==expected,'Preserved input mutation')
    with (output/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
    print(json.dumps({key:record[key] for key in ('status','matrix_comparison','vectors_comparison','permutations','reference_recheck')},indent=2))


if __name__=='__main__':main()
