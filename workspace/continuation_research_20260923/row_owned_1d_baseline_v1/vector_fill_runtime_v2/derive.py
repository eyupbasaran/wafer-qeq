"""Additive source-only rebind to fresh vector-fill compile/runtime v2."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'vector_fill_runtime_v1'
PINS={'driver.py':'7b1078f6fb09b95876301c15f132d9e5de35091e8428b4f9431cb6bbd4c7465d',
 'contract.py':'dfbc4b21e9086882625201fcffac6c591816fb765f710c3fde929c9fdfc1a851',
 'check_session.py':'2125c6fe3120bc4a9664bb421e054b553b7b95755f9bb430847f67b0b30d832c',
 'audit.py':'94e296162ef39f4a63189fe6e916ee677ea9fadf91e9342c6e7c321af47b9230',
 'timestamps.py':'2d1de83d6a1a795fe71435a7a71c1dd28ab8b75e77ff6f7c2f20a914c829ff38',
 'prepare_outer.py':'d0a2d327853cc6c8bad55373136c76c940cbee035b8f8c7b267469071fb14382',
 'finalize_outer.py':'3812c62692a1da2b7e0d7ff2c006b3f6e96173113a0639becfc9fbefeeadbde8',
 'test_runtime.py':'23fab612aa227b9abd0c0b1bfcd1ab5bedbcaf4c4212385b003d7571e1ccf457',
 'test_outer.py':'3bd3629a9109061716fffb62ffbcb3062db84b8cf706b08f4f6e6fc5a97c2bb6',
 'test_integration.py':'a49024df29644b71243790113379ecb2bfa950e81be117cd6f2fc753d3dfc6c6',
 'compare_saved.py':'ae6187f0055b533569425c2d3e471527b02336511a9ab56553f2a386a58b41ae',
 'test_compare_saved.py':'8ad4f27685226d82975cdb094089d9a89a1886f6b1c098387775e7ea181b782d'}
UNCHANGED=('driver.py','contract.py','check_session.py','audit.py','timestamps.py','test_runtime.py','test_compare_saved.py')

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def original(n):
    raw=(BASE/n).read_bytes();need(identity(raw)['sha256']==PINS[n],'Pinned vector-fill v1 '+n);return raw

def outputs():
    made={}
    for n in PINS:
        s=original(n).decode()
        if n in ('prepare_outer.py','test_outer.py'):
            for old,new in [('vector_fill_compile_v1','vector_fill_compile_v2'),
                ('qeq-vector-fill-profile-compile-v1-20260923','qeq-vector-fill-profile-compile-v2-20260923'),
                ('qeq-vector-fill-profile-20260923-compile-v1','qeq-vector-fill-profile-20260923-compile-v2')]:s=s.replace(old,new)
        if n in ('prepare_outer.py','compare_saved.py'):
            for old,new in [('vector_fill_runtime_control_v1','vector_fill_runtime_control_v2'),
                ('qeq-vector-fill-profile-runtime-v1-20260923','qeq-vector-fill-profile-runtime-v2-20260923'),
                ('qeq-vector-fill-profile-20260923-runtime-v1','qeq-vector-fill-profile-20260923-runtime-v2'),
                ("SCHEMA='vector-fill-profile-runtime-v1'","SCHEMA='vector-fill-profile-runtime-v2'")]:s=s.replace(old,new)
        if n in ('finalize_outer.py','compare_saved.py'):s=s.replace('vector-fill-profile-final-audit-v1','vector-fill-profile-final-audit-v2')
        if n=='prepare_outer.py':
            anchor="    qp['preserved-profile-v3-deriver']"
            need(s.count(anchor)==1,'One qualification insertion')
            s=s.replace(anchor,"    qp['preserved-vector-v1-runtime-deriver']=BASE/'vector_fill_runtime_v1/derive.py'\n"+anchor)
        if n=='prepare_outer.py':
            s=s.replace('integration-tests-v1/result.json','integration-tests-v2/result.json')
        if n=='test_integration.py':
            old="exec(compile(raw,str(P),'exec'),globals())"
            replacement='''s=raw.decode()
old="""            self.assertFalse(p.COMPILE_BASE.joinpath('preparation.json').exists())
            with self.assertRaises(FileNotFoundError) as failure:p.compile_gate('a'*64)
            self.assertEqual(Path(failure.exception.filename),p.COMPILE_BASE/'preparation.json')"""
new="""            absent=p.BASE/'__synthetic_missing_vector_compile__'
            self.assertFalse(absent.exists())
            with mock.patch.object(p,'COMPILE_BASE',absent),mock.patch.object(p,'COMPILED',absent/'attempt-v1/retrieved'):
                with self.assertRaises(FileNotFoundError) as failure:p.compile_gate('a'*64)
            self.assertEqual(Path(failure.exception.filename),absent/'preparation.json')"""
assert s.count(old)==1
exec(compile(s.replace(old,new),str(P)+'#queue-independent-test','exec'),globals())'''
            need(s.count(old)==1,'One integration-test harness entry')
            s=s.replace(old,replacement)
        compile(s,n,'exec');made[n]=s.encode()
        if n in UNCHANGED:need(made[n]==original(n),'Scientific/readback source unchanged '+n)
    return made

def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','changes.diff')),'Exclusive new runtime source files')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),raw.decode().splitlines(True),fromfile='runtime-v1/'+n,tofile='runtime-v2/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY_VECTOR_FILL_RUNTIME_V2_REBIND',
        inputs=PINS,outputs={n:identity(raw) for n,raw in made.items()},unchanged_files=UNCHANGED,
        actual_compile_receipt_required=True,operational_controls_generated=False,network_connections=0),f,indent=2)

if __name__=='__main__':generate()
