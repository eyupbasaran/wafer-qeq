"""Synthetic evidence tests only; no frozen source-case execution or audit."""
import ast
import copy
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
import audit_saved as a
P=a.replay_helpers()

def fixture():
    path=a.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Pinned synthetic fixture only')
    module=ast.parse(path.read_text(encoding='utf-8'))
    functions=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    a.need(len(functions)==1,'One exact synthetic fixture function')
    namespace={'a':P,'np':np}
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),namespace)
    return namespace['fixture']()

def model_result(case):
    result,trace,chi,B,w=fixture();counts=result['counts']
    purposes=['krylov','checkpoint'] if case['mode']=='all_products' else ['checkpoint']
    for purpose in ('krylov','checkpoint'):
        counts['coefficient_multiplications_'+purpose]=2
        if purpose in purposes:
            for suffix in ('requested','completed'):counts['directional_model_calls_'+suffix+'_'+purpose]=1
            counts['directional_neumaier_products_'+purpose]=1
            counts['directional_neumaier_terms_'+purpose]=2
        else:
            counts['csr_products_'+purpose]=1;counts['csr_logical_accumulated_entries_'+purpose]=2
    for suffix in ('requested','completed'):counts['directional_model_calls_'+suffix]=len(purposes)
    result['directional_model_calls']=[dict(index=i,purpose=purpose,own=case['own'],owner=case['owner'],
        completed=True,coefficient_terms=dict(north=1,south=1)) for i,purpose in enumerate(purposes,1)]
    return result,trace,chi,B,w

def good_report(case):
    result,trace,chi,B,w=model_result(case)
    return dict(case_id=case['case_id'],status=a.PASS,qualified=True,scientific_attempts=1,
        endpoint={'offline_joint_pass':True},full_replay_performed=True,
        replay=P.replay(result,trace,chi,B,w),model_ledger=a.verify_model_ledger(result,case,2,dict(north=1,south=1)))

def watchdog(case_id):
    command=[sys.executable,'-B',str((a.HERE/'run_case.py').resolve()),'--plan-sha256',a.PLAN_SHA,'--case-id',case_id]
    intent=dict(command=command,processes=0,limit_seconds=120.0,known_terminated=False,failure=None)
    result=dict(command=command,processes=1,limit_seconds=120.0,known_terminated=True,failure=None,
        returncode=0,wall_seconds=1.0,cpu_seconds=.5,passed=True)
    return intent,result

class Tests(unittest.TestCase):
    def test_parent_replay_and_all_four_synthetic_policy_ledgers(self):
        for case in a.CASES:
            with self.subTest(case=case):
                report=good_report(case);self.assertTrue(a.qualified(report))
                self.assertFalse(report['replay']['H_products_independently_replayed'])
                self.assertFalse(report['model_ledger']['H_products_independently_replayed'])

    def test_saved_vector_bit_change_rejected_by_reused_P1_replay(self):
        result,trace,chi,B,w=model_result(a.CASES[0]);trace['step_p'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)

    def test_extra_reduction_rejected(self):
        result,trace,chi,B,w=model_result(a.CASES[0]);result['counts']['global_scalar_reductions_fp32']+=1
        with self.assertRaises(ValueError):P.replay(result,trace,chi,B,w)

    def test_requested_completed_and_H_counters_all_checked(self):
        for key in ('directional_model_calls_requested','directional_model_calls_completed_checkpoint',
                    'directional_neumaier_terms_checkpoint','coefficient_multiplications_krylov','csr_products_krylov','H32_checkpoint'):
            result,*_=model_result(a.CASES[0]);result['counts'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,dict(north=1,south=1))

    def test_unexpected_arithmetic_counter_rejected(self):
        result,*_=model_result(a.CASES[0]);result['counts']['kahan_products_checkpoint']=1
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,dict(north=1,south=1))

    def test_model_call_completion_grouping_order_and_exact_terms(self):
        changes=[('completed',False),('own','south'),('owner','descending'),('index',2),
                 ('purpose','krylov'),('coefficient_terms',dict(north=2,south=0))]
        for key,value in changes:
            result,*_=model_result(a.CASES[0]);result['directional_model_calls'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[0],2,dict(north=1,south=1))
        result,*_=model_result(a.CASES[2]);result['directional_model_calls'].reverse()
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[2],2,dict(north=1,south=1))

    def test_geometric_census_own_chunk_boundary(self):
        # Tiny analogous geometry: two row bands, two column blocks, two columns per block.
        h=sparse.csr_matrix(np.ones((4,4),dtype='f4'))
        self.assertEqual(a.direction_terms(h,'north',row_band=2,column_band=2,chunk=1),dict(north=12,south=4))
        self.assertEqual(a.direction_terms(h,'south',row_band=2,column_band=2,chunk=1),dict(north=4,south=12))

    def test_watchdog_exact_case_count_command_bound(self):
        intent,result=watchdog(a.CASES[0]['case_id']);self.assertTrue(a.verify_watchdog(intent,result,a.CASES[0]['case_id']))
        for key,value in [('processes',2),('limit_seconds',180),('known_terminated',False),('cpu_seconds',121),('wall_seconds',float('nan'))]:
            bad=copy.deepcopy(result);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):a.verify_watchdog(intent,bad,a.CASES[0]['case_id'])
        with self.assertRaises(ValueError):a.verify_watchdog(intent,result,a.CASES[1]['case_id'])

    def test_failed_source_attempt_is_not_reclassified_successful(self):
        intent,result=watchdog(a.CASES[0]['case_id']);result.update(returncode=2,passed=False)
        self.assertFalse(a.verify_watchdog(intent,result,a.CASES[0]['case_id']))

    def test_all_four_cases_required_and_no_omission(self):
        reports=[good_report(case) for case in a.CASES]
        self.assertEqual(a.summarize(reports)['qualified_case_count'],4)
        with self.assertRaises(ValueError):a.summarize(reports[:-1])
        reports[-1]=copy.deepcopy(reports[0])
        with self.assertRaises(ValueError):a.summarize(reports)

    def test_a_PASS_string_cannot_hide_missing_endpoint_replay_or_counts(self):
        for field in ('endpoint','replay','model_ledger','scientific_attempts','full_replay_performed'):
            reports=[good_report(case) for case in a.CASES];del reports[0][field]
            with self.subTest(field=field):self.assertEqual(a.summarize(reports)['qualified_case_count'],3)
        reports=[good_report(case) for case in a.CASES];reports[0]['endpoint']['offline_joint_pass']=False
        self.assertEqual(a.summarize(reports)['qualified_case_count'],3)
        reports=[good_report(case) for case in a.CASES];del reports[0]['replay']['total_H']
        self.assertEqual(a.summarize(reports)['qualified_case_count'],3)

    def test_no_solver_or_Hproduct_import_in_auditor(self):
        tree=ast.parse(Path(a.__file__).read_text(encoding='utf-8'))
        imports=[node for node in ast.walk(tree) if isinstance(node,(ast.Import,ast.ImportFrom))]
        names=[node.module or '' for node in imports if isinstance(node,ast.ImportFrom)]
        names.extend(alias.name for node in imports if isinstance(node,ast.Import) for alias in node.names)
        self.assertFalse(any(name in ('run_case','adapter','core','model') for name in names))

if __name__=='__main__':unittest.main(verbosity=2)
