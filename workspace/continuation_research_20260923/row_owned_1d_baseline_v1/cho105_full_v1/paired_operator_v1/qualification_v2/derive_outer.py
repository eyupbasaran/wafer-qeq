"""Additive v2 host adapters; no operational controls or input generation."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'qualification'
PINS={'prepare_outer.py':'3f26dcbe671a71144bab36a98e6a316dc713c62c6268819e2342ab809009f249',
    'finalize_outer.py':'a9e69149add95621dd6235d5dbf1234f955420f63c879e0fe8cc2e8ae2648255',
    'test_outer.py':'e584d1e772533574437fbe6d2f745d92ae152dd3adb5b276c519a32219118c49'}
def need(v,s):
    if not v:raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact outer anchor '+a);return s.replace(a,b,1)
def outputs():
    old={}
    for n,pin in PINS.items():
        raw=(PARENT/n).read_bytes();need(identity(raw)['sha256']==pin,'Pinned preserved outer '+n);old[n]=raw
    out={}
    for n,raw in old.items():
        s=raw.decode()
        for a,b in [('compile_control_v1','compile_control_v2'),('runtime_control_v1','runtime_control_v2'),
            ('qeq-cho105-paired-operator-compile-v1-20260923','qeq-cho105-paired-operator-compile-v2-20260923'),
            ('qeq-cho105-paired-operator-20260923-compile-v1','qeq-cho105-paired-operator-20260923-compile-v2'),
            ('qeq-cho105-paired-operator-runtime-v1-20260923','qeq-cho105-paired-operator-runtime-v2-20260923'),
            ('qeq-cho105-paired-operator-20260923-runtime-v1','qeq-cho105-paired-operator-20260923-runtime-v2'),
            ('cho105-paired-operator-runtime-v1','cho105-paired-operator-runtime-v2')]:s=s.replace(a,b)
        if n=='prepare_outer.py':
            s=once(s,"OUT=HERE.parent/'runtime_control_v2'","FIXTURE=HERE.parent/'qualification/fixture-v1'\nFIXTURE_SHA='e469dd3f9c816c7fbe80e3175a82b755113b7d8670b534024f895f28aac1ecbe'\nOUT=HERE.parent/'runtime_control_v2'")
            s=s.replace("HERE/'fixture-v1'","FIXTURE").replace("HERE/'fixture-v1/manifest.json'","FIXTURE/'manifest.json'").replace("HERE/'fixture-v1/driver-inputs.npz'","FIXTURE/'driver-inputs.npz'")
            s=once(s,"    need(not OUT.exists(),'Fresh component runtime controls');m=parent();b=bounds();admission=compile_gate(receipt)","    need(not OUT.exists(),'Fresh component runtime controls');need(fixture_sha==FIXTURE_SHA,'Exact preserved input-only fixture');m=parent();b=bounds();admission=compile_gate(receipt)")
            s=once(s,"'tests-v3/result.json','outer-tests-v3/result.json','PLAN.md','CORE_SOURCE_FREEZE.json'","'core-tests-v1/result.json','outer-tests-v1/result.json','PLAN.md','CORE_SOURCE_FREEZE.json',\n        'derive_core.py','test_correction.py','CORE_CORRECTION.md','derive_outer.py','outer-changes.diff'")
            s=once(s,"'mock-main-helper':PARENT.parent.parent/'mock_remote_preflight.py'","'mock-main-helper':PARENT.parent.parent/'mock_remote_preflight.py',\n        'compile-v2-tests':COMPILE_BASE/'tests-v3/result.json',\n        'preserved-input-manifest':FIXTURE/'manifest.json',\n        'preserved-outer-freeze':HERE.parent/'qualification/OUTER_SOURCE_FREEZE.json'")
        elif n=='finalize_outer.py':s=once(s,"p.HERE/'fixture-v1'","p.FIXTURE")
        else:
            s=once(s,"p.prepare('a'*64,'b'*64)","p.prepare('a'*64,p.FIXTURE_SHA)")
            anchor='    def test_finalizer_failure_exit_status(self):'
            s=once(s,anchor,'''    def test_corrected_core_and_preserved_fixture(self):
        self.assertEqual(p.c.H_TERMINAL_PHASE,5)
        self.assertIs(p.driver.c,p.c)
        self.assertIs(f.c,p.c)
        self.assertEqual(p.COMPILE_BASE,p.HERE.parent/'compile_control_v2')
        self.assertEqual(p.OUT,p.HERE.parent/'runtime_control_v2')
        self.assertEqual(p.FIXTURE,p.HERE.parent/'qualification/fixture-v1')
        self.assertEqual(p.identity((p.FIXTURE/'manifest.json').read_bytes())['sha256'],p.FIXTURE_SHA)
        fixture,meta=p.c.load_fixture(p.FIXTURE,p.FIXTURE_SHA)
        self.assertEqual(meta['archive']['sha256'],'803f7f9da710d1b7a9d6ea2b1a50084598f6f3894dd12a8753aed1bd19ae31a0')
        self.assertFalse((p.HERE/'fixture-v1').exists())
        out,scope,files=synthetic()
        self.assertEqual(files['contract.py'],(p.HERE/'contract.py').read_bytes())
        self.assertIn(b'H_TERMINAL_PHASE=5',files['contract.py'])
        scope['validate_provenance'](files)
'''+anchor)
        out[n]=s.encode();compile(out[n],n,'exec')
    return out,old
def generate():
    out,old=outputs();need(not any((HERE/n).exists() for n in (*out,'outer-changes.diff')),'Fresh additive v2 outer source')
    for n,raw in out.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(old[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='qualification/'+n,tofile='qualification_v2/'+n)) for n,raw in out.items())
    with (HERE/'outer-changes.diff').open('x',encoding='utf-8') as f:f.write(diff)
    print(json.dumps(dict(status='PASS_ADDITIVE_V2_HOST_ADAPTER_SOURCE_ONLY',files={n:identity(v) for n,v in out.items()},controls_generated=False,fixture_recomputed=False,network_connections=0),indent=2))
if __name__=='__main__':generate()
