"""One prospective centered-RHS host falsifier; separate endpoint audit."""
import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'auxiliary_baseline_v1'
KERNEL_SHA='9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531'
ANCHOR="            b_s = np.negative(chi,dtype=F); b_t = np.full(n,-1,dtype=F)"
REPLACEMENT="""            center_sum = _matched_sum(np.ascontiguousarray(chi))
            center = np.divide(center_sum,F(n),dtype=F)
            centered_chi = np.subtract(chi,center,dtype=F)
            numeric(finite(center) and finite(centered_chi), 'Finite centered RHS')
            b_s = np.negative(centered_chi,dtype=F); b_t = np.full(n,-1,dtype=F)
            extra['centering_logical_SUM'] += 1
            extra['centering_divisions'] += 1
            extra['centering_subtractions'] += n"""

def need(v,label):
    if not bool(v): raise ValueError(label)
def ident(p):
    p=Path(p);need(p.is_file() and not p.is_symlink(),'Regular input')
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
def plain(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [plain(x) for x in v]
    return v
def save(p,v):
    with Path(p).open('x') as f:json.dump(plain(v),f,indent=2,allow_nan=False)
def arrays(p,v):
    with Path(p).open('xb') as f:np.savez_compressed(f,**v)
    return ident(p)
def kernel():
    p=OLD/'candidate-v1/kernel.py';need(ident(p)['sha256']==KERNEL_SHA,'Pinned optimized baseline')
    s=p.read_text();need(s.count(ANCHOR)==1,'Single RHS anchor')
    out=s.replace(ANCHOR,REPLACEMENT)
    anchor='dict(sh=sh,th=th,s0=s,t0=t,b_s=b_s,b_t=b_t,'
    need(out.count(anchor)==1,'Single prediction event')
    out=out.replace(anchor,'dict(center_sum=np.asarray(center_sum),center=np.asarray(center),centered_chi=centered_chi,sh=sh,th=th,s0=s,t0=t,b_s=b_s,b_t=b_t,')
    compile(out,'centered_auxiliary','exec');return out.encode()
def freeze():
    p=json.loads((OLD/'plan.json').read_bytes());pins={}
    paths=[HERE/'screen.py',HERE/'test_screen.py',HERE/'PLAN.md',OLD/'plan.json',OLD/'adapter.py',OLD/'derive.py',OLD/'candidate-v1/kernel.py',OLD/'audit_saved.py',OLD/'audit-inputs.json',OLD/'audit-result-v1.json']
    paths += [Path(r['path']) for g in ('inputs','dependencies') for r in p[g].values()]
    for group in ('inputs','dependencies'):
        for row in p[group].values():need(ident(row['path'])=={k:row[k] for k in ('bytes','sha256')},'Original baseline input/dependency')
    for name,pin in p['local_files'].items():need(ident(OLD/name)==pin,'Original baseline source '+name)
    baseline=json.loads((OLD/'audit-result-v1.json').read_bytes())
    need(baseline['qualified'] and baseline['counts']['total_H']==113,'Accepted original baseline')
    for path in paths:pins[str(path.resolve())]=ident(path)
    test=json.loads((HERE/'tests-v2/result.json').read_bytes())
    need(test['passed'] and test['known_terminated'] and test['returncode']==0,'Source tests pass')
    raw=kernel();save(HERE/'plan.json',dict(schema='cho105-centered-RHS-screen-v1',cases=1,automatic_retry=False,
        parent_plan=ident(OLD/'plan.json'),pins=pins,kernel=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
        tests=ident(HERE/'tests-v2/result.json'),cooperative_seconds=110,outer_seconds=120,
        original_problem_gates_unchanged=True,reference_read_by_solver=False,native_prediction=False))
    print(json.dumps(ident(HERE/'plan.json')))
def check(expected):
    need(ident(HERE/'plan.json')['sha256']==expected,'Frozen prospective plan')
    p=json.loads((HERE/'plan.json').read_bytes())
    for path,pin in p['pins'].items():need(ident(path)==pin,'Frozen source/input '+path)
    raw=kernel();need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==p['kernel'],'Frozen centered kernel')
    return p,raw
def run(expected):
    p,raw=check(expected);out=HERE/'case-v1';out.mkdir();(out/'events').mkdir()
    save(out/'intent.json',dict(plan=ident(HERE/'plan.json'),case='frame0-cold-centered',attempts=1))
    start=time.monotonic();events=[];state={}
    def guard():need(time.monotonic()-start<110,'Cooperative bound')
    def emit(kind,label,a,metadata):
        i=len(events);name=f'{i:03d}-{label}.npz';pin=arrays(out/'events'/name,a)
        events.append(dict(index=i,kind=kind,label=label,path='events/'+name,identity=pin,metadata=plain(metadata)));guard()
    result=dict(status='FAIL_CENTERED_SCREEN',scientific_attempts=1,reference_read_by_solver=False,native_execution=False)
    try:
        sys.path.insert(0,str(OLD));adapter=load(OLD/'adapter.py','centering_parent_adapter')
        pp=json.loads((OLD/'plan.json').read_bytes());h=sparse.load_npz(pp['inputs']['h32_csr.npz']['path'])
        with np.load(pp['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={n:z[n].copy() for n in z.files}
        solved=adapter.run(h,v,raw,guard,emit,state)
        result.update({k:plain(v) for k,v in solved.items() if k not in ('s','t','q','events')})
        result['endpoint']=arrays(out/'endpoint.npz',{k:solved[k] for k in ('s','t','q')})
        check(expected);guard()
    except Exception as e:result.update(status='FAIL_CENTERED_SCREEN',error=repr(e))
    finally:
        result.update(events=events,plan=ident(HERE/'plan.json'),source=ident(__file__),wall_seconds_operational=time.monotonic()-start,
            complete_recurrence_replay=False,performance_claimed=False)
        save(out/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','updates','refinement_rounds','error','counts')},indent=2))
    return 0 if result['status']=='FIRST_ACCEPTED' else 2
def audit(expected):
    check(expected);sys.path.insert(0,str(OLD));a=load(OLD/'audit_saved.py','center_parent_audit')
    p=json.loads((OLD/'plan.json').read_bytes());refs=json.loads((OLD/'audit-inputs.json').read_bytes())
    q=a.load(a.QUALITY,a.QUALITY_SHA,'centering_quality');h,v,src,reference,_=q.problem(p,refs)
    r=json.loads((HERE/'case-v1/result.json').read_bytes());need(r['plan']==ident(HERE/'plan.json'),'Result plan')
    need(r['endpoint']==ident(HERE/'case-v1/endpoint.npz'),'Endpoint hash')
    with np.load(HERE/'case-v1/endpoint.npz',allow_pickle=False) as z:charge=z['q'].astype('f8')
    quality=q.quality(h.astype('f8'),v['chi'].astype('f8'),charge,reference['represented']['q_kkt'])
    source=q.quality(sparse.csr_matrix(src['h64']),src['chi64'],charge,reference['source']['q_kkt'])
    count=r['counts'];aux=count['auxiliary'];ch=count['charge'];extra=count['extra']
    products=aux.get('source_returned_matvecs',0)+aux.get('fresh_residual_H_products',0)+ch.get('H32_checkpoint',0)
    sums=aux.get('logical_sum_reductions',0)+ch.get('global_scalar_reductions_fp32',0)+extra.get('reconstruction_reductions',0)+extra.get('centering_logical_SUM',0)
    need(products==len(r['fullrow_model_calls']) and all(x['completed'] for x in r['fullrow_model_calls']),'Complete recorded H count')
    for e in r['events']:need(ident(HERE/'case-v1'/e['path'])==e['identity'],'Saved event')
    capture=json.loads((HERE/'run-capture-v1/result.json').read_bytes())
    expected_rc=0 if r['status']=='FIRST_ACCEPTED' else 2
    need(capture['known_terminated'] and capture['returncode']==expected_rc and capture['failure'] is None,'Complete bounded host call')
    need(extra.get('centering_logical_SUM')==1 and extra.get('centering_divisions')==1 and extra.get('centering_subtractions')==105,'Exact centering work')
    prediction=next(e for e in r['events'] if e['kind']=='prediction')
    with np.load(HERE/'case-v1'/prediction['path'],allow_pickle=False) as z:
        center_sum=a.sum32(v['chi']);center=a.div(center_sum,np.float32(105));centered=a.sub(v['chi'],center)
        for name,value in dict(center_sum=center_sum,center=center,centered_chi=centered,b_s=np.negative(centered,dtype='f4')).items():
            need(np.array_equal(z[name].view('u4'),np.asarray(value,dtype='f4').view('u4')),'Exact predictor centering '+name)
    accepted=r['status']=='FIRST_ACCEPTED' and quality['offline_joint_pass']
    report=dict(status='PASS_ENDPOINT_SCREEN',accepted=accepted,quality=quality,source_diagnostic=source,
        total_H=products,logical_SUM_values=sums,updates=r['updates'],refinement_rounds=r['refinement_rounds'],
        baseline_H=113,H_reduction_fraction=1-products/113,promote=bool(accepted and products<=.9*113),
        complete_recurrence_replay=False,centering_bits_verified=True,native_prediction=False,performance_claimed=False,
        result_identity=ident(HERE/'case-v1/result.json'),plan=ident(HERE/'plan.json'))
    save(HERE/'audit-v1.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('freeze','run','audit'));p.add_argument('--plan-sha256');args=p.parse_args()
    if args.mode=='freeze':freeze()
    elif args.mode=='run':raise SystemExit(run(args.plan_sha256))
    else:audit(args.plan_sha256)
