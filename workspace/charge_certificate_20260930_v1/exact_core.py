"""Exact dyadic/integer helpers, including guarded binary64 digit products."""
from fractions import Fraction
import hashlib
import math
import numpy as np

D=1<<32

def pair(x):
    f=Fraction(x)
    return {'numerator':str(f.numerator),'denominator':str(f.denominator),'display_float':float(f)}

def unpair(x):return Fraction(int(x['numerator']),int(x['denominator']))

def ceil_sqrt(n):
    a=math.isqrt(n)
    return a+(a*a<n)

def dyadic(values):
    ratios=[float(x).as_integer_ratio() for x in values]
    power=max((d.bit_length()-1 for _,d in ratios),default=0)
    return [v<<(power-(d.bit_length()-1)) for v,d in ratios],power

def digit_parts(A,bits):
    assert A.dtype==np.int64 and A.ndim==2
    assert np.max(np.abs(A))<(1<<(2*bits))
    sign=np.where(A<0,-1,1);v=np.abs(A);mask=(1<<bits)-1
    return [(sign*(v&mask)).astype('f8'),(sign*(v>>bits)).astype('f8')]

def exact_defect(A,B,bits=20,block=64):
    m=A.shape[0];assert A.shape==B.shape==(m,m)
    assert m*((1<<bits)-1)**2<(1<<53)
    partsB=digit_parts(B,bits);rows=[];digest=hashlib.sha256();samples={}
    selected={(0,0),(m-1,m-1),(0,m-1),(m-1,0),(m//2,m//3)}
    maximum=0;products=0
    for start in range(0,m,block):
        stop=min(m,start+block);partsA=digit_parts(A[start:stop],bits)
        values=np.zeros((stop-start,m),dtype=object)
        for i in range(2):
            for j in range(2):
                dot=partsA[i]@partsB[j];products+=1
                assert np.isfinite(dot).all() and np.max(np.abs(dot))<(1<<53)
                assert np.array_equal(dot,np.rint(dot))
                values+=dot.astype(np.int64).astype(object)*(1<<((i+j)*bits))
        for local,row in enumerate(values):
            row[start+local]-=D*D
            # We retain K0 R-I rather than its negative; the norm is identical.
            maximum=max(maximum,max(abs(int(x)) for x in row))
            assert maximum<(1<<63)
            rows.append(sum(abs(int(x)) for x in row))
        exact=values.astype('<i8');digest.update(exact.tobytes(order='C'))
        for r,c in selected:
            if start<=r<stop:samples[f'{r},{c}']=int(exact[r-start,c])
    return dict(row_abs_sums=[str(x) for x in rows],matrix_sha256=digest.hexdigest(),
        max_entry_abs=str(maximum),selected_entries=samples,digit_gemm_calls=products,
        equivalent_full_digit_products=4,scalar_digit_products=4*m**3,
        digit_bits=bits,row_block=block,exactness_limit=str(m*((1<<bits)-1)**2))

def constants(K,Rint,defect):
    n=K.shape[0]-1;m=n+1
    Kint=np.rint(K*D).astype('i8')
    # Entrywise conversion error is computed from each stored float exactly.
    sums=[]
    for row,krow in zip(K,Kint):
        integers,power=dyadic(row)
        scale=max(power,32)
        shift=scale-power
        sums.append(Fraction(sum(abs((v<<shift)-(int(q)<<(scale-32))) for v,q in zip(integers,krow)),1<<scale))
    delta=max(sums)
    row_one=[sum(abs(int(v)) for v in row) for row in Rint]
    rnorm=Fraction(max(row_one),D);firstnorm=Fraction(max(row_one[:n]),D)
    defect0=Fraction(max(map(int,defect['row_abs_sums'])),D*D)
    epsilon=defect0+delta*rnorm
    assert epsilon<1
    inflation=firstnorm*epsilon/(1-epsilon)
    maxsquare=max(sum(int(v)**2 for v in row[:n]) for row in Rint[:n])
    C0=Fraction(ceil_sqrt(maxsquare),D);z0=Fraction(max(abs(int(v)) for v in Rint[:n,n]),D)
    return {k:pair(v) for k,v in dict(delta_K_inf=delta,R_inf=rnorm,R_first_rows_inf=firstnorm,
        quantized_defect_inf=defect0,epsilon=epsilon,inverse_row_error=inflation,
        C0_upper=C0,z0=z0,C_upper=C0+inflation,z_upper=z0+inflation).items()}
