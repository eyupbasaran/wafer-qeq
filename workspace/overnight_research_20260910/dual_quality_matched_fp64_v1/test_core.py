"""Tiny conventional-PCG, charge-sign, freeze and failure accounting tests."""
from pathlib import Path
import argparse,io,json,math,unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import base_contract as b
import dual_core as d

def toy():
    n=12;h=np.eye(n)*4
    for i in range(n):h[i,(i+1)%n]=h[(i+1)%n,i]=-.5
    chi=np.sin(np.arange(n)*.73)+np.arange(n)/7
    kkt=np.block([[h,np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    solved=np.linalg.solve(kkt,np.r_[-chi,0.])
    return sparse.csr_matrix(h),chi.astype('f8'),solved[:n],solved[n],np.arange(n).reshape(-1,3)

class Tests(unittest.TestCase):
    def run_toy(self,**kw):
        h,chi,qref,lam,g=toy();saved={}
        def emit(name,arrays,record):saved[name]=({k:v.copy() for k,v in arrays.items()},record)
        end,r,trace=d.observe(h,chi,qref,b.CholeskyBlocks(h,g,True),checkpoint=emit,**kw)
        return h,chi,qref,lam,end,r,saved
    def test_exact_base_file_preserved(self):
        here=Path(__file__).resolve().parent;source=here.parent/'saved_control_accuracy_screen_v1/solver_core.py'
        self.assertEqual((here/'base_contract.py').read_bytes(),source.read_bytes())
    def test_joint_solution_sign_and_first_crossings(self):
        h,chi,qref,lam,end,r,saved=self.run_toy()
        self.assertEqual(r['status'],'PASS_TIGHT_JOINT_GATE')
        np.testing.assert_allclose(end['q'],qref,rtol=0,atol=1e-8)
        self.assertAlmostEqual(r['lambda_kkt'],-r['u']);self.assertAlmostEqual(r['lambda_kkt'],lam,places=8)
        self.assertLess(np.max(np.abs(h@end['q']+chi+r['lambda_kkt'])),1e-8)
        for name,eta,qerr in b.MILESTONES:
            first=next(i for i in range(1,r['last_completed_pair']+1) if all((saved[f'pair-{i:04d}'][1]['metrics']['true_eta']<=eta,
                saved[f'pair-{i:04d}'][1]['metrics']['charge_error_max']<=qerr,saved[f'pair-{i:04d}'][1]['metrics']['neutrality_abs']<=1e-10)))
            self.assertEqual(r['milestones'][name]['pair_round'],first)
    def test_t_freezes_early_and_performs_no_more_work(self):
        _,_,_,_,end,r,saved=self.run_toy();self.assertGreater(r['last_completed_pair'],1)
        self.assertEqual(r['counts']['t_updates'],1);self.assertEqual(r['counts']['t_H_aux_certificate'],1);self.assertEqual(r['counts']['t_freezes'],1)
        t=saved['pair-0001'][0]['t_x_after']
        for step in range(2,r['last_completed_pair']+1):
            arr,record=saved[f'pair-{step:04d}'];np.testing.assert_array_equal(arr['t_x_after'],t)
            self.assertEqual(record['rhs']['t']['status'],'FROZEN_NO_WORK');self.assertNotIn('t_Hp',arr)
    def test_every_matvec_and_recurrence_saved(self):
        h,chi,_,_,_,r,saved=self.run_toy()
        for name,(a,record) in saved.items():
            if name=='initial':continue
            for label in d.LABELS:
                rr=record['rhs'][label]
                if rr['frozen_before']:continue
                np.testing.assert_array_equal(a[label+'_Hp'],h@a[label+'_p_before'])
                np.testing.assert_array_equal(a[label+'_x_updated'],a[label+'_x_before']+rr['alpha']*a[label+'_p_before'])
                np.testing.assert_array_equal(a[label+'_r_updated'],a[label+'_r_before']-rr['alpha']*a[label+'_Hp'])
                if 'beta' in rr:np.testing.assert_array_equal(a[label+'_p_next'],a[label+'_z_next']+rr['beta']*a[label+'_p_before'])
            np.testing.assert_array_equal(a['Hq'],h@a['q_after']);np.testing.assert_array_equal(a['q_after'],a['s_x_after']-record['u']*a['t_x_after'])
        c=r['counts'];self.assertEqual(c['H_charge_certificate'],c['completed_pair_rounds'])
        self.assertEqual(c['H_total'],sum(c[l+'_H_krylov']+c[l+'_H_aux_certificate'] for l in d.LABELS)+c['H_charge_certificate'])
        self.assertEqual(c['B_setup_actions'],0);self.assertEqual(c['C_actions'],0)
        self.assertEqual(c['logical_scalar_reductions'],sum(c[k] for k in d.GLOBAL_REDUCTIONS)+sum(c[l+'_'+k] for l in d.LABELS for k in d.RHS_REDUCTIONS))
    def test_zero_charge_initial_solution_no_solve_or_H_zero(self):
        h,chi,qref,_,g=toy();end,r,_=d.observe(h,np.ones(12),np.zeros(12),b.CholeskyBlocks(h,g,True))
        self.assertEqual(r['status'],'PASS_TIGHT_JOINT_GATE');self.assertEqual(r['counts']['H_total'],0);self.assertEqual(r['counts']['B_total_actions'],0)
        self.assertIsNone(r['u']);self.assertIsNone(r['lambda_kkt'])
    def test_cap_keeps_one_complete_pair_without_beta(self):
        _,_,_,_,_,r,saved=self.run_toy(maxiter=1)
        self.assertEqual(r['status'],'CAP_WITHOUT_TIGHT_GATE');self.assertEqual(r['last_completed_pair'],1)
        self.assertEqual(r['counts']['H_total'],4);self.assertEqual(r['counts']['B_total_actions'],2)
        self.assertNotIn('beta',saved['pair-0001'][1]['rhs']['s'])
    def test_wrong_reference_cannot_pass_when_both_auxiliaries_freeze(self):
        h,chi,qref,_,g=toy();end,r,_=d.observe(h,chi,qref+.1,b.CholeskyBlocks(h,g,True))
        self.assertEqual(r['status'],'AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET')
        self.assertEqual(r['frozen'],dict(s=True,t=True));self.assertIsNone(r['milestones']['primary'])
    def test_fixed_guard_failure_preserves_partial_round(self):
        h,chi,qref,_,g=toy();calls=[];saved={}
        def guard():
            calls.append(1)
            if len(calls)==4:raise TimeoutError('synthetic guard before t update')
        end,r,_=d.observe(h,chi,qref,b.CholeskyBlocks(h,g,True),guard=guard,checkpoint=lambda n,a,v:saved.update({n:(a,v)}))
        self.assertEqual(r['status'],'RESOURCE_OR_TIME_BOUND');self.assertEqual(r['counts']['s_updates'],1);self.assertEqual(r['counts']['t_updates'],0)
        self.assertEqual(r['counts']['H_charge_certificate'],0);self.assertFalse(r['endpoint_q_matches_latest_auxiliaries'])
        self.assertIn('s_x_updated',saved['pair-0001'][0]);self.assertEqual(r['last_completed_pair'],0)
    def test_writer_error_not_retried(self):
        h,chi,qref,_,g=toy();calls=[]
        def fail(n,a,r):calls.append(n);raise OSError('synthetic writer')
        _,r,_=d.observe(h,chi,qref,b.CholeskyBlocks(h,g,True),checkpoint=fail)
        self.assertEqual(r['status'],'BREAKDOWN_OR_ERROR');self.assertEqual(calls,['initial']);self.assertEqual(r['counts']['H_total'],0)
    def test_negative_curvature_not_repaired(self):
        n=6;h=np.ones((n,n))*2;np.fill_diagonal(h,1.);h=sparse.csr_matrix(h);chi=np.arange(n,dtype='f8')-2.5
        saved={};_,r,_=d.observe(h,chi,np.zeros(n),b.CholeskyBlocks(h,np.arange(n).reshape(-1,3),True),checkpoint=lambda n,a,v:saved.update({n:(a,v)}))
        self.assertEqual(r['status'],'BREAKDOWN_OR_ERROR');self.assertEqual(r['counts']['s_H_krylov'],1)
        self.assertEqual(r['counts']['s_updates'],0);self.assertIn('s_Hp',saved['pair-0001'][0])
    def test_false_recursive_freeze_candidate_continues_without_repair(self):
        h,chi,qref,_,g=toy();real=np.linalg.norm;calls=[];saved={}
        # Fifth norm call is the first s recursive norm, after joint2+aux2 norms.
        def norm(v,*args,**kwargs):
            calls.append(1);return 0. if len(calls)==5 else real(v,*args,**kwargs)
        with patch.object(d.np.linalg,'norm',side_effect=norm):
            _,r,_=d.observe(h,chi,qref,b.CholeskyBlocks(h,g,True),maxiter=1,checkpoint=lambda n,a,v:saved.update({n:(a,v)}))
        self.assertEqual(r['counts']['s_false_freeze_candidates'],1);self.assertFalse(r['frozen']['s'])
        self.assertEqual(r['counts']['residual_replacements'],0);self.assertEqual(r['counts']['restarts'],0)
        self.assertEqual(saved['pair-0001'][1]['rhs']['s']['status'],'FALSE_RECURSIVE_FREEZE_CANDIDATE')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);out=p.parse_args().output;out.mkdir();stream=io.StringIO()
    files=[Path(__file__),Path(__file__).with_name('dual_core.py'),Path(__file__).with_name('base_contract.py')];before={x.name:b.sha(x) for x in files}
    r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));assert before=={x.name:b.sha(x) for x in files}
    with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
    b.write_json(out/'result.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        source_hashes=before,maximum_test_rows=12,actual_source_preparations=0,actual_source_cases=0))
    print(stream.getvalue());raise SystemExit(0 if r.wasSuccessful() else 1)
