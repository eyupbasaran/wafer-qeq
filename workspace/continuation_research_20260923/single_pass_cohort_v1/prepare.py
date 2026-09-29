"""Freeze eight temporal CPU comparisons without running any source case."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
INPUT_ROOT=WORK/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1'
INNER=HERE.parent/'single_pass_inner_v1'
FRAMES=(998,1004,1010,1016)
ARMS=('baseline','candidate')
COMMON_INPUT_SHA='6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'
PERM_SHA='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
CORE_SHA={'baseline':'b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f',
    'candidate':'eb91cc621b2a1ffe6a8cc852bf4cc85ea425480ed5b8cc0f22976cc24ab4feba'}
HELPERS={'blocked_model.py':'743b7ceb692ad9705dd3108a663a3f3125a1bf845e6707bade36eb6b9ce25144',
    'kahan_model.py':'a6d7c36e15cd46718dd8100aee9f692f97d032c291bc9bfe7e9859fdac90b0bc'}
# frame: nnz, represented H32, reference vectors, frozen per-frame preparation result
FROZEN={
998:(1259622,'b7e73992b401c14a9f08980f0fac902ba4549e4acd68155c599ee330058f73bb','def62ccbf9731764bb7f9327783798411a95f665da3331e4f84cab7ebb36fe9a','f1b759e46bfe4db1118507489360f335995e000e2aa2bb3ed88ceaf31cdcb1b8'),
1004:(1259758,'d6e8ccea96f1d583f7ef9e94b1a6500b9d2b4d20aa2f495bca73cb282932da32','2c0ff078b51aff3ddcc30de338ae12b43fc9c7c695e22639a9ebb1dd52e97952','7967d3c164d04cd26cd0ff8251b27f31cea1d459cc6551fe10dbaed2638c0ef7'),
1010:(1259834,'395d14e2fd673fa0682cd4babbde9d187a13ce8ee422904a0a18ce19efc2863b','da3066baf2d567b40e659bc0d73127adf264ebf4130dae157b778f5737423c36','021b8f769b2924cbb9df5f3f84b9b2e2b423b897f3e9c51cdc9743323f5819f5'),
1016:(1259746,'f1439e5342f4a04b6c013e470615d94e614af167f2256cca61c19f130aae3e7a','5c3978a15a31155b834b72910de660749bceb5ec23b4298d72a98c4c077ea9b6','77879567938dd6a0c57b47b45b1e8a1873a4ec3d7c8435f0794fa7d6e81a73a0')}
LOCAL_ONCE=WORK/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'

def need(ok,label):
    if not ok:raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular pinned file')
    need(path.stat().st_size<=128*1024**2,'Bounded file');return path.read_bytes()

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def pin(path,digest=None):
    item=identity(read(path));need(digest is None or item['sha256']==digest,'Pinned identity '+str(path))
    return dict(path=str(path),**item)

def save(path,obj):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')

def prepare():
    need(not (HERE/'plan.json').exists() and not (HERE/'code-v1').exists()
        and not (HERE/'audit-inputs.json').exists(),'Exclusive cohort preparation')
    source={};modules={}
    for arm in ARMS:
        src=CPU/'code' if arm=='baseline' else INNER/'candidate-v1/code'
        source[arm]={n:read(src/n) for n in ('core.py',*HELPERS)}
        for n,raw in source[arm].items():need(identity(raw)['sha256']==(CORE_SHA[arm] if n=='core.py' else HELPERS[n]),'Exact arm source')
        modules[arm]={n:identity(raw) for n,raw in source[arm].items()}
    delta=source['baseline']['core.py']
    for old,new in ((b"p = op.project(p, 'search', 2)",b"p = op.project(p, 'search', 1)"),
        (b"'r_update'), 'residual', 2)",b"'r_update'), 'residual', 1)")):
        need(delta.count(old)==1,'Unique two-edit source anchor');delta=delta.replace(old,new,1)
    need(delta==source['candidate']['core.py'],'Only the two reviewed edits')
    perm=pin(CPU/'inputs/permutation.npz',PERM_SHA)
    cases=[];audit={}
    for frame in FRAMES:
        nnz,hsha,rsha,psha=FROZEN[frame];base=INPUT_ROOT/f'frame-{frame}'
        prep=pin(base/'result.json',psha);j=json.loads(read(base/'result.json'))
        need(j['status']=='PASS_REPRESENTED_H32_REFERENCE' and j['geometry']['n']==3000
            and j['geometry']['nnz']==nnz and not j['failed_gates'],'Qualified represented frame')
        h=pin(base/'solver-only/h32_csr.npz',hsha);v=pin(base/'solver-only/solver-inputs.npz',COMMON_INPUT_SHA)
        reference=pin(base/'reference/reference-vectors.npz',rsha)
        for name,item in (('solver-only/h32_csr.npz',h),('solver-only/solver-inputs.npz',v),('reference/reference-vectors.npz',reference)):
            need({k:item[k] for k in ('bytes','sha256')}==j['outputs'][name],'Preparation output binding')
        audit[str(frame)]=dict(preparation_result=prep,reference_vectors=reference)
        for arm in ARMS:
            case_id=f'frame-{frame}-{arm}'
            cases.append(dict(case_id=case_id,frame=frame,variant=arm,inner_passes=2 if arm=='baseline' else 1,n=3000,nnz=nnz,
                inputs={'h32_csr.npz':h,'solver-inputs.npz':v,'permutation.npz':perm},
                output=f'cases-v1/{case_id}',capture=f'captures-v1/{case_id}'))
    (HERE/'code-v1').mkdir()
    for arm in ARMS:
        folder=HERE/'code-v1'/arm;folder.mkdir()
        for name,raw in source[arm].items():
            with (folder/name).open('xb') as f:f.write(raw)
    save(HERE/'audit-inputs.json',dict(schema='single-pass-cohort-audit-inputs-v1',frames=audit,
        source_preparation=pin(INPUT_ROOT/'result.json','2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb'),
        solver_may_read=False))
    plan=dict(schema='single-pass-inner-cohort-v1',case_order=[c['case_id'] for c in cases],cases=cases,
        frames=list(FRAMES),variants=list(ARMS),scientific_attempts_max=8,arm='kahan_hq',maxiter=200,period=16,
        online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        outer_seconds=120,cooperative_seconds=110,batch_seconds=960,zero_start_each_case=True,
        initial_passes=2,checkpoint_charge_passes=2,checkpoint_gradient_passes=2,
        reference_free_control_flow=True,native_execution=False,frame997_rerun=False,
        coordinate_order='seed0 H[p,:][:,p] sorted CSR; chi/B/w[p]',
        checkpoint_hq='canonical-row separately-rounded FP32 Kahan',krylov_h='SciPy represented FP32 CSR',
        modules=modules,local_once=pin(LOCAL_ONCE),
        local_files={n:identity(read(HERE/n)) for n in ('prepare.py','run_case.py','run_batch.py','test_source.py','PROTOCOL.md')})
    save(HERE/'plan.json',plan)
    print(json.dumps(dict(status='PASS_FIXED_EIGHT_CASES_PREPARED',plan=identity(read(HERE/'plan.json')),
        audit_inputs=identity(read(HERE/'audit-inputs.json')),actual_source_cases_run=0),indent=2))

if __name__=='__main__':prepare()
