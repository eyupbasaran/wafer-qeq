"""Deferred source-only detached compile generator; actual CHO ABI6 closure required."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
UTILITY=ROOT/'scalar_sum_40x25_compile_v1/derive.py'
UTILITY_SHA='0441fa4ef05a80b30c8d1dff1dbd2fd5e9f37b3263c50e17ec6bf333b0e0102e'
BASE=ROOT/'selective_exact_full_compile_v1'
EXACT=ROOT/'exact_gather_compile_v1/remote.py'
EXACT_SHA='98429d090e4e95cad7e996afc8003e5bfad3dcd8447e18300acac4487927d2d1'
CANDIDATE=ROOT/'naive_hp_subphase_source_v1'
CANDIDATE_SHA='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
SCHEMA='naive-hp-subphase-compile-v1'
JOB='qeq-naive-hp-subphase-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v1'
STATUS='PASS_COMPILED_NAIVE_HP_SUBPHASE_OPERATOR'
PRIOR=ROOT/'cho105_full_v1/runtime_control_abi6_v1'
PRIOR_JOB='qeq-cho105-abi6-full-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-abi6-full-20260923-runtime-v1'
INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'
INITIALIZER_HELPER_SHA='aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd'

def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pin(path,sha):
    raw=Path(path).read_bytes();need(ident(raw)['sha256']==sha,'Pinned source '+str(path));return raw
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def utility():
    pin(UTILITY,UTILITY_SHA);b=load(UTILITY,'profile_compile_utilities')
    b.PRIOR=PRIOR;b.PRIOR_JOB=PRIOR_JOB;b.PRIOR_NAMESPACE=PRIOR_NAMESPACE
    return b

def predecessor(receipt):
    b=utility();code=b.function(pin(UTILITY,UTILITY_SHA).decode(),'predecessor')
    code=code.replace('PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY','PASS_CHO105_ABI6_FULL_TERMINAL_READBACK_ONLY')
    scope=dict(b.__dict__);exec(code,scope);return scope['predecessor'](receipt)

def source_contract():
    b=utility();s=b.function(pin(EXACT,EXACT_SHA).decode(),'verify_sources_contract')
    s=s.replace('row-owned1d-exact-gather-operator-source-v1','row-owned1d-naive-hp-subphase-operator-source-v1')
    s=s.replace('3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98','efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580')
    s=s.replace("candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003", "candidate['changed_source_files']==['kernel.csl','layout.csl'] and candidate['unchanged_source_file_count']==1002")
    s=s.replace("if n!='kernel.csl'", "if n not in ('kernel.csl','layout.csl')")
    s=s.replace('Exact standalone parent and one transport-kernel change','Exact standalone parent and reviewed profile kernel/layout change')
    s=s.replace('Layout, collective sources and all 1000 matrix modules unchanged','Collective sources and all 1000 matrix modules unchanged')
    s+='''\n    need(candidate['sources']['kernel.csl']==dict(bytes=25148,sha256='85be0a2cc321e40897fee25c3deb5278923cc95c9974ae078728db8b0d2a9af8')
        and candidate['source_review_manifest_sha256']=='3579d777698829fd52a867912342887f64ef1be6fed96a87a1a0390d3a45730a','Exact reviewed naive profile source')
    need(candidate['abi']['profile_words']==dict(bytes=50,dtype='u2',extent=25)
        and candidate['declared_profile_state_bytes']==56 and candidate['tsc_enabled_before_input_matrix_validation'] is True,'Local eight-clock ABI')
    need(candidate['independent_forward_naive_bitwise_oracle_required'] is True
        and candidate['old_neumaier_output_hash_applicable'] is False
        and candidate['instrumentation_overhead_measured'] is False
        and candidate['observed_first_native_Hp_replayed'] is False,'Input-specific source-only diagnostic')
'''
    return s

def common(raw):
    b=utility();s=raw.decode()
    s=s.replace('row-owned1d-selective-exact-full-compile-v1',SCHEMA)
    s=s.replace('/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1',NAMESPACE)
    s=s.replace('PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER',STATUS)
    s=s.replace('72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34',CANDIDATE_SHA)
    return b.replace_fn(s,'verify_sources_contract',source_contract())

def bootstrap_source():
    b=utility();s=common(b.readpin(BASE/'control.py',b.PINS['control.py']))
    code=b.function(s,'bootstrap')
    transport=HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
    b.readpin(transport,'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335')
    t=b.load(transport,'profile_compile_transport')
    custody=ast.literal_eval(next(n.value for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='CUSTODY_SOURCE' for k in n.targets)))
    scope=dict(t=t,r=types.SimpleNamespace(BOUNDS={'outer_seconds':1440}),changed=b.once,need=need,CUSTODY_SOURCE=custody)
    exec(code,scope)
    return b.adapter().derive_bootstrap(scope['bootstrap'](),'compile',1440)

def qualification_paths():
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md','lifecycle.py','collector.py','elf_initializers.py')}|{
        'candidate-source-tests':CANDIDATE/'tests-v2/result.json','candidate-freezer-tests':CANDIDATE/'prepare-tests-v1/result.json',
        'candidate-freeze-capture':CANDIDATE/'freeze-capture-v1/result.json','candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'candidate-freezer':CANDIDATE/'prepare.py','candidate-deriver':CANDIDATE/'derive.py',
        'parent-utility':UTILITY,'parent-exact-contract':EXACT,'qualified-deadline-adapter':ROOT/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detached-source':ROOT/'disconnect_safe_launch_v1/derive.py',
        'actual-disconnect-test':ROOT/'disconnect_qualification_2200_v1/capture-v1/result.json'}

def outputs():
    b=utility();control=common(b.readpin(BASE/'control.py',b.PINS['control.py']))
    control=b.once(control,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_source_v1'",
        "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/naive_hp_subphase_source_v1'")
    control=b.assignment(control,'PRIOR_JOB',PRIOR_JOB);control=b.assignment(control,'PRIOR_NAMESPACE',PRIOR_NAMESPACE)
    for name,body in [('prior','def prior(receipt):\n    import derive\n    return derive.predecessor(receipt)'),
        ('bootstrap','def bootstrap():\n    import derive\n    return derive.bootstrap_source()[0]'),
        ('qualification_paths','def qualification_paths():\n    import derive\n    return derive.qualification_paths()'),
        ('launch','def launch():\n    import lifecycle\n    return lifecycle.launch(sys.modules[__name__])')]:control=b.replace_fn(control,name,body)
    control=b.once(control,"('tests-v1/result.json','candidate-source-tests','candidate-inner-tests')",
        "('tests-v1/result.json','candidate-source-tests','candidate-freezer-tests','candidate-freeze-capture')")
    old=b.readpin(b.DETACHED/'control.py',b.DETACHED_PINS['control.py']).decode()
    control=control[:control.index("if __name__=='__main__':")]+old[old.index("if __name__=='__main__':"):]
    remote=common(b.readpin(BASE/'remote.py',b.PINS['remote.py']))
    remote=remote.replace('resident_static_fit_proven=True','operator_static_fit_proven=True')
    remote=b.adapter().derive_remote(remote,bootstrap_source()[1])
    lifecycle=b.readpin(b.DETACHED/'lifecycle.py',b.DETACHED_PINS['lifecycle.py']).decode()
    lifecycle=lifecycle.replace('row-owned1d-strict-full-progress-compile-v1',SCHEMA)
    lifecycle=b.once(lifecycle,"        prior_preserved=predecessor['preserved_remote_files'],deadline_epoch=manifest['deadline_epoch'],",
        "        deadline_epoch=manifest['deadline_epoch'],")
    made={'control.py':control.encode(),'remote.py':remote.encode(),'lifecycle.py':lifecycle.encode(),
        'collector.py':b.readpin(b.DETACHED/'collector.py',b.DETACHED_PINS['collector.py']),
        'elf_initializers.py':pin(BASE/'elf_initializers.py',INITIALIZER_HELPER_SHA)}
    for n,raw in made.items():compile(raw,n,'exec')
    return made

def generate(receipt):
    # This gate is deliberately deferred; no fabricated receipt or unclosed queue.
    proof=predecessor(receipt);pin(CANDIDATE/'candidate-v1/manifest.json',CANDIDATE_SHA)
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','preparation.json')),'Fresh future compile controls')
    test=json.loads((HERE/'tests-v1/result.json').read_text());need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0,'Offline adapter tests')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_COMPILE_SOURCE_GENERATION_ONLY',
        candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,outputs={n:ident(v) for n,v in made.items()},
        compile_seconds=1200,compiler_invocations=0,runtime_sessions=0,network_connections=0),f,indent=2)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
