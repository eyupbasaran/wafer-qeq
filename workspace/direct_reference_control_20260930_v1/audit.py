"""Independent new-reference audit; correction evidence is explicitly reused."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import statistics
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUT=ROOT/'charge_check_correction_20260930_v1/inputs-v1';CERT=ROOT/'charge_certificate_20260930_v1'
OLD=ROOT/'charge_check_correction_20260930_v1';LIMIT=Q(1,1000000)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def value(x):return Q(int(x['numerator']),int(x['denominator']))
def pack(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))
def direct_residual(v,q):
    n=len(q);qq=[Q(float(x)) for x in q];g=[]
    for i in range(n):
        s=Q(float(v['chi'][i]))
        for k in range(int(v['H_indptr'][i]),int(v['H_indptr'][i+1])):
            s+=Q(float(v['H_data'][k]))*qq[int(v['H_indices'][k])]
        g.append(s)
    avg=sum(g)/n
    return sum((x-avg)**2 for x in g),sum(qq)
def checkproof(proof,squared,neutral):
    a=int(proof['residual_square_numerator']);den=int(proof['residual_square_denominator'])
    root=int(proof['ceil_root_numerator']);rden=int(proof['residual_denominator'])
    assert den==rden*rden and Q(a,den)==squared
    assert root*root>=a and (root==0 or (root-1)*(root-1)<a)
    assert value(proof['neutrality'])==neutral
    return Q(root,rden)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    t0=time.perf_counter();source=HERE/'benchmark-v1/result.json';r=json.loads(source.read_text())
    assert json.loads((HERE/'benchmark-capture-v1/result.json').read_text())['passed']
    assert r['script_sha256']==sha(HERE/'benchmark.py') and r['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    assert r['input_manifest_sha256']==sha(INPUT/'manifest.json') and r['certificate_manifest_sha256']==sha(CERT/'SHA256_MANIFEST.json')
    cm=json.loads((CERT/'SHA256_MANIFEST.json').read_text())
    for p in ('states-v1/result.json','build-v1/result.json'):
        assert sha(CERT/p)==cm['files'][p]['sha256']
    assert sha(OLD/'SHA256_MANIFEST.json')=='e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092'
    oldmeta=json.loads((OLD/'SHA256_MANIFEST.json').read_text());assert sha(OLD/'check-v1/result.json')==oldmeta['files']['check-v1/result.json']['sha256']
    oldruns=json.loads((OLD/'check-v1/result.json').read_text());oldcert=json.loads((CERT/'states-v1/result.json').read_text())
    constants=json.loads((CERT/'build-v1/result.json').read_text());meta=json.loads((INPUT/'manifest.json').read_text())
    # Analytic unit case: diag(2,2), chi=(-1,1), exact neutral q=(.5,-.5).
    tv=dict(H_data=np.array([2.,2.]),H_indices=np.array([0,1]),H_indptr=np.array([0,1,2]),chi=np.array([-1.,1.]))
    assert direct_residual(tv,[.5,-.5])==(Q(0),Q(0))
    assert abs(Q(1.)-Q(2**-54))==1-Q(1,2**54)
    out=dict(status='PASS_INDEPENDENT_REFERENCE_CONTROL_AUDIT',source_result_sha256=sha(source),
        audit_sha256=sha(Path(__file__)),unit_tests=2,problems={},native_speedup=False,publication_ready=False,
        correction_raw_residuals_newly_recomputed=False,correction_scope='Exact terminal t bytes and bounds matched to previously independently audited frozen states')
    for name,p in r['problems'].items():
        begin=time.perf_counter();m=meta['problems'][name];assert sha(INPUT/m['file'])==m['sha256']
        with np.load(INPUT/m['file'],allow_pickle=False) as z:v={k:z[k] for k in z.files}
        C=value(constants['problems'][name]['constants']['C_upper']);zb=value(constants['problems'][name]['constants']['z_upper'])
        assert C==value(p['C']) and zb==value(p['z'])
        old=oldruns['problems'][name]['arms']['fsai'];tr=OLD/'check-v1'/old['trace_file'];assert sha(tr)==old['trace_sha256']
        with np.load(tr,allow_pickle=False) as z:trace={k:z[k] for k in z.files}
        oldbyid={x['id']:x for x in oldcert['problems'][name]['methods']['stationary']['rows']}
        cache={};refrecords=0;corrrecords=0;radii={};ledger=[]
        for run in p['runs']:
            path=HERE/'benchmark-v1'/run['arrays_file'];assert sha(path)==run['arrays_sha256']
            with np.load(path,allow_pickle=False) as z:arrays={k:z[k] for k in z.files}
            expected=dict(exact_H=0,binary64_H=0,G=0,GT=0,correction_updates=0)
            if run['arm']!='correction':
                q=arrays['reference_candidate'];key=hashlib.sha256(q.tobytes()).hexdigest()
                if key not in cache:cache[key]=direct_residual(v,q)
                square,neutral=cache[key];rn=checkproof(run['details']['exact_residual_proof'],square,neutral)
                rho=C*rn+zb*abs(neutral);assert rho==value(run['details']['reference_radius'])
                radii[run['arm']+'-r'+str(run['repeat'])]=pack(rho);expected['exact_H']=1
            else:expected['G']=expected['GT']=1
            for i,record in enumerate(run['records']):
                assert record['id']==m['ids'][i]
                if run['arm']!='correction':
                    dist=max(abs(Q(float(x))-Q(float(y))) for x,y in zip(v['q'][i],q))
                    assert dist==value(record['distance']);lo=max(Q(0),dist-rho);up=dist+rho;refrecords+=1
                else:
                    k=record['step'];t=arrays['q'+str(i)+'_terminal_t'];saved=trace[f'q{i}_k{k}_t']
                    assert t.dtype==saved.dtype and t.tobytes()==saved.tobytes()
                    previous=oldbyid[record['id']]['records'];decisive=next((x['step'] for x in previous if x['certified_accept_under_arithmetic_assumptions'] or x['certified_violation_under_arithmetic_assumptions']),4)
                    assert k==decisive and len(record['visits'])==k+1
                    for j,visit in enumerate(record['visits']):
                        assert j==visit['step'];oldstate=previous[j]
                        assert value(visit['upper'])==value(oldstate['charge_error_upper']) and value(visit['lower'])==value(oldstate['charge_error_lower'])
                    lo=value(previous[k]['charge_error_lower']);up=value(previous[k]['charge_error_upper']);corrrecords+=1
                    expected['exact_H']+=k+1;expected['binary64_H']+=k;expected['G']+=k;expected['GT']+=k;expected['correction_updates']+=k
                assert lo==value(record['lower']) and up==value(record['upper'])
                assert record['accepted']==(up<=LIMIT) and record['violation']==(lo>LIMIT)
                assert record['violation'] if record['id'].startswith('synthetic_') else record['accepted']
            assert run['classification_gate'] is True and expected==run['operations']
            k=expected['correction_updates'];ex=expected['exact_H'];n=p['n']
            ledger.append(dict(arm=run['arm'],repeat=run['repeat'],exact_H_coefficient_products=ex*p['H_nnz'],
                binary64_H_coefficient_products=k*p['H_nnz'],factor_coefficient_products=(expected['G']+expected['GT'])*p['G_nnz'],
                binary64_SUM_reductions=(1+3*k) if run['arm']=='correction' else 0,
                exact_global_SUM_operations=3*ex,exact_correction_MAX_operations=ex,integer_square_roots=ex,
                exact_distance_components=(len(m['ids'])*n) if run['arm']!='correction' else 0,
                exact_distance_MAX_operations=len(m['ids']) if run['arm']!='correction' else 0,
                note='Derived after run from fixed source and verified update counts; not hardware reductions or complete scalar instruction counts'))
        timings={arm:[x['incremental_seconds'] for x in p['runs'] if x['arm']==arm] for arm in ('dense','sparse','correction')}
        stats={arm:dict(observations=t,median=statistics.median(t),minimum=min(t),maximum=max(t)) for arm,t in timings.items()}
        out['problems'][name]=dict(distinct_direct_reference_vectors_independently_checked=len(cache),
            reference_decisions_verified=refrecords,correction_decisions_matched=corrrecords,reference_radii=radii,
            timings=stats,incremental_dense_over_correction_median=stats['dense']['median']/stats['correction']['median'],
            all_dense_observations_below_all_correction_observations=max(timings['dense'])<min(timings['correction']),
            derived_work_ledgers=ledger,audit_seconds=time.perf_counter()-begin)
        print(name,'PASS','distinct direct references',len(cache),'median timings',{k:v['median'] for k,v in stats.items()},flush=True)
    out['wall_seconds']=time.perf_counter()-t0
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True)
if __name__=='__main__':main()
