"""Synthetic saved-trace tests only; no source case or H solve."""
import copy
import unittest
import numpy as np
import audit_saved as a

def fixture():
    chi=np.asarray([-1,1],dtype='f4');r=-chi;B=np.ones(2,dtype='f4');zero=np.zeros(2,dtype='f4')
    vector=lambda x:np.asarray([x],dtype='f4')
    scalar=lambda x:np.asarray([x],dtype='f4')
    trace={'last_q':r.copy(),'denominator':a.norm(r),'d':np.float32(2),'initial_r':vector(r),
        'prec_r':vector(r),'prec_y':vector(r),'prec_z':vector(r),'prec_rho':scalar(2),
        'step_q_before':vector(zero),'step_r_before':vector(r),'step_p_candidate':vector(r),'step_rho':scalar(2),
        'step_p':vector(r),'step_Hp':vector(r),'step_pHp':scalar(2),'step_PHp':vector(r),'step_pPHp':scalar(2),
        'step_alpha':scalar(1),'step_q_after':vector(r),'step_r_after':vector(zero),'step_recursive_eta':scalar(0),
        'checkpoint_q_before':vector(r),'checkpoint_r_before':vector(zero),'checkpoint_q_after':vector(r),
        'checkpoint_Hq32':vector(r),'checkpoint_g32':vector(zero),'checkpoint_r_fresh32':vector(-zero),
        'checkpoint_eta32':scalar(0),'checkpoint_charge_sum32':scalar(0),'checkpoint_charge_l1_32':scalar(2),'checkpoint_xi32':scalar(0)}
    sums={'projection_initial':2,'recursive_denominator':1,'constraint_setup':1,'constraint':1,'rho':1,
        'projection_search':1,'pHp':1,'projection_operator':1,'pPHp':1,'projection_residual':1,'recursive_norm':1,
        'projection_charge_checkpoint':2,'projection_replacement':2,'online_norm':1,'online_charge':1,'online_abs_charge':1}
    counts={'sum32_'+k:v for k,v in sums.items()};counts.update(completed_updates=1,H32_krylov=1,H32_checkpoint=1,global_scalar_reductions_fp32=19)
    for k,v in [('initial',2),('search',1),('operator',1),('residual',1),('charge_checkpoint',2),('replacement',2)]:counts['projection32_'+k]=v
    result=dict(counts=counts,steps=[dict(step=1,completed=True,transition='RETURN_ONLINE_CANDIDATE')],
        preconditioners=[dict(origin='INITIAL',step=0,trace_index=0)],
        checkpoints=[dict(step=1,reasons=['RECURSIVE_CANDIDATE'],recursive_eta=0.0,eta_online=0.0,xi_online=0.0,
            charge_sum_online=0.0,charge_l1_online=2.0,online_candidate=True,restart=False,
            counts_before={'global_scalar_reductions_fp32':12},counts_after_online={'global_scalar_reductions_fp32':19})])
    return result,trace,chi,B,B.copy()

class Tests(unittest.TestCase):
    def test_saved_vector_scalar_replay_passes_and_does_not_claim_products(self):
        r,t,chi,B,w=fixture();value=a.replay(r,t,chi,B,w)
        self.assertEqual(value['logical_scalar_reductions'],19)
        self.assertTrue(value['changed_search_and_residual_projections_bitwise_verified'])
        self.assertFalse(value['all_floating_operations_independently_replayed'])
        self.assertFalse(value['H_products_independently_replayed'])
    def test_changed_projection_update_and_checkpoint_bits_are_checked(self):
        for name in ('step_p','step_r_after','step_q_after','step_p_candidate','checkpoint_q_after','checkpoint_r_fresh32','prec_z'):
            r,t,chi,B,w=fixture();t[name].view('u4').reshape(-1)[0]^=np.uint32(1)
            with self.subTest(name=name),self.assertRaises(ValueError):a.replay(r,t,chi,B,w)
    def test_no_missing_or_extra_trace_arrays(self):
        for extra in (False,True):
            r,t,chi,B,w=fixture()
            if extra:t['hidden_result']=np.zeros(2,dtype='f4')
            else:del t['step_p']
            with self.assertRaises(ValueError):a.replay(r,t,chi,B,w)
    def test_ledger_rejects_old_two_pass_count_and_extra_reduction(self):
        for key in ('sum32_projection_search','sum32_projection_residual','global_scalar_reductions_fp32'):
            r,t,chi,B,w=fixture();r['counts'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.replay(r,t,chi,B,w)
    def test_checkpoint_gate_and_trigger_are_checked(self):
        for key,value in [('online_candidate',False),('reasons',['PERIOD16']),('recursive_eta',1.0),('restart',True)]:
            r,t,chi,B,w=fixture();r['checkpoints'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):a.replay(r,t,chi,B,w)
    def test_formula_is_conditional_not_assumed_measured(self):
        self.assertEqual(8*55+4+7*6,486)
        self.assertEqual((10*55+4+7*6)-(8*55+4+7*6),110)
        r,t,chi,B,w=fixture();r['steps'][0]['completed']=False
        with self.assertRaises(ValueError):a.count_ledger(r)
    def test_pinned_original_endpoint_function_retains_all_three_gates(self):
        from scipy import sparse
        original=a.original_auditor();h=sparse.eye(2,format='csr',dtype='f8');chi=np.asarray([-1.,1.]);ref=-chi
        self.assertTrue(original.quality(h,chi,ref,ref)['offline_joint_pass'])
        self.assertFalse(original.quality(h,chi,ref+1e-3,ref)['offline_joint_pass'])

if __name__=='__main__':unittest.main(verbosity=2)
