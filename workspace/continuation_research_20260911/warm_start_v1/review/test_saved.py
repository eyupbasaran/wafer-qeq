"""Analytic/synthetic saved-reference and disposition controls only."""
import copy
import json
from pathlib import Path
import sys
import time
import unittest
START=time.perf_counter()
import numpy as np
from scipy import sparse
from audit_common import outer_receipt
from audit_saved import sequence_summary
from check_equations import represented_inputs,saved_equations

F=np.float32

def analytic():
    h64=sparse.eye(2,format='csr',dtype=np.float64)*2
    h32=h64.astype(F);chi64=np.array([2.,-2.]);chi=chi64.astype(F)
    inputs=dict(chi=chi,B=np.full(2,.5,dtype=F),w=np.full(2,.5,dtype=F))
    refs=dict(aux_s=np.array([-1.,1.]),aux_t=np.array([-.5,-.5]),q_aux=np.array([-1.,1.]),
              q_kkt=np.array([-1.,1.]),u_aux=np.array(0.),lambda_kkt=np.array(0.))
    return h64,chi64,h32,inputs,refs

def frame(step,passed=True,status='ONLINE_CANDIDATE_RETURNED'):
    complete=status!='NUMERICAL_BREAKDOWN'
    trace=dict(endpoint_quality=dict(joint_pass=passed),updates=2,initial_checkpoint_accepted=False) if complete else None
    return dict(step=step,source_status=status,complete_trace_verified=complete,trace=trace,
                counts={'H32_checkpoint':2,'H32_krylov':2,'initial_paid_checkpoints':1})

class Tests(unittest.TestCase):
    def test_analytic_reference_and_paid_audit_products(self):
        H,chi,h32,inputs,refs=analytic()
        q=represented_inputs(H,chi,h32,inputs);r=saved_equations(h32,inputs['chi'],refs)
        self.assertTrue(q['coefficient_cast_bit_exact']);self.assertEqual(r['audit_H32_products'],4)
        self.assertEqual(r['audit_factorizations'],0);self.assertEqual(r['audit_rhs_solves'],0)
        self.assertTrue(all(r['gates'].values()));self.assertFalse(r['positive_definiteness_certificate'])
    def test_reference_lambda_sign_charge_and_extra_array(self):
        for which in ('lambda','t_sign','charge','extra'):
            _,_,H,z,r=analytic()
            if which=='lambda':r['lambda_kkt']=np.array(1.)
            elif which=='t_sign':r['aux_t']=-r['aux_t']
            elif which=='charge':r['q_kkt'][0]+=.01
            else:r['unexpected']=np.array(0.)
            with self.subTest(which=which),self.assertRaises(ValueError):saved_equations(H,z['chi'],r)
    def test_representation_pattern_cast_chi_and_jacobi(self):
        for which in ('coefficient','chi','B','w','extra'):
            H,c,h,z,_=analytic()
            if which=='coefficient':h.data.view(np.uint32)[0]^=1
            elif which=='extra':z['q_reference']=np.zeros(2,dtype=F)
            else:z[which].view(np.uint32)[0]^=1
            with self.subTest(which=which),self.assertRaises(ValueError):represented_inputs(H,c,h,z)
    def test_false_acceptance_invalidates_all_descendants(self):
        frames=[frame(k,passed=k!=999) for k in range(997,1017)]
        result=sequence_summary(frames)
        self.assertFalse(result['scientific_gate_pass']);self.assertEqual(result['first_invalid_step'],999)
        self.assertEqual(result['invalid_dependent_steps'],list(range(1000,1017)))
        self.assertTrue(frames[-1]['independent_endpoint_pass']);self.assertFalse(frames[-1]['dependent_sequence_valid'])
        self.assertEqual(result['groups']['all']['all_attempted_counts']['H32_checkpoint'],40)
        self.assertEqual(result['groups']['bootstrap']['validated_sequence_frames'],2)
    def test_all_pass_and_terminal_failure_dispositions(self):
        result=sequence_summary([frame(k) for k in range(997,1017)])
        self.assertTrue(result['scientific_gate_pass']);self.assertEqual(result['groups']['evaluation']['attempted_frames'],16)
        for status in ('ITERATION_CAP','NUMERICAL_BREAKDOWN'):
            result=sequence_summary([frame(997),frame(998,False,status)])
            self.assertEqual(result['first_invalid_step'],998);self.assertFalse(result['scientific_gate_pass'])
            self.assertEqual(result['groups']['all']['attempted_frames'],2)
    def test_outer_call_identity_and_failures(self):
        script=Path(__file__).resolve();outer=dict(passed=True,known_terminated=True,processes=1,returncode=0,
            failure=None,limit_seconds=120.,wall_seconds=1.,cpu_seconds=.5,
            command=[sys.executable,'-B',str(script),'--plan','tiny','--allowance','110'])
        options={'--plan':'tiny','--allowance':110}
        outer_receipt(outer,120,script,options)
        mutations=[{'processes':2},{'returncode':2},{'failure':'timeout'},{'cpu_seconds':121.},
                   {'command':outer['command']+['--qref','forbidden']}]
        for change in mutations:
            bad=copy.deepcopy(outer);bad.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):outer_receipt(bad,120,script,options)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),wall_seconds=time.perf_counter()-START,
        process_cpu_seconds=time.process_time(),actual_source_inputs=False,reference_factorizations=0)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
