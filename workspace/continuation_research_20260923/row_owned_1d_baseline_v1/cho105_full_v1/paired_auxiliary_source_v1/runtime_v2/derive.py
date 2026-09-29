"""Additive exact compiled-metadata correction. No SDK or network."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'runtime_v1'
PINS={'contract.py':'f85b793503a0a10d88dc77d48daa98627708be4fb35df49950d012b6475398c9','finalize.py':'b38ee48119365137b36fb4d30b0f4295591aaf657c8bb0e0a5692313903b51fc','prepare_fixture.py':'96782dae252e69b7efa465f0f6064dd2c795f3eb232531746bf6009b470f10e2','prepare_outer.py':'646a8e89170e5ec4c92916b53e4e4310943f2933afa9edad51bb811fe4f883e2','check_session.py':'b0eecc9bf2f7f6c578c0513517d7c30b43d0faeae93d3ac3c6cd13de404cdf7c','fixture-v1/manifest.json':'fc34154b0faf1fa3decd24e06db3be80e203a5b399a323ba9345f41d2e20893a','tests-v1/result.json':'0259440b4852ec0283b42a790bdc158c7ba3aa5cb1d1162cbe584b8c2d8d6715','outer-tests-v1/result.json':'88570814e9c50d701c6e09332dabfee558ae07b3d0391f44db70150829e438e4','fixture-v1/driver-inputs.npz':'3fbbfd38e277c2fe55a70cc48766c63b608ff0a5d429f5e87b7722fe54ce86fa','finalize_outer.py':'88de6700a8ecffef8e4b16e94ac1b70f399d0ebbb683b6d95ba860b29d76e1fe','test_outer.py':'e5be553ca6c8c04b55b0376379cda694b94226024894edf9627dedd2afe7a50f','driver.py':'3194b115dc5ad04ef7537f8c2ef3532516ddb428da1af2d417edcbc547f2b376','test_runtime.py':'f068238aa025b4936840ecb56819471b5758bbd18a6b7fb0abf24276e4701957','PROTOCOL.md':'13270dda5aae9b67d182ba61634e81f385c7c63d86c5714222435277ee94cff5'}
META={'params':{'nrows':'105','ncols':'105','pcols':'7','prows':'5','max_row_group_nnz':'196'},'colors':{}}
META_SHA='7659c35bb4c1a2dd19747be0a6f095d7a3b955329c8da13b95cfe4646b97d834'
def need(v,s):
    if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):need(s.count(a)==1,'Exact correction anchor '+a);return s.replace(a,b,1)
def original(n):
    b=(OLD/n).read_bytes();need(sha(b)==PINS[n],'Preserved v1 '+n);return b
def outputs():
    out={n:original(n) for n in PINS if n not in ('test_runtime.py','test_outer.py','PROTOCOL.md','tests-v1/result.json','outer-tests-v1/result.json')}
    s=out['driver.py'].decode();s=once(s,"c.need({k:int(v) for k,v in meta['params'].items()}==c.PARAMS,'Compiled geometry')","c.need(meta=="+repr(META)+",'Exact authenticated compiled geometry and SDK metadata')")
    out['driver.py']=s.encode()
    s=out['prepare_outer.py'].decode()
    for a,b in [("OUT=HERE.parent/'runtime_control_v1'","OUT=HERE.parent/'runtime_control_v2'"),("JOB='qeq-cho105-paired-auxiliary-runtime-v1-20260923'","JOB='qeq-cho105-paired-auxiliary-runtime-v2-20260923'"),("NAMESPACE='/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v1'","NAMESPACE='/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v2'"),("SCHEMA='cho105-paired-auxiliary-runtime-v1'","SCHEMA='cho105-paired-auxiliary-runtime-v2'"),("'test_runtime.py','test_outer.py','tests-v1/result.json','outer-tests-v1/result.json','PROTOCOL.md'","'test_integration.py','tests-v1/result.json','PROTOCOL.md'")]:s=once(s,a,b)
    anchor="m=parent();out.update(m.detached.qualification_paths())"
    s=once(s,anchor,"out.update({'preserved-v1-inner-tests':HERE.parent/'runtime_v1/tests-v1/result.json','preserved-v1-outer-tests':HERE.parent/'runtime_v1/outer-tests-v1/result.json'})\n    "+anchor)
    s=once(s,"'test_integration.py','tests-v1/result.json','PROTOCOL.md'","'test_integration.py','tests-v2/result.json','PROTOCOL.md'")
    s=once(s,"elf.inspect_build(COMPILED/'build',c.PARAMS,fabric_width=14,offset_x=4,offset_y=1)","elf.inspect_build(COMPILED/'build',"+repr(META['params'])+",fabric_width=14,offset_x=4,offset_y=1)")
    out['prepare_outer.py']=s.encode()
    out['finalize_outer.py']=once(out['finalize_outer.py'].decode(),"out=p.HERE.parent/'native-final-audit-v1'","out=p.HERE.parent/'native-final-audit-v2'").encode()
    return out
def generate():
    metadata=HERE.parent/'compile_control_v1/attempt-v1/retrieved/build/out.json';raw=metadata.read_bytes()
    need(sha(raw)==META_SHA and json.loads(raw)==META,'Actual authenticated metadata exact object')
    made=outputs();need(not any((HERE/n).exists() for n in made),'Exclusive additive source/fixture')
    for n,b in made.items():
        (HERE/n).parent.mkdir(parents=True,exist_ok=True)
        with (HERE/n).open('xb') as f:f.write(b)
    changes=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),b.decode().splitlines(True),fromfile='runtime_v1/'+n,tofile='runtime_v2/'+n)) for n,b in made.items() if n.endswith('.py') and b!=original(n))
    with (HERE/'changes.diff').open('x') as f:f.write(changes)
    result={'status':'PASS_LOCAL_ADDITIVE_SOURCE_ONLY','parent_files':PINS,'actual_compiled_metadata_sha256':META_SHA,'exact_compiled_metadata':META,'outputs':{n:sha(b) for n,b in made.items()},'driver_session_body_unchanged':True,'network_connections':0,'runtime_sessions':0}
    with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2)
    for n in PINS:original(n)
    print(json.dumps(result,indent=2))
if __name__=='__main__':generate()
