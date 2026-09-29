"""Synthetic saved warm event/ledger replay, never a molecular solve."""
import copy,unittest
from unittest.mock import patch
import numpy as np
import prepare,audit_saved as audit
from test_source import projected_case,auxiliary_case
class Tests(unittest.TestCase):
 def test_projected_paid_initial_and_terminal(self):
  q=audit.projected_helper()
  for exact in (False,True):
   a,r,h,v,seed=projected_case(exact);x=q.ledger(r,prepare.CASES[0]['case_id']);self.assertEqual(x['H'],1 if exact else 3);q.checkpoint_replay(a,r,v['chi']);audit.warm_initial_check(q,a,r,h,v,seed)
   bad=copy.deepcopy(r);bad['fullrow_model_calls']=bad['fullrow_model_calls'][1:]
   with self.assertRaises(ValueError):q.ledger(bad,prepare.CASES[0]['case_id'])
 def test_wrong_seed_or_initial_product_rejected(self):
  q=audit.projected_helper();a,r,h,v,seed=projected_case()
  with self.assertRaises(ValueError):audit.warm_initial_check(q,a,r,h,v,-seed)
  a['checkpoint_Hq32'].view('u4')[0,0]^=np.uint32(1)
  with self.assertRaises(ValueError):audit.warm_initial_check(q,a,r,h,v,seed)
 def test_full_auxiliary_warm_event_replay(self):
  r,h,v,s,t,e=auxiliary_case();m0,m,calls=audit.auxiliary_helpers();sh=np.zeros((4,105),dtype='f4');th=sh.copy();sh[0]=s;th[0]=t
  x=m.audit_frame_events(h,v,sh,th,e,r);m.exact(x['kernel_counts'],r['counts'],'Every paid/warm counter');self.assertEqual(calls,r['fullrow_model_calls']);self.assertTrue(x['all_events_consumed'])
  bad=copy.deepcopy(e);next(a for a,b in bad if b['kind']=='solve')['Hx0'][:]=0;m0,m,calls=audit.auxiliary_helpers()
  with self.assertRaises(ValueError):m.audit_frame_events(h,v,sh,th,bad,r)
 def test_cross_method_seed_rejected(self):
  seeds,sources=prepare.seed_inputs();wrong={k:v.copy() for k,v in seeds.items()};wrong['q']=seeds['s'].copy();p=dict(seed_sources=sources,seeds={})
  with patch.object(prepare,'seed_inputs',lambda:(seeds,sources)),patch.object(prepare,'checked',lambda x:None),patch.object(audit,'archive',lambda x:wrong):
   with self.assertRaises(ValueError):audit.seed_binding(p)
 def test_missing_paid_work_and_charge_gate(self):
  q=audit.projected_helper();a,r,h,v,seed=projected_case();r['counts']['initial_paid_checkpoints']=0
  with self.assertRaises(ValueError):q.ledger(r,prepare.CASES[0]['case_id'])
  ref=(-v['chi']/np.float32(2)).astype('f8');bad=ref.copy();bad[0]+=2e-6;bad[1]-=2e-6;self.assertFalse(q.quality(h.astype('f8'),v['chi'].astype('f8'),bad,ref)['charge_pass'])
if __name__=='__main__':unittest.main(verbosity=2)
