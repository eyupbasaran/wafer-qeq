"""Fresh v2 reuse of pinned independent test definitions; no old entrypoints run."""
from pathlib import Path
import ast
import contextlib
import importlib.util
import io
import json
import sys
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent;CASE=HERE.parents[1]
OLD=CASE.parent/'scalar_custom_timing_v1/review/driver-independent-v1'
OUT=HERE/'evidence-v1';OUT.mkdir()
spec=importlib.util.spec_from_file_location('scalar_driver_v2_review',CASE/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
M,A=d.load_fixture(CASE/'host/evidence-v3/manifest.json',CASE/'host/evidence-v3/arrays.npz')
driver_sha=d.sha(CASE/'simulator_driver.py')
source=OLD/'recheck.py';assert d.sha(source)=='64aece5956e615a835981739d1758ba087ad88296a600294f3970c583c8ec397'

class Counts(ast.NodeTransformer):
    def visit_Constant(self,node):
        changes={138:144,168:174,344:356,146816:147968}
        if type(node.value) is int and node.value in changes:return ast.copy_location(ast.Constant(changes[node.value]),node)
        return node

tree=ast.parse(source.read_text());selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef))]
tree=Counts().visit(ast.Module(body=selected,type_ignores=[]));ast.fix_missing_locations(tree)
env={'__name__':'independent_v2_host','CASE':CASE,'HERE':HERE,'OUT':OUT,'d':d,'M':M,'A':A}
exec(compile(tree,str(source),'exec'),env)

with np.load(CASE.parent/'scalar_custom_timing_v1/host/evidence-v2/arrays.npz',allow_pickle=False) as z:
    oldarrays={k:z[k].copy() for k in z.files}
newkeys={f'epoch_{e:02d}_init_result' for e in range(1,7)}

class Additions(unittest.TestCase):
    def test_all_old_arrays_bitidentical_and_only_six_new_fields(self):
        self.assertEqual(set(A)-set(oldarrays),newkeys);self.assertFalse(set(oldarrays)-set(A))
        for key,old in oldarrays.items():
            self.assertEqual(A[key].shape,old.shape);self.assertEqual(A[key].dtype,old.dtype)
            self.assertEqual(A[key].tobytes(),old.tobytes(),key)
        self.assertEqual(M['d2h_spec']['init_result'],[3,'f4']);self.assertEqual(len(M['h2d_extents']),14)
        self.assertEqual(len(M['d2h_spec']),16)
    def test_init_result_every_epoch_expected_and_rejects_corruption(self):
        for epoch,mode,label in d.SEQUENCE:
            got=A[f'epoch_{epoch:02d}_init_result']
            expected=np.tile(np.array([64,64*epoch,0],dtype='f4'),(8,8,1))
            np.testing.assert_array_equal(got.view('u4'),expected.view('u4'))
            raw=env['raw'](epoch,mode,label);d.validate(raw,M,A,epoch,mode,label)
            raw['init_result'][4,2,2]=1
            with self.assertRaisesRegex(ValueError,'init_result'):d.validate(raw,M,A,epoch,mode,label)

inventory=env['exact_input_review']()
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(env['Tests']),unittest.defaultTestLoader.loadTestsFromTestCase(Additions)])
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
assert d.sha(CASE/'simulator_driver.py')==driver_sha
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
rec=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
         input_review=inventory,driver_sha256=driver_sha,manifest_sha256=d.MANIFEST_SHA,arrays_sha256=d.ARRAYS_SHA,
         all_old_array_bits_preserved=True,new_arrays=sorted(newkeys),adapted_count_expectations=dict(raw=144,operations=174,stages=356,words=147968),
         reused_test_definition_sha256=d.sha(source),review_script_sha256=d.sha(Path(__file__)),
         scope='Local host/fake tests only; new INIT-barrier source liveness requires separate review and execution.')
with (OUT/'result.json').open('x') as f:json.dump(rec,f,indent=2)
print(stream.getvalue());print(json.dumps(rec,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
