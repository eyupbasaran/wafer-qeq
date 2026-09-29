"""Synthetic accepted/capped recurrence tests; no frame997 outputs are accessed."""
import copy
import unittest
import numpy as np
import audit_saved as a
import test_audit_saved as f
G=a.helpers();P=a.recurrence_helpers(G)

def capped_fixture():
    result,one,chi,B,w=f.fixture(a.CASES[0]);k=200
    trace={name:(np.repeat(value,k,axis=0) if value.ndim and name not in ('last_q','initial_r') else value.copy()) for name,value in one.items()}
    r=-chi;indices=np.arange(1,k+1,dtype='f4');q=indices[:,None]*r
    trace['step_q_before']=(indices-1)[:,None]*r
    trace['step_q_before'][0]=np.zeros(2,dtype='f4')  # Cold start is +0 in both lanes, not 0*r signed zero.
    for name in ('step_q_after','checkpoint_q_before','checkpoint_q_after'):trace[name]=q.copy()
    trace['last_q']=q[-1].copy()
    trace['checkpoint_Hq32']=np.zeros((k,2),dtype='f4')
    trace['checkpoint_g32']=np.tile(chi,(k,1))
    trace['checkpoint_r_fresh32']=np.tile(r,(k,1))
    trace['replacement_r32']=np.tile(r,(k-1,1))
    trace['checkpoint_eta32']=np.ones(k,dtype='f4')
    trace['checkpoint_charge_l1_32']=np.multiply(indices,np.float32(2),dtype='f4')
    result['status']='ITERATION_CAP'
    result['steps']=[dict(step=i,completed=True,transition='RETURN_CAP' if i==k else 'RESTART') for i in range(1,k+1)]
    result['preconditioners']=[dict(origin='INITIAL' if i==0 else 'RESTART',step=i,trace_index=i) for i in range(k)]
    result['checkpoints']=[]
    for i in range(1,k+1):
        reasons=[]
        if i%16==0:reasons.append('PERIOD16')
        reasons.append('RECURSIVE_CANDIDATE')
        if i==k:reasons.append('CAP')
        before=8*i+4+7*(i-1)
        cp=dict(step=i,reasons=reasons,recursive_eta=0.0,eta_online=1.0,xi_online=0.0,
            charge_sum_online=0.0,charge_l1_online=float(2*i),online_candidate=False,restart=i<k,
            counts_before={'global_scalar_reductions_fp32':before},counts_after_online={'global_scalar_reductions_fp32':before+7})
        if i<k:cp['counts_after_restart']={'global_scalar_reductions_fp32':before+9}
        result['checkpoints'].append(cp)
    for key in result['counts']:
        if key not in ('sum32_projection_initial','sum32_recursive_denominator','sum32_constraint_setup','projection32_initial'):
            result['counts'][key]*=k
    result['counts'].update(restarts=k-1,global_scalar_reductions_fp32=8*k+4+7*k)
    return result,trace,chi,B,w

class Tests(unittest.TestCase):
    def test_unchanged_accepted_fixture_replays(self):
        result,trace,chi,B,w=f.fixture(a.CASES[0]);result['status']='ONLINE_CANDIDATE_RETURNED'
        replay=P.replay(result,trace,chi,B,w)
        self.assertEqual(replay['updates'],1);self.assertFalse(replay['H_products_independently_replayed'])

    def test_complete_capped_fixture_replays_all_200_updates(self):
        result,trace,chi,B,w=capped_fixture();replay=P.replay(result,trace,chi,B,w)
        self.assertEqual(replay['updates'],200);self.assertEqual(replay['checkpoints'],200)
        self.assertEqual(replay['restarts'],199);self.assertEqual(replay['logical_scalar_reductions'],3004)
        self.assertFalse(replay['H_products_independently_replayed'])

    def test_cap_cannot_be_a_short_or_accepted_return(self):
        result,trace,chi,B,w=f.fixture(a.CASES[0]);result['status']='ITERATION_CAP';result['steps'][-1]['transition']='RETURN_CAP'
        with self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)
        result,trace,chi,B,w=capped_fixture();result['status']='ONLINE_CANDIDATE_RETURNED'
        with self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)

    def test_cap_checks_no_earlier_acceptance_and_no_final_restart(self):
        for index,key,value in [(0,'online_candidate',True),(-1,'restart',True),(-1,'reasons',['RECURSIVE_CANDIDATE'])]:
            result,trace,chi,B,w=capped_fixture();result['checkpoints'][index][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)
        result,trace,chi,B,w=capped_fixture();trace['step_q_after'].view('u4')[120,0]^=np.uint32(1)
        with self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)

    def test_clean_rc2_cap_is_complete_but_timeout_is_not(self):
        outer=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(a.complete_process(outer,'ITERATION_CAP',False))
        self.assertFalse(a.complete_process(outer,'FAIL_OWNER_FIRST_SOLVER_CASE',False))
        for key,value in [('failure','Timeout'),('known_terminated',False),('wall_seconds',121),('returncode',1)]:
            changed=copy.deepcopy(outer);changed[key]=value
            with self.subTest(key=key):self.assertFalse(a.complete_process(changed,'ITERATION_CAP',False))

    def test_true_accuracy_failure_and_strict_budget_false_rejection_are_distinct(self):
        endpoint=dict(projected_relative_residual=4e-7,scaled_neutrality=1e-9,offline_joint_pass=True)
        report=a.terminal_interpretation('ITERATION_CAP',endpoint)
        self.assertIn('REJECTION_DESPITE',report['classification']);self.assertFalse(report['actual_device_gate_evaluated'])
        endpoint['projected_relative_residual']=8e-7
        self.assertIn('STRICTER',a.terminal_interpretation('ITERATION_CAP',endpoint)['classification'])
        endpoint.update(projected_relative_residual=2e-6,offline_joint_pass=False)
        self.assertIn('ENDPOINT_FAILURE',a.terminal_interpretation('ITERATION_CAP',endpoint)['classification'])

    def test_audited_cap_is_retained_without_being_called_a_converged_case(self):
        reports=[f.report(case) for case in a.CASES]
        for r in reports:r['completed_scientific_outcome']=True
        reports[0].update(status=a.CAP_PASS,qualified=False,candidate_status='ITERATION_CAP')
        summary=a.summarize(reports,G)
        self.assertEqual(summary['audited_outcome_count'],4);self.assertEqual(summary['qualified_case_count'],3)
        self.assertEqual(summary['status'],'PASS_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED')

if __name__=='__main__':unittest.main(verbosity=2)
