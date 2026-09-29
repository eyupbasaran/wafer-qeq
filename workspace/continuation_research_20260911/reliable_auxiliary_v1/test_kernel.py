"""Tiny synthetic policy/arithmetic tests; no prescribed data or reference solves."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'linear_q_v1/candidate'))
import core
import kernel

F = np.float32


def old_kernel():
    path = HERE.parent/'source_dual_history_v1/kernel.py'
    spec = importlib.util.spec_from_file_location('pinned_old_aux_for_tiny_test',path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def controlled_core(accepted_checks=(), corrupt_kahan=None):
    class Ops(core.Ops):
        def __init__(self,*args):
            super().__init__(*args)
            self.check_index = 0
            if corrupt_kahan is not None:
                self.kahan = corrupt_kahan

        def online(self,q,den):
            values = list(super().online(q,den))
            values[3] = F(0 if self.check_index in accepted_checks else 1)
            values[6] = F(0)
            self.check_index += 1
            return tuple(values)

    class Controller:
        ONLINE_TOL = core.ONLINE_TOL
        U32 = core.U32
        NumericalBreakdown = core.NumericalBreakdown

    Controller.Ops = Ops
    return Controller


def inputs(matrix=None,chi=None):
    H = csr_matrix(np.asarray(matrix if matrix is not None else [[1,0],[0,1]],dtype=F))
    n = H.shape[0]
    chi = np.asarray(chi if chi is not None else np.arange(n)-F(n-1)/F(2),dtype=F)
    B = np.divide(F(1),H.diagonal(),dtype=F)
    sh = np.zeros((4,n),dtype=F); th = np.zeros_like(sh)
    return H,chi,B,B.copy(),sh,th


class KernelTests(unittest.TestCase):
    def run_case(self,args=None,checker=core):
        records = []
        def emit(kind,label,arrays,metadata):
            json.dumps(metadata,allow_nan=False)
            self.assertTrue(all(isinstance(v,np.ndarray) and not v.dtype.hasobject for v in arrays.values()))
            records.append((kind,label,{k:v.copy() for k,v in arrays.items()},metadata))
        state = {}
        result = kernel.run_frame(*(args or inputs()),checker,state=state,emit=emit)
        return result,records,state

    def test_fixed_policy_and_identity_first_accept(self):
        self.assertEqual((kernel.MAX_UPDATES,kernel.MAX_ROUNDS),(400,8))
        result,records,_ = self.run_case()
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        self.assertEqual(result['updates'],dict(s=1,t=1))
        self.assertEqual(result['refinement_rounds'],0)
        self.assertEqual([r[0] for r in records],['prediction','solve','solve','check'])
        self.assertEqual(result['counts']['charge']['H32_checkpoint'],1)
        self.assertEqual(result['counts']['extra']['reconstruction_reductions'],2)
        self.assertTrue(np.array_equal(result['q'],np.array([.5,-.5],dtype=F)))

    def test_source_initial_recurrence_and_elementary_counts_match(self):
        args = inputs([[2,.2,.1],[.2,3,.3],[.1,.3,4]],[-1,.4,2])
        result,records,_ = self.run_case(args,controlled_core({0}))
        old = old_kernel()
        expected = {}
        for rhs in ('s','t'):
            record = next(r for r in records if r[1] == rhs+'-initial')
            a = record[2]
            prior = old.solve(args[0],a['b'],args[2],a['x0'],imax=400)['arrays']
            for name in prior:
                self.assertTrue(np.array_equal(a[name].view('u4'),prior[name].view('u4')),name)
            for name,value in old.counts(record[3]['updates'],3,args[0].nnz).items():
                expected[name] = expected.get(name,0)+value
        for name,value in expected.items():
            self.assertEqual(result['counts']['auxiliary'][name],value,name)

    def test_last_update_target_and_charge_accept_precede_caps(self):
        with patch.object(kernel,'MAX_UPDATES',1):
            result,_,_ = self.run_case()
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        self.assertTrue(all(s['status']=='INNER_CANDIDATE' for s in result['solves']))

    def test_finite_capped_endpoints_both_run_then_paid_check(self):
        args = inputs([[2,.5],[.5,3]],[-1,2])
        with patch.object(kernel,'MAX_UPDATES',1):
            result,records,_ = self.run_case(args,controlled_core({0}))
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        self.assertTrue(all(s['status']=='INNER_UPDATE_CAP' for s in result['solves']))
        self.assertEqual([r[0] for r in records],['prediction','solve','solve','check'])

    def test_both_budget_cap_only_after_failed_gate(self):
        with patch.object(kernel,'MAX_UPDATES',1):
            result,records,_ = self.run_case(checker=controlled_core())
        self.assertEqual(result['status'],'BOTH_UPDATE_CAP')
        self.assertEqual(records[-1][0],'check')
        self.assertFalse(any(r[0]=='residual' for r in records))

    def test_exact_zero_skip_still_checks_and_can_accept(self):
        result,records,_ = self.run_case(checker=controlled_core({1}))
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        residuals = [r for r in records if r[0]=='residual']
        self.assertEqual([r[3]['disposition'] for r in residuals],['EXACT_ZERO','EXACT_ZERO'])
        self.assertEqual(len(result['solves']),2)
        self.assertTrue(result['checks'][-1]['auxiliaries_unchanged'])
        self.assertEqual(result['counts']['auxiliary']['fresh_residual_H_products'],2)
        self.assertEqual(result['counts']['charge']['H32_checkpoint'],2)

    def test_stagnation_after_failed_paid_second_gate(self):
        result,records,_ = self.run_case(checker=controlled_core())
        self.assertEqual(result['status'],'STAGNATION')
        self.assertEqual(records[-1][0],'check')
        self.assertEqual(len(result['checks']),2)

    def test_round_cap_precedes_unchanged_stagnation_and_accept_precedes_both(self):
        with patch.object(kernel,'MAX_ROUNDS',1):
            rejected,_,_ = self.run_case(checker=controlled_core())
            accepted,_,_ = self.run_case(checker=controlled_core({1}))
        self.assertEqual(rejected['status'],'ROUND_CAP')
        self.assertEqual(accepted['status'],'FIRST_ACCEPTED')

    def test_actual_tiny_refinement_relative_rho_first_crossing(self):
        args = inputs([[2,.2,.1],[.2,3,.3],[.1,.3,4]],[-1,.4,2])
        result,records,_ = self.run_case(args,controlled_core({1}))
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        solves = [r for r in records if r[0]=='solve' and r[3]['role']=='refinement']
        self.assertTrue(solves)
        for _,label,a,m in solves:
            residual = next(r for r in records if r[1]==label.replace('-refine-','-residual-'))[2]
            target = np.multiply(F(.01),residual['rho0'],dtype=F)
            self.assertEqual(a['rho_target'].view('u4'),target.view('u4'))
            self.assertTrue(np.all(a['x0']==0))
            self.assertTrue(np.all(a['Hx0']==0))
            self.assertTrue(np.all(a['rho'][:-1]>target))
            self.assertLessEqual(a['rho'][-1],target)
            self.assertEqual(len(a['beta']),m['updates'])
            self.assertEqual(len(a['d']),m['updates']+1)
        self.assertEqual(result['counts']['auxiliary']['initial_H_products'],len(result['solves']))

    def test_exhausted_rhs_emits_freeze_without_phantom_fresh_H(self):
        H = [[2,.5,0,.5],[.5,2,.5,0],[0,.5,2,.5],[.5,0,.5,2]]
        args = inputs(H,[1,2,4,8])
        with patch.object(kernel,'MAX_UPDATES',2):
            result,records,_ = self.run_case(args,controlled_core({1}))
        self.assertEqual(result['status'],'FIRST_ACCEPTED')
        rs = [r for r in records if r[0]=='residual']
        self.assertEqual(rs[0][3]['disposition'],'BUDGET_EXHAUSTED')
        self.assertEqual(set(rs[0][2]),{'x'})
        self.assertEqual(rs[1][3]['disposition'],'EXACT_ZERO')
        self.assertEqual(result['counts']['auxiliary']['fresh_residual_H_products'],1)

    def test_zero_rho_nonzero_fresh_residual_is_breakdown_not_skip(self):
        args = inputs(chi=[0,0])
        checker = controlled_core(corrupt_kahan=lambda x:np.full_like(x,F(1e-30)))
        result,records,_ = self.run_case(args,checker)
        self.assertEqual(result['status'],'NUMERICAL_BREAKDOWN')
        failure = records[-1]
        self.assertEqual(failure[0],'residual')
        self.assertEqual(failure[3]['disposition'],'NUMERICAL_BREAKDOWN')
        self.assertTrue(np.any(failure[2]['r']!=0))
        self.assertEqual(failure[2]['rho0'],0)

    def test_inputs_and_histories_are_never_modified(self):
        args = inputs([[2,.2,.1],[.2,3,.3],[.1,.3,4]],[-1,.4,2])
        copies = [a.copy() for a in args[1:]]
        self.run_case(args,controlled_core({1}))
        for actual,before in zip(args[1:],copies):
            self.assertTrue(np.array_equal(actual.view('u4'),before.view('u4')))

    def test_guard_and_emit_failures_propagate_without_history_commit(self):
        calls = []
        def guard():
            calls.append(1)
            if len(calls)==3: raise TimeoutError('synthetic bound')
        state = {}
        with self.assertRaises(TimeoutError):
            kernel.run_frame(*inputs(),core,guard=guard,state=state)
        self.assertIsNotNone(state.get('active_solve'))
        def emit(*args): raise OSError('synthetic output failure')
        with self.assertRaises(OSError): kernel.run_frame(*inputs(),core,emit=emit)


if __name__ == '__main__':
    unittest.main()
