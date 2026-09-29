"""Additive host adapter rebind after the identifier-only component correction."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;PARENT=HERE.parent/'qualification_v2'
PINS={'prepare_outer.py':'650ee49802032e0a9334b385bc5b4a6a33f6c05f1b61ec53aa8daba1b3590575',
    'finalize_outer.py':'e0f1f68d488cdcc9418e889958569449eea8b1e17db7fe79277ffe1e57a85d62',
    'test_outer.py':'62650945529080ba62f82dbadb669c62a4aa80c737f457efeca057a47e256724'}
def need(v,s):
    if not v:raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact v3 outer anchor '+a);return s.replace(a,b,1)
def outputs():
    old={};made={}
    for n,pin in PINS.items():
        raw=(PARENT/n).read_bytes();need(ident(raw)['sha256']==pin,'Pinned v2 host adapter '+n);old[n]=raw;s=raw.decode()
        for a,b in [('compile_control_v2','compile_control_v3'),('runtime_control_v2','runtime_control_v3'),
            ('qeq-cho105-paired-operator-compile-v2-20260923','qeq-cho105-paired-operator-compile-v3-20260923'),
            ('qeq-cho105-paired-operator-20260923-compile-v2','qeq-cho105-paired-operator-20260923-compile-v3'),
            ('qeq-cho105-paired-operator-runtime-v2-20260923','qeq-cho105-paired-operator-runtime-v3-20260923'),
            ('qeq-cho105-paired-operator-20260923-runtime-v2','qeq-cho105-paired-operator-20260923-runtime-v3'),
            ('cho105-paired-operator-runtime-v2','cho105-paired-operator-runtime-v3'),('candidate-v1','candidate-v2')]:s=s.replace(a,b)
        if n=='prepare_outer.py':
            s=once(s,"FIXTURE=HERE.parent/'qualification/fixture-v1'","FIXTURE=HERE/'fixture-v1'")
            s=once(s,'e469dd3f9c816c7fbe80e3175a82b755113b7d8670b534024f895f28aac1ecbe','11e2221514f35ccc3af1f1d7575b0d1856afd31f828f1bc75d030cb87a51151a')
            s=once(s,"'CORE_CORRECTION.md'","'OUTER_CORRECTION.md'")
            s=once(s,"'compile-v2-tests':COMPILE_BASE/'tests-v3/result.json'","'compile-v3-tests':COMPILE_BASE/'tests-v1/result.json'")
        elif n=='test_outer.py':
            s=once(s,"self.assertEqual(p.FIXTURE,p.HERE.parent/'qualification/fixture-v1')","self.assertEqual(p.FIXTURE,p.HERE/'fixture-v1')")
            s=once(s,"self.assertFalse((p.HERE/'fixture-v1').exists())","self.assertTrue((p.HERE/'fixture-v1').is_dir())")
        made[n]=s.encode();compile(made[n],n,'exec')
    return made,old
def generate():
    made,old=outputs();need(not any((HERE/n).exists() for n in (*made,'outer-changes.diff')),'Fresh additive v3 host source')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(old[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='qualification_v2/'+n,tofile='qualification_v3/'+n)) for n,raw in made.items())
    with (HERE/'outer-changes.diff').open('x',encoding='utf-8') as f:f.write(diff)
    print(json.dumps(dict(status='PASS_IDENTIFIER_CORRECTED_HOST_ADAPTER_SOURCE_ONLY',files={n:ident(v) for n,v in made.items()},operational_controls_generated=False,network_connections=0),indent=2))
if __name__=='__main__':generate()
