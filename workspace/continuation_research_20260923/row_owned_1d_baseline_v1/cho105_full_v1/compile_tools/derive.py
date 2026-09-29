"""Deferred detached compile-only controls for the two frozen complete CHO cases."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
SOURCE=HERE.parent/'source_tools'
PARENT=BASE/'scalar_sum_40x25_compile_v1/derive.py'
PARENT_SHA='0441fa4ef05a80b30c8d1dff1dbd2fd5e9f37b3263c50e17ec6bf333b0e0102e'
INIT_PARENT=BASE/'selective_exact_full_compile_v1/elf_initializers.py'
INIT_PARENT_SHA='aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd'
CANDIDATES={5:'1f46c4313f36c60d36b6511b1263dc9adac4cb674f39b2c5bf644aefc61878bb',6:'efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173'}
INITIALIZER_SHA='ae043d75190b022aea6f6cf77da8693cd2947ddbf6241404807924329248e887'
ARRAY_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
MATRIX_SHA='fdefd849a2f73adbbdfc28be034c2e28eda330e95c5b6bffc54acf70f10742c0'
PERM_SHA='ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98'
PARAMS=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def pin(path,sha):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==sha,'Pinned source '+str(path));return raw
def config(abi):
    need(type(abi) is int and abi in CANDIDATES,'Explicit ABI5 or ABI6')
    prior=(BASE/'scalar_sum_40x25_runtime_control_v1','qeq-scalar-sum40x25-runtime-v1-20260923','/home/ubuntu/qeq-scalar-sum40x25-20260923-runtime-v1','PASS_40X25_SCALAR_SUM_READBACK_ONLY') if abi==5 else (
        HERE.parent/'runtime_control_abi5_v1','qeq-cho105-abi5-full-runtime-v1-20260923','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v1','PASS_CHO105_ABI5_FULL_TERMINAL_READBACK_ONLY')
    return dict(abi=abi,directory=SOURCE/('candidate-abi%d-v1'%abi),output=HERE/('abi%d'%abi),
        schema='cho105-abi%d-full-compile-v1'%abi,job='qeq-cho105-abi%d-full-compile-v1-20260923'%abi,
        namespace='/home/ubuntu/qeq-cho105-abi%d-full-20260923-compile-v1'%abi,
        status='PASS_COMPILED_CHO105_ABI%d_FULL_SOLVER'%abi,prior=prior)

def initializer_source():
    s=pin(INIT_PARENT,INIT_PARENT_SHA).decode()
    for a,b in [('seed0-permuted','identity-ordered CHO105'),('1310','196'),('1259670','4239'),
                ('2624000','13860'),('7876000','41720'),('6065348','14680'),
                ('40,25,3000','7,5,105'),('divmod(owner,40)','divmod(owner,7)'),
                ('==1000','==35'),('== 1000','== 35'),('range(1000)','range(35)'),('compute_images=1000','compute_images=35'),
                ('One thousand preserved compute images','Thirty-five preserved compute images'),
                ('PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'),
                ('% 47','% 14'),('// 47','// 14'),('%47','%14'),('//47','//14'),
                ('5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',ARRAY_SHA),
                ('762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',MATRIX_SHA),
                ('0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',PERM_SHA)]:
        need(a in s,'Initializer anchor '+a);s=s.replace(a,b)
    compile(s,'cho_initializer','exec');return s.encode()

def contract(abi):
    return '''def verify_sources_contract(candidate,initializer):
    need(candidate['schema']==%r and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Frozen complete CHO source')
    need(candidate['geometry']==dict(width=7,height=5,n=105,owners=35,rows_per_owner=3)
        and candidate['parameters']==dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196),'Exact complete CHO mapping')
    need(candidate['source_file_count']==len(candidate['sources'])==39 and set(candidate['sources'])==
        {'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'}|
        {'matrix/pe_%%04d.csl'%%i for i in range(35)},'Closed35-owner source inventory')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA and candidate['matrix_array_archive']==
        dict(bytes=14680,sha256=%r),'Exact CSR archive and initializer')
    need(candidate['source_matrix_sha256']==initializer['source_matrix_sha256']==%r and
        candidate['permutation_sha256']==initializer['permutation_sha256']==%r,'Exact represented system and identity ordering')
    need(candidate['complete_system'] is True and candidate['frame']==0 and candidate['coordinate_order']=='identity'
        and candidate['input_provenance']['principal_submatrix'] is False,'Complete frame0, no principal-submatrix substitution')
    for name,value in [('abi_version',%d),('ordinary_mode',0),('external_starts_max',1),('matrix_h2d_operations',0),
        ('maximum_H_calls',400),('maximum_completed_updates',200),('period',16),('initial_projection_passes',2),
        ('checkpoint_projection_passes',2),('search_projection_passes',%d),('residual_projection_passes',%d)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed solver policy '+name)
    need(candidate['epoch_range']==[1,400] and candidate['online_relative_residual']==5e-7 and candidate['neutrality']==2**-24
        and candidate['offline_relative_residual']==candidate['offline_charge_max']==1e-6,'Frozen bounds and accuracy gates')
    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed',
        'full_solver_qualified','native_fullsolve_accepted','compiled_transport_qualified','complete_replica_native_proof'):
        need(candidate[name] is False,'Source-only scope '+name)
    for name,sha in candidate['sdk_source_pins'].items():need(candidate['sources'][name]['sha256']==sha,'Frozen SDK collective')
'''%('cho105-full-frame0-ABI%d-source-v1'%abi,ARRAY_SHA,MATRIX_SHA,PERM_SHA,abi,2 if abi==5 else 0,2 if abi==5 else 0)

def package_source(abi):
    return '''def package_paths():
    directory=CANDIDATE/%r
    raw=t.regular_bytes(directory/'manifest.json');need(t.sha(raw)==CANDIDATE_SHA,'Frozen complete CHO candidate')
    cm=json.loads(raw);raw=t.regular_bytes(directory/'initializer-manifest.json')
    need(t.sha(raw)==INITIALIZER_SHA,'Frozen CSR initializer');im=json.loads(raw);verify_sources_contract(cm,im)
    gate=load(HERE/'elf_initializers.py','cho_initializer_gate');gate.verify_manifest(im)
    need({p.relative_to(directory/'source').as_posix() for p in (directory/'source').rglob('*') if p.is_file()}==set(cm['sources']),'Closed source tree')
    paths={}
    for name,w in cm['sources'].items():
        t.safe_name(name);p=directory/'source'/name;need(t.item(t.regular_bytes(p))==w,'Frozen source '+name);paths['source/'+name]=p
    paths.update({'candidate-manifest.json':directory/'manifest.json','initializer-manifest.json':directory/'initializer-manifest.json',
        'permutation.npz':directory/'permutation.npz','remote.py':HERE/'remote.py','elf_initializers.py':HERE/'elf_initializers.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py','elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py'})
    for name,sha in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
        'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21','elf_initializers.py':INITIALIZER_HELPER_SHA,
        'permutation.npz':%r}.items():need(t.sha(t.regular_bytes(paths[name]))==sha,'Pinned helper/input '+name)
    return paths
'''%('candidate-abi%d-v1'%abi,PERM_SHA)

def parent(abi):
    pin(PARENT,PARENT_SHA);b=load(PARENT,'cho_compile_parent_%d'%abi);c=config(abi)
    b.CANDIDATE_SHA=CANDIDATES[abi];b.STATUS=c['status'];b.NAMESPACE=c['namespace'];b.JOB=c['job']
    b.PRIOR,b.PRIOR_JOB,b.PRIOR_NAMESPACE,_=c['prior'];b.CONTRACT=contract(abi);b.PACKAGE=package_source(abi)
    return b

def predecessor(receipt,abi):
    b=parent(abi);c=config(abi)
    s=b.function(pin(PARENT,PARENT_SHA).decode(),'predecessor')
    s=s.replace('PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY',c['prior'][3])
    scope=dict(b.__dict__);exec(s,scope);return scope['predecessor'](receipt)

def bootstrap_source(abi):return parent(abi).bootstrap_source()

def qualification_paths(abi):
    c=config(abi);out=c['output']
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md')}|{
        'arm-deriver':out/'derive.py','lifecycle':out/'lifecycle.py','collector':out/'collector.py',
        'initializer-helper':out/'elf_initializers.py','parent-deriver':PARENT,'parent-initializer':INIT_PARENT,
        'candidate-source-tests':SOURCE/'tests-v2/result.json','candidate-prepare-tests':SOURCE/'prepare-tests-v2/result.json',
        'candidate-manifest':c['directory']/'manifest.json','candidate-generator':SOURCE/'prepare.py',
        'candidate-source-deriver':SOURCE/'derive.py','candidate-review-manifest':SOURCE/'review-v1/manifest.json',
        'qualified-detach-adapter':BASE/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detach-parent':BASE/'disconnect_safe_launch_v1/derive.py',
        'real-disconnect-test':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'}

def outputs(abi):
    b=parent(abi);c=config(abi);made=b.outputs();init=initializer_source();initsha=identity(init)['sha256']
    for n in ('control.py','remote.py','lifecycle.py'):
        s=made[n].decode().replace('scalar-sum40x25-compile-v1',c['schema'])
        if n=='control.py':
            s=b.once(s,'ROOT=HERE.parents[2]','ROOT=HERE.parents[4]')
            s=b.once(s,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_v1'",
                "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/cho105_full_v1/source_tools'")
            s=b.assignment(s,'INITIALIZER_SHA',INITIALIZER_SHA);s=b.assignment(s,'INITIALIZER_HELPER_SHA',initsha)
            s=b.once(s,"('tests-v1/result.json','candidate-source-tests')","('tests-v1/result.json','candidate-source-tests','candidate-prepare-tests')")
            s=b.once(s,'        predecessor=predecessor)','        initializer_manifest_sha256=INITIALIZER_SHA,predecessor=predecessor)')
        elif n=='remote.py':
            s=b.assignment(s,'INITIALIZER_SHA',INITIALIZER_SHA);s=b.assignment(s,'PARAMS',PARAMS)
            old=pin(b.BASE/'remote.py',b.PINS['remote.py']).decode()
            s=b.replace_fn(s,'verify_sources',b.function(old,'verify_sources'))
            s=b.once(s,"        need(support.sha(IMAGE)==", "        data=load(ROOT/'elf_initializers.py','cho_initializer_gate')\n        data.verify_manifest(initializer)\n        need(support.sha(IMAGE)==")
            s=b.once(s,"        result['status']='FAIL_POSTCOMPILE'", "        result['status']='FAIL_INITIALIZERS'\n        initializers=data.inspect_build(ROOT/'build',initializer)\n        support.write('initialized-memory.json',initializers)\n        result['status']='FAIL_POSTCOMPILE'")
            s=s.replace('--fabric-dims=47,27','--fabric-dims=14,7').replace('fabric_width=47','fabric_width=14')
            s=b.once(s,"memory['stored_compute_images']==1000", "memory['stored_compute_images']==35")
            s=s.replace('One thousand compute images','Thirty-five compute images')
            s=b.once(s,'scientific_entrypoints=0,matrix_operations=0,','scientific_entrypoints=0,input_arrays_sha256='+repr(ARRAY_SHA)+',')
            s=b.once(s,'runtime_placement_verified=False,operator_static_fit_proven=True,',
                "matrix_initializer_status=initializers['status'],runtime_placement_verified=False,resident_static_fit_proven=True,")
        else:
            s=b.once(s,'        predecessor=predecessor,transport_contract=transport,','        initializer_manifest_sha256=c.INITIALIZER_SHA,predecessor=predecessor,transport_contract=transport,')
        made[n]=s.encode();compile(s,n,'exec')
    made['elf_initializers.py']=init
    made['derive.py']=('"""Frozen arm-specific adapter. No operations at import."""\nimport hashlib,importlib.util\nfrom pathlib import Path\n'
        "P=Path(__file__).resolve().parent.parent/'derive.py'\n"
        "if hashlib.sha256(P.read_bytes()).hexdigest()!=%r:raise ValueError('Pinned CHO deriver')\n"%identity(Path(__file__).read_bytes())['sha256']+
        "s=importlib.util.spec_from_file_location('cho_compile_source',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
        "ABI=%d\nPRIOR_JOB=m.config(ABI)['prior'][1]\nPRIOR_NAMESPACE=m.config(ABI)['prior'][2]\n"%abi+
        "def predecessor(receipt):return m.predecessor(receipt,ABI)\ndef bootstrap_source():return m.bootstrap_source(ABI)\ndef qualification_paths():return m.qualification_paths(ABI)\n").encode()
    for n,raw in made.items():compile(raw,n,'exec')
    return made

def generate(abi):
    c=config(abi);pin(c['directory']/'manifest.json',CANDIDATES[abi]);pin(c['directory']/'initializer-manifest.json',INITIALIZER_SHA)
    need(not c['output'].exists(),'Fresh arm controls only')
    made=outputs(abi);c['output'].mkdir()
    for n,raw in made.items():
        with (c['output']/n).open('xb') as f:f.write(raw)
    old=parent(abi).outputs()
    diff=''.join(''.join(difflib.unified_diff(old.get(n,b'').decode().splitlines(True),raw.decode().splitlines(True),fromfile='pinned-parent/'+n,tofile='cho105/'+n)) for n,raw in made.items())
    with (c['output']/'changes.diff').open('x') as f:f.write(diff)
    with (c['output']/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY',abi=abi,
        candidate_manifest_sha256=CANDIDATES[abi],outputs={n:identity(v) for n,v in made.items()},
        compiler_calls=0,network_connections=0,operational_preparation_complete=False),f,indent=2)
    print(json.dumps(dict(status='PASS_SOURCE_ONLY',abi=abi,files=len(made),network_connections=0)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--abi',type=int,choices=(5,6),required=True);a=p.parse_args();generate(a.abi)
