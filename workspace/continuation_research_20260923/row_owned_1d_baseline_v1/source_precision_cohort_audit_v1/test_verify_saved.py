"""Tiny analytical/reference and closed-population tests, no source run."""
import ast,copy
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import verify_saved as v

class Tests(unittest.TestCase):
    def test_analytic_reference_and_charge_only_rejection(self):
        m=v.helper();h=2*sparse.eye(3,format='csr',dtype='f8');chi=np.asarray([-100.,0.,100.]);q=-chi/2
        z=dict(aux_s=q.copy(),aux_t=np.full(3,-.5),q_aux=q.copy(),q_kkt=q.copy(),u_aux=np.asarray(0.),lambda_kkt=np.asarray(0.))
        self.assertTrue(all(m.reference_check(h,chi,z)[1].values()))
        r=m.quality(h,chi,q+np.asarray([2e-6,-2e-6,0.]),q)
        self.assertLessEqual(r['projected_relative_residual'],1e-6);self.assertGreater(r['charge_max_abs_error'],1e-6);self.assertFalse(r['offline_joint_pass'])
        z['lambda_kkt']+=1e-3
        with self.assertRaises(ValueError):m.reference_check(h,chi,z)

    def test_fixed_all9_population(self):
        cases=[dict(case_id=x) for x in v.IDS];frames={str(f):{} for f in v.FRAMES}
        plan=dict(case_order=list(v.IDS),cases=cases,frames=frames)
        result=dict(planned_case_count=9,no_case_omitted=True,cases=cases,frames=frames);v.population(plan,result)
        for changed in (cases[:-1],cases[::-1],cases[:-1]+[cases[0]]):
            with self.assertRaises(ValueError):v.population(plan,dict(result,cases=changed))

    def test_exact_classifications_and_hashboard_conflict(self):
        with self.assertRaises(ValueError):v.close(dict(passed=True),dict(passed=False),'boolean')
        rec=dict(path='toy',bytes=1,sha256='a'*64)
        plan=dict(inputs=[rec],local_files={});self.assertEqual(len(v.input_pins(plan)),1)
        plan['inputs'].append(dict(rec,sha256='b'*64))
        with self.assertRaises(ValueError):v.input_pins(plan)

    def test_no_solver_api_and_exact_helper_calls(self):
        tree=ast.parse(Path(v.__file__).read_text())
        calls=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='m']
        self.assertEqual(set(calls),{'quality','reference_check'})
        for node in ast.walk(tree):
            if isinstance(node,ast.Name):self.assertNotIn(node.id,('splu','spsolve','compute_reference'))

if __name__=='__main__':unittest.main(verbosity=2)
