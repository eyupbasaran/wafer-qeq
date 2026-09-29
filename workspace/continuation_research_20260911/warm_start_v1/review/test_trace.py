"""Synthetic-only independent warm-start trace controls; no source inputs."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

START=time.perf_counter()
import numpy as np
from scipy import sparse
from audit_trace import audit_trace
from trace_contract import trace_inventory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'candidate'))
spec=importlib.util.spec_from_file_location('synthetic_candidate_core',HERE.parent/'candidate/core.py')
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
F=np.float32

def fixture(initial,cap=200):
    H=sparse.eye(2,format='csr',dtype=F);chi=np.array([1,-1],dtype=F)
    B=w=np.ones(2,dtype=F)
    q,stop,state=core.iterate(H,chi,B,w,'kahan_hq',np.asarray(initial,dtype=F),cap)
    arrays=core.arrays(state)
    record=dict(status=stop['status'],steps=state['steps'],checkpoints=state['checkpoints'],
                preconditioner_events=state['preconditioners'],counts=dict(state['counts']),
                initialization_counts=state['initialization_counts'])
    return H,chi,B,w,arrays,record

def audit(data,initial,cap=200):
    H,chi,B,w,a,r=data
    trace_inventory(a,r,2,'kahan_hq')
    return audit_trace(H,chi,B,w,'kahan_hq',a,r,cap,np.array([-1.,1.]),q_initial=np.array(initial,dtype=F))

class Tests(unittest.TestCase):
    def test_zero_updates_still_pay(self):
        data=fixture([-1,1]);result=audit(data,[-1,1])
        self.assertEqual(result['updates'],0);self.assertTrue(result['initial_checkpoint_accepted'])
        self.assertEqual(result['counts']['H32_checkpoint'],1)
        self.assertEqual(result['counts']['initial_paid_checkpoints'],1)
        self.assertEqual(result['initialization_counts']['kahan_add_sub_operations_checkpoint'],8)
        self.assertEqual(result['audit_only_H_applications'],2)
        self.assertTrue(result['endpoint_quality']['joint_pass'])
    def test_initial_projection_is_not_free(self):
        data=fixture([0,2]);result=audit(data,[0,2])
        self.assertEqual(result['updates'],0)
        np.testing.assert_array_equal(data[4]['last_q'],[-1,1])
        self.assertEqual(result['counts']['projection32_charge_checkpoint'],2)
    def test_zero_input_one_update(self):
        data=fixture([0,0]);result=audit(data,[0,0])
        self.assertEqual(result['updates'],1);self.assertEqual(result['checkpoints'],2)
        self.assertEqual(result['counts']['H32_krylov'],1)
        self.assertFalse(result['initial_checkpoint_accepted'])
        self.assertTrue(result['endpoint_quality']['joint_pass'])
    def test_wrong_incoming_charge(self):
        with self.assertRaises(AssertionError):audit(fixture([-1,1]),[0,0])
    def test_initial_checkpoint_cost_or_semantics_corruptions(self):
        for field in ['counts','initialization_counts','reasons','recursive_eta','placeholder']:
            data=list(copy.deepcopy(fixture([-1,1])));record=data[5]
            if field=='counts':record['counts']['H32_checkpoint']=0
            elif field=='initialization_counts':record[field]['H32_checkpoint']=0
            elif field=='placeholder':record['checkpoints'][0]['initial_r_before_semantics']='recurrence residual'
            elif field=='reasons':record['checkpoints'][0][field]=['ZERO_PROJECTED_RHS']
            else:record['checkpoints'][0][field]=0.0
            with self.subTest(field=field),self.assertRaises(AssertionError):audit(data,[-1,1])
    def test_each_initial_array_corruption(self):
        for name in ['initial_q_input','initial_projected_rhs','initial_r','checkpoint_Hq32','checkpoint_q_before']:
            data=list(copy.deepcopy(fixture([0,0])));data[4][name].view(np.uint32).flat[0]^=1
            with self.subTest(name=name),self.assertRaises(AssertionError):audit(data,[0,0])
    def test_unknown_array_and_bad_shape(self):
        data=list(fixture([-1,1]));data[4]['extra']=np.zeros(1,dtype=F)
        with self.assertRaises(AssertionError):audit(data,[-1,1])
        data=list(fixture([-1,1]));data[4]['initial_q_input']=data[4]['initial_q_input'].reshape(2)
        with self.assertRaises(AssertionError):audit(data,[-1,1])
    def test_cap_and_nonzero_initial_recurrence(self):
        n=8;H=sparse.diags([np.ones(n-1),np.arange(2,10),np.ones(n-1)],[-1,0,1],format='csr',dtype=F)
        truth=np.array([1,-1]*4,dtype=F);chi=-(H@truth);B=(1/H.diagonal()).astype(F);w=B.copy()
        initial=np.array([.125,-.125]*4,dtype=F)
        _,stop,s=core.iterate(H,chi,B,w,'kahan_hq',initial,1)
        record=dict(status=stop['status'],steps=s['steps'],checkpoints=s['checkpoints'],
                    preconditioner_events=s['preconditioners'],counts=dict(s['counts']),initialization_counts=s['initialization_counts'])
        a=core.arrays(s);trace_inventory(a,record,n,'kahan_hq')
        result=audit_trace(H,chi,B,w,'kahan_hq',a,record,1,truth.astype(np.float64),q_initial=initial)
        self.assertEqual(record['status'],'ITERATION_CAP');self.assertEqual(result['updates'],1)
        self.assertIsNone(result['first_online_step'])

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),wall_seconds=time.perf_counter()-START,
                          process_cpu_seconds=time.process_time(),actual_source_inputs=False)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
