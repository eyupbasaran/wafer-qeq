"""ABI32 one-policy transport contract; closed exact extension of ABI30."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
PIN='844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344'
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a));return s.replace(a,b)
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)
def main():
    parent=R/'continuation_research_20260928/selective_portable_v1';out=H/'portable-v1'
    assert not out.exists()
    originals={n:(parent/n).read_bytes() for n in ('contract.py','driver.py')}
    assert ident(originals['contract.py'])==dict(bytes=12347,sha256='19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f')
    assert ident(originals['driver.py'])==dict(bytes=8285,sha256='453ed959d48eec08f48c9d234c39bb11c80e01a701cb9272da1121f9a6988c53')
    contract=originals['contract.py'].decode()
    old="SOURCE_SHAS = {0: '41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33', 1: 'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'}"
    changes=[(old,"SOURCE_SHAS = {2: '"+PIN+"'}",1),
        ('ABI30 CHO105 transport/readback contract','ABI32 ordinary CHO105 transport/readback contract',1),
        ('cho105_abi30_policy_all_dynamic_full_static_initial_final_v1','cho105_abi32_ordinary_all_dynamic_full_static_initial_final_v1',1),
        ('PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY','PASS_CHO105_ORDINARY_READBACK_ABI32_ONLY',1),
        ("manifest['abi'] == 30","manifest['abi'] == 32",1),
        ('cho105-sdk-selective-compile-admission-v1','cho105-sdk-ordinary-compile-admission-v1',1),
        ("arm='sdk', abi=30","arm='sdk', abi=32",1),
        ('policy in (0, 1)','policy in (2,)',1)]
    for a,b,n in changes:contract=once(contract,a,b,n)
    driver=originals['driver.py'].decode()
    for a,b,n in [('ABI30','ABI32',3),('SELECTIVE','ORDINARY',2),('choices=(0, 1)','choices=(2,)',1)]:driver=once(driver,a,b,n)
    for name,source in [('contract.py',contract),('driver.py',driver)]:
        compile(source,name,'exec');write(out/name,source.encode())
    pins={n:ident((out/n).read_bytes()) for n in originals}
    freeze=dict(schema='cho105-ordinary-portable-freeze-v1',portable=pins,parent_portable={n:ident(b) for n,b in originals.items()},
        compiler_or_runtime_executed=False,numerical_oracle_packaged=False,
        change_scope='ABI/policy/source identity only; exact unchanged 85-read cold one-entry session and persistence checks',
        source_tests_pending=True,simulator_admission=False)
    write(out/'FREEZE.json',(json.dumps(freeze,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(freeze,indent=2))
if __name__=='__main__':main()
