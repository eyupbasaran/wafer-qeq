"""Toy tests and saved-vector reads only; no frame998 factorization or solve."""
import copy
import inspect
import unittest
from unittest import mock
import numpy as np
from scipy import sparse
import prepare as p
import run as r

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=r.load(p.record(p.REF,p.PINS[p.REF]),'toy_source_reference')
        cls.quality=r.load(p.record(p.QUALITY,p.PINS[p.QUALITY]),'toy_source_quality')

    def toy(self):
        h=sparse.csr_matrix(np.array([[4.00000003,-.2,0],[-.2,5.00000004,-.3],[0,-.3,6.00000005]],dtype='f8'))
        raw=np.zeros((3,13),dtype='f8');raw[:,0]=[1.000000013,2.000000027,4.000000053]
        raw[:,6]=-raw[:,0];raw[:,7]=-1
        h32,vectors,_=self.ref.represented_inputs(h,raw,3)
        return h,raw,h32,vectors

    def test_nine_actual_saved_bindings_without_source_solve(self):
        plan=p.prospective()
        self.assertEqual(plan['case_order'],list(p.IDS));self.assertEqual(len(plan['cases']),9)
        self.assertEqual(sum(c['prior_qualified'] for c in plan['cases']),6)
        self.assertEqual(plan['outer_seconds'],180);self.assertEqual(plan['cooperative_seconds'],160)
        self.assertFalse(plan['old_acceptances_modified']);self.assertTrue(plan['posthoc_exploratory'])
        inp=plan['inputs']
        represented=sparse.load_npz(inp['solver-only/h32_csr.npz']['path']).astype('f8')
        chi=r.archive(inp['solver-only/solver-inputs.npz'])['chi'].astype('f8')
        saved=r.archive(inp['reference/reference-vectors.npz'])['q_kkt']
        for case in plan['cases']:
            q=r.endpoint(case,3000);self.assertEqual(q.shape,(3000,));self.assertEqual(q.dtype,np.float64)
            self.assertEqual(r.evaluate(represented,chi,q,saved,self.quality),case['prior_endpoint'])

    def test_exact_cast_and_one_bit_rejections(self):
        h,raw,h32,v=self.toy();r.cast_check(h,raw,h32,v,self.ref)
        wrong=h32.copy();wrong.data.view('u4')[0]^=np.uint32(1)
        with self.assertRaises(ValueError):r.cast_check(h,raw,wrong,v,self.ref)
        wrong=copy.deepcopy(v);wrong['chi'].view('u4')[0]^=np.uint32(1)
        with self.assertRaises(ValueError):r.cast_check(h,raw,h32,wrong,self.ref)

    def test_tiny_source_reference_keeps_fp64_and_two_formulations(self):
        h,raw,h32,v=self.toy();calls=[];real=self.ref.splu
        def capture(matrix):calls.append(matrix.copy());return real(matrix)
        counts={}
        with mock.patch.object(self.ref,'splu',side_effect=capture):
            arrays,metrics,gates=self.ref.compute_reference(h,raw[:,0],counts=counts)
        self.assertEqual([a.shape for a in calls],[(3,3),(4,4)])
        np.testing.assert_array_equal(calls[0].toarray(),h.toarray())
        self.assertFalse(np.array_equal(calls[0].toarray(),h32.astype('f8').toarray()))
        self.assertTrue(all(gates.values()));self.assertLess(np.max(np.abs(arrays['q_aux']-arrays['q_kkt'])),1e-10)
        self.assertEqual(counts['factorizations_started'],2);self.assertEqual(counts['factorizations_completed'],2)
        self.assertEqual(counts['solve_calls_completed'],2);self.assertEqual(counts['scalar_rhs_solutions_completed'],3)

    def test_inverse_mapping(self):
        n=17;at=np.random.Generator(np.random.PCG64(1)).permutation(n);inv=np.argsort(at)
        original=np.arange(n,dtype='f4')+.25;selected=original[at]
        case=dict(files={'vectors.npz':{}},permutation={},ordering='seed1')
        arrays=dict(last_q=selected,checkpoint_q_after=selected[None,:])
        with mock.patch.object(r,'archive',side_effect=[arrays,dict(new_to_old=at,old_to_new=inv)]):
            np.testing.assert_array_equal(r.endpoint(case,n),original.astype('f8'))
        self.assertFalse(np.array_equal(at,inv))
        with mock.patch.object(r,'archive',side_effect=[arrays,dict(new_to_old=at,old_to_new=at)]):
            with self.assertRaises(ValueError):r.endpoint(case,n)

    def test_final_checkpoint_only(self):
        n=3;case=dict(files={'vectors.npz':{}},permutation={},ordering='identity')
        arrays=dict(last_q=np.ones(n,dtype='f4'),checkpoint_q_after=np.zeros((1,n),dtype='f4'))
        with mock.patch.object(r,'archive',side_effect=[arrays,dict(new_to_old=np.arange(n,dtype='i8'),old_to_new=np.arange(n,dtype='i8'))]):
            with self.assertRaises(ValueError):r.endpoint(case,n)

    def test_unchanged_quality_and_decomposition(self):
        h=sparse.eye(3,format='csr',dtype='f8');chi=np.asarray([1.,-1.,0.]);ref=-chi
        q=ref+np.asarray([2e-6,-2e-6,0.]);value=r.evaluate(h,chi,q,ref,self.quality)
        self.assertFalse(value['offline_joint_pass']);self.assertGreater(value['charge_max_abs_error'],1e-6)
        source=ref+np.asarray([1e-7,-2e-7,1e-7])
        np.testing.assert_allclose((q-ref)+(ref-source),q-source,rtol=0,atol=1e-15)

    def test_no_new_trajectory_or_retry_and_prefactorization_join(self):
        text=inspect.getsource(r.run)
        self.assertEqual(text.count('ref.compute_reference('),1)
        self.assertIn('ref.compute_reference(h64,raw[:,0]',text)
        self.assertLess(text.index('qs=[endpoint('),text.index('ref.compute_reference('))
        self.assertLess(text.index("value==case['prior_endpoint']"),text.index('ref.compute_reference('))
        self.assertIn('output.mkdir(exist_ok=False)',text);self.assertNotIn('iterate(',text)
        self.assertEqual(p.IDS,tuple('frame-998-'+o+'-'+a for o in p.ORDERS for a in p.LABELS))

if __name__=='__main__':unittest.main(verbosity=2)
