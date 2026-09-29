"""Same compile identity; explicit actual ABI5-runtime-v3 predecessor only."""
import ast,hashlib,importlib.util,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load():
    s=importlib.util.spec_from_file_location('abi6_v3_deriver',HERE/'abi6/derive.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_preserved_eight_sources_and_exact_control_delta(self):
        old=HERE/'abi6-before-runtime-v3-rebind';record=json.loads((old/'snapshot-manifest.json').read_bytes());changed=[]
        for n,w in record['files'].items():
            b=(old/n).read_bytes();self.assertEqual(dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()),w)
            if b!=(HERE/'abi6'/n).read_bytes():changed.append(n)
        self.assertEqual(sorted(changed),['control.py','derive.py'])
        expected=(old/'control.py').read_text().replace('qeq-cho105-abi5-full-runtime-v2-20260923','qeq-cho105-abi5-full-runtime-v3-20260923').replace('/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v2','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v3')
        self.assertEqual(expected,(HERE/'abi6/control.py').read_text())
    def test_scope_unchanged_and_only_correct_predecessor(self):
        d=load();c=d.m.config(6)
        self.assertEqual(c['prior'][:3],(HERE.parent/'runtime_control_abi5_v3','qeq-cho105-abi5-full-runtime-v3-20260923','/home/ubuntu/qeq-cho105-abi5-full-20260923-runtime-v3'))
        self.assertEqual((c['output'],c['job'],c['namespace']),(HERE/'abi6','qeq-cho105-abi6-full-compile-v1-20260923','/home/ubuntu/qeq-cho105-abi6-full-20260923-compile-v1'))
        self.assertEqual(hashlib.sha256((HERE/'derive.py').read_bytes()).hexdigest(),'cec553583f5c0550fb363ccf05c0cf674a86d4cbc5324e09bbaf13bfa7273bfe')
        self.assertEqual(hashlib.sha256((HERE/'abi5/control.py').read_bytes()).hexdigest(),'3e4cf95f779c30ff0a1a3c9449305dcc3d8fd28db6d7aee2a06254ca163ae82d')
        with self.assertRaises(ValueError):d.m.config(5)
    def test_actual_qualification_loop_all_keys(self):
        d=load();paths=d.qualification_paths();source=(HERE/'abi6/control.py').read_text()
        fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='prepare');loop=next(n for n in fn.body if isinstance(n,ast.For))
        result=dict(returncode=0,passed=True,known_terminated=True,failure=None)
        class T:
            def regular_bytes(self,p):return json.dumps(result).encode() if p==paths['abi6-predecessor-correction-test-result'] else p.read_bytes()
        exec(ast.get_source_segment(source,loop),dict(t=T(),json=json,qualification_paths=lambda:paths,need=lambda ok,msg:self.assertTrue(ok,msg)))
        self.assertEqual(paths['abi6-predecessor-correction-test-result'],HERE/'abi6-rebind-tests-v2/result.json')
        for k,p in paths.items():
            if k!='abi6-predecessor-correction-test-result':self.assertTrue(p.is_file(),k)
    def test_no_guessed_receipt_is_admitted(self):
        with self.assertRaises((ValueError,FileNotFoundError)):load().predecessor('not-a-receipt')
if __name__=='__main__':unittest.main(verbosity=2)
