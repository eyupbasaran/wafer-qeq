"""Input-only frame checks and synthetic controls. No molecular solve/reference."""
import json,unittest
import numpy as np
from scipy import sparse
import prepare,data,run_case

def source_plan():
    parent=data.load(*prepare.PINS['projected_prepare'],'additional_source_test_parent')
    return dict(dependencies={n:prepare.pin(p,s) for n,(p,s) in prepare.PINS.items()},projected_sources=parent.source_contract())

class Tests(unittest.TestCase):
    def test_complete_frame_selectors_and_distinct_inputs(self):
        seen=[]
        for f in prepare.FRAMES:
            x=data.frame(f);self.assertEqual(x['h32'].shape,(105,105));self.assertEqual(x['provenance']['frame'],f)
            self.assertEqual(x['capacity'],int(np.diff(x['h32'].indptr).reshape(35,3).sum(axis=1).max()))
            np.testing.assert_array_equal(x['h32'].toarray().view('u4'),x['h64'].astype('f4').view('u4'))
            np.testing.assert_array_equal(x['chi32'].view('u4'),x['chi64'].astype('f4').view('u4'));seen.append(x['h32'].data.tobytes())
        self.assertEqual(len(set(seen)),3)
        for f in (0,2,16,True):
            with self.assertRaises(ValueError):data.frame(f)
    def test_fixed_nine_before_any_solve(self):
        p,a,b=prepare.prospective();self.assertEqual(len(p['cases']),9);self.assertEqual(p['frame_order'],[1,7,15]);self.assertFalse(p['held_out'])
        self.assertEqual(p['audit_inputs_identity'],prepare.ident(json.dumps(a,indent=2,allow_nan=False).encode()))
        self.assertEqual(len(b),12);self.assertEqual(a['reference_calls'],6)
        self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())
    def test_projected_tiny_case_unchanged(self):
        p=source_plan();h=sparse.eye(105,format='csr',dtype='f4')*np.float32(2);chi=np.resize(np.array([-1,0,1],dtype='f4'),105);b=np.full(105,.5,dtype='f4')
        for policy in prepare.POLICIES[:2]:
            c=run_case.projected(p,policy,lambda:None);self.assertEqual(c.ONLINE_TOL,np.float32(5e-7));self.assertEqual(c.MAXITER,200)
            q,stop,state=c.iterate(h,chi,b,b.copy(),'csr',state={},guard=lambda:None)
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED');np.testing.assert_array_equal(q,-chi/np.float32(2))
    def test_auxiliary_tiny_case_unchanged(self):
        p=source_plan();adapter=run_case.auxiliary(p);h=sparse.eye(105,format='csr',dtype='f4');v=dict(chi=np.resize(np.array([-1,0,1],dtype='f4'),105),B=np.ones(105,dtype='f4'),w=np.ones(105,dtype='f4'))
        r=adapter.run(h,v,prepare.checked(p['dependencies']['auxiliary_kernel']).read_bytes());self.assertEqual(r['status'],'FIRST_ACCEPTED');self.assertEqual(r['counts']['auxiliary']['elided_positive_zero_initial_H_products'],2)
    def test_reference_isolation_and_late_failure(self):
        raw=(prepare.HERE/'run_case.py').read_text()
        for s in ('audit-inputs','q_kkt','compute_reference','reference_prepare'):self.assertNotIn(s,raw)
        self.assertIn("except BaseException as exc:result.update(status='FAIL_ADDITIONAL_CHO_CASE'",raw)
        self.assertIn("status='FAIL_ADDITIONAL_CHO_REFERENCES',error=",(prepare.HERE/'reference_prepare.py').read_text())
    def test_source_derivation_changes_only_frame_selection(self):
        _,s,_=data.loader();self.assertIn("z['edge_offsets'][frame:frame+2]",s);self.assertNotIn("z['hessian'][0]",s);self.assertNotIn('4239',s)
        self.assertIn('reconstructed',s)
if __name__=='__main__':unittest.main(verbosity=2)
