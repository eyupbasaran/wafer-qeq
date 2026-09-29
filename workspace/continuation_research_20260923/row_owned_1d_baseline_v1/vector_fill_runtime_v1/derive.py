"""Pinned profile-v3 derivative; no operational preparation or native invocation."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'naive_hp_subphase_runtime_v3'
PINS={'driver.py':'b4f6533e2287631e9707bd98968199c7be349ff145b1d3f6e337d02299058a51',
 'contract.py':'1f13d670210483e384fe7a8061f2f09245a10acbf390cb56351a58e4005eb948',
 'check_session.py':'2125c6fe3120bc4a9664bb421e054b553b7b95755f9bb430847f67b0b30d832c',
 'audit.py':'94e296162ef39f4a63189fe6e916ee677ea9fadf91e9342c6e7c321af47b9230',
 'timestamps.py':'2d1de83d6a1a795fe71435a7a71c1dd28ab8b75e77ff6f7c2f20a914c829ff38',
 'prepare_outer.py':'8ef84f79e68eecd3be1ba5eca388b924cb7962eecba695f785afbf5ed2dcf5ca',
 'finalize_outer.py':'2ed12d53022deec9ed850efc4e5e590d8b7fb93c4d9f9f9762895959d54ff7ea'}
OLD_CANDIDATE='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
CANDIDATE='c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd'
def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def original(n):
    raw=(BASE/n).read_bytes();need(identity(raw)['sha256']==PINS[n],'Exact profile-v3 '+n);return raw
def once(s,a,b):need(s.count(a)==1,'Unique vector-fill anchor '+a[:60]);return s.replace(a,b,1)
def outputs():
    made={}
    for n in PINS:
        s=original(n).decode()
        if n=='contract.py':s=once(s,OLD_CANDIDATE,CANDIDATE)
        if n=='driver.py':
            s=once(s,'row-owned1d-naive-hp-subphase-operator-source-v1','row-owned1d-vector-fill-profile-operator-source-v1')
            s=once(s,'PASS_COMPILED_NAIVE_HP_SUBPHASE_OPERATOR','PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR')
        if n=='prepare_outer.py':
            for a,b in [('naive_hp_subphase_runtime_control_v3','vector_fill_runtime_control_v1'),
                ('naive_hp_subphase_compile_v3','vector_fill_compile_v1'),
                ('naive_hp_subphase_source_v1','vector_fill_source_v1'),
                ('qeq-naive-hp-subphase-compile-v3-20260923','qeq-vector-fill-profile-compile-v1-20260923'),
                ('/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v3','/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v1'),
                ('PASS_COMPILED_NAIVE_HP_SUBPHASE_OPERATOR','PASS_COMPILED_VECTOR_FILL_PROFILE_OPERATOR'),
                ('qeq-naive-hp-subphase-runtime-v3-20260923','qeq-vector-fill-profile-runtime-v1-20260923'),
                ('/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v3','/home/ubuntu/qeq-vector-fill-profile-20260923-runtime-v1'),
                ("SCHEMA='naive-hp-subphase-runtime-v3'","SCHEMA='vector-fill-profile-runtime-v1'"),
                ("STATUS='PASS_NAIVE_HP_SUBPHASE_READBACK_ONLY'","STATUS='PASS_VECTOR_FILL_PROFILE_READBACK_ONLY'"),
                ('PASS_LOCAL_NAIVE_HP_PROFILE_RUNTIME_PREPARATION_ONLY','PASS_LOCAL_VECTOR_FILL_PROFILE_RUNTIME_PREPARATION_ONLY')]:
                need(a in s,'Present runtime identity '+a);s=s.replace(a,b)
            s=once(s,"'finalize_outer.py','test_runtime.py'","'finalize_outer.py','test_derivation.py','test_runtime.py'")
            s=once(s,"    qp['mock-Linux-helper']", "    qp['preserved-profile-v3-deriver']=BASE/'naive_hp_subphase_runtime_v3/derive.py'\n    qp['mock-Linux-helper']")
        if n=='finalize_outer.py':
            for a,b in [('naive-hp-subphase-final-audit-v3','vector-fill-profile-final-audit-v1'),
                ('PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC','PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC'),
                ('FAIL_NATIVE_NAIVE_HP_ARITHMETIC_EQUIVALENCE','FAIL_NATIVE_VECTOR_FILL_ARITHMETIC_EQUIVALENCE'),
                ('FAIL_NAIVE_HP_PROFILE_EVIDENCE_JOIN','FAIL_VECTOR_FILL_PROFILE_EVIDENCE_JOIN')]:s=s.replace(a,b)
            s=once(s,'compiler_invocations=0,new_runtime_sessions=0,network_connections=0)',
                'compiler_invocations=0,new_runtime_sessions=0,network_connections=0,\n        whole_operation_decision_threshold=.20,matched_performance_comparison_completed=False)')
        compile(s,n,'exec');made[n]=s.encode()
    return made
def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','changes.diff')),'Exclusive source-only runtime derivative')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),v.decode().splitlines(True),fromfile='profile-v3/'+n,tofile='vector-fill/'+n)) for n,v in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY_VECTOR_FILL_RUNTIME_DERIVATION',
        candidate_manifest_sha256=CANDIDATE,outputs={n:identity(v) for n,v in made.items()},
        unchanged_scientific_files=['check_session.py','audit.py','timestamps.py'],runtime_seconds=2400,
        operational_controls_generated=False,network_connections=0),f,indent=2)
if __name__=='__main__':generate()
