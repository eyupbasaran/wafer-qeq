"""Generate standard-library ABI32 custody metadata and remote runner, pre-outcome."""
import hashlib,importlib.util,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent;OLD=R/'continuation_research_20260928/selective_runtime_tools_v1'
PINS={'provenance.py':'b44d86cb429ca514062ede29d1d697bd8dcc3e39ab0577a0408c21d992dc9930',
      'remote_runtime.py':'4fecf8640a0f51a1608d8cb92e7f896858f02804ca59279b0078db452ae8e449'}
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def once(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
def read(n):
    b=(OLD/n).read_bytes();assert ident(b)['sha256']==PINS[n];return b.decode()
def main():
    source=read('provenance.py');candidate=json.loads((H/'candidate-v1/manifest.json').read_bytes())
    start=source.index('CANDIDATE_SHAS=');end=source.index('\nINPUT_SHA',start)
    source=source[:start]+"CANDIDATE_SHAS={2:'844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344'}"+source[end:]
    source=once(source,"SOURCE_REVIEW_SHA='a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e'","SOURCE_REVIEW_SHA='36744a15b09c548b0b6870e3c3d65b75404d12030b6f2ae2b805d9ac5b759d50'")
    source=once(source,"HARNESS_FREEZE_SHA='4b6552bc7a4501d2978c91c5c9adfe3c3623466f491d4039a347b0b8c57a3e07'","HARNESS_FREEZE_SHA='c86efaffb0fcff33ffc7f0306247016e7b67dcb03dcc7ef49f1c14b0cd36a7bc'")
    begin=source.index('HARNESS_PINS=');end=source.index('\ndef need(',begin)
    freeze=json.loads((H/'portable-v1/FREEZE.json').read_bytes())
    source=source[:begin]+'HARNESS_PINS='+repr(freeze['portable'])+'\n\n'+source[end:]
    source=source.replace('cho105-sdk-selective-compile-admission-v1','cho105-sdk-ordinary-compile-admission-v1')
    source=source.replace('cho105-sdk-resident-accumulation-policy-source-v1','cho105-sdk-ordinary-control-source-v1')
    source=source.replace('cho105-selective-prospective-auditor-binding-v1','cho105-ordinary-prospective-auditor-binding-v1')
    source=source.replace('cho105-selective-static-audit-v1','cho105-ordinary-static-audit-v1')
    source=source.replace('PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT','PASS_LOCAL_CHO105_ORDINARY_ALL35_INITIALIZED_ELF_STATIC_AUDIT')
    source=source.replace('abi=30','abi=32').replace("['abi']==30","['abi']==32").replace('ABI30','ABI32')
    source=once(source,'value in (0,1)','value in (2,)')
    source=once(source,"set(b['policies'])=={'0','1'},'Both policies bound before any runtime'","set(b['policies'])=={'2'},'Ordinary-only policy bound before its runtime'")
    source=once(source,"AUDIT_ID=dict(bytes=11904,sha256='4fff548212b79382462cc7a75387a66d780d8b2c83c2a22ce94e479eed5c2145')","AUDIT_ID=dict(bytes=11488,sha256='fe1932723adaf24098b9fe8a179d46554980c9e9e9228e1a4adbecda0ccbab67')")
    for name in ('kernel.csl','hypersparse_spmv/pe.csl'):
        old={'kernel.csl':'7f8ba52706b16634df6ffb1e86b8ad35df7bbf5212ad69696443b99f85caa730','hypersparse_spmv/pe.csl':'b3b7118dc0ea2881b327cff3c500dc634a2886a562af37c19ff56e0fa67a8471'}[name]
        source=once(source,old,candidate['sources'][name]['sha256'])
    begin=source.index("    need(source['schema']==",source.index('def check_independent_proofs('))
    end=source.index('\n    return True',begin)
    source=source[:begin]+'''    need(source['schema']=='cho105-ordinary-source-review-v1' and source['status']=='PASS_SAME_AUTHOR_EXACT_EXTENSION_REVIEW' and
         type(source['abi']) is int and source['abi']==32 and policy(source['accumulation_policy'])==expected_policy and
         source['source_inventory']==a['source_inventory'] and len(source['source_inventory'])==44 and
         source['candidate_manifest_sha256']==CANDIDATE_SHAS[expected_policy] and source['compiler_params']==params(expected_policy) and
         source['source_only'] is True and source['runtime_admission'] is False and all(v is True for v in source['checks'].values()),
         'Exact same-author extension source proof; no new independent author claim')'''+source[end:]
    source=source.replace('check_independent_proofs','check_source_static_proofs')
    source=source.replace('Exact independent ABI32 policy proof','Exact separately parsed ABI32 image proof')
    source=source.replace('Standard-library ABI32 actual custody joins, mechanically derived from ABI29.','Standard-library ABI32 ordinary custody; same-author source extension explicitly scoped.')
    wrapper=read('remote_runtime.py');s=importlib.util.spec_from_file_location('ordinary_remote_parent',OLD/'remote_runtime.py')
    parent=importlib.util.module_from_spec(s);s.loader.exec_module(parent)
    remote=parent.adapted_source()
    override=wrapper[wrapper.index('\ndef verify_session(')+1:].split("\nif __name__=='__main__':",1)[0]
    remote+='\n'+override+"\nif __name__=='__main__':raise SystemExit(main())\n"
    remote=once(remote,"manifest['accumulation_policy'] in (0,1)","manifest['accumulation_policy'] in (2,)")
    remote=remote.replace('cho105-selective-runtime-v1','cho105-ordinary-runtime-v1').replace('PASS_CHO105_SELECTIVE_READBACK_ONLY','PASS_CHO105_ORDINARY_READBACK_ONLY')
    remote=remote.replace('PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY','PASS_CHO105_ORDINARY_READBACK_ABI32_ONLY')
    remote=remote.replace('cho105_abi30_policy_all_dynamic_full_static_initial_final_v1','cho105_abi32_ordinary_all_dynamic_full_static_initial_final_v1').replace('ABI30 expected-policy','ABI32 expected-policy')
    out=H/'runtime-tools-v1';out.mkdir(exist_ok=True)
    generated={'provenance.py':source.encode(),'remote_runtime.py':remote.encode()}
    for name,b in generated.items():
        compile(b,name,'exec')
        with (out/name).open('xb') as f:f.write(b)
    result=dict(status='GENERATED_PREOUTCOME_CUSTODY_TOOLS_NOT_YET_TESTED',parents=PINS,generated={n:ident(b) for n,b in generated.items()},native_execution=False)
    with (out/'DERIVATION.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
