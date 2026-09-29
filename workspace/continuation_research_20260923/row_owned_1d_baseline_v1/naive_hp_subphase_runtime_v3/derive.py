"""Final additive host source binding, with unchanged19-read scientific code."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'naive_hp_subphase_runtime_v2'
PINS={'driver.py':'b4f6533e2287631e9707bd98968199c7be349ff145b1d3f6e337d02299058a51',
 'contract.py':'1f13d670210483e384fe7a8061f2f09245a10acbf390cb56351a58e4005eb948',
 'check_session.py':'2125c6fe3120bc4a9664bb421e054b553b7b95755f9bb430847f67b0b30d832c',
 'audit.py':'94e296162ef39f4a63189fe6e916ee677ea9fadf91e9342c6e7c321af47b9230',
 'timestamps.py':'2d1de83d6a1a795fe71435a7a71c1dd28ab8b75e77ff6f7c2f20a914c829ff38',
 'prepare_outer.py':'4b758d8b00ebd039ff009695af1cb08d9050a0ee5bd9541b8577a3e9c5f53b2a',
 'finalize_outer.py':'d018ba410ce5ceee9a7397a1d395b4094517019e83fe29bc82d299de7f592c2e'}
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def original(n):
    raw=(BASE/n).read_bytes();need(ident(raw)['sha256']==PINS[n],'Frozen v2 '+n);return raw
def once(s,a,b):need(s.count(a)==1,'Unique final binding '+a[:80]);return s.replace(a,b,1)
def outputs():
    out={}
    for n in PINS:
        s=original(n).decode()
        if n=='prepare_outer.py':
            for a,b in [('naive_hp_subphase_compile_v2','naive_hp_subphase_compile_v3'),
                ('qeq-naive-hp-subphase-compile-v2-20260923','qeq-naive-hp-subphase-compile-v3-20260923'),
                ('/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v2','/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v3'),
                ('naive_hp_subphase_runtime_control_v2','naive_hp_subphase_runtime_control_v3'),
                ('qeq-naive-hp-subphase-runtime-v2-20260923','qeq-naive-hp-subphase-runtime-v3-20260923'),
                ('/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v2','/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v3'),
                ("SCHEMA='naive-hp-subphase-runtime-v2'","SCHEMA='naive-hp-subphase-runtime-v3'"),
                ('tests-v2/result.json','tests-v1/result.json'),('outer-tests-v2/result.json','outer-tests-v1/result.json')]:s=s.replace(a,b)
            s=once(s,"'finalize_outer.py','test_runtime.py','test_outer.py','READINESS.md','tests-v1/result.json','outer-tests-v1/result.json')",
                "'finalize_outer.py','test_runtime.py','test_outer.py','test_integration.py','READINESS.md','tests-v1/result.json','outer-tests-v1/result.json','integration-tests-v1/result.json')")
            s=once(s,"    for n in ('tests-v1/result.json','outer-tests-v1/result.json'):",
                "    qp['mock-Linux-helper']=BASE/'cho105_full_v1/runtime_tools/mock_remote_preflight.py'\n"
                "    qp['preserved-v2-integration-test']=BASE/'naive_hp_subphase_runtime_v2/test_integration.py'\n"
                "    qp['preserved-v2-integration-capture']=BASE/'naive_hp_subphase_runtime_v2/integration-tests-v2/result.json'\n"
                "    qp.update({'preserved-v2-'+n:BASE/'naive_hp_subphase_runtime_v2'/n for n in ('test_runtime.py','test_outer.py')})\n"
                "    for n in ('tests-v1/result.json','outer-tests-v1/result.json','integration-tests-v1/result.json'):")
        elif n=='finalize_outer.py':s=once(s,'naive-hp-subphase-final-audit-v2','naive-hp-subphase-final-audit-v3')
        compile(s,n,'exec');out[n]=s.encode()
    return out
def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','changes.diff')),'Fresh source-only generation')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),raw.decode().splitlines(True),fromfile='v2/'+n,tofile='v3/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY_FINAL_BINDING',outputs={n:ident(raw) for n,raw in made.items()},
        unchanged_scientific_files=['driver.py','contract.py','check_session.py','audit.py','timestamps.py'],
        runtime_seconds=2400,operational_controls_generated=False,network_connections=0),f,indent=2)
if __name__=='__main__':generate()
