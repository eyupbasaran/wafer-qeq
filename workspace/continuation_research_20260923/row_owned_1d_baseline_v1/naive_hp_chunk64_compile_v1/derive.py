"""Deferred chunk64 compiler controls; no actual receipt/candidate assumed."""
import argparse,ast,hashlib,importlib.util,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'naive_hp_subphase_compile_v1/derive.py'
PARENT_SHA='e2f0a97b518da1a8fa7e038ca254b390dcbf6bdc590e4778407f28902fae8905'
FREEZER=ROOT/'naive_hp_chunk64_source_v1/prepare.py'
FREEZER_SHA='0f66f66a90c7cfd288d940d41310fd696a62bdbc1b6cb4c7bc2b043a7cba936e'
CANDIDATE=FREEZER.parent
PRIOR=ROOT/'naive_hp_subphase_runtime_control_v3'
PROFILE_AUDIT=ROOT/'naive-hp-subphase-final-audit-v3/result.json'
PRIOR_JOB='qeq-naive-hp-subphase-runtime-v3-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v3'
JOB='qeq-naive-hp-chunk64-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-naive-hp-chunk64-20260923-compile-v1'
STATUS='PASS_COMPILED_NAIVE_HP_CHUNK64_OPERATOR'
SCHEMA='naive-hp-chunk64-compile-v1'
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def sha(v):need(isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None,'Explicit actual SHA')
def load(path,name,pin=None):
    raw=Path(path).read_bytes()
    if pin:need(ident(raw)['sha256']==pin,'Pinned local source '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def binding():return json.loads((HERE/'source-bindings.json').read_bytes())
def parent(candidate_sha):
    sha(candidate_sha);b=load(PARENT,'chunk64_profile_compile_parent',PARENT_SHA)
    b.HERE=HERE;b.CANDIDATE=CANDIDATE;b.CANDIDATE_SHA=candidate_sha;b.JOB=JOB;b.NAMESPACE=NAMESPACE;b.STATUS=STATUS;b.SCHEMA=SCHEMA
    b.PRIOR=PRIOR;b.PRIOR_JOB=PRIOR_JOB;b.PRIOR_NAMESPACE=PRIOR_NAMESPACE
    prior_contract=b.source_contract
    def contract():
        s=prior_contract()
        for a,z in [('row-owned1d-naive-hp-subphase-operator-source-v1','row-owned1d-naive-hp-chunk64-operator-source-v1'),
            ('efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580','f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'),
            ("candidate['changed_source_files']==['kernel.csl','layout.csl'] and candidate['unchanged_source_file_count']==1002", "candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003"),
            ("if n not in ('kernel.csl','layout.csl')","if n!='kernel.csl'"),
            ("bytes=25148,sha256='85be0a2cc321e40897fee25c3deb5278923cc95c9974ae078728db8b0d2a9af8'","bytes=26696,sha256='3a9f3649585f21459f75fee6d06131f189ba2dcc878f97dd3e33decfed6a7e10'"),
            ('3579d777698829fd52a867912342887f64ef1be6fed96a87a1a0390d3a45730a','c7d111a6fcbf799f825f1cd13279240176096f8cc6afc12ec85cffdb52c86379')]:
            need(s.count(a)==1,'Single chunk source contract edit '+a[:65]);s=s.replace(a,z,1)
        return s+'''\n    need(candidate['product_chunk_words']==64 and candidate['declared_added_product_payload_bytes']==256
        and candidate['accumulation_association_unchanged'] is True
        and candidate['every_product_checked_in_original_order'] is True
        and candidate['exact_gather_engine_unchanged'] is True
        and candidate['native_arithmetic_equivalence_proven'] is False,'Source-only product materialization')
'''
    b.source_contract=contract;b.qualification_paths=qualification_paths;b.predecessor=predecessor
    return b
def qualification_paths():
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md','source-bindings.json','lifecycle.py','collector.py','elf_initializers.py')}|{
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json','candidate-freezer-tests':CANDIDATE/'prepare-tests-v1/result.json',
        'candidate-freeze-capture':CANDIDATE/'freeze-capture-v1/result.json','candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'candidate-freezer':FREEZER,'candidate-deriver':CANDIDATE/'derive.py','parent-profile-adapter':PARENT,
        'scalar-profile-final-audit':PROFILE_AUDIT}
def admit(receipt,audit_sha):
    sha(receipt);sha(audit_sha);b=parent('0'*64);u=b.utility()
    code=u.function(Path(u.__file__).read_text(),'predecessor')
    code=code.replace('PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY','PASS_NAIVE_HP_SUBPHASE_READBACK_ONLY')
    scope=dict(u.__dict__);exec(code,scope);proof=scope['predecessor'](receipt)
    need(proof['operation_status']=='PASS_NAIVE_HP_SUBPHASE_READBACK_ONLY' and proof['operation_returncode']==0,'Successful scalar profile custody')
    raw=PROFILE_AUDIT.read_bytes();need(ident(raw)['sha256']==audit_sha,'Explicit scalar-profile final audit')
    v=json.loads(raw)
    need(v['status']=='PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC' and v['runtime_receipt_sha256']==receipt
        and v['native_execution_proven'] is True and v['all_results_acknowledged'] is True
        and v['timing_interpretable'] is True and v['arithmetic']['all_3000_words_bitwise_equal'] is True,
        'Qualified scalar-profile arithmetic and clocks required')
    return dict(proof,profile_final_audit=ident(raw))
def predecessor(receipt):
    v=binding();need(v['profile_runtime_receipt_sha256']==receipt,'Frozen scalar-profile predecessor')
    return admit(receipt,v['profile_final_audit_sha256'])
def bootstrap_source():return parent(binding()['candidate_manifest_sha256']).bootstrap_source()
def outputs(candidate_sha):
    b=parent(candidate_sha);out=b.outputs()
    out['control.py']=out['control.py'].replace(b"/naive_hp_subphase_source_v1'",b"/naive_hp_chunk64_source_v1'")
    for n,v in out.items():compile(v,n,'exec')
    return out
def frozen_candidate(candidate_sha):
    sha(candidate_sha);need(ident((CANDIDATE/'candidate-v1/manifest.json').read_bytes())['sha256']==candidate_sha,'Actual frozen chunk64 candidate')
    # The freezer imports its same-directory derivation; use an isolated alias.
    prior=sys.modules.pop('derive',None);sys.path.insert(0,str(CANDIDATE))
    try:return load(FREEZER,'chunk64_complete_freezer',FREEZER_SHA).check(CANDIDATE/'candidate-v1')
    finally:
        sys.path.pop(0);sys.modules.pop('derive',None)
        if prior is not None:sys.modules['derive']=prior
def generate(receipt,candidate_sha,audit_sha):
    need(not any((HERE/n).exists() for n in ('source-bindings.json','control.py','preparation.json')),'Fresh deferred controller')
    proof=admit(receipt,audit_sha);frozen_candidate(candidate_sha)
    t=json.loads((HERE/'tests-v1/result.json').read_bytes());need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0,'Passing adapter tests')
    made=outputs(candidate_sha);v=dict(candidate_manifest_sha256=candidate_sha,profile_runtime_receipt_sha256=receipt,profile_final_audit_sha256=audit_sha)
    with (HERE/'source-bindings.json').open('x') as f:json.dump(v,f,indent=2)
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_SOURCE_GENERATION_ONLY',predecessor=proof,outputs={n:ident(v) for n,v in made.items()},network_connections=0),f,indent=2)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);p.add_argument('--candidate-sha256',required=True);p.add_argument('--profile-final-audit-sha256',required=True);a=p.parse_args();generate(a.prior_receipt,a.candidate_sha256,a.profile_final_audit_sha256)
