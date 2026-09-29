"""Synthetic saved-evidence tests only; no source case or actual output audit."""
import ast
import copy
import sys
import unittest
import numpy as np
from scipy import sparse
import audit_saved as a
G=a.helpers();P=G.replay_helpers()

def fixture(case):
    path=G.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Preserved small synthetic fixture')
    tree=ast.parse(path.read_text(encoding='utf-8'));function=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    a.need(len(function)==1,'One exact fixture function');scope={'np':np,'a':P}
    exec(compile(ast.Module(body=function,type_ignores=[]),str(path),'exec'),scope)
    result,trace,chi,B,w=scope['fixture']();counts=result['counts']
    counts.update(coefficient_multiplications_krylov=2,coefficient_multiplications_checkpoint=2,
        csr_products_krylov=1,csr_logical_accumulated_entries_krylov=2,
        owner_first_model_calls_requested=1,owner_first_model_calls_completed=1,owner_first_present_partials_checkpoint=2)
    counts['owner_first_'+case['arm']+'_products_checkpoint']=1;counts['owner_first_'+case['arm']+'_terms_checkpoint']=2
    result['owner_first_model_calls']=[dict(index=1,purpose='checkpoint',arm=case['arm'],own='north',owner_interleave=case['owner_interleave'],
        completed=True,coefficient_terms=dict(north=1,south=1),owner_partials_consumed=2)]
    return result,trace,chi,B,w

CENSUS=dict(coefficient_terms=dict(north=1,south=1),present_row_blocks=2)

def report(case):
    r,t,chi,B,w=fixture(case)
    return dict(case_id=case['case_id'],status=a.PASS,qualified=True,scientific_attempts=1,full_replay_performed=True,
        endpoint={'offline_joint_pass':True},replay=P.replay(r,t,chi,B,w),model_ledger=a.verify_model_ledger(r,case,2,CENSUS,complete=True))

class Tests(unittest.TestCase):
    def test_frozen_source_plan_verification_does_not_read_actual_cases(self):
        self.assertEqual(a.verify_plan()['cases'],list(a.CASES))

    def test_all_four_synthetic_accepted_ledgers_and_conditional_recurrence(self):
        reports=[report(case) for case in a.CASES]
        self.assertEqual(a.summarize(reports,G)['qualified_case_count'],4)
        for r in reports:
            self.assertFalse(r['replay']['H_products_independently_replayed'])
            self.assertFalse(r['model_ledger']['H_products_independently_replayed'])

    def test_partial_failed_call_keeps_requested_cost_without_success_formula(self):
        case=a.CASES[0];r,*_=fixture(case)
        r['owner_first_model_calls'][0]=dict(index=1,purpose='checkpoint',arm=case['arm'],own='north',owner_interleave=case['owner_interleave'],completed=False)
        for key in ('owner_first_model_calls_completed','owner_first_present_partials_checkpoint','owner_first_naive_products_checkpoint','owner_first_naive_terms_checkpoint'):r['counts'][key]=0
        value=a.verify_model_ledger(r,case,2,CENSUS)
        self.assertEqual(value['requested_calls'],1);self.assertEqual(value['completed_calls'],0)
        self.assertFalse(value['complete_successful_path'])
        with self.assertRaises(ValueError):a.verify_model_ledger(r,case,2,CENSUS,complete=True)

    def test_empty_pre_execution_failure_is_visible_and_valid_partial_ledger(self):
        value=a.verify_model_ledger(dict(counts={},owner_first_model_calls=[]),a.CASES[0],2,CENSUS)
        self.assertEqual(value['requested_calls'],0);self.assertFalse(value['complete_successful_path'])

    def test_model_call_order_arm_own_counts_and_present_blocks_are_exact(self):
        changes=[('index',2),('own','south'),('arm','neumaier'),('owner_interleave','west_then_east'),
                 ('purpose','krylov'),('owner_partials_consumed',1),('coefficient_terms',dict(north=2,south=0)),('completed',False)]
        for key,value in changes:
            r,*_=fixture(a.CASES[0]);r['owner_first_model_calls'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(r,a.CASES[0],2,CENSUS)

    def test_all_work_counters_and_unexpected_arithmetic_rejected(self):
        keys=('H32_krylov','H32_checkpoint','coefficient_multiplications_krylov','coefficient_multiplications_checkpoint',
            'csr_products_krylov','owner_first_model_calls_requested','owner_first_model_calls_completed',
            'owner_first_present_partials_checkpoint','owner_first_naive_terms_checkpoint')
        for key in keys:
            r,*_=fixture(a.CASES[0]);r['counts'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(r,a.CASES[0],2,CENSUS)
        r,*_=fixture(a.CASES[0]);r['counts']['owner_first_neumaier_products_checkpoint']=1
        with self.assertRaises(ValueError):a.verify_model_ledger(r,a.CASES[0],2,CENSUS)

    def test_conditional_replay_rejects_mutated_vector_and_scalar_counter(self):
        r,t,chi,B,w=fixture(a.CASES[0]);t['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):P.replay(r,t,chi,B,w)
        r,t,chi,B,w=fixture(a.CASES[0]);r['counts']['global_scalar_reductions_fp32']+=1
        with self.assertRaises(ValueError):P.replay(r,t,chi,B,w)

    def test_sparse_geometry_census_from_tiny_number_of_entries(self):
        rows=np.asarray([0,0,0,120,120,120],dtype='i4');cols=np.asarray([0,1,75,0,3,75],dtype='i4')
        h=sparse.csr_matrix((np.ones(6,dtype='f4'),(rows,cols)),shape=(3000,3000))
        self.assertEqual(a.geometry_census(h),dict(coefficient_terms=dict(north=4,south=2),present_row_blocks=4))

    def test_watchdog_exact_new_case_path_and_caps(self):
        case_id=a.CASES[0]['case_id'];command=[sys.executable,'-B',str((a.HERE/'run_case.py').resolve()),'--plan-sha256',a.PLAN_SHA,'--case-id',case_id]
        intent=dict(command=command,processes=0,limit_seconds=120.0,known_terminated=False,failure=None)
        done=dict(command=command,processes=1,limit_seconds=120.0,known_terminated=True,failure=None,returncode=0,wall_seconds=1,cpu_seconds=1,passed=True)
        self.assertTrue(G.verify_watchdog(intent,done,case_id))
        for key,value in [('limit_seconds',180),('processes',2),('cpu_seconds',121),('known_terminated',False)]:
            bad=copy.deepcopy(done);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):G.verify_watchdog(intent,bad,case_id)
        with self.assertRaises(ValueError):G.verify_watchdog(intent,done,a.CASES[1]['case_id'])
        done.update(returncode=2,passed=False);self.assertFalse(G.verify_watchdog(intent,done,case_id))

    def test_missing_or_unqualified_case_never_hidden_by_aggregate(self):
        reports=[report(case) for case in a.CASES]
        with self.assertRaises(ValueError):a.summarize(reports[:-1],G)
        for field in ('endpoint','replay','model_ledger','scientific_attempts','full_replay_performed'):
            changed=copy.deepcopy(reports);del changed[0][field]
            self.assertEqual(a.summarize(changed,G)['qualified_case_count'],3)
        changed=copy.deepcopy(reports);changed[0]['model_ledger']['complete_successful_path']=False
        self.assertEqual(a.summarize(changed,G)['qualified_case_count'],3)
        changed=copy.deepcopy(reports);changed[0]['endpoint']['offline_joint_pass']=False
        self.assertEqual(a.summarize(changed,G)['qualified_case_count'],3)

if __name__=='__main__':unittest.main(verbosity=2)
