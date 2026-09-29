import unittest
from unittest import mock
import numpy as np
import model as m
import prepare as p

class Tests(unittest.TestCase):
    def test_pair_derivative_central_differences(self):
        for r in (.7,1.5,4.,9.):
            _,derivative,_=m.kernel(r,1.02,.9)
            errors=[]
            for step in (1e-3,1e-4,1e-5):
                fd=(m.kernel(r+step,1.02,.9)[0]-m.kernel(r-step,1.02,.9)[0])/(2*step)
                errors.append(abs(float(fd-derivative)))
            self.assertLess(errors[-1],1e-7*max(1.,abs(float(derivative))))
            self.assertLess(errors[1],errors[0]*.2+1e-10)

    def test_pair_force_sign_action_reaction_and_cartesian_difference(self):
        q=np.array([.4,.6]);d=np.array([[1.2,.3,-.2]]);ii=np.array([0]);jj=np.array([1]);r=np.linalg.norm(d,axis=1)
        h,dh,_=m.kernel(r,1.,1.);force=m.force(q,ii,jj,d,dh)
        self.assertLess(force[0]@d[0],0.);np.testing.assert_array_equal(force.sum(axis=0),np.zeros(3))
        step=1e-5
        for axis in range(3):
            e=np.eye(3)[axis]*step
            # Moving atom i positively changes d=xj-xi negatively; q remains fixed.
            ep=q.prod()*m.kernel(np.linalg.norm(d[0]-e),1.,1.)[0]
            em=q.prod()*m.kernel(np.linalg.norm(d[0]+e),1.,1.)[0]
            self.assertAlmostEqual(float(-(ep-em)/(2*step)),force[0,axis],places=8)

    def test_multiplicity_self_image_and_translation(self):
        q=np.array([.2,-.3]);ii=np.array([0,0,0]);jj=np.array([1,1,0]);d=np.array([[1.,0,0],[1.,0,0],[2.,0,0]])
        h,dh,_=m.kernel(np.linalg.norm(d,axis=1),1.,1.)
        f=m.force(q,ii,jj,d,dh);single=m.force(q,ii[:1],jj[:1],d[:1],dh[:1])
        np.testing.assert_allclose(f,2*single,rtol=0,atol=1e-17)
        hm=m.edge_matrix(2,[10.,11.],ii,jj,h);self.assertEqual(hm[0,1],2*h[0]);self.assertEqual(hm[0,0],10+2*h[2])
        pos=np.array([[24.7,.2,0],[.3,.2,0]]);image=np.array([25.,0,0])
        np.testing.assert_allclose((pos[1]+image-pos[0]),(pos[1]+7+image-(pos[0]+7)),atol=4e-15)

    def test_three_atom_cancellation_and_energy_gap_with_charge_defect(self):
        q=np.array([.5,-1.,.5]);ii=np.array([0,0,1]);jj=np.array([1,2,2]);d=np.array([[1.,0,0],[2.,0,0],[1.,0,0]])
        val,der,_=m.kernel(np.linalg.norm(d,axis=1),1.,1.);f=m.force(q,ii,jj,d,der)
        self.assertAlmostEqual(f[1,0],0.,places=15);np.testing.assert_allclose(f.sum(axis=0),0.,atol=1e-15)
        h=m.edge_matrix(3,[30.,30.,30.],ii,jj,val);lam=2.;chi=-h@q-lam
        candidate=q+np.array([1e-6,2e-6,-1e-6]);metrics,_=m.observables(h,chi,candidate,q,lam,ii,jj,d,der)
        self.assertLess(metrics['raw_energy_difference_eV'],0.)
        self.assertGreater(metrics['energy_quadratic_eV'],0.)
        self.assertAlmostEqual(metrics['energy_neutrality_term_eV'],-4e-6,places=14)
        self.assertFalse(metrics['raw_energy_gap_assumed_nonnegative'])

    def test_original_reference_check_no_factorization(self):
        h=np.array([[4.,1.],[1.,5.]]);q=np.array([.2,-.2]);chi=-h@q-3.
        ref=dict(q_kkt=q,q_aux=q.copy(),lambda_kkt=np.array(3.))
        with mock.patch('numpy.linalg.solve',side_effect=AssertionError('No solve')):m.reference_check(h,chi,ref)
        bad=dict(ref,q_aux=q+1e-5)
        with self.assertRaises(ValueError):m.reference_check(h,chi,bad)

    def test_actual_six_case_provenance_without_observable_evaluation(self):
        with mock.patch('numpy.linalg.solve',side_effect=AssertionError('No solve')),mock.patch('model.frame_model',side_effect=AssertionError('No frame evaluation')):
            plan=p.prospective()
        self.assertEqual(len(plan['cases']),6);self.assertEqual(plan['frame_order'],[0,1,7,15])
        self.assertEqual([r['kind'] for r in plan['cases']],['native','native']+['host-centered']*4)
        self.assertGreater(len(plan['input_files']),100)
        for row in plan['cases']:self.assertEqual(len(row['q_bits_sha256']),64)

    def test_reject_duplicate_json_and_changed_q_identity(self):
        with self.assertRaises(ValueError):p.closed(b'{"a":1,"a":2}')
        rd=p.Reader()
        with self.assertRaises(ValueError):rd.read(p.DATA/'manifest.json','0'*64)
        with self.assertRaises(ValueError):m.kernel(0.,1.,1.)

if __name__=='__main__':unittest.main(verbosity=2)
