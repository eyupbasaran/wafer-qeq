"""Predecessor-only source correction tests; no transport or operations."""
import ast,hashlib,importlib.util,json,sys,unittest
from pathlib import Path
from unittest import mock
HERE=Path(__file__).resolve().parent
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_preserved_snapshot_and_two_file_delta(self):
        old=HERE/'abi6-before-runtime-v2-rebind';record=json.loads((old/'snapshot-manifest.json').read_bytes())
        changed=[]
        for n,pin in record['files'].items():
            raw=(old/n).read_bytes();self.assertEqual(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),pin)
            if raw!=(HERE/'abi6'/n).read_bytes():changed.append(n)
        self.assertEqual(sorted(changed),['control.py','derive.py'])
    def test_exact_prior_and_stable_compiler_identity(self):
        d=load(HERE/'abi6/derive.py','cho_abi6_rebound');c=d.m.config(6)
        self.assertEqual(c['prior'][:3],(HERE.parent/'runtime_control_abi5_v2','qeq-cho105-abi5-full-runtime-v2-20260923','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v2'))
        self.assertEqual(c['job'],'qeq-cho105-abi6-full-compile-v1-20260923')
        self.assertEqual(c['namespace'],'/home/ubuntu/qeq-cho105-abi6-full-20260923-compile-v1')
        self.assertEqual(c['output'],HERE/'abi6')
        with self.assertRaises(ValueError):d.m.config(5)
        before=(HERE/'abi6-before-runtime-v2-rebind/control.py').read_text();after=(HERE/'abi6/control.py').read_text()
        expected=before.replace('qeq-cho105-abi5-full-runtime-v1-20260923','qeq-cho105-abi5-full-runtime-v2-20260923').replace('/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v1','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v2').replace("('tests-v1/result.json','candidate-source-tests','candidate-prepare-tests')","('tests-v1/result.json','candidate-source-tests','candidate-prepare-tests','abi6-predecessor-correction-test-result')")
        self.assertEqual(after,expected)
        self.assertEqual(hashlib.sha256((HERE/'derive.py').read_bytes()).hexdigest(),'cec553583f5c0550fb363ccf05c0cf674a86d4cbc5324e09bbaf13bfa7273bfe')
        self.assertEqual(hashlib.sha256((HERE/'abi5/control.py').read_bytes()).hexdigest(),'3e4cf95f779c30ff0a1a3c9449305dcc3d8fd28db6d7aee2a06254ca163ae82d')
    def test_all_qualification_loop_lookups_are_reachable(self):
        d=load(HERE/'abi6/derive.py','cho_abi6_qualification');paths=d.qualification_paths()
        source=(HERE/'abi6/control.py').read_text();fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
        loop=next(n for n in fn.body if isinstance(n,ast.For));snippet=ast.get_source_segment(source,loop)
        fake=dict(returncode=0,known_terminated=True,passed=True,failure=None)
        class T:
            def regular_bytes(self,path):
                if path==paths['abi6-predecessor-correction-test-result']:return json.dumps(fake).encode()
                return path.read_bytes()
        env=dict(json=json,t=T(),qualification_paths=lambda:paths,need=lambda ok,msg:self.assertTrue(ok,msg))
        exec(snippet,env)
        self.assertEqual(paths['abi6-predecessor-correction-test-result'],HERE/'abi6-rebind-tests-v1/result.json')
        for name,path in paths.items():
            if name!='abi6-predecessor-correction-test-result':self.assertTrue(path.is_file(),name)
    def test_predecessor_lookup_still_requires_actual_closed_evidence(self):
        d=load(HERE/'abi6/derive.py','cho_abi6_predecessor')
        with self.assertRaises((ValueError,FileNotFoundError)):d.predecessor('not-a-receipt')
if __name__=='__main__':unittest.main(verbosity=2)
