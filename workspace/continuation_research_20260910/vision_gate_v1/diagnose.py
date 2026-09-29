"""Counterfactual checkpoint evaluation at every saved R1_1000 charge; no solver."""
import time
START=time.perf_counter()
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
POLICY=HERE.parent/'r1_1000_policy_v1'
QEQ=HERE.parent/'r1_1000_qeq_v1'
F=np.float32
U=2.**-24
MODEL_SHA='6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452'
PINS={
 'csr':('71de0b8cd91fbef17b3f469c2fe8147132578f06b0e47141f771734fcfc7d001','92cf5b1119e9ebea60e16333a4804883a0f51749c6b28317c9ef9f54afa2cc8a','0cf16c5660effbcf5b312f419114806c8e145e942d401485a821c422532daa00',40),
 'pairwise':('4a9c07f31500b60d5e18fbdee24a945f2f96fe56b6b262b06a2cdb57621a2d8f','b8c8176b5ab7855da890fec1ae87437ee307ed2b9c49d8bc4b42b0b306aaef60','8e05dd02878e74d83ef4f17b38eaab7a9a7af9ee58365d6850fa9f6c32016603',7),
 'blocked':('00d6720deb5ad465a4fd0d38bf592d13839e1828b671e9d7c781832094c2a8b6','87fac227f53ebd6e21b61c9d0558652271d66a32ca17d1efe7085166c2619c73','7ab9d0cd1289523ec112576be1c1ccec0f429dd6e827c0230b8c356fd32e2516',7)}
BUNDLE_SHA='2075f20d2e319856d97a676a228f39acbf4c258348b06b97add1f5bd147683b5'
REF_SHA='a1c382a15e23d73825af844ef17a5319402ebc11c663065342cbe8cbfff682b2'
REF_AUDIT_SHA='f920df78b2e22d5b504a74b2eb624cc4a1a9076ae6e7a8d9ff1f54532594522f'
METHODS=('csr','pairwise','blocked','kahan_hq','kahan_gradient','rounded_f64_hq')

def need(ok,why):
    if not bool(ok):raise ValueError(why)

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def pinned(path,digest):
    need(Path(path).is_file() and not Path(path).is_symlink() and sha(path)==digest,'Pinned input '+str(path))
    return Path(path)

def read(path,digest):return json.loads(pinned(path,digest).read_bytes())

def save_json(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def same(a,b,label):
    a,b=np.asarray(a),np.asarray(b)
    need(a.dtype==b.dtype==np.dtype('float32') and a.shape==b.shape and a.tobytes()==b.tobytes(),label)

def project64(v):return v-math.fsum(v)/len(v)

def norm64(v):return math.sqrt(math.fsum(float(x)*float(x) for x in v))

def project32(v):
    for _ in range(2):
        mean=np.divide(np.sum(np.ascontiguousarray(v),dtype=F),F(len(v)),dtype=F)
        v=np.subtract(v,mean,dtype=F)
    return v

def online(raw,q,den):
    fresh=np.negative(project32(raw),dtype=F)
    size=np.sqrt(np.sum(np.multiply(fresh,fresh,dtype=F),dtype=F),dtype=F)
    eta=np.divide(size,den,dtype=F)
    total=np.sum(np.ascontiguousarray(q),dtype=F)
    l1=np.sum(np.ascontiguousarray(np.abs(q)),dtype=F)
    xi=np.divide(np.abs(total),l1,dtype=F) if l1 else F(0)
    need(np.isfinite(fresh).all() and all(np.isfinite(v) for v in (eta,total,l1,xi)),'Finite online diagnostic')
    return fresh,eta,total,l1,xi,bool(eta<=F(5e-7) and xi<=F(U))

class KahanRows:
    """Vectorize independent rows; retain each canonical row's term order."""
    def __init__(self,H):
        need(H.format=='csr' and H.dtype==F and H.has_canonical_format,'Canonical FP32 CSR')
        self.n=H.shape[0];self.lengths=np.diff(H.indptr);self.nnz=int(H.nnz)
        self.groups=[]
        for k in range(int(self.lengths.max())):
            rows=np.flatnonzero(self.lengths>k)
            positions=H.indptr[rows]+k
            self.groups.append((rows,H.indices[positions].copy(),H.data[positions].copy()))

    def apply(self,q,initial=None):
        need(q.dtype==F and q.shape==(self.n,),'FP32 input')
        s=np.zeros(self.n,dtype=F) if initial is None else initial.copy()
        need(s.dtype==F and s.shape==q.shape,'FP32 initial sum')
        c=np.zeros_like(s)
        for rows,columns,coefficients in self.groups:
            term=np.multiply(coefficients,q[columns],dtype=F)
            y=np.subtract(term,c[rows],dtype=F)
            t=np.add(s[rows],y,dtype=F)
            c[rows]=np.subtract(np.subtract(t,s[rows],dtype=F),y,dtype=F)
            s[rows]=t
        need(np.isfinite(s).all(),'Finite compensated sum')
        return s

def concentration(error):
    energy=np.sort(np.square(error.astype(np.float64)))[::-1]
    total=math.fsum(energy)
    return {str(p):math.fsum(energy[:max(1,math.ceil(len(energy)*p/100))])/total if total else 0.
            for p in (1,5,10,25)}

def proxy_depths(H):
    n=H.shape[0];length=np.diff(H.indptr)
    rows=np.repeat(np.arange(n),length)
    segments=np.bincount(rows*40+H.indices//75,minlength=n*40).reshape(n,40)
    return {'csr':length.astype(np.float64)+1,
            'pairwise':np.ceil(np.log2(np.maximum(length,1)))+1,
            'blocked':np.ceil(np.log2(np.maximum(segments.max(axis=1),1)))+7}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--plan-sha256',required=True);args=ap.parse_args()
    args.output.mkdir();inputs={};rows=[];saved={};counts={}
    result={'status':'FAIL_DIAGNOSTIC','scope':'All54 fixed saved charges, counterfactual only',
            'plan_sha256':args.plan_sha256,'script_sha256':sha(__file__),'solver_runs':0,'reference_solves':0}
    save_json(args.output/'intent.json',result)
    def bind(path,digest):
        pinned(path,digest);inputs[str(path.resolve())]=digest
    def guard():
        need(time.perf_counter()-START<120 and time.process_time()<120,'Diagnostic computational allowance')
    try:
        for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
            need(os.environ.get(key)=='1','Single-thread environment')
        bind(HERE/'PLAN.md',args.plan_sha256);bind(Path(__file__),result['script_sha256'])
        bundle=QEQ/'reference/evidence-v1/solver-only';bind(bundle/'manifest.json',BUNDLE_SHA)
        manifest=read(bundle/'manifest.json',BUNDLE_SHA)
        need({p.name for p in bundle.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'},'Solver-only closure')
        for name,digest in manifest['files'].items():bind(bundle/name,digest)
        refpath=QEQ/'reference/evidence-v1/result.json';refauditpath=QEQ/'reference/review/actual-v1/result.json'
        bind(refpath,REF_SHA);bind(refauditpath,REF_AUDIT_SHA)
        reference=read(refpath,REF_SHA);refaudit=read(refauditpath,REF_AUDIT_SHA)
        need(reference['status']=='PASS_REPRESENTED_H32_REFERENCE' and
             refaudit['status']=='PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE' and
             refaudit['result_sha256']==REF_SHA,'New passing reference')
        need(reference['outputs']['solver-only/manifest.json']['sha256']==BUNDLE_SHA,'Same represented input')
        qrefpath=refpath.parent/'reference/reference-vectors.npz'
        bind(qrefpath,reference['outputs']['reference/reference-vectors.npz']['sha256'])
        with np.load(qrefpath,allow_pickle=False) as z:qref=z['q_kkt'].copy()
        H=sparse.load_npz(bundle/'h32_csr.npz');H64=H.astype(np.float64)
        with np.load(bundle/'solver-inputs.npz',allow_pickle=False) as z:chi=z['chi'].copy()
        need(H.shape==(3000,3000) and H.nnz==1259602 and H.dtype==F and chi.dtype==F,'New case ABI')
        modelpath=POLICY/'blocked_model.py';bind(modelpath,MODEL_SHA)
        spec=importlib.util.spec_from_file_location('diagnostic_models',modelpath)
        model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
        pair=model.RaggedRows(H);blocked=model.BlockedRows(H);kahan=KahanRows(H)
        depths=proxy_depths(H);den64=norm64(project64(chi.astype(np.float64)))
        saved={name:[] for name in ('q','truth_gradient','truth_fresh')}
        for method in METHODS:
            for field in ('gradient','fresh'):saved[method+'_'+field]=[]
        counts.update(states=0,truth_FP64_H_products=0,absolute_product_FP64_H_products=0,
            csr_FP32_H_products=0,pairwise_FP32_H_products=0,blocked_FP32_H_products=0,
            kahan_FP32_product_passes=0,rounded_FP64_results_reused=0)
        minproduct=math.inf;maxproduct=0.;matching=0
        for arm,(rsha,vsha,asha,expected) in PINS.items():
            recordpath=POLICY/f'case-{arm}-v1/result.json';vp=recordpath.parent/'vectors.npz'
            auditpath=POLICY/f'audit-{arm}-v1/result.json'
            for path,digest in ((recordpath,rsha),(vp,vsha),(auditpath,asha)):bind(path,digest)
            record=read(recordpath,rsha);audit=read(auditpath,asha)
            need(audit['status']=='PASS_INDEPENDENT_POLICY_TRACE_AUDIT' and audit['case_result_sha256']==rsha and
                 audit['vectors_sha256']==vsha and audit['reference_result_sha256']==REF_SHA,'Audited trace lineage')
            with np.load(vp,allow_pickle=False) as z:
                needed=('checkpoint_q_after','checkpoint_Hq32','checkpoint_g32','checkpoint_r_fresh32',
                        'checkpoint_eta32','checkpoint_charge_sum32','checkpoint_charge_l1_32','checkpoint_xi32','denominator')
                a={key:z[key].copy() for key in needed}
            need(len(a['checkpoint_q_after'])==len(record['checkpoints'])==expected,'All fixed states')
            for index,(q,cp) in enumerate(zip(a['checkpoint_q_after'],record['checkpoints'])):
                guard();counts['states']+=1
                truth_h=H64@q.astype(np.float64);counts['truth_FP64_H_products']+=1
                truth_g=truth_h+chi.astype(np.float64);truth_fresh=-project64(truth_g)
                true_eta=norm64(truth_fresh)/den64
                qerror=float(np.max(np.abs(q.astype(np.float64)-qref)))
                total=math.fsum(q.astype(np.float64));l1=math.fsum(np.abs(q.astype(np.float64)))
                xi=abs(total)/l1 if l1 else 0.
                quality=bool(true_eta<=1e-6 and qerror<=1e-6 and xi<=U)
                exactproducts=np.abs(H.data.astype(np.float64)*q[H.indices].astype(np.float64))
                nonzero=exactproducts[exactproducts>0]
                if len(nonzero):minproduct=min(minproduct,float(nonzero.min()))
                maxproduct=max(maxproduct,float(exactproducts.max(initial=0.)))
                absdot=abs(H64)@np.abs(q.astype(np.float64));counts['absolute_product_FP64_H_products']+=1
                outputs={'csr':H@q,'pairwise':pair.apply(q),'blocked':blocked.apply(q)[0],
                         'kahan_hq':kahan.apply(q),'rounded_f64_hq':truth_h.astype(F)}
                for key in ('csr','pairwise','blocked'):counts[key+'_FP32_H_products']+=1
                counts['kahan_FP32_product_passes']+=2;counts['rounded_FP64_results_reused']+=1
                direct=kahan.apply(q,initial=chi)
                entry={'source_arm':arm,'checkpoint_index':index,'step':cp['step'],
                    'original_online_candidate':cp['online_candidate'],'true_eta':true_eta,'charge_error':qerror,
                    'charge_sum':total,'scaled_neutrality':xi,'quality_pass':quality,'methods':{}}
                saved['q'].append(q.copy());saved['truth_gradient'].append(truth_g);saved['truth_fresh'].append(truth_fresh)
                for method in METHODS:
                    g=direct if method=='kahan_gradient' else np.add(outputs[method],chi,dtype=F)
                    fresh,eta,s,l,x,decision=online(g,q,a['denominator'])
                    gap=fresh.astype(np.float64)-truth_fresh
                    values={'eta_online':float(eta),'decision':decision,'gradient_gap_l2':norm64(g.astype(np.float64)-truth_g),
                        'fresh_gap_l2':norm64(gap),'fresh_gap_normalized':norm64(gap)/den64,
                        'error_energy_top_percent':concentration(gap)}
                    if method in depths:
                        d=depths[method];gamma=d*U/(1-d*U)
                        e=gamma*absdot+U*np.abs(outputs[method].astype(np.float64)+chi.astype(np.float64))
                        # Diagnostic bound proxy only: no directed rounding or bound
                        # for on-device projector/global-norm evaluation is provided.
                        values['roundoff_proxy_normalized']=norm64(e)/den64
                        values['proxy_covers_raw_gradient_observed']=bool(np.all(np.abs(g.astype(np.float64)-truth_g)<=e+1e-12))
                    if method==arm:
                        same(outputs[method],a['checkpoint_Hq32'][index],'Original Hq bits')
                        same(g,a['checkpoint_g32'][index],'Original gradient bits')
                        same(fresh,a['checkpoint_r_fresh32'][index],'Original fresh residual bits')
                        for value,key in ((eta,'eta32'),(s,'charge_sum32'),(l,'charge_l1_32'),(x,'xi32')):
                            same(np.asarray(value),a['checkpoint_'+key][index],'Original '+key+' bits')
                        need(decision is cp['online_candidate'],'Original online decision');matching+=1
                    entry['methods'][method]=values;saved[method+'_gradient'].append(g.copy());saved[method+'_fresh'].append(fresh.copy())
                rows.append(entry)
        need(counts['states']==matching==54,'Complete diagnostic coverage')
        summary={}
        for method in METHODS:
            decisions=[row['methods'][method]['decision'] for row in rows]
            good=[row['quality_pass'] for row in rows]
            summary[method]={'states':54,'would_accept':sum(decisions),
                'false_acceptance_at_saved_state':sum(a and not b for a,b in zip(decisions,good)),
                'would_reject_qualified_state':sum(not a and b for a,b in zip(decisions,good)),
                'fresh_gap_normalized_median':float(np.median([r['methods'][method]['fresh_gap_normalized'] for r in rows])),
                'fresh_gap_normalized_max':max(r['methods'][method]['fresh_gap_normalized'] for r in rows),
                'error_energy_top10_percent_median':float(np.median([r['methods'][method]['error_energy_top_percent']['10'] for r in rows]))}
        guard()
        with (args.output/'arrays.npz').open('xb') as f:np.savez_compressed(f,**{k:np.asarray(v) for k,v in saved.items()})
        for path,digest in inputs.items():pinned(path,digest)
        guard();result.update(status='PASS_COUNTERFACTUAL_DIAGNOSTIC',counts=counts,original_states_bit_exact=matching,
            source_quality_pass_states=sum(r['quality_pass'] for r in rows),summary=summary,states=rows,
            smallest_nonzero_exact_product=minproduct,largest_absolute_exact_product=maxproduct,
            exact_nonzero_products_in_fp32_normal_range=bool(minproduct>=np.finfo(F).tiny and maxproduct<=np.finfo(F).max),
            inputs=inputs,arrays_sha256=sha(args.output/'arrays.npz'),
            limitations=['54 correlated checkpoints from three existing trajectories; not54 independent systems.',
                'Counterfactual decisions do not predict a changed trajectory or earlier actual return.',
                'Kahan is an established control; rounded-FP64-Hq is a higher-precision Hq control, not a gradient-accuracy ceiling.',
                'Product-range check excludes intermediate summation/projector/norm normality and does not establish a rigorous bound.',
                'Roundoff proxies are not rigorous certificates; error concentration is oracle information.',
                'No charge-error/force guarantee follows from residual norm alone; no performance measured.'])
    except Exception as exc:result['error']=repr(exc)
    result.update(wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time())
    save_json(args.output/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','error','counts','summary','wall_seconds','cpu_seconds')}))
    return 0 if result['status']=='PASS_COUNTERFACTUAL_DIAGNOSTIC' else 2

if __name__=='__main__':raise SystemExit(main())
