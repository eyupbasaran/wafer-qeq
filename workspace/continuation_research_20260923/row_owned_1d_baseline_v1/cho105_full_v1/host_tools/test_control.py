"""Matched source and tiny synthetic diagonal checks, no CHO solve."""
import unittest
import json
import hashlib
import numpy as np
from scipy import sparse
import prepare
import run_case


class Tests(unittest.TestCase):
    def test_both_unchanged_gates_and_toy_solve(self):
        plan=prepare.source_contract()
        for arm in prepare.CASES:
            core=run_case.load(plan,arm,lambda:None)
            self.assertEqual(core.ONLINE_TOL,np.float32(5e-7));self.assertEqual(core.MAXITER,200)
            h=sparse.eye(105,format='csr',dtype='f4')*np.float32(2)
            chi=np.resize(np.array([-1.,0.,1.],dtype='f4'),105)
            b=np.full(105,.5,dtype='f4');state={}
            q,stop,state=core.iterate(h,chi,b,b.copy(),'csr',state=state,guard=lambda:None)
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED')
            np.testing.assert_array_equal(q,-chi/np.float32(2))
            counts=state['counts'];lanes=counts['global_scalar_reductions_fp32']
            self.assertEqual(counts['source_associated_local_FP32_additions'],70*lanes)
            self.assertEqual(counts['source_associated_global_FP32_additions'],34*lanes)
            self.assertEqual(sum(x['width'] for x in state['op'].reduction_phases),lanes)
            if arm=='strict_p2':self.assertGreater(counts['projection32_search'],0)
            else:self.assertEqual(counts['projection32_search'],0)

    def test_source_identity_and_reference_isolation(self):
        p=prepare.source_contract()
        self.assertEqual(p['core_identity']['strict_p2']['sha256'],prepare.CORE_PINS['core.py'])
        text=(prepare.HERE/'run_case.py').read_text()
        self.assertNotIn('audit-inputs',text);self.assertNotIn('q_kkt',text)
        self.assertNotIn('load_frame',text);self.assertNotIn('reference_math',text)

    def test_prepared_fixture_and_audit_only_binding(self):
        p,a=prepare.prospective();raw=json.dumps(a,indent=2,allow_nan=False).encode()
        self.assertEqual(p['audit_inputs_identity'],dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.assertEqual(p['cases'],['strict_p2','residual_update'])
        self.assertFalse(a['solver_may_read'])
        self.assertEqual(set(p['inputs']),{'h32_csr.npz','solver-inputs.npz','permutation.npz'})
        self.assertEqual(p['n'],105);self.assertEqual(p['nnz'],4239)


if __name__=='__main__':unittest.main(verbosity=2)
