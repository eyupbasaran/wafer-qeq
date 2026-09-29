"""Synthetic diagonal graph only; no source matrix/trajectory or child process."""
import time
START=time.perf_counter()
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
from audit_trace import audit_trace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import core


def toy(zero=False):
    H=sparse.diags(np.linspace(2,9,3000,dtype=np.float32),format='csr')
    chi=np.full(3000,2,dtype=np.float32) if zero else np.sin(np.arange(3000,dtype=np.float32)).astype(np.float32)
    B=np.ones(3000,dtype=np.float32)
    q,stop,state=core.iterate(H,chi,B,B.copy(),'blocked',maxiter=3)
    record=dict(status=stop['status'],steps=copy.deepcopy(state['steps']),
        checkpoints=copy.deepcopy(state['checkpoints']),preconditioner_events=copy.deepcopy(state['preconditioners']),counts=dict(state['counts']))
    return H,chi,B,core.arrays(state),record


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.case=toy()

    def run_case(self,case):
        H,chi,B,a,r=case
        return audit_trace(H,chi,B,B.copy(),'blocked',a,r,maxiter=3)

    def test_complete_synthetic_trace_and_every_partial(self):
        r=self.run_case(self.case)
        self.assertEqual((r['updates'],r['checkpoints'],r['restarts']),(3,1,0))
        self.assertEqual((r['audit_only_H_applications'],r['audit_blocked_H_equivalents']),(4,1))
        self.assertEqual(r['counts']['local_block_products_completed'],40)
        self.assertEqual(r['counts']['blocked_global_tree_additions_completed'],3000*63)

    def test_zero_projected_rhs(self):
        r=self.run_case(toy(True))
        self.assertEqual((r['updates'],r['checkpoints'],r['first_online_step']),(0,1,0))

    def test_partial_count_and_candidate_corruptions_rejected(self):
        for mutate in [
            lambda a,r:a['checkpoint_block_partials'].__setitem__((0,1,1),np.float32(1)),
            lambda a,r:a['checkpoint_Hq32'].__setitem__((0,0),np.float32(1)),
            lambda a,r:a.__setitem__('checkpoint_block_partials',a['checkpoint_block_partials'].astype(np.float64)),
            lambda a,r:r['counts'].__setitem__('local_block_products_completed',39),
            lambda a,r:r['checkpoints'][0]['counts_after_online'].__setitem__('blocked_checkpoint_H_completed',2),
            lambda a,r:r['checkpoints'][0].__setitem__('online_candidate',True),
            lambda a,r:r.__setitem__('status','NUMERICAL_BREAKDOWN'),
        ]:
            H,chi,B,aa,rr=self.case;a=copy.deepcopy(aa);r=copy.deepcopy(rr);mutate(a,r)
            with self.assertRaises((AssertionError,KeyError,IndexError)):
                self.run_case((H,chi,B,a,r))

    def test_no_recurrence_change_or_audit_solver_import(self):
        old=ast.parse((ROOT.parents[1]/'overnight_research_20260910/resident_fp32_stopping_v1/core.py').read_text())
        new=ast.parse((ROOT/'core.py').read_text())
        for name in ('iterate','reasons','save','PairwiseRows'):
            a=next(n for n in old.body if getattr(n,'name',None)==name)
            b=next(n for n in new.body if getattr(n,'name',None)==name)
            self.assertEqual(ast.dump(a),ast.dump(b))
        text=(ROOT/'review/audit_trace.py').read_text()
        self.assertNotIn('import core',text);self.assertNotIn('.iterate(',text)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    r=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
           failures=len(result.failures),errors=len(result.errors),actual_source_reads=0,
           scope='Synthetic3000-entry diagonal only; no actual workload or child process',
           whole_process_cpu_seconds=time.process_time(),wall_seconds=time.perf_counter()-START)
    with (a.output/'result.json').open('x') as f:json.dump(r,f,indent=2)
    print(json.dumps(r));raise SystemExit(0 if result.wasSuccessful() else 2)
