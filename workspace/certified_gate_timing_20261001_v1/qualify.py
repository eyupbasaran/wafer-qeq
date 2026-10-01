"""Synthetic pipeline and selective-gate tests; no chemistry solves."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import time
import numpy as np
from scipy import sparse
from common import *
import campaign
from engines import Endpoint
checker=load('integration_independent_predicate_check',ROOT/'certified_neutrality_filter_20261001_v1/checker.py')
def exact(a,b):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),'Exact synthetic arrays')
def main():
    start=time.monotonic();tests=[]
    for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
    class Subject:pass
    for residual,expected in ((0.,False),(1.,False)):
        s=Subject();s.policy='certified';s.q=np.asarray([1.,2**-24,-(1-2**-24),2**-149],dtype=np.float32)
        s.checkpoints=[dict(eta=residual,accepted=residual==0.)];s.certificates=[];s.certificate_arrays={}
        need(Endpoint.adjudicate(s)==expected,'Exact-negative boundary cannot pass')
        need(len(s.certificates)==int(residual==0.),'No unnecessary certificate after residual failure')
        if s.certificates:checker.check(s.q,s.certificates[0]['decision'],{k.removeprefix('cert_0_'):v for k,v in s.certificate_arrays.items()})
        tests.append('boundary-and-residual-short-circuit-'+str(residual))
    parent=PARENT/'synthetic-fixture-v1';inp=parent/'inputs-v1/cho';geometry=inp/'geometry.npz';frames=[];matrices={}
    for step in range(3):
        p=inp/f'frame-{step}.npz'
        with np.load(p,allow_pickle=False) as z:
            H=sparse.csr_matrix((z['data'].copy(),z['indices'].copy(),z['indptr'].copy()),shape=tuple(z['shape']));chi=z['chi'].copy()
        matrices[step]=(H,chi);frames.append(dict(step=step,path=str(p),sha256=sha(p),nnz=H.nnz))
    info=dict(n=17,frames=frames,geometry_sha256=sha(geometry));arrays=certs=endpoints=0
    for policy in POLICIES:
        outroot=HERE/'synthetic-v1'/policy/'evidence-v1'
        need(campaign.run('cho',0,policy,dict(info=info,outroot=outroot,geometry=geometry,loader=lambda f,n:tuple(v.copy() for v in matrices[f['step']])))==0,'Synthetic pipeline returns')
        term=read(outroot/'cho-r0/terminal.json');need(term['record_count']==15,'Full synthetic census')
        for e in term['frames']:
            r=read(outroot/e['result_path']);old=read(parent/'evidence-v1'/e['result_path'])
            need(r['updates']==old['updates'] and r['total_H']==old['total_H'],'Unchanged synthetic recurrence counts')
            with np.load(outroot/r['trace_path'],allow_pickle=False) as a,np.load(parent/'evidence-v1'/old['trace_path'],allow_pickle=False) as b:
                need({k for k in a.files if not k.startswith('cert_')}==set(b.files),'Complete common trace schema')
                for k in b.files:exact(a[k],b[k]);arrays+=1
                for entry in r['neutrality_certificates']:
                    i=entry['checkpoint'];pre=f'cert_{i}_';checked=checker.check(a['checkpoint_q'][i],entry['decision'],{k[len(pre):]:a[k] for k in a.files if k.startswith(pre)})
                    need(checked['accepted'],'Independent synthetic certificate');certs+=1
            need(r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'No owned callback cycles')
            need(sum(r['components_wall_ns'].values())/1e9==r['method_seconds'],'Exact paid method ledger');endpoints+=1
        need(term['shard_wall_ns']==term['phase_wall_ns']+term['evidence_wall_ns']+term['terminal_cleanup_wall_ns']+term['orchestration_wall_ns'],'Complete disjoint scope')
    need(endpoints==30 and certs==15,'Closed synthetic scope')
    save(HERE/'QUALIFICATION.json',dict(status='PASS_SYNTHETIC_FIXED_GATE_INTEGRATION',tests=tests,synthetic_endpoints=endpoints,exact_array_comparisons=arrays,certificates=certs,wall_seconds=time.monotonic()-start,files={p.name:sha(p) for p in HERE.glob('*.py')},real_solves=0))
    print('PASS_SYNTHETIC_FIXED_GATE_INTEGRATION',endpoints,arrays,certs)
if __name__=='__main__':main()
