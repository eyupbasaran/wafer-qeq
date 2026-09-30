"""Independent exact integer maximal-row witness; not a full matrix audit."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT=ROOT/'charge_check_correction_20260930_v1/inputs-v1'
PIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def value(x):return Q(int(x['numerator']),int(x['denominator']))
def saveq(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))
def to_integers(v):
    ratios=[float(a).as_integer_ratio() for a in v];den=max(d for _,d in ratios)
    assert den>0 and den&(den-1)==0
    return [num*(den//d) for num,d in ratios],den
def sparse_norms(values,cols,ptr,n):
    colsum=[Q(0)]*n;row=[]
    for i in range(n):
        total=Q(0)
        for k in range(int(ptr[i]),int(ptr[i+1])):
            a=abs(Q(float(values[k])));total+=a;colsum[int(cols[k])]+=a
        row.append(total)
    return max(row),max(colsum)
def exact_product_row(data,n,row):
    g,dg=to_integers(data['G_data']);h,dh=to_integers(data['H_data'])
    gc=list(map(int,data['G_indices']));gp=list(map(int,data['G_indptr']))
    hc=list(map(int,data['H_indices']));hp=list(map(int,data['H_indptr']))
    perm=list(map(int,data['permutation']));assert sorted(perm)==list(range(n))
    inverse=[0]*n
    for i,j in enumerate(perm):inverse[j]=i
    y=[0]*n;first_products=0
    for k in range(gp[row],gp[row+1]):
        original_row=perm[gc[k]]
        for j in range(hp[original_row],hp[original_row+1]):
            y[inverse[hc[j]]]+=g[k]*h[j];first_products+=1
    b=[]
    for j in range(n):b.append(sum(y[gc[k]]*g[k] for k in range(gp[j],gp[j+1])))
    return y,dg*dh,b,dg*dg*dh,first_products+len(g)
def tests():
    data=dict(H_data=np.array([2.,3.]),H_indices=np.array([0,1]),H_indptr=np.array([0,1,2]),
        G_data=np.array([.5,.25,1.]),G_indices=np.array([0,0,1]),G_indptr=np.array([0,1,3]),permutation=np.array([1,0]))
    y,d,b,e,_=exact_product_row(data,2,1)
    assert [Q(x,d) for x in y]==[Q(3,4),Q(2)]
    assert [Q(x,e) for x in b]==[Q(3,8),Q(35,16)]
    assert sparse_norms(data['G_data'],data['G_indices'],data['G_indptr'],2)==(Q(5,4),Q(1))
    return dict(passed=3,nonidentity_permutation=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    started=time.perf_counter();unit=tests();assert sha(INPUT/'manifest.json')==PIN
    capture=json.loads((HERE/'screen-capture-v1/result.json').read_text());assert capture['passed'] and capture['known_terminated']
    source=HERE/'screen-v1/result.json';r=json.loads(source.read_text());assert r['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    assert r['script_sha256']==sha(HERE/'screen.py');meta=json.loads((INPUT/'manifest.json').read_text())
    out=dict(status='PASS_INDEPENDENT_EXACT_ROW_AUDIT',source_result_sha256=sha(source),script_sha256=sha(Path(__file__)),
        full_matrix_exact_audit=False,unit_tests=unit,problems={},publication_ready=False)
    for name,p in r['problems'].items():
        begin=time.perf_counter();m=meta['problems'][name];assert sha(INPUT/m['file'])==m['sha256']==p['input_sha256']
        with np.load(INPUT/m['file'],allow_pickle=False) as z:data={k:z[k] for k in ('G_data','G_indices','G_indptr','H_data','H_indices','H_indptr','permutation')}
        n=m['n'];row=p['max_defect_row'];y,yd,b,bd,products=exact_product_row(data,n,row)
        exact_norm=sum(abs(Q(x,bd)-(1 if j==row else 0)) for j,x in enumerate(b))
        witness=HERE/'screen-v1'/p['witness_file'];assert sha(witness)==p['witness_sha256']
        with np.load(witness,allow_pickle=False) as z:
            assert int(z['row_index'])==row
            a_error=sum(abs(Q(float(v))-Q(x,yd)) for v,x in zip(z['A_row'],y))
            b_error=sum(abs(Q(float(v))-Q(x,bd)) for v,x in zip(z['B_row'],b))
            observed=sum(abs(Q(float(v))-(1 if j==row else 0)) for j,v in enumerate(z['B_row']))
        gi,g1=sparse_norms(data['G_data'],data['G_indices'],data['G_indptr'],n)
        hi,_=sparse_norms(data['H_data'],data['H_indices'],data['H_indptr'],n)
        assert (gi,g1,hi)==tuple(value(p[k]) for k in ('G_inf','G_one','H_inf'))
        gamma=Q(2*n,(1<<53)-2*n);assert gamma==value(p['gamma'])
        error=gamma*(gi*hi+value(p['A_inf']))*g1
        assert error==value(p['product_error_inf_upper'])
        assert observed==value(p['delta_hat'])==value(p['exact_defect_row_norms'][row])
        assert a_error<=gamma*gi*hi and b_error<=error
        assert max(Q(0),observed-error)<=exact_norm<=observed+error
        if p['outcome']=='FAIL_SUFFICIENT_CONDITION':assert exact_norm>=1
        if p['outcome']=='PASS':assert value(p['delta_upper'])<1 and exact_norm<1
        classified=0
        for record in p.get('evaluated_saved_states',[]):
            for state in record['records']:
                lo=value(state['lower']);up=value(state['upper'])
                assert 0<=lo<=up and state['accept']==(up<=Q(1,1000000)) and state['violation']==(lo>Q(1,1000000))
                classified+=1
        out['problems'][name]=dict(exact_row=row,exact_row_defect_norm=saveq(exact_norm),
            exact_integer_coefficient_products=products,A_row_actual_error=saveq(a_error),B_row_actual_error=saveq(b_error),
            product_rounding_enclosure_pass=True,independent_failure_witness=exact_norm>=1,
            saved_bound_classifications_rechecked=classified,full_product_independently_recomputed=False,
            seconds=time.perf_counter()-begin)
        print(name,'exact maximal-row defect',float(exact_norm),'FAIL witness',exact_norm>=1,flush=True)
    out['wall_seconds']=time.perf_counter()-started
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True)
if __name__=='__main__':main()
