"""Source, actual input identity and synthetic event wire checks; no CHO solve."""
import ast,json,tempfile,unittest
from pathlib import Path
import numpy as np
import prepare,run_case
class Tests(unittest.TestCase):
    def test_actual_prospective_has_one_case_and_separate_refs(self):
        p,a=prepare.prospective();self.assertEqual(p['cases'],[prepare.CASE]);self.assertEqual(p['n'],105);self.assertEqual(p['nnz'],4239)
        self.assertEqual(p['audit_inputs_identity'],prepare.derive.identity(json.dumps(a,indent=2,allow_nan=False).encode()))
        self.assertNotIn('reference/represented-reference.npz',json.dumps(p));self.assertNotIn('source/system.npz',json.dumps(p))
        run_case.check(p);self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())
    def test_late_failure_explicitly_resets_status(self):
        tree=ast.parse(Path(run_case.__file__).read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        handler=next(n for n in ast.walk(fn) if isinstance(n,ast.ExceptHandler));text=ast.get_source_segment(Path(run_case.__file__).read_text(),handler)
        self.assertIn("status='FAIL_CHO_AUXILIARY_CASE'",text);self.assertIn('traceback=',text)
    def test_typed_archive_and_exclusive_writes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.npz';spec=run_case.arrays(p,{'q':np.zeros(105,dtype='f4')});self.assertEqual(spec['array_inventory']['q']['shape'],[105])
            with self.assertRaises(FileExistsError):run_case.arrays(p,{'q':np.zeros(105,dtype='f4')})
            with self.assertRaises(ValueError):run_case.arrays(Path(d)/'bad.npz',{'q':np.asarray([object()],dtype=object)})
    def test_runner_never_reads_audit_contract(self):
        s=Path(run_case.__file__).read_text();self.assertNotIn('audit-inputs.json',s);self.assertNotIn('reference_module',s);self.assertNotIn('q_kkt',s)
        self.assertIn("scientific_attempts=0",s);self.assertEqual(s.count('solved=adapter.run('),1)
if __name__=='__main__':unittest.main(verbosity=2)
