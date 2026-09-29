"""Input-only and synthetic controls; no molecular solves or factorizations."""
import copy,unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import adapter,prepare
def source_plan():
 old=prepare.helpers();parent=adapter.load(*old.PINS['projected_prepare'],'warm_test_projected_contract')
 return dict(dependencies={n:old.pin(p,s) for n,(p,s) in old.PINS.items()},projected_sources=parent.source_contract())
def projected_case(exact=False):
 p=source_plan();h=sparse.eye(105,format='csr',dtype='f4')*np.float32(2);chi=np.resize(np.array([-1,0,1],dtype='f4'),105);b=np.full(105,.5,dtype='f4');seed=np.multiply(chi,np.float32(-.5 if exact else -.25),dtype='f4')
 core=adapter.projected(p,seed);q,stop,s=core.iterate(h,chi,b,b.copy(),'csr',state={},guard=lambda:None)
 r=dict(status=stop['status'],matrix_nnz=105,counts=s['counts'],steps=s['steps'],checkpoints=s['checkpoints'],preconditioners=s.get('preconditioners',[]),prospective_reduction_phases=s['op'].reduction_phases,fullrow_model_calls=s['op'].fullrow_model_calls)
 return core.arrays(s),r,h,dict(chi=chi,B=b,w=b.copy()),seed
def auxiliary_case():
 p=source_plan();h=sparse.diags(np.linspace(1,2,105,dtype='f4'),format='csr');v=dict(chi=np.resize(np.array([-1,0,1],dtype='f4'),105),B=np.ones(105,dtype='f4'),w=np.ones(105,dtype='f4'))
 s=np.multiply(v['chi'],np.float32(-.3),dtype='f4');t=np.full(105,-.4,dtype='f4');events=[]
 def emit(k,l,a,m):events.append(({n:x.copy() for n,x in a.items()},copy.deepcopy(m)))
 a=adapter.auxiliary(p,s,t);r=a.run(h,v,prepare.checked(p['dependencies']['auxiliary_kernel']).read_bytes(),emit=emit);r['kernel_events']=r.pop('events')
 return r,h,v,s,t,events
class Tests(unittest.TestCase):
 def test_two_owned_cases(self):
  p,a,b=prepare.prospective();self.assertEqual(len(p['cases']),2);self.assertEqual(p['source_frame'],0);self.assertEqual(p['target_frame'],1);self.assertEqual(p['online_tolerance'],5e-7)
  self.assertEqual(set(p['seed_sources']),{'residual_update','reliable_auxiliary'});self.assertNotIn('references',p);self.assertFalse((prepare.HERE/'plan.json').exists());self.assertFalse((prepare.HERE/'cases').exists())
 def test_projected_nonzero_paid_initial(self):
  a,r,h,v,seed=projected_case();self.assertEqual(r['status'],'ONLINE_CANDIDATE_RETURNED');self.assertEqual(r['counts']['initial_paid_checkpoints'],1)
  self.assertEqual([x['purpose'] for x in r['fullrow_model_calls']],['checkpoint','krylov','checkpoint']);np.testing.assert_array_equal(a['initial_q_input'][0].view('u4'),seed.view('u4'));np.testing.assert_array_equal(a['initial_r'][0].view('u4'),a['checkpoint_r_fresh32'][0].view('u4'))
 def test_exact_seed_still_pays_H(self):
  _,r,*_=projected_case(True);self.assertEqual(r['status'],'ONLINE_CANDIDATE_RETURNED');self.assertEqual(len(r['steps']),0);self.assertEqual(len(r['fullrow_model_calls']),1)
 def test_auxiliary_nonzero_seeds_pay_both_H(self):
  r,h,v,s,t,e=auxiliary_case();self.assertEqual(r['status'],'FIRST_ACCEPTED');self.assertEqual(r['counts']['auxiliary']['initial_H_products'],2);self.assertEqual(sum(c['purpose']=='initial_H_products' for c in r['fullrow_model_calls']),2)
  np.testing.assert_array_equal(e[0][0]['s0'],s);np.testing.assert_array_equal(e[0][0]['t0'],t);self.assertEqual(r['counts']['extra']['previous_state_seed_copy_elements'],210);self.assertNotIn('predictor_multiplies',r['counts']['extra'])
 def test_history_must_be_own_accepted(self):
  original=prepare.read
  def changed(p):
   v=original(p)
   if str(p)==str(prepare.PINNED['q_seed_audit'][0]):v=copy.deepcopy(v);next(x for x in v['cases'] if x['case_id']=='residual_update')['qualified']=False
   return v
  with patch.object(prepare,'read',changed):
   with self.assertRaises(ValueError):prepare.seed_inputs()
 def test_seed_policy_and_reference_isolation(self):
  with self.assertRaises(ValueError):adapter.regular(np.zeros(105,dtype='f8'))
  b=np.zeros(105,dtype='f4');b[0]=np.nan
  with self.assertRaises(ValueError):adapter.regular(b)
  for word in ('q_kkt','compute_reference','audit-inputs.json'):self.assertNotIn(word,(prepare.HERE/'run_case.py').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
