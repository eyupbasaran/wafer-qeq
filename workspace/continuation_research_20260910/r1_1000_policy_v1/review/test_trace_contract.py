"""Synthetic diagonal controls only; no actual source or saved policy reads."""
import time
START=time.perf_counter()
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
from audit_trace import audit_trace
from trace_contract import trace_inventory,prefix_check

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import core


def toy(arm,zero=False):
    H=sparse.diags(np.linspace(2,9,3000,dtype=np.float32),format='csr')
    chi=np.full(3000,2,dtype=np.float32) if zero else np.sin(np.arange(3000,dtype=np.float32)).astype(np.float32)
    B=np.ones(3000,dtype=np.float32)
    _,stop,state=core.iterate(H,chi,B,B.copy(),arm,maxiter=3)
    record=dict(status=stop['status'],steps=copy.deepcopy(state['steps']),
        checkpoints=copy.deepcopy(state['checkpoints']),
        preconditioner_events=copy.deepcopy(state['preconditioners']),counts=dict(state['counts']))
    return H,chi,B,core.arrays(state),record


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.cases={arm:toy(arm) for arm in ('csr','pairwise','blocked')}

    def audit(self,arm,case):
        H,chi,B,a,r=case
        trace_inventory(a,r,3000,arm)
        return audit_trace(H,chi,B,B.copy(),arm,a,r,maxiter=3)

    def test_all_three_complete_controls(self):
        for arm,case in self.cases.items():
            result=self.audit(arm,case)
            self.assertEqual((result['updates'],result['checkpoints'],result['restarts']),(3,1,0))
            self.assertEqual(result['audit_only_H_applications'],4)
            self.assertEqual(result['audit_blocked_H_equivalents'],1 if arm=='blocked' else 0)

    def test_zero_rhs_first_return_for_all_arms(self):
        for arm in self.cases:
            result=self.audit(arm,toy(arm,True))
            self.assertEqual((result['updates'],result['checkpoints'],result['first_online_step']),(0,1,0))

    def test_closed_abi_rejects_unknown_keys_shapes_dtypes(self):
        for arm,case in self.cases.items():
            _,_,_,old,r=case
            mutations=[lambda a:a.__setitem__('extra',np.zeros(1,dtype=np.float32)),
                lambda a:a.__setitem__('extra_step',np.zeros((3,3000),dtype=np.float32)),
                lambda a:a.__setitem__('step_Hp',a['step_Hp'][:2]),
                lambda a:a.__setitem__('step_Hp',a['step_Hp'].astype(np.float64)),
                lambda a:a.__setitem__('ordinary_beta_step',a['ordinary_beta_step'].astype(np.int32))]
            if arm=='blocked':mutations.append(lambda a:a.__setitem__('checkpoint_block_partials',a['checkpoint_block_partials'][:,:,:39]))
            for change in mutations:
                a=copy.deepcopy(old);change(a)
                with self.assertRaises(AssertionError):trace_inventory(a,r,3000,arm)

    def test_arithmetic_ledger_and_first_return_corruptions(self):
        for arm,case in self.cases.items():
            H,chi,B,aa,rr=case
            mutations=[lambda a,r:a['step_Hp'].__setitem__((0,0),np.float32(123)),
                lambda a,r:r['checkpoints'][0].__setitem__('online_candidate',True),
                lambda a,r:r['counts'].__setitem__('H_applications_completed',999)]
            if arm=='blocked':mutations.append(lambda a,r:a['checkpoint_block_partials'].__setitem__((0,0,1),np.float32(1)))
            for change in mutations:
                a=copy.deepcopy(aa);r=copy.deepcopy(rr);change(a,r)
                with self.assertRaises(AssertionError):self.audit(arm,(H,chi,B,a,r))

    def test_prefix_same_three_controls(self):
        _,_,_,previous,pr=self.cases['csr']
        for arm in ('pairwise','blocked'):
            _,_,_,current,record=self.cases[arm]
            result=prefix_check(current,record,previous,pr)
            self.assertEqual(result['completed_update_prefix'],3)
            self.assertIsNone(result['first_changed_checkpoint_index'])

    def test_prefix_changed_boundary_and_corruption(self):
        _,_,_,aa,rr=self.cases['csr']
        a=copy.deepcopy(aa);r=copy.deepcopy(rr)
        a['checkpoint_Hq32'][0,0]=np.nextafter(a['checkpoint_Hq32'][0,0],np.float32(np.inf))
        result=prefix_check(a,r,aa,rr)
        self.assertEqual((result['first_changed_checkpoint_index'],result['first_changed_checkpoint_step']),(0,3))
        for change in [lambda x,y:x['checkpoint_q_before'].__setitem__((0,0),np.float32(123)),
                       lambda x,y:x['step_Hp'].__setitem__((0,0),np.float32(123)),
                       lambda x,y:y['checkpoints'][0].__setitem__('step',2),
                       lambda x,y:x.__setitem__('d',np.array(123,dtype=np.float32))]:
            b=copy.deepcopy(a);s=copy.deepcopy(r);change(b,s)
            with self.assertRaises(AssertionError):prefix_check(b,s,aa,rr)

    def test_unchanged_helpers_and_no_solver_import(self):
        pins={'audit_trace.py':'27babda1b50ba8bbb0d4c30b15b0f0e5ca0c4f60f7eaa96b70c37f06b4badd9c',
              'independent_association.py':'7cdaacf1cfa5dbf5cb9f5d5203afb1d22cdad88369a815eb25f47480eacf828c'}
        for name,pin in pins.items():
            data=(ROOT/'review'/name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),pin)
            self.assertNotIn('import core',data.decode());self.assertNotIn('.iterate(',data.decode())


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),actual_source_reads=0,
        actual_saved_policy_reads=0,source_solver_runs=0,scope='Synthetic diagonal controls only',
        whole_process_cpu_seconds=time.process_time(),active_wall_seconds=time.perf_counter()-START)
    with (args.output/'result.json').open('x') as stream:json.dump(receipt,stream,indent=2)
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
