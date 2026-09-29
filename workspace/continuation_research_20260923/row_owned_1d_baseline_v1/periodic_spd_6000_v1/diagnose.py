"""Two fixed represented-block Cholesky diagnostics; no QEq/Hq/trajectory."""
import os
for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[_key]='1'
import argparse,hashlib,io,json,platform,time
from pathlib import Path
import numpy as np
import scipy
from scipy import sparse
from scipy.linalg.lapack import dpotrf,dpocon
from threadpoolctl import threadpool_info,threadpool_limits
HERE=Path(__file__).resolve().parent;CAPACITY=HERE.parent/'periodic_capacity_6000_v1'
RESULT_SHA='7711eae8e802e17c08af8575f06e36f08e6644a6d30720dee5f64a4468f439ee'
PLAN_SHA='41e165885a00feab1b92f6364507d7e9bcea6bcb8208cf75d20e3b3e3f188a2d'
MAX_INPUT=64*1024**2;ARRAY_ALLOWANCE=512*1024**2;BLOCK=128;RESIDUAL_LIMIT=1e-10

def need(value,label):
    if not bool(value):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular input');before=path.stat()
    need(before.st_size<=MAX_INPUT,'Bounded input');raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns) and len(raw)==before.st_size,'Stable input')
    return raw
def save(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
def pin(path,sha):
    raw=read(path);need(identity(raw)['sha256']==sha,'Pinned '+str(path));return raw
def array_id(a):return dict(dtype=a.dtype.str,shape=list(a.shape),**identity(a.tobytes(order='C')))
def csr_id(h):return {k:array_id(getattr(h,k)) for k in ('data','indices','indptr')}
def canonical(h,dtype=None):
    need(sparse.isspmatrix_csr(h) and h.shape[0]==h.shape[1] and h.has_canonical_format and h.has_sorted_indices
        and np.isfinite(h.data).all() and np.all(h.data!=0),'Canonical finite nonzero CSR')
    if dtype is not None:need(h.dtype==np.dtype(dtype),'Exact coefficient dtype')
    return h
def same(a,b,label):
    need(a.shape==b.shape and a.dtype==b.dtype and np.array_equal(a.indptr,b.indptr)
        and np.array_equal(a.indices,b.indices) and a.data.tobytes()==b.data.tobytes(),label)
def symmetric(h):
    ht=h.T.tocsr();ht.sort_indices();same(h,ht,'Exact symmetric coefficient/coordinate bits')
def undo_mapping(mapped,p,inverse):
    n=mapped.shape[0];canonical(mapped,'f4')
    need(p.dtype==inverse.dtype==np.dtype('i8') and p.shape==inverse.shape==(n,)
        and np.array_equal(np.sort(p),np.arange(n)) and np.array_equal(inverse[p],np.arange(n))
        and np.array_equal(p[inverse],np.arange(n)),'Exact mutually inverse mapping')
    original=mapped[inverse,:][:,inverse].tocsr();original.sort_indices()
    again=original[p,:][:,p].tocsr();again.sort_indices();same(again,mapped,'Full mapping roundtrip')
    return original
def extract_blocks(tiled):
    canonical(tiled,'f4');n=tiled.shape[0]//2;need(tiled.shape==(2*n,2*n),'Even two-sheet dimension')
    a=tiled[:n,:n].tocsr();b=tiled[:n,n:].tocsr();c=tiled[n:,:n].tocsr();d=tiled[n:,n:].tocsr()
    for h in (a,b,c,d):h.sort_indices();canonical(h,'f4')
    same(a,d,'Exact equal diagonal blocks');same(b,c,'Exact equal cross blocks');symmetric(a);symmetric(b)
    return a,b
def source_blocks(h,x,lengths):
    """Independent coefficient partition; never call the prior lift implementation."""
    canonical(h,'f8');n=h.shape[0]
    need(x.dtype==np.dtype('f8') and x.shape==(n,3) and lengths.dtype==np.dtype('f8') and lengths.shape==(3,)
        and np.isfinite(x).all() and np.isfinite(lengths).all() and np.all(lengths>0)
        and np.all((x>=0)&(x<lengths)),'Original wrapped FP64 geometry')
    row=np.repeat(np.arange(n,dtype='i4'),np.diff(h.indptr))
    shift=-np.rint((x[h.indices,0]-x[row,0])/lengths[0]).astype('i8')
    need(np.all(np.abs(shift)<=1),'Unique original-image translation')
    cross=(shift%2)!=0
    out=[]
    for mask in (~cross,cross):
        part=sparse.csr_matrix((h.data[mask].copy(),(row[mask],h.indices[mask])),shape=h.shape);part.sort_indices()
        canonical(part,'f8');symmetric(part);out.append(part)
    zero=out[0].astype(bool).multiply(out[1].astype(bool));need(zero.nnz==0,'Disjoint source block support')
    plus=(out[0]+out[1]).tocsr();plus.sort_indices();same(plus,h,'Source H64 plus block exactly original')
    return tuple(out)
def represented_modes(a,b,h32):
    for h in (a,b,h32):canonical(h,'f4')
    need(a.astype(bool).multiply(b.astype(bool)).nnz==0,'Disjoint represented block support')
    plus=(a+b).tocsr();plus.sort_indices();same(plus,h32,'Represented plus block exactly original H32')
    minus=(a.astype('f8')-b.astype('f8')).tocsr();minus.sort_indices();symmetric(minus)
    # Promote before the subtraction; no new FP32 combination or coefficient rounding.
    return plus.astype('f8'),minus
def reconstruct(a,factor,guard=lambda:None):
    n=len(a);need(a.dtype==factor.dtype==np.dtype('f8') and a.shape==factor.shape==(n,n),'Dense reconstruction shape')
    columns=np.zeros(n,dtype='f8');reference_columns=np.zeros(n,dtype='f8');maximum=0.;frob2=0.;reference_frob2=0.;norminf=0.
    for lo in range(0,n,BLOCK):
        guard();hi=min(n,lo+BLOCK);residual=factor[lo:hi,:]@factor.T
        residual-=a[lo:hi,:];absolute=np.abs(residual)
        columns+=absolute.sum(axis=0);maximum=max(maximum,float(absolute.sum(axis=1).max(initial=0)))
        frob2+=float(np.sum(residual*residual));reference_frob2+=float(np.sum(a[lo:hi,:]*a[lo:hi,:]))
        reference_abs=np.abs(a[lo:hi,:]);reference_columns+=reference_abs.sum(axis=0)
        norminf=max(norminf,float(reference_abs.sum(axis=1).max(initial=0)))
    norm1=float(reference_columns.max(initial=0));relative=maximum/norminf if norminf else None
    return dict(residual_norm_inf=maximum,residual_norm_one=float(columns.max(initial=0)),
        relative_inf=relative,relative_one=float(columns.max(initial=0))/norm1 if norm1 else None,
        relative_frobenius=float(np.sqrt(frob2/reference_frob2)) if reference_frob2 else None,
        relative_inf_over_n_eps=relative/(n*np.finfo('f8').eps) if relative is not None else None)
def factor_block(h,guard=lambda:None,save_factor=None):
    canonical(h,'f8');symmetric(h);guard();n=h.shape[0]
    need(n<=3000 and 2*n*n*8+4*BLOCK*n*8<=ARRAY_ALLOWANCE,'Dense working-array allowance')
    a=np.asarray(h.toarray(order='F'),dtype='f8',order='F');columns=np.zeros(n,dtype='f8')
    for lo in range(0,n,BLOCK):guard();columns+=np.abs(a[lo:lo+BLOCK,:]).sum(axis=0)
    anorm=float(columns.max(initial=0))
    factor,info=dpotrf(a,lower=1,clean=1,overwrite_a=0);guard()
    result=dict(dimension=n,matrix=csr_id(h),factorizations_requested=1,lapack_potrf_info=int(info),
        failed_leading_minor=int(info) if info>0 else None,formal_SPD_certificate=False)
    need(info>=0,'LAPACK API error')
    if info:
        result.update(status='CHOLESKY_NOT_POSITIVE_DEFINITE',numerical_SPD_evidence=False);return result
    need(np.isfinite(factor).all() and np.all(np.diag(factor)>0),'Positive finite completed Cholesky factor')
    result.update(factor=array_id(factor),minimum_factor_diagonal=float(np.diag(factor).min()),maximum_factor_diagonal=float(np.diag(factor).max()))
    result['reconstruction']=reconstruct(a,factor,guard)
    rcond,cinfo=dpocon(factor,anorm,uplo='L');guard()
    result.update(lapack_pocon_info=int(cinfo),matrix_one_norm=anorm,
        reciprocal_one_norm_condition_estimate=float(rcond) if np.isfinite(rcond) else None,
        condition_one_estimate=float(1/rcond) if np.isfinite(rcond) and rcond>0 else None)
    ok=cinfo==0 and np.isfinite(rcond) and rcond>0 and result['reconstruction']['relative_inf']<=RESIDUAL_LIMIT
    result.update(status='NUMERICAL_SPD_EVIDENCE' if ok else 'CONDITION_OR_RECONSTRUCTION_INDETERMINATE',numerical_SPD_evidence=bool(ok))
    if save_factor is not None:
        with Path(save_factor).open('xb') as f:np.save(f,factor,allow_pickle=False)
        result['saved_factor']=file_identity(save_factor)
    return result
def file_identity(path):
    path=Path(path);sha=hashlib.sha256();size=0
    with path.open('rb') as f:
        while block:=f.read(1024*1024):size+=len(block);sha.update(block)
    return dict(bytes=size,sha256=sha.hexdigest())
def inputs():
    raw=pin(CAPACITY/'result-v1/result.json',RESULT_SHA);result=json.loads(raw)
    old=json.loads(pin(CAPACITY/'plan-v1.json',PLAN_SHA))
    need(result['status']=='PASS_FIXED_SYNTHETIC_TWO_SHEET_CAPACITY_SCREEN' and result['plan_sha256']==PLAN_SHA
        and result['source_atoms']==3000 and result['tiled_atoms']==6000 and result['nnz']==2519340,'Exact complete structural result')
    paths=dict(capacity_result=dict(path=str(CAPACITY/'result-v1/result.json'),identity=identity(raw)),
        capacity_plan=dict(path=str(CAPACITY/'plan-v1.json'),identity=identity(read(CAPACITY/'plan-v1.json'))))
    for name in ('H64','H32','geometry','source_validation','geometric_tables'):paths[name]=old['inputs'][name]
    for name,value in result['artifacts'].items():paths[name]=dict(path=str(CAPACITY/'result-v1'/name),identity=value)
    for name,value in paths.items():need(identity(read(value['path']))==value['identity'],'Authenticated input '+name)
    return paths
def prospective():
    test=json.loads(read(HERE/'tests-v2/result.json'));need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0,'Passed bounded toy tests')
    return dict(schema='periodic6000-represented-block-numerical-SPD-v1',inputs=inputs(),
        sources={n:identity(read(HERE/n)) for n in ('PLAN.md','diagnose.py','test_diagnose.py','tests-v2/result.json','tests-v2/stdout.txt','tests-v2/stderr.txt')},
        modes=['symmetric_plus','antisymmetric_minus'],factorizations=2,factor_dtype='float64',coefficient_model='exact promoted represented H32',
        outer_seconds=120,cooperative_seconds=110,threads=1,attempts=1,array_allowance_bytes=ARRAY_ALLOWANCE,reconstruction_block=BLOCK,
        reconstruction_relative_inf_sanity=RESIDUAL_LIMIT,new_QEq_solves=0,new_Hq_products=0,eigenvalue_sweeps=0,
        versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))
def run(plan_path,plan_sha,output):
    started=time.monotonic();plan=json.loads(pin(plan_path,plan_sha));need(plan==prospective(),'Prospective exact source/input plan')
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive output');output.mkdir()
    save(output/'intent.json',dict(plan_sha256=plan_sha,plan=plan));stage='load-and-coordinates'
    def guard():need(time.monotonic()-started<110,'Fixed110-second cooperative bound')
    try:
        inp=plan['inputs'];h64=sparse.load_npz(inp['H64']['path']);h32=sparse.load_npz(inp['H32']['path'])
        canonical(h64,'f8');canonical(h32,'f4');need(h64.shape==h32.shape==(3000,3000) and h64.nnz==h32.nnz==1259670,'Exact source dimensions')
        same(h64.astype('f4'),h32,'Source64 exact represented32 cast');symmetric(h64);symmetric(h32)
        source=json.loads(read(inp['source_validation']['path']))
        need(source['status']=='PASS_SOURCE_FRAME' and source['failed_gates']==[],'Qualified source validation')
        for name,key in (('H64','source_hessian_csr.npz'),('geometry','source_vectors.npz')):need(source['outputs'][key]==inp[name]['identity'],'Source output join '+name)
        with np.load(inp['geometry']['path'],allow_pickle=False) as z:
            xyz=z['raw_atom_values'][:,3:6].copy();cell=z['cell'];ids=z['atom_ids'];origin=z['box_origin'];periodic=z['periodic']
        need(np.array_equal(ids,np.arange(1,3001)) and np.array_equal(cell,np.eye(3)*31.0430456)
            and np.array_equal(origin,np.zeros(3)) and np.all(periodic==1),'Same original periodic geometry')
        with np.load(inp['tables.npz']['path'],allow_pickle=False) as z:p=z['permutation_new_to_old'];inverse=z['permutation_old_to_new']
        with np.load(inp['geometric_tables']['path'],allow_pickle=False) as z:oldp=z['permutation_new_to_old']
        expected=np.empty((25,80,3),dtype='i8');expected[:,:40]=oldp.reshape(25,40,3);expected[:,40:]=oldp.reshape(25,40,3)+3000
        need(np.array_equal(p,expected.reshape(-1)),'Exactly two geometric mapping copies')
        mapped=sparse.load_npz(inp['mapped-H32.npz']['path']);need(mapped.shape==(6000,6000) and mapped.nnz==2519340,'Saved full mapped lift')
        tiled=undo_mapping(mapped,p,inverse);a,b=extract_blocks(tiled);guard()
        s0,s1=source_blocks(h64,xyz,np.diag(cell).copy());same(s0.astype('f4'),a,'A0 source64 cast equals saved represented block')
        same(s1.astype('f4'),b,'A1 source64 cast equals saved represented block');plus,minus=represented_modes(a,b,h32)
        proof=dict(exact_block_swap=True,exact_source_order_unmapping=True,source_H64_plus_exact=True,
            source_H64_cast_blocks_exact=True,represented_plus_equals_original_H32=True,A0_H64=csr_id(s0),A1_H64=csr_id(s1),A0_H32=csr_id(a),A1_H32=csr_id(b))
        save(output/'block-identities.json',proof)
        # Release source and 6000 sparse storage before dense factorization.
        del h64,h32,mapped,tiled,a,b,s0,s1
        results=[]
        with threadpool_limits(limits=1):
            pools=threadpool_info();need(all(x.get('num_threads')==1 for x in pools if x.get('user_api') in ('blas','openmp')),'One actual BLAS/OpenMP thread')
            for label,h in zip(plan['modes'],(plus,minus)):
                stage=label;guard();value=factor_block(h,guard,output/(label+'-factor.npy'));value['mode']=label
                save(output/(label+'.json'),value);results.append(value)
        need(plan==prospective() and identity(read(plan_path))['sha256']==plan_sha,'Frozen plan/source/inputs after diagnostic');guard()
        success=all(x['numerical_SPD_evidence'] for x in results)
        result=dict(status='NUMERICAL_SPD_EVIDENCE_BOTH_REPRESENTED_BLOCKS' if success else 'NUMERICAL_SPD_NOT_ESTABLISHED',
            plan_sha256=plan_sha,blocks=results,block_identity=proof,actual_threadpools=pools,factorizations_requested=2,
            formal_interval_certificate=False,source_H64_SPD_claimed=False,solver_acceptance_proven=False,native_execution=False,
            physical_stability_proven=False,independent_chemistry=False,new_QEq_solves=0,new_Hq_products=0,
            memory=array_memory_note(),elapsed_seconds_operational=time.monotonic()-started)
        save(output/'result.json',result);return result
    except BaseException as exc:save(output/'failure.json',dict(stage=stage,error=repr(exc),automatic_retry=False));raise
def array_memory_note():
    return dict(no_dense6000=True,maximum_dense_block_dimension=3000,maximum_two_dense_FP64_bytes=144000000,
        reconstruction_rows=BLOCK,conservative_array_allowance_bytes=ARRAY_ALLOWANCE,OS_memory_hard_limit=False,
        factor_disk_bytes_approximately=144000256,interpreter_BLAS_workspace_excluded=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',type=Path);parser.add_argument('--plan',type=Path)
    parser.add_argument('--plan-sha256');parser.add_argument('--output',type=Path);args=parser.parse_args()
    if args.prepare:need(args.prepare.resolve().parent==HERE,'Owned prospective plan');save(args.prepare,prospective())
    else:print(json.dumps(run(args.plan,args.plan_sha256,args.output),indent=2))
