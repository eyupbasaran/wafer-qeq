"""Synthetic resource/array-ABI controls. No source arrays or solver call."""
import time
START=time.perf_counter()
import argparse
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import audit_actual as audit


def arrays(zero=False):
    n=3;k=0 if zero else 1;p=k;c=1
    r=dict(steps=[] if zero else [dict(transition='RETURN_CAP')],
           checkpoints=[dict(restart=False)],preconditioner_events=[{} for _ in range(p)])
    a=dict(initial_r=np.zeros((1,n),dtype=np.float32),last_q=np.zeros(n,dtype=np.float32),
           denominator=np.asarray(1,dtype=np.float32),d=np.asarray(1,dtype=np.float32))
    if k:
        for key in ('q_before','r_before','p_candidate','p','Hp','PHp','q_after','r_after'):a['step_'+key]=np.zeros((k,n),dtype=np.float32)
        for key in ('rho','pHp','pPHp','alpha','recursive_eta'):a['step_'+key]=np.zeros(k,dtype=np.float32)
    if p:
        for key in ('r','y','z'):a['prec_'+key]=np.zeros((p,n),dtype=np.float32)
        a['prec_rho']=np.zeros(p,dtype=np.float32)
    for key in ('q_before','r_before','q_after','Hq32','g32','r_fresh32'):a['checkpoint_'+key]=np.zeros((c,n),dtype=np.float32)
    for key in ('eta32','charge_sum32','charge_l1_32','xi32'):a['checkpoint_'+key]=np.zeros(c,dtype=np.float32)
    a['checkpoint_block_partials']=np.zeros((c,n,40),dtype=np.float32)
    return a,r


class Tests(unittest.TestCase):
    def test_resource_boundary_rejection(self):
        good=[25.,25.,1.,1.,60.,1000,1000]
        audit.resource_check(*good)
        mutations=[(0,float('nan')),(1,float('inf')),(2,-1.),(4,61.),(4,0.),
                   (2,60.),(3,60.),(0,179.),(1,179.),(5,2*1024**3),(6,2*1024**3),(5,-1),(6,-1)]
        for i,value in mutations:
            x=list(good);x[i]=value
            with self.assertRaises(AssertionError):audit.resource_check(*x)

    def test_windows_sampler_success_and_failure(self):
        value=audit.rss()
        self.assertIs(type(value),int);self.assertGreater(value,0)
        with patch.object(audit.ctypes.windll.psapi,'GetProcessMemoryInfo',return_value=0):
            with self.assertRaisesRegex(AssertionError,'RSS inspection'):audit.rss()

    def test_exact_inventory_normal_and_zero_update(self):
        for zero in (False,True):
            a,r=arrays(zero);audit.trace_inventory(a,r,n=3)
        a,r=arrays();r['steps'][0]['transition']='BETA'
        for key in ('beta','rho_next'):a['ordinary_'+key]=np.zeros(1,dtype=np.float32)
        a['ordinary_beta_step']=np.zeros(1,dtype=np.int64)
        audit.trace_inventory(a,r,n=3)
        r['checkpoints'][0]['restart']=True;a['replacement_r32']=np.zeros((1,3),dtype=np.float32)
        audit.trace_inventory(a,r,n=3)

    def test_unknown_missing_partialshape_and_dtype_rejected(self):
        for mutate in [
            lambda a:a.__setitem__('extra',np.zeros(1,dtype=np.float32)),
            lambda a:a.__setitem__('step_unverified',np.zeros(1,dtype=np.float32)),
            lambda a:a.pop('step_Hp'),
            lambda a:a.__setitem__('checkpoint_block_partials',np.zeros((1,3,39),dtype=np.float32)),
            lambda a:a.__setitem__('checkpoint_block_partials',np.zeros((1,120),dtype=np.float32)),
            lambda a:a.__setitem__('last_q',a['last_q'].astype(np.float64)),
        ]:
            a,r=arrays();mutate(a)
            with self.assertRaises(AssertionError):audit.trace_inventory(a,r,n=3)

    def test_new_namespace_and_frozen_numerical_dependencies(self):
        self.assertEqual(audit.OVERNIGHT.name,'overnight_research_20260910')
        self.assertEqual(audit.RESIDENT.parent,audit.OVERNIGHT)
        for name,digest in audit.REVIEW_PINS.items():
            self.assertEqual(audit.sha(Path(audit.__file__).with_name(name)),digest)
        self.assertEqual(audit.sha(audit.HERE/'PLAN.md'),audit.PLAN_SHA)
        self.assertEqual(audit.sha(audit.HERE/'budget-ledger-v1.json'),audit.LEDGER_SHA)
        self.assertEqual(audit.sha(audit.HERE/'driver.py'),audit.DRIVER_SHA)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=len(r.failures),errors=len(r.errors),actual_source_array_reads=0,solver_calls=0,
        whole_process_cpu_seconds=time.process_time(),active_wall_seconds=time.perf_counter()-START)
    with (a.output/'result.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt));raise SystemExit(0 if r.wasSuccessful() else 2)
