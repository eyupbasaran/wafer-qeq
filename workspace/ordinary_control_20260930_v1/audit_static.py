"""ABI32 saved-image audit retaining all prior byte/fit/negative-control gates."""
import hashlib,importlib.util,json,sys,types
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
REVIEW_SHA=None  # Selected from exact locally authored review and rechecked below.
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def derive():
    p=R/'continuation_research_20260928/selective_review_v1/audit_elf_v2.py'
    assert sha(p)=='d4069a7874cc295cd7a498cf959e8da597faa9aeca3d1ebbf2758145d91c5132'
    spec=importlib.util.spec_from_file_location('ordinary_parent_static',p)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    source=parent.adapted_source()
    for a,b in [("m['abi']==30","m['abi']==32"),
                ("schema='cho105-selective-static-audit-v1'","schema='cho105-ordinary-static-audit-v1'"),
                ("status='PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=30",
                 "status='PASS_LOCAL_CHO105_ORDINARY_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=32")]:
        assert source.count(a)==1,a;source=source.replace(a,b)
    m=types.ModuleType('ordinary_static');m.__file__=str(Path(__file__).resolve())
    exec(compile(source,str(Path(__file__).resolve())+'::ABI32','exec'),m.__dict__)
    m.HERE=H;m.ROOT=R;m.CANDIDATE=H/'candidate-v1'
    m.MANIFEST_SHA='844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344'
    m.PARAMS=read(m.CANDIDATE/'manifest.json')['compiler_params'];m.ACCUMULATION_POLICY=2
    m.INIT=parent.INIT;m.INIT_SHA=parent.INIT_SHA;m.MEM=parent.MEM;m.MEM_SHA=parent.MEM_SHA
    m.REVIEW=H/'source-review-v1/result.json'
    review_sha=sha(m.REVIEW)
    def verify_review(inventory):
        assert sha(m.REVIEW)==review_sha,'Stable prior local source review'
        result=read(m.REVIEW)
        assert result['status']=='PASS_SAME_AUTHOR_EXACT_EXTENSION_REVIEW' and result['abi']==32
        assert result['candidate_manifest_sha256']==m.MANIFEST_SHA and result['source_inventory']==inventory
        assert result['accumulation_policy']==2 and result['compiler_params']==m.PARAMS
        assert all(v is True for v in result['checks'].values())
        for script,item in result['tests'].items():
            assert m.ident(m.raw(H/script))==item['source'],'Reviewed test source unchanged'
        return result
    m.verify_review=verify_review;m.verify_rpc=parent.verify_rpc;m.zero_object=parent.zero_object
    return m
def main():
    target=H/'compile-v1/retrieval-v1/retrieved';m=derive()
    m.audit(target/'build',target/'source',H/'static-audit-v1')
if __name__=='__main__':main()
