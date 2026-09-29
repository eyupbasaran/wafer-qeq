"""Additive fix for both remote ELF parameter arguments; no native execution."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'runtime_v2'
FREEZE_SHA='72c3520c8d81fb926f0859678a0709098c39e3e8a6556dd5260b17b807effbf6'
PARAMS={'nrows':'105','ncols':'105','pcols':'7','prows':'5','max_row_group_nnz':'196'}
NAMES=('contract.py','driver.py','check_session.py','prepare_fixture.py','finalize.py','prepare_outer.py','finalize_outer.py','fixture-v1/manifest.json','fixture-v1/driver-inputs.npz')
def need(v,s):
    if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def original(n):
    b=(OLD/'FINAL_SOURCE_FREEZE.json').read_bytes();need(identity(b)['sha256']==FREEZE_SHA,'Pinned preserved v2 freeze')
    rec=json.loads(b);raw=(OLD/n).read_bytes();need(identity(raw)==rec['final_sources'][n],'Frozen v2 '+n);return raw
def once(s,a,b):need(s.count(a)==1,'Exact v3 anchor '+a);return s.replace(a,b,1)
def outputs():
    out={n:original(n) for n in NAMES};s=out['prepare_outer.py'].decode()
    for a,b in [("OUT=HERE.parent/'runtime_control_v2'","OUT=HERE.parent/'runtime_control_v3'"),
        ('qeq-cho105-paired-auxiliary-runtime-v2-20260923','qeq-cho105-paired-auxiliary-runtime-v3-20260923'),
        ('/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v2','/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v3'),
        ("SCHEMA='cho105-paired-auxiliary-runtime-v2'","SCHEMA='cho105-paired-auxiliary-runtime-v3'"),
        ("'test_integration.py','tests-v2/result.json','PROTOCOL.md'","'test_actual.py','real_remote_main.py','tests-v2/result.json','PROTOCOL.md'")]:s=once(s,a,b)
    anchor="need(remote.count('os.getuid() == 1000')==1 and 'os.getuid() == 35' not in remote,'UID1000 separate from35 PEs')"
    addition="remote=m.replace(remote,\"elf.inspect_build(ROOT/'build', PARAMS, fabric_width=14, offset_x=4, offset_y=1)\",\"elf.inspect_build(ROOT/'build', "+repr(PARAMS)+", fabric_width=14, offset_x=4, offset_y=1)\")\n    "
    addition+="remote=m.replace(remote,\"elf.recheck(ROOT/'build', memory, PARAMS)\",\"elf.recheck(ROOT/'build', memory, "+repr(PARAMS)+")\")\n    "
    s=once(s,anchor,addition+anchor)
    s=once(s,"m=parent();out.update(m.detached.qualification_paths())","out.update({'preserved-v2-freeze':HERE.parent/'runtime_v2/FINAL_SOURCE_FREEZE.json','preserved-v2-tests':HERE.parent/'runtime_v2/tests-v2/result.json'})\n    m=parent();out.update(m.detached.qualification_paths())")
    out['prepare_outer.py']=s.encode();out['finalize_outer.py']=once(out['finalize_outer.py'].decode(),"out=p.HERE.parent/'native-final-audit-v2'","out=p.HERE.parent/'native-final-audit-v3'").encode()
    for n,b in out.items():
        if n.endswith('.py'):compile(b,n,'exec')
    return out
def generate():
    out=outputs();need(not any((HERE/n).exists() for n in out),'Exclusive v3 sources and fixture')
    for n,b in out.items():
        (HERE/n).parent.mkdir(parents=True,exist_ok=True)
        with (HERE/n).open('xb') as f:f.write(b)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),b.decode().splitlines(True),fromfile='runtime_v2/'+n,tofile='runtime_v3/'+n)) for n,b in out.items() if n.endswith('.py') and b!=original(n))
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    result=dict(status='PASS_LOCAL_V3_SOURCE_ONLY',parent_final_freeze_sha256=FREEZE_SHA,remote_ELF_argument_corrections=2,compiled_params=PARAMS,
        outputs={n:identity(b) for n,b in out.items()},SDK_driver_unchanged=out['driver.py']==original('driver.py'),network_connections=0,runtime_sessions=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':generate()
