"""Additive local path correction; no compilation, SDK, transport, or science."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={5:{'prepare_outer.py':'5224508274a9255f5b393871079499dc8ff36e29f908bf79b2ec113e3af19f32','finalize_outer.py':'766271658424efc1086e040bd9bcb37aed3e0c66ada4b6cc8832d6ceafcebe53'},6:{'prepare_outer.py':'17d55c51904d44ff714ce587c6a7d9696cf66df40a67f407c23bfb1edfc20140','finalize_outer.py':'56bae85f5b8b3df4bb78e30802b892c8a91d5c6e059e87617c9ed6876bf2b1b2'}}
def need(x,label):
    if not x:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact correction anchor '+a[:80]);return s.replace(a,b,1)
FIX="""    result=detached.adapt_sources({n:text.encode() for n,text in out.items()})
    s=result['launch_once.py'].decode()
    s=replace(s,'WORKSPACE=HERE.parents[2]','WORKSPACE=HERE.parents[3]')
    s=replace(s,\"COMPILE=HERE.parent/'full-compile-v2'\",\"COMPILE=HERE.parent/'compile_tools/abi\"+str(ABI)+\"'\")
    s=replace(s,\"CANDIDATE=HERE.parent/'candidate-full-v1'\",\"CANDIDATE=HERE.parent/'source_tools/candidate-abi\"+str(ABI)+\"-v1'\")
    result['launch_once.py']=s.encode()
    s=result['acknowledge_once.py'].decode()
    s=replace(s,\"TRANSPORT = HERE.parents[2] /\",\"TRANSPORT = HERE.parents[3] /\")
    result['acknowledge_once.py']=s.encode()
    s=result['collector.py'].decode()
    s=replace(s,\"Path(__file__).resolve().parents[3]/'strict_full_progress_compile_v1/collector.py'\",\"Path(__file__).resolve().parents[2]/'strict_full_progress_compile_v1/collector.py'\")
    result['collector.py']=s.encode()
    for n,raw in result.items():compile(raw,n,'exec')
    return result"""
def outputs(abi):
    need(abi in PINS,'Fixed CHO ABI');folder=HERE/f'abi{abi}';old={}
    for n,pin in PINS[abi].items():
        raw=(folder/n).read_bytes();need(identity(raw)['sha256']==pin,'Preserved v1 '+n);old[n]=raw.decode()
    s=old['prepare_outer.py']
    for a,b in [(f"'runtime_control_abi{abi}_v1'",f"'runtime_control_abi{abi}_v2'"),(f"'qeq-cho105-abi{abi}-full-runtime-v1-20260923'",f"'qeq-cho105-abi{abi}-full-runtime-v2-20260923'"),(f"'/home/ubuntu/qeq-cho105-abi{abi}-full-20260923-runtime-v1'",f"'/home/ubuntu/qeq-cho105-abi{abi}-full-20260923-runtime-v2'"),(f"SCHEMA='cho105-abi{abi}-full-runtime-v1'",f"SCHEMA='cho105-abi{abi}-full-runtime-v2'")]:s=once(s,a,b)
    s=once(s,"    return detached.adapt_sources({n:text.encode() for n,text in out.items()})",FIX)
    # The detached lifecycle schema must match the new envelope; arithmetic is untouched.
    s=once(s,"    s=result['collector.py'].decode()",f"    result['lifecycle.py']=result['lifecycle.py'].replace(b'cho105-abi{abi}-full-runtime-v1',b'cho105-abi{abi}-full-runtime-v2')\n    s=result['collector.py'].decode()")
    s=once(s,"names=('prepare_outer.py','finalize_outer.py',","names=('prepare_outer_v2.py','finalize_outer_v2.py',")
    s=once(s,"    for n in TEMPLATE_PINS:qp", "    qp.update({'cho-v2-path-correction':HERE.parent/'correct_outer_v2.py',\n        'cho-v2-path-test-source':HERE.parent/'test_outer_v2.py',\n        'cho-v2-path-regression-tests':HERE.parent/'outer-v2-tests-v2/result.json'})\n    for n in TEMPLATE_PINS:qp")
    f=once(old['finalize_outer.py'],'import prepare_outer as p','import prepare_outer_v2 as p')
    f=once(f,f"'abi{abi}-native-final-audit-v1'",f"'abi{abi}-native-final-audit-v2'")
    made={'prepare_outer_v2.py':s.encode(),'finalize_outer_v2.py':f.encode()}
    for n,raw in made.items():compile(raw,n,'exec')
    return made
def generate():
    made={abi:outputs(abi) for abi in (5,6)}
    for abi,files in made.items():
        for n in files:need(not(HERE/f'abi{abi}'/n).exists(),'Exclusive additive source '+n)
    diff=[]
    for abi,files in made.items():
        for n,raw in files.items():
            with(HERE/f'abi{abi}'/n).open('xb') as f:f.write(raw)
            parent=n.replace('_v2.py','.py')
            diff.extend(difflib.unified_diff((HERE/f'abi{abi}'/parent).read_text().splitlines(True),raw.decode().splitlines(True),fromfile=f'abi{abi}/{parent}',tofile=f'abi{abi}/{n}'))
    with(HERE/'outer-v2-changes.diff').open('x') as f:f.write(''.join(diff))
    report=dict(status='PASS_ADDITIVE_LOCAL_PATH_CORRECTION_SOURCE_ONLY',files={f'abi{abi}/{n}':identity(raw) for abi,files in made.items() for n,raw in files.items()},compiler_calls=0,network_connections=0,runtime_sessions=0)
    with(HERE/'outer-v2-source.json').open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
if __name__=='__main__':generate()
