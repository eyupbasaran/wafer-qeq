"""Original package tests plus actual generated adapter import resolution."""
import ast,hashlib,unittest
from pathlib import Path
import derive_v2 as d
P=Path(__file__).resolve().parent/'test_derive.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ef632543d55022f4546dce8b3fd1283386710636920f97e3f867c8ceb5b8f7b0'
s=raw.decode().replace('import derive as d','import derive_v2 as d')
s=s.replace("'runtime_control_v3'","'runtime_control_v4'").replace("'tests-v1/result.json'","'tests-v2/result.json'")
s=s[:s.index("if __name__=='__main__':")]
exec(compile(s,str(P)+'#v2','exec'),globals())
class BindingTests(unittest.TestCase):
    def test_actual_generated_adapter_imports(self):
        made=d.outputs();tree=ast.parse(made['control.py'].decode());scope={}
        for name in ('prior','bootstrap','qualification_paths'):
            node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
            exec(ast.get_source_segment(made['control.py'].decode(),node),scope)
        with self.assertRaises(ValueError):scope['prior']('not-a-receipt')
        self.assertEqual(scope['qualification_paths'](),d.qualification_paths())
        compile(scope['bootstrap'](),'<no-execution bootstrap>','exec')
        self.assertEqual(d.qualification_paths()['derive.py'],d.HERE/'derive_v2.py')
        self.assertEqual(d.qualification_paths()['tests-v2/result.json'],d.HERE/'tests-v2/result.json')
    def test_identity_stays_compile_v1_and_only_adapter_import_changes(self):
        self.assertEqual(d.JOB,'qeq-vector-fill-profile-compile-v1-20260923')
        self.assertEqual(d.NAMESPACE,'/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v1')
        self.assertEqual(d.outputs()['remote.py'],d.p.outputs()['remote.py'])
        self.assertFalse((d.HERE/'preparation.json').exists())
if __name__=='__main__':unittest.main(verbosity=2)
