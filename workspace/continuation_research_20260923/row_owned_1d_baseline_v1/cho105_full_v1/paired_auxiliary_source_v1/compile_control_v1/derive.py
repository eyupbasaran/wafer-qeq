"""Deferred ABI8 compiler: exact successful paired-component evidence required."""
import argparse,ast,hashlib,importlib.util,json,re,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent;CHO=SOURCE.parent
PARENT=CHO/'paired_operator_v1/compile_control_v3/derive.py'
PARENT_SHA='8ca5bd5bdaeab423eae77da6fd5a0c990aa7de0e8f0e275f66846e9e5846d3df'
CANDIDATE_SHA='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946'
PRIOR=CHO/'paired_operator_v1/runtime_control_v4'
PRIOR_JOB='qeq-cho105-paired-operator-runtime-v4-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v4'
QUALIFICATION=CHO/'paired_operator_v1/qualification_v4'
JOB='qeq-cho105-paired-auxiliary-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-compile-v1'
SCHEMA='cho105-paired-auxiliary-compile-v1'
STATUS='PASS_COMPILED_CHO105_PAIRED_AUXILIARY'
ARRAY_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
BAD_FIELD='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2d811e856fd'
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(path,name,pin=None):
    raw=Path(path).read_bytes()
    if pin:need(ident(raw)['sha256']==pin,'Pinned source '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def read(path):return json.loads(Path(path).read_bytes())
def function(text,name):
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(text,node)
def parent():
    m=load(PARENT,'paired_component_compile_v3_parent',PARENT_SHA)
    m.HERE=HERE;m.JOB=JOB;m.NAMESPACE=NAMESPACE;m.SCHEMA=SCHEMA;m.CANDIDATE_SHA=CANDIDATE_SHA
    return m
def source_contract():
    return '''def verify_sources_contract(candidate,initializer):
    need(candidate['schema']=='cho105-cold-paired-auxiliary-source-v2' and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Exact cold full auxiliary source')
    need(candidate['geometry']==[7,5] and candidate['owners']==35 and candidate['n']==105 and candidate['capacity']==196
        and candidate['params']==dict(pcols=7,prows=5) and candidate['abi_version']==8 and candidate['internal_component_abi_version']==7,'Exact complete CHO ABI8')
    need(candidate['entrypoints']==['start'] and candidate['native_qualified'] is False and candidate['full_solver_qualified'] is False
        and candidate['compiled_memory_fit_proven'] is False and candidate['original_atom_order'] is True,'Uncompiled cold full-solver scope')
    need(candidate['max_updates_per_RHS']==400 and candidate['max_correction_rounds']==8 and candidate['max_H_traversals']==825
        and candidate['final_online_eta']==5e-7 and candidate['final_neutrality']==2**-24,'Unchanged prospective source bounds/gates')
    need(set(candidate['sources'])=={'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'}|
        {'matrix/pe_%04d.csl'%i for i in range(35)},'Closed39-source tree')
    need(candidate['sources']['kernel.csl']==dict(bytes=51621,sha256='dd9c659be896895f6d02ee65f3aa8e75946b069d27b515be6f32fc3c007d1d94')
        and candidate['sources']['layout.csl']==dict(bytes=9127,sha256='01adf8a315a9ed9983f598f00cc2d5b3d49fb20e5a64345b5e582181a439f5c5'),'Reviewed identifier-corrected ABI8 kernel/layout')
    need(len(candidate['abi'])==22 and candidate['abi']['aux_status']==dict(dtype='u4',extent=32)
        and candidate['abi']['aux_vectors']==dict(dtype='u4',extent=54) and candidate['abi']['aux_scalars']==dict(dtype='u4',extent=24)
        and candidate['abi']['aux_phase_counts']==dict(dtype='u4',extent=48) and candidate['abi']['aux_time']==dict(dtype='u2',extent=6),'Full auxiliary ABI')
    need(candidate['carried_parent_files']['initializer-manifest.json']['sha256']==INITIALIZER_SHA
        and candidate['carried_parent_files']['matrix-arrays.npz']==dict(bytes=14680,sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd')
        and candidate['carried_parent_files']['h32_csr.npz']['sha256']==initializer['source_matrix_sha256']=='fdefd849a2f73adbbdfc28be034c2e28eda330e95c5b6bffc54acf70f10742c0'
        and candidate['carried_parent_files']['permutation.npz']['sha256']==initializer['permutation_sha256']=='ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98','Same full matrix and identity order')
    need(candidate['original_initializer_source_hashes_not_reinterpreted'] is True,'Original initializer provenance preserved')
'''
def validate_success(final,receipt):
    need(re.fullmatch('[0-9a-f]{64}',receipt or '') is not None,'Actual component receipt required')
    wanted=dict(status='PASS_NATIVE_CHO105_PAIRED_COMPONENT',native_execution_proven=True,hardware_execution=False,
        component_qualified=True,all_results_acknowledged=True,complete_gather_verified=True,complete_runtime_matrix_persistence_verified=True,
        runtime_receipt_sha256=receipt,compile_receipt_sha256='5c9c5c307c30b42731aafd9a1ebf34d460aeeca41203af0a6a1ec81409e07779')
    for n,v in wanted.items():need(type(final.get(n)) is type(v) and final[n]==v,'Successful native component qualification '+n)
def predecessor(receipt,final_path=None,final_sha=None):
    if final_path is None:
        frozen=read(HERE/'derivation.json')['predecessor'];final_path=Path(frozen['final_audit']['path']);final_sha=frozen['final_audit']['identity']['sha256']
    path=Path(final_path).resolve();need(path.is_file() and not path.is_symlink(),'Existing exact component final audit')
    raw=path.read_bytes();need(re.fullmatch('[0-9a-f]{64}',final_sha or '') is not None and ident(raw)['sha256']==final_sha,'Explicit canonical final-audit hash')
    final=json.loads(raw);validate_success(final,receipt)
    prepared=read(PRIOR/'preparation.json')
    for n,pin in prepared['outputs'].items():need(ident((PRIOR/n).read_bytes())==pin,'Frozen component controls '+n)
    for n,record in prepared['local_qualification'].items():need(ident(Path(record['path']).read_bytes())==record['identity'],'Frozen component local evidence '+n)
    ackmod=load(PRIOR/'acknowledge_once.py','aux_prior_component_ack')
    proof=ackmod.verify_local(receipt)
    need(proof['operation_returncode']==0 and proof['operation']['status']=='PASS_CHO105_PAIRED_COMPONENT_READBACK_ONLY','Complete qualified component operation')
    final_source=(QUALIFICATION/'finalize_outer.py').read_bytes()
    need(ident(final_source)['sha256']=='e0f1f68d488cdcc9418e889958569449eea8b1e17db7fe79277ffe1e57a85d62','Pinned component ACK verifier')
    scope={'p':types.SimpleNamespace(need=need,JOB=PRIOR_JOB,RUNTIME_STATUS='PASS_CHO105_PAIRED_COMPONENT_READBACK_ONLY')}
    exec(function(final_source.decode(),'verify_ack'),scope);scope['verify_ack'](read(PRIOR/'acknowledgement-v1/result.json'),receipt)
    local=read(path.parent/'local-component-audit.json');need(local==final['local_component_audit'] and local['status']=='PASS_LOCAL_COMPONENT_RAW_AND_ARITHMETIC','Canonical complete local component audit retained')
    names=('preparation.json','runtime-v1/intent.json','runtime-v1/result.json','runtime-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status='PASS_CHO105_PAIRED_COMPONENT_READBACK_ONLY',
        known_terminated=True,exact_ACK_verified=True,component_qualified=True,final_shutdown_requested=False,
        final_audit=dict(path=str(path),identity=ident(raw)),local_evidence={n:ident((PRIOR/n).read_bytes()) for n in names})
def bootstrap_source():
    source,contract=parent().bootstrap_source()
    need('PASS_COMPILED_CHO105_PAIRED_OPERATOR' in source,'Inherited compile custody status')
    source=source.replace('PASS_COMPILED_CHO105_PAIRED_OPERATOR',STATUS)
    compile(source,'full-auxiliary-detached-bootstrap','exec')
    return source,contract
def outputs():
    b=parent();out=b.outputs();u=b.parent().parent().parent().utility()
    for n in ('control.py','remote.py'):
        s=out[n].decode();s=u.replace_fn(s,'verify_sources_contract',source_contract())
        s=s.replace('PASS_COMPILED_CHO105_PAIRED_OPERATOR',STATUS)
        if n=='control.py':
            s=u.once(s,"/cho105_full_v1/paired_operator_v1'","/cho105_full_v1/paired_auxiliary_source_v1'")
            s=u.assignment(s,'PRIOR_JOB',PRIOR_JOB);s=u.assignment(s,'PRIOR_NAMESPACE',PRIOR_NAMESPACE)
        else:
            need(s.count(BAD_FIELD)==1,'Single inherited malformed metadata assignment');s=s.replace(BAD_FIELD,ARRAY_SHA)
            s=u.once(s,'operator_static_fit_proven=True','resident_static_fit_proven=True')
        out[n]=s.encode()
    for n,raw in out.items():
        compile(raw,n,'exec')
        for value in re.findall(rb"['\"]([0-9a-f]{60,66})['\"]",raw):need(len(value)==64,'Every generated SHA literal is64 digits: '+n)
    return out
def qualification_paths():
    paths={n:HERE/n for n in ('derive.py','test_derive.py','READINESS.md','lifecycle.py','collector.py','elf_initializers.py')}
    paths['tests-v1/result.json']=HERE/'tests-v2/result.json'
    paths.update({'parent-component-compile':PARENT,'candidate-manifest':SOURCE/'candidate-v2/manifest.json',
        'candidate-source-tests':SOURCE/'identifier-tests-v2/result.json','candidate-freezer-tests':SOURCE/'prepare-tests-v1/result.json',
        'candidate-freeze-capture':SOURCE/'identifier-prepare-capture-v2/result.json','candidate-freezer':SOURCE/'prepare_identifier_v2.py'})
    cm=read(SOURCE/'candidate-v2/manifest.json')
    for group in ('generator_inputs','local_qualification_files','identifier_correction_inputs'):
        for n,pin in cm[group].items():
            path=SOURCE/n;need(ident(path.read_bytes())==pin,'Frozen auxiliary evidence '+n);paths['auxiliary-'+n]=path
    base=parent().qualification_paths()
    for n in ('qualified-deadline-adapter','qualified-detached-source','actual-disconnect-test','parent-initializer'):paths[n]=base[n]
    return paths
def generate(receipt,final_path,final_sha):
    proof=predecessor(receipt,final_path,final_sha);need(ident((SOURCE/'candidate-v2/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen ABI8 source')
    out=outputs();need(not any((HERE/n).exists() for n in (*out,'derivation.json','preparation.json')),'Fresh auxiliary compile source controls')
    t=read(HERE/'tests-v2/result.json');need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0,'Bounded local adapter tests')
    for n,raw in out.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_FULL_AUXILIARY_COMPILE_SOURCE_ONLY',
        candidate_manifest_sha256=CANDIDATE_SHA,predecessor=proof,outputs={n:ident(v) for n,v in out.items()},compiler_calls=0,runtime_sessions=0),f,indent=2)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--component-receipt',required=True);p.add_argument('--component-final-audit',type=Path,required=True);p.add_argument('--component-final-audit-sha256',required=True)
    a=p.parse_args();generate(a.component_receipt,a.component_final_audit,a.component_final_audit_sha256)
