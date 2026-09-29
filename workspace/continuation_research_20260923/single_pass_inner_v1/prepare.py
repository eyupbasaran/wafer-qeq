"""Freeze a source-only two-literal ablation; never runs a source solver case."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
CPU_PLAN_SHA='036fc597157e54c2497f4b37efb450a7941b06ea3801be71dca8a48184b14deb'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
MODULES={'core.py':CORE_SHA,
    'blocked_model.py':'743b7ceb692ad9705dd3108a663a3f3125a1bf845e6707bade36eb6b9ce25144',
    'kahan_model.py':'a6d7c36e15cd46718dd8100aee9f692f97d032c291bc9bfe7e9859fdac90b0bc'}
INPUTS={'h32_csr.npz':'762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
    'solver-inputs.npz':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331',
    'permutation.npz':'0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'}
EDITS=(
    ("p = op.project(p, 'search', 2)","p = op.project(p, 'search', 1)"),
    ("r = op.project(op.sub(r, op.mul(alpha, v, 'r_update'), 'r_update'), 'residual', 2)",
     "r = op.project(op.sub(r, op.mul(alpha, v, 'r_update'), 'r_update'), 'residual', 1)"))

def need(ok,label):
    if not ok:raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular source/input')
    need(path.stat().st_size<=64*1024**2,'Bounded input');return path.read_bytes()

def transform(raw):
    need(identity(raw)['sha256']==CORE_SHA,'Exact frame997 core')
    text=raw.decode()
    for old,new in EDITS:
        need(text.count(old)==1,'Unique inner projection anchor');text=text.replace(old,new,1)
    compile(text,'single-pass-inner-core','exec')
    return text.encode()

def source_files():
    parent=read(CPU/'plan.json');need(identity(parent)['sha256']==CPU_PLAN_SHA,'Frozen parent plan')
    plan=json.loads(parent);need(plan['frame']==997 and plan['maxiter']==200 and plan['arm']=='kahan_hq','Frame997 provenance')
    sources={}
    for name,digest in MODULES.items():
        raw=read(CPU/'code'/name);need(identity(raw)['sha256']==digest,'Parent module '+name)
        need(identity(raw)=={k:plan['files']['code/'+name][k] for k in ('bytes','sha256')},'Parent plan source binding')
        sources[name]=raw
    inputs={}
    for name,digest in INPUTS.items():
        path=CPU/'inputs'/name;pin=identity(read(path));need(pin['sha256']==digest,'Frame997 input '+name)
        need(pin=={k:plan['files']['inputs/'+name][k] for k in ('bytes','sha256')},'Parent plan input binding')
        inputs[name]=dict(path=str(path),**pin)
    return sources,inputs

def prepare():
    target=HERE/'candidate-v1';need(not target.exists() and not (HERE/'plan.json').exists(),'Exclusive source preparation')
    sources,inputs=source_files();candidate=dict(sources);candidate['core.py']=transform(sources['core.py'])
    target.mkdir();(target/'code').mkdir()
    for name,raw in candidate.items():
        with (target/'code'/name).open('xb') as f:f.write(raw)
    diff=''.join(difflib.unified_diff(sources['core.py'].decode().splitlines(True),candidate['core.py'].decode().splitlines(True),
        fromfile='frame997-parent/core.py',tofile='single-pass-inner/core.py'))
    with (target/'changes.diff').open('xb') as f:f.write(diff.encode())
    plan=dict(schema='frame997-single-pass-inner-ablation-v1',scientific_attempts=1,
        frame=997,n=3000,nnz=1259670,coordinate_order='seed0 H[p,:][:,p] sorted CSR; chi/B/w[p]',
        arm='kahan_hq',maxiter=200,period=16,online_eta=5e-7,offline_eta=1e-6,
        offline_charge_max=1e-6,neutrality=2**-24,outer_seconds=120,cooperative_seconds=115,
        inner_search_passes=1,inner_residual_passes=1,initial_passes=2,
        checkpoint_charge_passes=2,checkpoint_gradient_passes=2,
        reference_free_control_flow=True,baseline_rerun=False,native_execution=False,
        checkpoint_hq='unchanged canonical-row separately-rounded FP32 Kahan; not the native Neumaier operator',
        parent_plan_sha256=CPU_PLAN_SHA,parent_modules={n:identity(v) for n,v in sources.items()},
        candidate_modules={n:identity(v) for n,v in candidate.items()},inputs=inputs,
        local_files={n:identity(read(HERE/n)) for n in ('prepare.py','run_case.py','test_source.py','PROTOCOL.md')},
        diff=identity(diff.encode()),output='case-v1')
    with (HERE/'plan.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(plan,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')
    after,_=source_files();need(after==sources,'Original frame997 sources preserved')
    print(json.dumps(dict(status='PASS_SOURCE_ONLY_ABLATION_PREPARED',plan=identity(read(HERE/'plan.json')),
        actual_source_cases_run=0),indent=2))

if __name__=='__main__':prepare()
