"""ABI32 portable tests using the preserved fake SDK only; never native evidence."""
import ast,copy,hashlib,importlib.util,json,sys,types,unittest
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent;P=H/'portable-v1'
sys.path.insert(0,str(P))
import contract as c
import driver as d

def load_inherited():
    path=R/'continuation_research_20260928/selective_portable_v1/test_portable.py'
    # The inherited source is part of the preserved portable freeze.
    freeze=json.loads((path.parent/'FREEZE.json').read_bytes())
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='96040c7a1188187f402cec8c24c0d678c11289a570eaed39082e97ee42767972'
    source=raw.decode().split('class AllCompPortableTests',1)[0]
    begin=source.index('HERE = Path(__file__)');end=source.index('\n\n\nclass FakeTypes:',begin)
    source=source[:begin]+"HERE=Path(PORTABLE_PATH)\nCANDIDATES={2:Path(CANDIDATE_PATH)}"+source[end:]
    assert source.count('    policy = 1')==1;source=source.replace('    policy = 1','    policy = 2')
    assert source.count("self.memory['pilot_status'][:,:,23] = 30")==1
    source=source.replace("self.memory['pilot_status'][:,:,23] = 30","self.memory['pilot_status'][:,:,23] = 32")
    source=source.replace('FAIL_CHO105_SELECTIVE_SESSION_ABI30','FAIL_CHO105_ORDINARY_SESSION_ABI32')
    source=source.replace("self.assertRaisesRegex(ValueError, 'Exact candidate manifest')","self.assertRaisesRegex(ValueError, 'Explicit compile-time accumulation policy')")
    m=types.ModuleType('ordinary_inherited_portable_tests');m.__file__=str(Path(__file__).resolve())
    m.__dict__.update(PORTABLE_PATH=str(P),CANDIDATE_PATH=str(H/'candidate-v1'))
    exec(compile(source,str(path)+'::ABI32-fake-tests','exec'),m.__dict__)
    return m

class InterfaceTests(unittest.TestCase):
    def test_only_explicit_integer_policy_two(self):
        self.assertEqual(c.source_sha(2),'844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344')
        for value in (0,1,3,-1,True,False,'2',None,2.0):
            with self.assertRaises(ValueError):c.source_sha(value)
    def test_cold_census_zero_required(self):
        z={'initial_'+n:c.np.zeros((c.H,c.W,size),dtype='<'+kind) for n,(size,kind) in c.DYNAMIC.items()}
        c.check_cold(z);z['initial_arith_status'][6,4,7]=1
        with self.assertRaisesRegex(ValueError,'arith_status'):c.check_cold(z)
    def test_data_paths_AST_unchanged(self):
        parent=R/'continuation_research_20260928/selective_portable_v1/contract.py'
        def functions(path):return {n.name:n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef)}
        before=functions(parent);after=functions(P/'contract.py')
        for name in ('static_arrays','plan','decode','check_static','check_cold','check_capture','arrays','regular','closed_json','safe_name','read'):
            self.assertEqual(ast.dump(before[name]),ast.dump(after[name]),name)
        self.assertEqual(len(c.plan()),85);self.assertEqual(sum(35*r['extent'] for r in c.plan()),66080)
    def test_portable_freeze(self):
        freeze=json.loads((P/'FREEZE.json').read_bytes())
        for name,pin in freeze['portable'].items():self.assertEqual(c.identity((P/name).read_bytes()),pin)
        self.assertFalse(freeze['simulator_admission'])

def main():
    out=H/'portable-tests-v2';out.mkdir()
    inherited=load_inherited();suite=unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(inherited.PortableTests))
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(InterfaceTests))
    with (out/'tests.txt').open('x',encoding='utf8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    evidence=dict(status='PASS_ABI32_PORTABLE_SYNTHETIC_TESTS' if result.wasSuccessful() else 'FAIL_ABI32_PORTABLE_SYNTHETIC_TESTS',
        tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),native_execution=False,
        test_source=c.identity(Path(__file__).read_bytes()),
        network_used=False,synthetic_outputs_not_native_evidence=True,
        inherited_test_sha256=hashlib.sha256((R/'continuation_research_20260928/selective_portable_v1/test_portable.py').read_bytes()).hexdigest())
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(evidence,f,indent=2)
    print(json.dumps(evidence));return 0 if result.wasSuccessful() else 2
if __name__=='__main__':raise SystemExit(main())
