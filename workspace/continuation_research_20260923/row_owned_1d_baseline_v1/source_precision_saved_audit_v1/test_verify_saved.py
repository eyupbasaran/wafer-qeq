"""Tiny analytical saved references only; no source diagnostic execution."""
import ast
import copy
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import verify_saved as v


def fixture():
    h=sparse.eye(3,format='csr',dtype='f8')*2
    chi=np.asarray([-1.,0.,1.],dtype='f8');q=-chi/2
    return h,chi,dict(aux_s=q.copy(),aux_t=np.full(3,-.5),q_aux=q.copy(),q_kkt=q.copy(),u_aux=np.asarray(0.),lambda_kkt=np.asarray(0.))


class Tests(unittest.TestCase):
    def test_exact_analytic_reference_equations(self):
        h,chi,z=fixture();metrics,gates=v.reference_check(h,chi,z)
        self.assertTrue(all(gates.values()));self.assertEqual(metrics['kkt_full_relative_l2'],0)
        self.assertTrue(v.quality(h,chi,z['q_kkt'],z['q_kkt'])['offline_joint_pass'])

    def test_perturbed_charge_multiplier_and_auxiliary_rejected(self):
        h,chi,z=fixture()
        for key in ('q_kkt','q_aux','aux_s','aux_t','lambda_kkt','u_aux'):
            bad=copy.deepcopy(z);bad[key].flat[0]+=1e-3
            with self.assertRaises(ValueError):v.reference_check(h,chi,bad)

    def test_metric_comparison_has_exact_boolean_classification(self):
        v.close(dict(x=1e-6,passed=True),dict(x=1e-6,passed=True),'toy')
        with self.assertRaises(ValueError):v.close(dict(x=1e-6,passed=False),dict(x=1e-6,passed=True),'toy')
        with self.assertRaises(ValueError):v.close(float('nan'),0.,'finite')

    def test_residual_pass_charge_only_failure_is_rejected(self):
        h=sparse.eye(3,format='csr',dtype='f8')*2
        chi=np.asarray([-100.,0.,100.]);reference=-chi/2
        q=reference+np.asarray([2e-6,-2e-6,0.])
        result=v.quality(h,chi,q,reference)
        self.assertLessEqual(result['projected_relative_residual'],1e-6)
        self.assertLessEqual(result['scaled_neutrality'],2**-24)
        self.assertGreater(result['charge_max_abs_error'],1e-6)
        self.assertFalse(result['offline_joint_pass'])

    def test_partial_duplicate_or_selected_population_rejected(self):
        cases=[dict(case_id=x) for x in v.IDS]
        plan=dict(case_order=list(v.IDS),cases=cases)
        result=dict(case_count=9,no_case_omitted=True,cases=cases)
        v.population(plan,result)
        for changed in (cases[:-1],cases[::-1],cases[:-1]+[cases[0]]):
            with self.assertRaises(ValueError):v.population(plan,dict(result,cases=changed))

    def test_recursive_input_inventory_and_duplicate_conflict(self):
        rec=dict(path='synthetic-only',bytes=1,sha256='a'*64)
        plan=dict(inputs={'x':rec},cases=[{'files':{'x':rec}}],local_files={'run.py':dict(bytes=2,sha256='b'*64)})
        pins=v.input_pins(plan);self.assertEqual(len(pins),2)
        plan['cases'][0]['files']['x']=dict(rec,sha256='c'*64)
        with self.assertRaises(ValueError):v.input_pins(plan)

    def test_no_solver_factorization_or_diagnostic_import(self):
        source=Path(v.__file__).read_text();tree=ast.parse(source)
        names=[n.id for n in ast.walk(tree) if isinstance(n,ast.Name)]
        self.assertNotIn('splu',names);self.assertNotIn('spsolve',names)
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):self.assertFalse(any(x.name in ('run','prepare','reference_math') for x in n.names))
            if isinstance(n,ast.ImportFrom):self.assertNotIn(n.module,('run','prepare','reference_math','scipy.sparse.linalg'))
        self.assertEqual(len(v.IDS),9);self.assertEqual(len(set(v.IDS)),9)


if __name__=='__main__':unittest.main(verbosity=2)
