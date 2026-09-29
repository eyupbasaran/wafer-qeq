"""Generate ABI32 policy/custody extension, preserving numerical audit functions."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def once(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
def main():
    old=R/'continuation_research_20260928/selective_audit_v1/audit_terminal.py';raw=old.read_bytes()
    assert ident(raw)==dict(bytes=11904,sha256='4fff548212b79382462cc7a75387a66d780d8b2c83c2a22ce94e479eed5c2145')
    cm=json.loads((H/'candidate-v1/manifest.json').read_bytes());source=raw.decode()
    contract=ident((H/'portable-v1/contract.py').read_bytes())
    for a,b,n in [
        ('continuation_research_20260928/selective_portable_v1/contract.py','ordinary_control_20260930_v1/portable-v1/contract.py',2),
        ("dict(bytes=12347,sha256='19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f')",repr(contract),1),
        ('value in (0,1)','value in (2,)',1),
        ('cho105-selective-prospective-auditor-binding-v1','cho105-ordinary-prospective-auditor-binding-v1',1),
        ("set(b['policies'])=={'0','1'}, 'Both matched policies prospectively bound'","set(b['policies'])=={'2'}, 'Only explicit ordinary control prospectively bound'",1),
        ("    need(b['policies']['0']['source_pins']==b['policies']['1']['source_pins'], 'Common selector-scaffold source')\n",'',1),
        ("    need(b['policies']['0']['source_manifest_sha256']!=b['policies']['1']['source_manifest_sha256'],\n         'Distinct explicit compile-time policy manifests')\n",'',1),
        ('"{0:1,1:0,2:101,13:1,23:30}"','"{0:1,1:0,2:101,13:1,23:32}"',1),
        ('"bs=[1,0,0,0,H,H,1,H,H,H,3*H,H,isroot,isroot,30,H,0,0,2+6*H,0,3*H,1,H,1]"',
         '"bs=[1,0,0,0,H,H,1,H,H,H,3*H,H,isroot,isroot,32,H,0,0,2+6*H,0,3*H,1,H,1]"',1),
        ("([0,H,1,1,0,H,1,0] if expected_policy==0 else [1,H,1,1,K,C,0,0])","[2,H,1,0,H,0,0,0]",1),
        ('choices=(0,1)','choices=(2,)',1),
        ('PASS_LOCAL_CHO105_SELECTIVE_COLD_ENDPOINT_PENDING_OUTER_CUSTODY','PASS_LOCAL_CHO105_ORDINARY_COLD_ENDPOINT_PENDING_OUTER_CUSTODY',1),
        ('FAIL_LOCAL_CHO105_SELECTIVE_AUDIT','FAIL_LOCAL_CHO105_ORDINARY_AUDIT',1),
    ]:source=once(source,a,b,n)
    for n,oldpin in [('kernel.csl','7f8ba52706b16634df6ffb1e86b8ad35df7bbf5212ad69696443b99f85caa730'),
                     ('hypersparse_spmv/pe.csl','b3b7118dc0ea2881b327cff3c500dc634a2886a562af37c19ff56e0fa67a8471')]:
        source=once(source,oldpin,cm['sources'][n]['sha256'])
    oldpins="CANDIDATE_PINS = {\n    0: '41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',\n    1: 'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'}"
    source=once(source,oldpins,"CANDIDATE_PINS = {2: '844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344'}")
    source=once(source,'LOCAL ONLY ABI30 audit, derived from the frozen accepted ABI29 audit.',
        'LOCAL ONLY ABI32 ordinary audit, derived from frozen ABI30 and ABI29 audits.')
    compile(source,'ABI32-ordinary-terminal-auditor','exec')
    out=H/'audit-v1';out.mkdir()
    with (out/'audit_terminal.py').open('xb') as f:f.write(source.encode())
    record=dict(status='GENERATED_UNTESTED_ABI32_AUDITOR',parent_auditor=ident(raw),generated_auditor=ident(source.encode()),
        portable_contract=contract,mathematical_function_equivalence_test_pending=True,native_execution=False)
    with (out/'DERIVATION.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
if __name__=='__main__':main()
