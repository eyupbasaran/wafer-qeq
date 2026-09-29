"""Execute actual qualification lookups with bounded local stubs; never prepare or launch."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
import derive as d

RAW=d.outputs()

def function(raw,name,scope):
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name==name]
    d.need(len(nodes)==1,'Unique generated function '+name)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'test:'+name,'exec'),scope)
    return scope[name]

def gate_lookup(raw,mutation=None):
    """Run unchanged prepare statements through all qualification gates, stopping before pins/write."""
    paths={};reads=[]
    passed=dict(returncode=0,known_terminated=True,passed=True,failure=None)
    synthetic={d.HERE/name:json.dumps(passed).encode() for name in ('tests-v1/result.json','tests-v2/result.json')}
    # Generated helper exists only after this test passes and generator runs.
    synthetic[d.HERE/'test_initializers.py']=RAW['test_initializers.py']
    for label,path in [('candidate-source-tests',d.CANDIDATE/'freeze-tests-v2/result.json'),
        ('candidate-derivation-capture',d.CANDIDATE/'freeze-capture-v1/result.json')]:
        synthetic[path]=d.read(path)
    if mutation:
        path,key,value=mutation;record=json.loads(synthetic[path]);record[key]=value;synthetic[path]=json.dumps(record).encode()
    def regular(path):
        path=Path(path);reads.append(path)
        return synthetic[path] if path in synthetic else d.read(path)
    scope=dict(HERE=d.HERE,CANDIDATE=d.CANDIDATE,need=d.need,json=json,
        t=types.SimpleNamespace(regular_bytes=regular,item=d.item),
        prior=lambda receipt:dict(receipt_sha256=receipt),package_paths=lambda:{})
    function(raw,'qualification_paths',scope)
    paths=scope['qualification_paths']()
    prepare=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
    boundary=next(i for i,n in enumerate(prepare.body) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='pins' for x in n.targets))
    prepare.body=prepare.body[:boundary]
    exec(compile(ast.Module(body=[prepare],type_ignores=[]),'test:prepare-readonly-prefix','exec'),scope)
    scope['prepare'](d.PRIOR_RECEIPT)
    return paths,reads

class Tests(unittest.TestCase):
    def test_v1_failure_reproduced_v2_all_qualification_lookups_execute(self):
        with self.assertRaises(KeyError):gate_lookup(d.read(d.PARENT/'control.py'))
        paths,reads=gate_lookup(RAW['control.py'])
        self.assertEqual(set(paths),{'derive.py','test_derive.py','test_initializers.py','tests-v2/result.json','candidate-source-tests','candidate-derivation-capture'})
        for name,path in paths.items():self.assertIn(path,reads,name)
        for name in ('tests-v2/result.json','candidate-source-tests','candidate-derivation-capture'):
            self.assertEqual(reads.count(paths[name]),2,'Qualification file hashed and gate actually evaluated')

    def test_each_qualification_gate_fails_closed(self):
        gates=[d.HERE/'tests-v2/result.json',d.CANDIDATE/'freeze-tests-v2/result.json',d.CANDIDATE/'freeze-capture-v1/result.json']
        for path in gates:
            for key,value in [('returncode',1),('returncode',False),('known_terminated',False),('passed',False),('failure','synthetic')]:
                with self.subTest(path=path,key=key),self.assertRaises(ValueError):gate_lookup(RAW['control.py'],(path,key,value))

    def test_only_declared_differences_and_helpers_unchanged(self):
        for name,raw in RAW.items():
            self.assertEqual(raw,d.transform(name,d.read(d.PARENT/name)));compile(raw,name,'exec')
            with self.assertRaises(ValueError):d.transform(name,d.read(d.PARENT/name)+b' ')
        for name in ('elf_initializers.py','test_initializers.py'):self.assertEqual(RAW[name],d.read(d.PARENT/name))

    def test_actual_completed_q55_predecessor_readonly(self):
        proof=d.parent_module().admit_actual(d.PRIOR_RECEIPT)
        self.assertEqual(proof['receipt_sha256'],d.PRIOR_RECEIPT)
        self.assertEqual(proof['compile_invocations'],0);self.assertEqual(proof['runtime_sessions_requested'],1)

    def test_new_namespace_and_job_everywhere(self):
        control=RAW['control.py'].decode();remote=RAW['remote.py'].decode()
        self.assertIn(d.JOB,remote);self.assertIn(d.NAMESPACE,remote)
        self.assertNotIn('row-owned1d-full-p2-compile-v1',control+remote)
        self.assertNotIn('/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v1',control+remote)
        self.assertIn('PRIOR_EXPECTED_RECEIPT='+repr(d.PRIOR_RECEIPT),control)

    def test_all_other_literal_local_paths_exist_or_are_exclusive_outputs(self):
        # Imports execute no main/SDK/network code. Resolve scope constants without invoking prepare.
        scope={'__file__':str(d.HERE/'control.py'),'__name__':'local_path_test'}
        tree=ast.parse(RAW['control.py']);prefix=[]
        for node in tree.body:
            if isinstance(node,ast.ImportFrom) and node.module=='pathlib':prefix.append(node)
            elif isinstance(node,ast.Assign):
                names=[x.id for x in node.targets if isinstance(x,ast.Name)]
                if names and names[0] in ('HERE','ROOT','PRIOR','SUPPORT_ROOT','ACK_TEMPLATE','CANDIDATE','ORIGINAL','TRANSPORT'):prefix.append(node)
        exec(compile(ast.Module(body=prefix,type_ignores=[]),'local-paths','exec'),scope)
        for name in ('PRIOR','SUPPORT_ROOT','ACK_TEMPLATE','CANDIDATE','ORIGINAL','TRANSPORT'):self.assertTrue(scope[name].exists(),name)
        self.assertTrue((scope['ORIGINAL']/'permutation.npz').is_file())
        for name in ('process_support.py','elf_gate.py'):self.assertTrue((scope['SUPPORT_ROOT']/'attempt-v1/retrieved'/name).is_file())
        self.assertFalse((d.HERE/'preparation.json').exists());self.assertFalse((d.HERE/'attempt-v1').exists())

    def test_compile_bounds_science_and_reserve_unchanged(self):
        raw=RAW['remote.py'].decode()
        for token in ('compile_seconds=1200','runner_seconds=1380','outer_seconds=1440','transport_seconds=1800',
            'deadline_seconds=2400','--max-parallelism=2',"memory['max_low_memory_end']<=48128",'runtime_sessions_requested=0'):
            self.assertIn(token,raw)
        calls=[n for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')

if __name__=='__main__':
    parent=d.parent_module()
    parent.load(d.PARENT/'elf_initializers.py','elf_initializers')
    old=parent.load(d.PARENT/'test_initializers.py','full_compile_v2_initializer_tests')
    old.HERE=d.HERE;old.CANDIDATE=d.CANDIDATE/'candidate-v1'
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Tests),unittest.defaultTestLoader.loadTestsFromModule(old)])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
