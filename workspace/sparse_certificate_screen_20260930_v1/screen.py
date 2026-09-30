"""Fixed no-inverse FSAI sufficient-condition screen; no parameter search."""
import argparse
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import time
import numpy as np
import scipy
import scipy.sparse as sp

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT=ROOT/'charge_check_correction_20260930_v1/inputs-v1'
PIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'
CERT=ROOT/'charge_certificate_20260930_v1'
CPIN='6aa943c6674ba8df41119ed4993eb51223c9cacd27debe1646f68e4b3e57ec8a'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def enc(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))
def dec(x):return F(int(x['numerator']),int(x['denominator']))
def rowstats(A,subtract_identity=False):
    norms=[];powers=[];smallest=None;maximum=0.
    for i,row in enumerate(A):
        pairs=[float(x).as_integer_ratio() for x in row]
        p=max(d.bit_length()-1 for _,d in pairs);powers.append(p)
        vals=[a<<(p-(d.bit_length()-1)) for a,d in pairs]
        if subtract_identity:vals[i]-=1<<p
        norms.append(F(sum(abs(a) for a in vals),1<<p))
        nz=np.abs(row[row!=0])
        if len(nz):
            smallest=min(smallest,float(nz.min())) if smallest is not None else float(nz.min())
            maximum=max(maximum,float(nz.max()))
    return norms,max(powers),smallest,maximum
def root_upper_fraction(x):
    assert x>=0
    scale=1<<80;q=(x.numerator*scale*scale+x.denominator-1)//x.denominator
    r=math.isqrt(q);r+=r*r<q
    return F(r,scale)
def tests():
    n,p,_,_=rowstats(np.array([[1.,2**-54],[-.5,3.]]),True)
    assert n==[F(1,2**54),F(5,2)]
    assert p==54 and root_upper_fraction(F(2))**2>=2
    assert root_upper_fraction(F(4))==2
    for h,g,expect in [(np.eye(2),np.eye(2),True),(np.eye(2)*3,np.eye(2),False)]:
        b=g@h@g.T;assert (max(rowstats(b,True)[0])<1)==expect
    return dict(passed=5)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    start=time.perf_counter();assert sha(INPUT/'manifest.json')==PIN
    assert sha(CERT/'SHA256_MANIFEST.json')==CPIN
    cm=json.loads((CERT/'SHA256_MANIFEST.json').read_text())
    for key in ('states-v1/result.json','check_states.py'):
        assert sha(CERT/key)==cm['files'][key]['sha256']
    states=json.loads((CERT/'states-v1/result.json').read_text())
    meta=json.loads((INPUT/'manifest.json').read_text())
    report=dict(status='COMPLETE_FIXED_SPARSE_CERTIFICATE_SCREEN',script_sha256=sha(Path(__file__)),
        protocol_sha256=sha(HERE/'PROTOCOL.md'),input_manifest_sha256=PIN,certificate_manifest_sha256=CPIN,
        tests=tests(),numpy_version=np.__version__,scipy_version=scipy.__version__,problems={},
        reference_loads=0,dense_inverse_loads=0,new_solver_runs=0,native_runs=0,publication_ready=False)
    for name,m in meta['problems'].items():
        begin=time.perf_counter();assert sha(INPUT/m['file'])==m['sha256']
        with np.load(INPUT/m['file'],allow_pickle=False) as z:
            data={k:z[k] for k in ('H_data','H_indices','H_indptr','G_data','G_indices','G_indptr','permutation','chi')}
        n=m['n'];perm=data['permutation'];assert np.array_equal(np.sort(perm),np.arange(n))
        H=sp.csr_matrix((data['H_data'].astype('f8'),data['H_indices'],data['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((data['G_data'].astype('f8'),data['G_indices'],data['G_indptr']),shape=(n,n))
        assert H.has_canonical_format and G.has_canonical_format and (H-H.T).nnz==0
        assert sp.triu(G,1).nnz==0 and np.all(G.diagonal()!=0)
        Hp=H[perm,:][:,perm].toarray();Gd=G.toarray()
        assert np.isfinite(Hp).all() and np.isfinite(Gd).all()
        load_seconds=time.perf_counter()-begin
        product_start=time.perf_counter();A=G@Hp;B=(G@A.T).T
        product_seconds=time.perf_counter()-product_start
        assert np.isfinite(A).all() and np.isfinite(B).all()
        norm_start=time.perf_counter()
        gn,pg,_,_=rowstats(Gd);gt,_,_,_=rowstats(Gd.T);hn,ph,_,_=rowstats(Hp)
        an,pa,_,_=rowstats(A);bn,pb,_,_=rowstats(B,True)
        # Every intermediate lies on a dyadic lattice much coarser than 2^-1022.
        assert pg+ph<900 and pa+pg<900
        ginf=max(gn);gone=max(gt);hinf=max(hn);ainf=max(an)
        assert ginf*hinf < F(2)**900 and ainf*gone < F(2)**900
        gamma=F(2*n,(1<<53)-2*n)
        error=gamma*(ginf*hinf+ainf)*gone
        observed=max(bn);lower=max(F(0),observed-error);upper=observed+error
        j=bn.index(observed);outcome='PASS' if upper<1 else ('FAIL_SUFFICIENT_CONDITION' if lower>=1 else 'INDETERMINATE')
        norms_seconds=time.perf_counter()-norm_start
        path=a.output/(name+'-witness.npz')
        with path.open('xb') as f:np.savez_compressed(f,row_index=np.array(j),A_row=A[j],B_row=B[j])
        p=dict(n=n,H_nnz=H.nnz,G_nnz=G.nnz,outcome=outcome,gamma=enc(gamma),product_error_inf_upper=enc(error),
            delta_hat=enc(observed),delta_lower=enc(lower),delta_upper=enc(upper),max_defect_row=j,
            G_inf=enc(ginf),G_one=enc(gone),H_inf=enc(hinf),A_inf=enc(ainf),
            exact_defect_row_norms=[enc(v) for v in bn],exact_A_row_norms=[enc(v) for v in an],
            dyadic_powers=dict(H=ph,G=pg,A=pa,B=pb),
            A_sha256=hashlib.sha256(A.astype('<f8').tobytes()).hexdigest(),
            B_sha256=hashlib.sha256(B.astype('<f8').tobytes()).hexdigest(),
            witness_file=path.name,witness_sha256=sha(path),input_sha256=m['sha256'],
            dense_named_bytes=sum(x.nbytes for x in (Hp,Gd,A,B)),peak_memory_measured=False,
            sparse_dense_products=2,scalar_coefficient_products=2*G.nnz*n,
            input_seconds=load_seconds,product_seconds=product_seconds,exact_norm_seconds=norms_seconds,
            historical_factor_setup_not_matched=m['historical_factor_setup_seconds'])
        if outcome=='PASS':
            C=ginf*gone/(1-upper)
            # Exact H*1 and P H*1 using represented sparse entries.
            sums=[sum((F(float(v)) for v in H.data[H.indptr[i]:H.indptr[i+1]]),F(0)) for i in range(n)]
            avg=sum(sums)/n;hnorm=root_upper_fraction(sum((x-avg)**2 for x in sums))
            zbound=F(1,n)+C*hnorm/n
            p['C_upper']=enc(C);p['z_upper']=enc(zbound);p['evaluated_saved_states']=[]
            for method,methoddata in states['problems'][name]['methods'].items():
                for row in methoddata['rows']:
                    records=[]
                    for item in row['records']:
                        proof=item['exact_residual_proof'];rn=F(int(proof['ceil_root_numerator']),int(proof['residual_denominator']))
                        s=dec(proof['neutrality']);tm=dec(proof['correction_max']);remainder=C*rn+zbound*abs(s)
                        hi=tm+remainder;lo=max(F(0),tm-remainder)
                        records.append(dict(step=item['step'],upper=enc(hi),lower=enc(lo),accept=hi<=F(1,1000000),violation=lo>F(1,1000000)))
                    p['evaluated_saved_states'].append(dict(method=method,id=row['id'],kind=row['kind'],records=records))
        p['total_seconds_not_benchmark']=time.perf_counter()-begin;report['problems'][name]=p
        print(name,outcome,'delta',float(lower),float(upper),flush=True)
    report['primary_both_conditions_pass']=all(p['outcome']=='PASS' for p in report['problems'].values())
    report['wall_seconds_not_benchmark']=time.perf_counter()-start
    with (a.output/'result.json').open('x') as f:json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
if __name__=='__main__':main()
