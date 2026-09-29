"""Bounded offline regressions; synthetic products never native evidence."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import numpy as np
from scipy import sparse
import screen_numerics as s


def synthetic_problem():
    chi = np.tile(np.array([1.,-1.]),s.N//2)
    p = np.arange(s.N-1,-1,-1,dtype=np.int64)
    q = np.tile((-chi).astype('<f4'),(3,1))
    h = sparse.eye(s.N,format='csr',dtype=np.float32)
    return dict(h=h,h64=h.astype(np.float64),chi=chi,p=p,inverse=p,
                reference=-chi,q=q[:,p].copy(),q_original=q)


class MetricsTests(unittest.TestCase):
    def setUp(self): self.p=synthetic_problem()
    def run_case(self,q=None,updates=None):
        if q is None:q=self.p['q'][2:3].copy()
        if updates is None:updates=np.array([55],dtype='<i4')
        return s.audit_arrays(self.p,updates,q)
    def test_exact(self):
        r=self.run_case();c=r['cases'][0]
        self.assertTrue(r['all_cases_pass_screen']);self.assertEqual(c['projected_product_error_relative'],0)
        self.assertEqual(c['host_fp64_proxy_residual'],0)
        self.assertFalse(r['native_custody_proven']);self.assertFalse(r['performance_claimed'])
    def test_coordinate_roundtrip(self):
        r=self.run_case();self.assertEqual(r['cases'][0]['product_error_norm'],0)
        wrong=self.p['q_original'][2:3].copy()
        self.assertGreater(self.run_case(wrong)['cases'][0]['projected_product_error_relative'],1)
    def test_explicit_subset_order(self):
        updates=np.array([55,48],dtype='<i4')
        r=self.run_case(self.p['q'][[2,0]].copy(),updates)
        self.assertEqual([x['checkpoint_update'] for x in r['cases']],[55,48])
    def test_duplicate(self):
        with self.assertRaises(ValueError):self.run_case(self.p['q'][:2],np.array([55,55],dtype='<i4'))
    def test_unknown(self):
        with self.assertRaises(ValueError):self.run_case(updates=np.array([49],dtype='<i4'))
    def test_empty(self):
        with self.assertRaises(ValueError):self.run_case(np.zeros((0,s.N),dtype='<f4'),np.array([],dtype='<i4'))
    def test_wrong_update_dtype(self):
        with self.assertRaises(ValueError):self.run_case(updates=np.array([55],dtype='<i8'))
    def test_wrong_product_dtype(self):
        with self.assertRaises(ValueError):self.run_case(self.p['q'][2:3].astype(np.float64))
    def test_wrong_shape(self):
        with self.assertRaises(ValueError):self.run_case(self.p['q'][2].copy())
    def test_nonfinite(self):
        q=self.p['q'][2:3].copy();q[0,0]=np.nan
        with self.assertRaises(ValueError):self.run_case(q)
    def test_constant_offset_blindspot_reported(self):
        q=self.p['q'][2:3].copy()+np.float32(0.125)
        r=self.run_case(q);c=r['cases'][0]
        self.assertEqual(c['projected_product_error_relative'],0)
        self.assertEqual(c['product_max_abs_error'],0.125)
        self.assertGreater(c['product_error_norm'],6)
        self.assertFalse(r['general_spmv_correctness_qualified'])
    def test_triangle_difference_bound(self):
        q=self.p['q'][2:3].copy();q[0,0]+=np.float32(2**-20)
        c=self.run_case(q)['cases'][0]
        self.assertLessEqual(c['residual_scalar_discrepancy'],c['projected_product_error_relative']+1e-15)
    def test_no_old_gate_claim(self):
        self.assertFalse(self.run_case()['prior_exact_gamma117_gate_reused'])


class DecisionTests(unittest.TestCase):
    def classify(self,truth,proxy,error,endpoint=True):
        return s.classify(dict(true_projected_relative_residual=truth,host_fp64_proxy_residual=proxy,
            projected_product_error_relative=error,endpoint_joint_pass=endpoint,scaled_neutrality=0))
    def test_true_above_online_crossing_is_not_failure(self):
        self.assertTrue(self.classify(5.6e-7,4.9e-7,7e-8)['decision'].startswith('PASS_'))
    def test_true_above_online_proxy_rejected_accuracy_screen(self):
        r=self.classify(9.4e-7,9.6e-7,2e-8)
        self.assertTrue(r['decision'].startswith('PASS_'));self.assertFalse(r['host_fp64_proxy_online_gate'])
    def test_false_rejection_risk(self):
        self.assertIn('FALSE_REJECTION',self.classify(3.5e-7,5.1e-7,2e-7)['decision'])
    def test_budget_not_general_product_failure(self):
        self.assertIn('INDETERMINATE',self.classify(3.5e-7,3.6e-7,5.1e-7)['decision'])
    def test_unsafe_acceptance(self):
        self.assertIn('UNSAFE_ENDPOINT',self.classify(1.1e-6,4e-7,7e-7,False)['decision'])
    def test_endpoint_fail_without_acceptance_indeterminate(self):
        self.assertIn('INDETERMINATE',self.classify(1.1e-6,1.1e-6,0,False)['decision'])
    def test_exact_boundary_allowed(self):
        self.assertTrue(self.classify(1e-6,5e-7,5e-7)['decision'].startswith('PASS_'))
    def test_thresholds_unchanged(self):
        t=s.thresholds();self.assertEqual(t['endpoint_residual'],1e-6)
        self.assertEqual(t['endpoint_charge_max_abs'],1e-6);self.assertEqual(t['endpoint_scaled_neutrality'],2**-24)
        self.assertEqual(t['online_residual'],5e-7)


class FileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.directory=Path(tempfile.mkdtemp(prefix='offline-test-files-',dir=s.HERE))
    def test_deterministic_archive(self):
        a=self.directory/'first.npz';b=self.directory/'second.npz'
        values={'q55':np.arange(s.N,dtype='<u4')};s.write_archive(a,values);s.write_archive(b,values)
        self.assertEqual(s.read(a),s.read(b));self.assertEqual(set(s.archive(s.read(a))),{'q55'})
    def test_no_clobber(self):
        a=self.directory/'exclusive.json';s.write_json(a,{'x':1})
        with self.assertRaises(FileExistsError):s.write_json(a,{'x':2})
    def test_owned_output(self):
        with self.assertRaises(ValueError):s.owned_output(s.HERE.parent/'not-owned.json')
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):s.json_load(b'{"x":1,"x":2}')
    def test_nan_json(self):
        with self.assertRaises(ValueError):s.json_load(b'{"x":NaN}')
    def test_truncated_archive(self):
        with self.assertRaises(zipfile.BadZipFile):s.archive(b'PK')
    def test_nested_archive(self):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:z.writestr('nested/file.npy',b'bad')
        with self.assertRaises(ValueError):s.archive(f.getvalue())
    def test_expansion_bound(self):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:z.writestr('a.npy',b'x'*50)
        with self.assertRaises(ValueError):s.archive(f.getvalue(),max_expanded=10)


class FrozenFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem=s.load_problem()
        cls.fixture=s.HERE/'fixture-v1'
    def test_frozen_checkpoint_baselines(self):
        expected=(9.459684894175315e-7,5.591205713227496e-7,3.500865789505152e-7)
        for i,e in enumerate(expected):
            m,_=s.quality(self.problem,self.problem['q_original'][i])
            self.assertAlmostEqual(m['true_projected_relative_residual'],e,places=18)
            self.assertTrue(m['endpoint_joint_pass'])
    def test_native_input_has_no_outputs(self):
        a=s.archive(s.read(self.fixture/'native-inputs.npz'))
        self.assertEqual(set(a),{'q48','q54','q55'})
        for i,step in enumerate(s.STEPS):np.testing.assert_array_equal(a['q'+str(step)],self.problem['q'][i].view('u4'))
    def test_frozen_manifest_identity(self):
        self.assertEqual(s.digest(s.read(self.fixture/'native-manifest.json')),
            '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4')
    def test_q55_rounding_only_proxy(self):
        hq=(self.problem['h64']@self.problem['q_original'][2].astype(np.float64))[self.problem['p']].astype('<f4')[None,:]
        r=s.audit_arrays(self.problem,np.array([55],dtype='<i4'),hq)
        self.assertTrue(r['all_cases_pass_screen']);self.assertTrue(r['cases'][0]['host_fp64_proxy_online_gate'])
        self.assertLess(r['cases'][0]['projected_product_error_relative'],2.2e-8)


class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem=s.load_problem()
        cls.fixture=s.HERE/'fixture-v1'
        cls.fixture_sha=s.digest(s.read(cls.fixture/'native-manifest.json'))
        cls.manifest=s.json_load(s.read(cls.fixture/'native-manifest.json'))
        cls.directory=Path(tempfile.mkdtemp(prefix='offline-binding-files-',dir=s.HERE))
    def create(self,changes=None,updates=(55,)):
        folder=self.directory/self._testMethodName;folder.mkdir()
        products=[]
        for step in updates:
            q=self.problem['q_original'][s.STEPS.index(step)]
            products.append((self.problem['h64']@q.astype(np.float64))[self.problem['p']].astype('<f4'))
        output=folder/'synthetic-output.npz'
        s.write_archive(output,dict(checkpoint_updates=np.asarray(updates,dtype='<i4'),hq_permuted=np.stack(products)))
        out_sha=s.digest(s.read(output))
        cases=[dict(checkpoint_update=step,q_input_bits_sha256=self.manifest['vector_bits_sha256']['q'+str(step)],
                    compiled_receipt_sha256=s.COMPILED_RECEIPT_SHA) for step in updates]
        execution=dict(fixture_manifest_sha256=self.fixture_sha,output_npz_sha256=out_sha,
            coordinate_order='permuted',protocol_pass=True,native_execution_proven=False,custody_audit_required=True)
        if len(cases)==1:execution.update(cases[0])
        else:execution['cases']=cases
        if changes:execution.update(changes)
        exe=folder/'synthetic-execution.json';s.write_json(exe,execution)
        return output,out_sha,exe
    def test_bound_synthetic_audit(self):
        output,sha,exe=self.create()
        result=s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
        self.assertTrue(result['all_cases_pass_screen']);self.assertFalse(result['native_custody_proven'])
    def test_bound_multiple_subset_order(self):
        output,sha,exe=self.create(updates=(55,48))
        result=s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
        self.assertEqual([c['checkpoint_update'] for c in result['cases']],[55,48])
    def test_wrong_output_identity(self):
        output,sha,exe=self.create()
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,'0'*64,exe)
    def test_wrong_fixture_identity(self):
        output,sha,exe=self.create()
        with self.assertRaises(ValueError):s.audit_output(self.fixture,'0'*64,output,sha,exe)
    def test_wrong_execution_case(self):
        output,sha,exe=self.create({'checkpoint_update':48})
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
    def test_wrong_execution_input_bits(self):
        output,sha,exe=self.create({'q_input_bits_sha256':'0'*64})
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
    def test_wrong_compiled_receipt(self):
        output,sha,exe=self.create({'compiled_receipt_sha256':'0'*64})
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
    def test_failed_protocol(self):
        output,sha,exe=self.create({'protocol_pass':False})
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)
    def test_wrong_coordinate_declaration(self):
        output,sha,exe=self.create({'coordinate_order':'original'})
        with self.assertRaises(ValueError):s.audit_output(self.fixture,self.fixture_sha,output,sha,exe)


if __name__=='__main__':unittest.main(verbosity=2)
