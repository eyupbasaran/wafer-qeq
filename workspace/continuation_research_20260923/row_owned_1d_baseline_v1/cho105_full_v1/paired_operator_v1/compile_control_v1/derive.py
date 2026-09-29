"""Deferred ABI7 component compiler; actual completed profile receipt/ACK required."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROW=HERE.parents[2]
SOURCE=HERE.parent
PARENT=ROW/'naive_hp_subphase_compile_v1/derive.py'
PARENT_SHA='e2f0a97b518da1a8fa7e038ca254b390dcbf6bdc590e4778407f28902fae8905'
INITIALIZER=ROW/'cho105_full_v1/compile_tools/abi6/elf_initializers.py'
INITIALIZER_HELPER_SHA='af710d6d791d173edd4d07eae94702b45d02d6f55ec1715e18fccd5df9135239'
INITIALIZER_SHA='ae043d75190b022aea6f6cf77da8693cd2947ddbf6241404807924329248e887'
CANDIDATE_SHA='cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c'
PRIOR=ROW/'naive_hp_subphase_runtime_control_v3'
PRIOR_JOB='qeq-naive-hp-subphase-runtime-v3-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v3'
JOB='qeq-cho105-paired-operator-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-compile-v1'
STATUS='PASS_COMPILED_CHO105_PAIRED_OPERATOR'
SCHEMA='cho105-paired-operator-compile-v1'
PARAMS=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(path,name,pin=None):
    raw=Path(path).read_bytes()
    if pin:need(ident(raw)['sha256']==pin,'Pinned source '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def source_contract():
    return '''def verify_sources_contract(candidate,initializer):
    need(candidate['schema']=='cho105-paired-operator-source-v1' and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Exact paired source')
    need(candidate['geometry']==[7,5] and candidate['owners']==35 and candidate['rows']==105 and candidate['capacity']==196
        and candidate['params']==dict(pcols=7,prows=5) and candidate['abi_version']==7,'Complete 105-row paired geometry')
    need(candidate['entrypoints']==['start','start_sum'] and candidate['solver_implemented'] is False
        and candidate['native_qualified'] is False and candidate['compiled_memory_fit_proven'] is False,'Component source-only scope')
    need(set(candidate['sources'])=={'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'}|
        {'matrix/pe_%04d.csl'%i for i in range(35)},'Closed 39-source tree')
    need(candidate['sources']['kernel.csl']==dict(bytes=31925,sha256='9322cec72039ba58908b7525a53fb1011bf754785dfcb44dde3e7fbd44d49a6c')
        and candidate['sources']['layout.csl']==dict(bytes=8882,sha256='dc4b9500cff115018d886747ebb77ebfdd79c74ccd22d4584579ab96deffb166'),'Reviewed paired kernel/layout')
    need(candidate['carried_parent_files']['initializer-manifest.json']['sha256']==INITIALIZER_SHA
        and candidate['carried_parent_files']['matrix-arrays.npz']==dict(bytes=14680,sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd')
        and candidate['carried_parent_files']['h32_csr.npz']['sha256']==initializer['source_matrix_sha256']=='fdefd849a2f73adbbdfc28be034c2e28eda330e95c5b6bffc54acf70f10742c0'
        and candidate['carried_parent_files']['permutation.npz']['sha256']==initializer['permutation_sha256']=='ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98','Unchanged complete matrix and identity order')
    need(candidate['original_initializer_source_hashes_not_reinterpreted'] is True,'Original initializer evidence retains its meaning')
'''
def parent():
    b=load(PARENT,'paired_profile_compile_parent',PARENT_SHA)
    b.CANDIDATE=SOURCE;b.CANDIDATE_SHA=CANDIDATE_SHA;b.SCHEMA=SCHEMA;b.JOB=JOB;b.NAMESPACE=NAMESPACE;b.STATUS=STATUS
    b.PRIOR=PRIOR;b.PRIOR_JOB=PRIOR_JOB;b.PRIOR_NAMESPACE=PRIOR_NAMESPACE;b.source_contract=source_contract
    return b
def predecessor(receipt):
    b=parent();u=b.utility();code=u.function(Path(u.__file__).read_text(),'predecessor')
    code=code.replace('PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY','PASS_NAIVE_HP_SUBPHASE_READBACK_ONLY')
    scope=dict(u.__dict__);exec(code,scope);return scope['predecessor'](receipt)
def bootstrap_source():return parent().bootstrap_source()
def qualification_paths():
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md','lifecycle.py','collector.py','elf_initializers.py')}|{
        'candidate-source-tests':SOURCE/'tests-v1/result.json','candidate-freezer-tests':SOURCE/'tests-v1/result.json',
        'candidate-freeze-capture':SOURCE/'prepare-capture-v1/result.json','candidate-manifest':SOURCE/'candidate-v1/manifest.json',
        'candidate-freezer':SOURCE/'prepare.py','candidate-deriver':SOURCE/'derive.py','parent-profile-compile':PARENT,
        'parent-initializer':INITIALIZER,'component-contract':SOURCE/'qualification/contract.py','component-tests':SOURCE/'qualification/tests-v3/result.json',
        'qualified-deadline-adapter':ROW/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detached-source':ROW/'disconnect_safe_launch_v1/derive.py','actual-disconnect-test':ROW/'disconnect_qualification_2200_v1/capture-v1/result.json'}
def outputs():
    b=parent();u=b.utility();out=b.outputs();helper=INITIALIZER.read_bytes();need(ident(helper)['sha256']==INITIALIZER_HELPER_SHA,'Pinned CHO initializer verifier')
    for name in ('control.py','remote.py'):
        s=out[name].decode();s=u.assignment(s,'INITIALIZER_SHA',INITIALIZER_SHA)
        if name=='control.py':
            s=u.once(s,'ROOT=HERE.parents[2]','ROOT=HERE.parents[4]')
            s=u.once(s,"/naive_hp_subphase_source_v1'","/cho105_full_v1/paired_operator_v1'")
            s=u.assignment(s,'INITIALIZER_HELPER_SHA',INITIALIZER_HELPER_SHA)
        else:
            s=u.assignment(s,'PARAMS',PARAMS)
            for a,z in [('--fabric-dims=47,27','--fabric-dims=14,7'),('fabric_width=47','fabric_width=14'),
                ("memory['stored_compute_images']==1000","memory['stored_compute_images']==35"),
                ('One thousand compute images','Thirty-five compute images'),
                ('5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a','1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2d811e856fd')]:
                need(a in s,'Exact component compiler anchor '+a);s=s.replace(a,z)
        out[name]=s.encode()
    out['elf_initializers.py']=helper
    for name,raw in out.items():compile(raw,name,'exec')
    return out
def generate(receipt):
    proof=predecessor(receipt);need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Actual frozen ABI7 candidate')
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'preparation.json','derivation.json')),'Fresh compiler source output')
    t=json.loads((HERE/'tests-v1/result.json').read_bytes());need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0,'Passed bounded source tests')
    for name,raw in made.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=proof,outputs={n:ident(v) for n,v in made.items()},compiler_calls=0,runtime_sessions=0,network_connections=0),f,indent=2)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
