"""Fixed matched incremental control; common inverse certificate is not free."""
import argparse
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import numpy as np
import scipy
import scipy.linalg as la
import scipy.sparse as sp
import scipy.sparse.linalg as sla

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT=ROOT/'charge_check_correction_20260930_v1/inputs-v1';CERT=ROOT/'charge_certificate_20260930_v1'
IPIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'
CPIN='6aa943c6674ba8df41119ed4993eb51223c9cacd27debe1646f68e4b3e57ec8a'
ORDER=[['dense','sparse','correction'],['sparse','correction','dense'],['correction','dense','sparse']]
LIMIT=F(1,1000000)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))
def decode(x):return F(int(x['numerator']),int(x['denominator']))
def bounds(lo,up):return dict(lower=encode(lo),upper=encode(up),accepted=up<=LIMIT,violation=lo>LIMIT)
def distance(x,y):return max(abs(F(float(a))-F(float(b))) for a,b in zip(x,y))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    start=time.perf_counter();assert sha(INPUT/'manifest.json')==IPIN and sha(CERT/'SHA256_MANIFEST.json')==CPIN
    cm=json.loads((CERT/'SHA256_MANIFEST.json').read_text())
    for p in ('check_states.py','build-v1/result.json','audit-v1/result.json'):
        assert sha(CERT/p)==cm['files'][p]['sha256']
    spec=importlib.util.spec_from_file_location('frozen_exact_residual',CERT/'check_states.py');exact=importlib.util.module_from_spec(spec);spec.loader.exec_module(exact)
    assert exact.tests()['passed']==14
    assert distance([1.], [2**-54])==1-F(1,2**54)
    cert=json.loads((CERT/'build-v1/result.json').read_text());meta=json.loads((INPUT/'manifest.json').read_text())
    out=dict(status='COMPLETE_MATCHED_INCREMENTAL_REFERENCE_CONTROL',protocol_sha256=sha(HERE/'PROTOCOL.md'),
        script_sha256=sha(Path(__file__)),input_manifest_sha256=IPIN,certificate_manifest_sha256=CPIN,
        order=ORDER,unit_tests=15,numpy_version=np.__version__,scipy_version=scipy.__version__,
        common_certificate_setup_in_timing=False,fsai_construction_in_timing=False,
        saved_reference_loads=0,dense_inverse_loads=0,new_native_runs=0,publication_ready=False,problems={})
    for name,m in meta['problems'].items():
        loadstart=time.perf_counter();assert sha(INPUT/m['file'])==m['sha256']
        with np.load(INPUT/m['file'],allow_pickle=False) as z:v={k:z[k] for k in z.files}
        n=m['n'];H=sp.csr_matrix((v['H_data'].astype('f8'),v['H_indices'],v['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((v['G_data'].astype('f8'),v['G_indices'],v['G_indptr']),shape=(n,n));GT=G.T.tocsr()
        perm=v['permutation'];inv=v['inverse'];assert np.array_equal(inv[perm],np.arange(n))
        chi=v['chi'].astype('f8');qs=v['q'];C=decode(cert['problems'][name]['constants']['C_upper']);zbound=decode(cert['problems'][name]['constants']['z_upper'])
        op=exact.ExactOperator(v['H_data'],v['H_indices'],v['H_indptr'],v['chi'])
        p=dict(n=n,H_nnz=H.nnz,G_nnz=G.nnz,input_seconds=time.perf_counter()-loadstart,
            common_historical_certificate_seconds=cert['problems'][name]['total_seconds'] if 'total_seconds' in cert['problems'][name] else None,
            historical_factor_setup=m['historical_factor_setup_seconds'],C=encode(C),z=encode(zbound),runs=[])
        for repeat,arms in enumerate(ORDER):
            for arm in arms:
                arrays={};t0=time.perf_counter();records=[];counts=dict(exact_H=0,binary64_H=0,G=0,GT=0,correction_updates=0)
                stages={};details={}
                if arm in ('dense','sparse'):
                    b=np.r_[-chi,0.];tc=time.perf_counter()
                    if arm=='dense':
                        K=np.ones((n+1,n+1),dtype='f8');K[:n,:n]=H.toarray();K[n,n]=0.
                    else:K=sp.bmat([[H,np.ones((n,1))],[np.ones((1,n)),None]],format='csc')
                    stages['kkt_assembly']=time.perf_counter()-tc;tc=time.perf_counter()
                    factor=la.lu_factor(K,check_finite=True) if arm=='dense' else sla.splu(K,permc_spec='COLAMD')
                    stages['factorization']=time.perf_counter()-tc;tc=time.perf_counter()
                    x=la.lu_solve(factor,b,check_finite=True) if arm=='dense' else factor.solve(b)
                    stages['one_rhs_solve']=time.perf_counter()-tc;assert np.isfinite(x).all();qref=x[:n]
                    arrays['reference_candidate']=qref.copy();arrays['lambda']=x[n:]
                    if arm=='dense':details['factor_array_bytes']=factor[0].nbytes+factor[1].nbytes
                    else:
                        details['factor_L_nnz']=factor.L.nnz;details['factor_U_nnz']=factor.U.nnz
                        details['factor_array_bytes']=sum(s.data.nbytes+s.indices.nbytes+s.indptr.nbytes for s in (factor.L,factor.U))+factor.perm_r.nbytes+factor.perm_c.nbytes
                    details['right_hand_sides']=1;tc=time.perf_counter()
                    rn,s,_,proof=op.residual(qref,np.zeros(n));rho=C*rn+zbound*abs(s);counts['exact_H']+=1
                    stages['exact_reference_validation']=time.perf_counter()-tc
                    details['reference_radius']=encode(rho);details['exact_residual_proof']=proof
                    tc=time.perf_counter()
                    for i,identity in enumerate(m['ids']):
                        d=distance(qs[i],qref);records.append(dict(id=identity,distance=encode(d),**bounds(max(F(0),d-rho),d+rho)))
                    stages['all_vector_distance_checks']=time.perf_counter()-tc
                else:
                    def M(x):
                        counts['G']+=1;counts['GT']+=1
                        return (GT@(G@x[perm]))[inv]
                    tc=time.perf_counter();u=M(np.ones(n));d=float(u.sum());assert d>0
                    stages['shared_M1_setup']=time.perf_counter()-tc;tc=time.perf_counter()
                    for i,identity in enumerate(m['ids']):
                        t=np.zeros(n);q=qs[i];visits=[];vstart=time.perf_counter()
                        for k in range(5):
                            rn,s,tm,proof=op.residual(q,t);counts['exact_H']+=1
                            rem=C*rn+zbound*abs(s);decision=bounds(max(F(0),tm-rem),tm+rem)
                            visits.append(dict(step=k,**decision))
                            if decision['accepted'] or decision['violation'] or k==4:break
                            remaining=q-t;g=H@remaining+chi;counts['binary64_H']+=1
                            r=g-float(g.sum())/n;charge=float(remaining.sum());mr=M(r)
                            t=t+mr+u*((charge-float(mr.sum()))/d);counts['correction_updates']+=1
                        arrays['q'+str(i)+'_terminal_t']=t.copy()
                        records.append(dict(id=identity,step=k,visits=visits,seconds=time.perf_counter()-vstart,**decision))
                    stages['all_vector_correction_checks']=time.perf_counter()-tc
                seconds=time.perf_counter()-t0
                gate=all((r['violation'] if r['id'].startswith('synthetic_') else r['accepted']) for r in records)
                serialstart=time.perf_counter();path=a.output/(name+'-'+arm+'-r'+str(repeat)+'.npz')
                with path.open('xb') as f:np.savez_compressed(f,**arrays)
                serial=time.perf_counter()-serialstart
                p['runs'].append(dict(arm=arm,repeat=repeat,incremental_seconds=seconds,stages=stages,details=details,
                    operations=counts,records=records,classification_gate=gate,arrays_file=path.name,arrays_sha256=sha(path),serialization_seconds=serial))
                print(name,repeat,arm,'seconds',seconds,'classification',gate,flush=True)
                if arm in ('dense','sparse'):del factor,K
        p['all_classification_gates']=all(r['classification_gate'] for r in p['runs']);out['problems'][name]=p
    out['all_classification_gates']=all(p['all_classification_gates'] for p in out['problems'].values())
    out['wall_seconds']=time.perf_counter()-start
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True,allow_nan=False)
if __name__=='__main__':main()
