"""Synthetic saved-output checks, including capped outcomes; no actual case audit."""
import ast
import copy
import sys
import unittest
import numpy as np
from scipy import sparse
import audit_saved as a
P=a.parent('0'*64);G=P.helpers();R=P.recurrence_helpers(G)
CENSUS=dict(rows=2,coefficient_terms=2,minimum_row_terms=1,maximum_row_terms=1)

def fixture(case):
    path=G.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Pinned tiny recurrence fixture')
    tree=ast.parse(path.read_text(encoding='utf-8'));functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    a.need(len(functions)==1,'One tiny fixture');scope={'np':np,'a':R}
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),scope)
    result,trace,chi,b,w=scope['fixture']();counts=result['counts']
    counts.update(coefficient_multiplications_krylov=2,coefficient_multiplications_checkpoint=2,
        csr_products_krylov=1,csr_logical_accumulated_entries_krylov=2,
        fullrow_model_calls_requested=1,fullrow_model_calls_completed=1,fullrow_rows_completed_checkpoint=2)
    counts['fullrow_'+case['arm']+'_products_checkpoint']=1;counts['fullrow_'+case['arm']+'_terms_checkpoint']=2
    result['fullrow_model_calls']=[dict(index=1,purpose='checkpoint',arm=case['arm'],accumulation_order='increasing_column',
        owner_merge=False,completed=True,coefficient_terms=2,rows_completed=2)]
    return result,trace,chi,b,w

def report(case):
    result,trace,chi,b,w=fixture(case)
    return dict(case_id=case['case_id'],status=a.PASS,qualified=True,scientific_attempts=1,full_replay_performed=True,
        completed_scientific_outcome=True,endpoint={'offline_joint_pass':True},replay=R.replay(result,trace,chi,b,w),
        model_ledger=a.verify_model_ledger(result,case,2,CENSUS,complete=True))

class Tests(unittest.TestCase):
    def test_both_ledgers_and_conditional_replay(self):
        reports=[report(case) for case in a.CASES];summary=a.summarize(reports,G)
        self.assertEqual(summary['qualified_case_count'],2);self.assertEqual(summary['audited_outcome_count'],2)
        self.assertEqual(summary['status'],'PASS_BOTH_FULLROW_OUTCOMES_AUDITED')
        for item in reports:self.assertFalse(item['replay']['H_products_independently_replayed'])

    def test_exact_model_record_and_counter_mutations_fail(self):
        for key,value in [('arm','neumaier'),('owner_merge',True),('accumulation_order','reverse'),('rows_completed',1),('coefficient_terms',3),('purpose','krylov')]:
            result,*_=fixture(a.CASES[0]);result['fullrow_model_calls'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,CENSUS)
        for key in ('fullrow_model_calls_requested','fullrow_model_calls_completed','fullrow_rows_completed_checkpoint','fullrow_naive_terms_checkpoint','csr_products_krylov'):
            result,*_=fixture(a.CASES[0]);result['counts'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,CENSUS)
        result,*_=fixture(a.CASES[0]);result['counts']['owner_first_naive_products_checkpoint']=1
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,CENSUS)

    def test_partial_and_empty_failures_retained(self):
        result,*_=fixture(a.CASES[0]);record=result['fullrow_model_calls'][0]
        record.update(completed=False);del record['coefficient_terms'];del record['rows_completed']
        for name in ('fullrow_model_calls_completed','fullrow_rows_completed_checkpoint','fullrow_naive_products_checkpoint','fullrow_naive_terms_checkpoint'):result['counts'][name]=0
        value=a.verify_model_ledger(result,a.CASES[0],2,CENSUS)
        self.assertEqual(value['requested_calls'],1);self.assertEqual(value['completed_calls'],0)
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,CENSUS,complete=True)
        value=a.verify_model_ledger(dict(counts={},fullrow_model_calls=[]),a.CASES[0],2,CENSUS)
        self.assertEqual(value['requested_calls'],0)

    def test_conditional_replay_rejects_tampered_vector_and_short_cap(self):
        result,trace,chi,b,w=fixture(a.CASES[0]);trace['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(result,trace,chi,b,w)
        result,trace,chi,b,w=fixture(a.CASES[0]);result['status']='ITERATION_CAP';result['steps'][-1]['transition']='RETURN_CAP'
        with self.assertRaises(ValueError):R.replay(result,trace,chi,b,w)

    def test_cap_is_audited_outcome_not_accepted_or_infrastructure_failure(self):
        reports=[report(case) for case in a.CASES]
        reports[0].update(status=a.CAP_PASS,qualified=False)
        summary=a.summarize(reports,G);self.assertEqual(summary['audited_outcome_count'],2);self.assertEqual(summary['qualified_case_count'],1)
        outer=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(outer,'ITERATION_CAP',False))
        outer['failure']='timeout';self.assertFalse(P.complete_process(outer,'ITERATION_CAP',False))
        endpoint=dict(projected_relative_residual=1.3e-6,scaled_neutrality=1e-9,offline_joint_pass=False)
        self.assertEqual(P.terminal_interpretation('ITERATION_CAP',endpoint)['classification'],'CAPPED_TERMINAL_INDEPENDENT_ENDPOINT_FAILURE')

    def test_no_case_omission_or_pass_default(self):
        reports=[report(case) for case in a.CASES]
        with self.assertRaises(ValueError):a.summarize(reports[:1],G)
        for key in ('endpoint','replay','model_ledger','scientific_attempts','full_replay_performed'):
            changed=copy.deepcopy(reports);del changed[0][key]
            self.assertEqual(a.summarize(changed,G)['qualified_case_count'],1)

    def test_exact_watchdog_and_structural_census(self):
        case=a.CASES[0]['case_id'];command=[sys.executable,'-B',str((a.HERE/'run_case.py').resolve()),'--plan-sha256','0'*64,'--case-id',case]
        intent=dict(command=command,processes=0,limit_seconds=120.0,known_terminated=False,failure=None)
        result=dict(command=command,processes=1,limit_seconds=120.0,known_terminated=True,failure=None,returncode=0,wall_seconds=1,cpu_seconds=1,passed=True)
        self.assertTrue(G.verify_watchdog(intent,result,case))
        result['processes']=2
        with self.assertRaises(ValueError):G.verify_watchdog(intent,result,case)
        self.assertEqual(a.row_census(sparse.eye(2,format='csr',dtype='f4')),CENSUS)

if __name__=='__main__':unittest.main(verbosity=2)
