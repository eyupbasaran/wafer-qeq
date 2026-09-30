"""Independent base-2^19 signed quotient/remainder inverse-defect audit."""
import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
import scipy.sparse as sp

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;D=2**32
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def value(x):return F(int(x['numerator']),int(x['denominator']))
def serial(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))

def verify_product(A,B):
    m=len(A);base=2**19;assert m*(base-1)**2<2**53
    # Floor quotient/remainder decomposition differs from the candidate's
    # sign-magnitude splitting and its row blocking.
    assert np.max(abs(A))<base**2 and np.max(abs(B))<base**2
    Bs=[(B%base).astype('f8'),(B//base).astype('f8')]
    digest=hashlib.sha256();sums=[];maxentry=0;selected={}
    pairs={(int((i*47)%m),int((i*83+7)%m)) for i in range(64)}
    pairs|={(0,0),(m-1,m-1),(0,m-1),(m-1,0),(m//2,m//3)}
    calls=0
    for lo in range(0,m,83):
        hi=min(m,lo+83);As=[(A[lo:hi]%base).astype('f8'),(A[lo:hi]//base).astype('f8')]
        exact=np.zeros((hi-lo,m),dtype=object)
        for j in (1,0):
            for i in (1,0):
                product=As[i]@Bs[j];calls+=1
                assert np.isfinite(product).all() and np.max(abs(product))<2**53
                assert np.array_equal(product,np.trunc(product))
                exact+=product.astype('i8').astype(object)*base**(i+j)
        for k,row in enumerate(exact):
            row[lo+k]-=D**2
            entries=[int(x) for x in row];sums.append(sum(map(abs,entries)))
            maxentry=max(maxentry,max(map(abs,entries)))
        assert maxentry<2**63
        packed=exact.astype('<i8');digest.update(packed.tobytes())
        for r,c in pairs:
            if lo<=r<hi:
                plain=sum(int(x)*int(y) for x,y in zip(A[r],B[:,c]))-(D**2 if r==c else 0)
                assert plain==int(packed[r-lo,c]);selected[f'{r},{c}']=str(plain)
    return sums,digest.hexdigest(),maxentry,selected,calls

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    a.output.mkdir();start=time.perf_counter();source=HERE/'build-v1'
    b=json.loads((source/'result.json').read_text());capture=json.loads((HERE/'build-capture-v2/result.json').read_text())
    assert capture['known_terminated'] and capture['passed']
    assert b['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    for f,h in b['source_sha256'].items():assert sha(HERE/f)==h
    inputs=ROOT/'charge_check_correction_20260930_v1/inputs-v1'
    assert sha(inputs/'manifest.json')==b['input_manifest_sha256']
    metadata=json.loads((inputs/'manifest.json').read_text())
    out=dict(status='PASS_INDEPENDENT_INTEGER_CONSTANTS_AUDIT',audit_sha256=sha(Path(__file__)),
        source_result_sha256=sha(source/'result.json'),reference_loads=0,native_runs=0,problems={})
    for name,m in metadata['problems'].items():
        begin=time.perf_counter();s=b['problems'][name];n=m['n'];size=n+1
        infile=inputs/m['file'];assert sha(infile)==m['sha256']==s['input_file_sha256']
        with np.load(infile,allow_pickle=False) as z:
            H=sp.csr_matrix((z['H_data'].astype('f8'),z['H_indices'],z['H_indptr']),shape=(n,n))
        K=np.zeros((size,size));K[:n,:n]=H.toarray();K[n,:n]=1;K[:n,n]=1
        A=np.zeros((size,size),dtype='i8');deltas=[]
        for i in range(n):
            delta=F(0)
            for k in range(H.indptr[i],H.indptr[i+1]):
                real=F(float(H.data[k]));integer=round(real*D)
                A[i,H.indices[k]]=integer;delta+=abs(real-F(integer,D))
            deltas.append(delta)
        A[n,:n]=D;A[:n,n]=D
        assert np.array_equal(A,np.rint(K*D).astype('i8'))
        file=source/s['inverse_file'];assert sha(file)==s['inverse_file_sha256']
        with np.load(file,allow_pickle=False) as z:
            assert z.files==['Rint'];R=z['Rint'];assert R.dtype==np.int64 and R.shape==A.shape
        rows,digest,maximum,samples,calls=verify_product(A,R)
        assert rows==list(map(int,s['defect']['row_abs_sums']))
        assert digest==s['defect']['matrix_sha256'] and maximum==int(s['defect']['max_entry_abs'])
        rownorm=[sum(abs(int(v)) for v in row) for row in R]
        delta=max(deltas);rnorm=F(max(rownorm),D);first=F(max(rownorm[:n]),D)
        defect=F(max(rows),D**2);eps=defect+delta*rnorm;assert eps<1
        d=first*eps/(1-eps)
        sq=max(sum(int(v)*int(v) for v in row[:n]) for row in R[:n])
        rt=math.isqrt(sq)
        if rt*rt<sq:rt+=1
        assert (rt-1)**2<sq<=rt**2 or sq==0
        c0=F(rt,D);z0=F(max(abs(int(x)) for x in R[:n,n]),D)
        computed=dict(delta_K_inf=delta,R_inf=rnorm,R_first_rows_inf=first,
            quantized_defect_inf=defect,epsilon=eps,inverse_row_error=d,C0_upper=c0,z0=z0,C_upper=c0+d,z_upper=z0+d)
        assert set(computed)==set(s['constants'])
        for key,x in computed.items():assert x==value(s['constants'][key]),key
        out['problems'][name]=dict(all_defect_entries_digest=digest,exact_row_sums_checked=len(rows),
            independent_digit_bits=19,row_block=83,digit_gemm_calls=calls,
            selected_plain_integer_entries=samples,constants={k:serial(v) for k,v in computed.items()},
            wall_seconds_not_performance=time.perf_counter()-begin)
        print(name,'all entries digest match; exact constants match',flush=True)
    out['wall_seconds_not_performance']=time.perf_counter()-start
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True)

if __name__=='__main__':main()
