"""Tiny saved-evidence mutations only; never execute a real cohort case."""
import ast
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import audit_saved as a
import prepare

P,G,R=a.helpers('0'*64)


def fixture():
    path=G.PARENT.parent/'test_audit_saved.py'
    a.need(a.identity(path)['sha256']=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803','Pinned tiny saved fixture')
    nodes=[n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='fixture']
    scope=dict(np=np,a=R);exec(compile(ast.Module(body=nodes,type_ignores=[]),'tiny-fixture','exec'),scope)
    result,trace,chi,B,w=scope['fixture']()
    for name in ('sum32_projection_search','sum32_projection_residual','projection32_search','projection32_residual'):result['counts'][name]=2
    result['counts']['global_scalar_reductions_fp32']=21
    result['checkpoints'][0]['counts_before']['global_scalar_reductions_fp32']=14
    result['checkpoints'][0]['counts_after_online']['global_scalar_reductions_fp32']=21
    return result,trace,chi,B,w


def model_record(case):
    result,*_=fixture();records=[]
    census=dict(rows=2,coefficient_terms=2,pairwise_padded_leaves=2,pairwise_padding_zeros=0,pairwise_tree_additions=0)
    for index,purpose in enumerate(('krylov','checkpoint'),1):
        arm=case[purpose+'_arm'];order='adjacent_pairtree_zero_padded' if arm=='pairwise' else 'increasing_column'
        record=dict(index=index,purpose=purpose,arm=arm,accumulation_order=order,owner_merge=False,
            completed=True,coefficient_terms=2,rows_completed=2)
        if arm=='pairwise':record.update(padded_leaves=2,padding_zeros=0,tree_additions=0)
        records.append(record)
        result['counts'].update({'coefficient_multiplications_'+purpose:2,'fullrow_model_calls_requested_'+purpose:1,
            'fullrow_model_calls_completed_'+purpose:1,'fullrow_'+arm+'_products_'+purpose:1,
            'fullrow_'+arm+'_terms_'+purpose:2,'fullrow_rows_completed_'+purpose:2})
    if case['checkpoint_label']=='pairwise':
        for name in ('padded_leaves','padding_zeros','tree_additions'):result['counts']['fullrow_pairwise_'+name+'_checkpoint']=census['pairwise_'+name]
    result['counts'].update(fullrow_model_calls_requested=2,fullrow_model_calls_completed=2)
    result['fullrow_model_calls']=records;return result,census


def report(case):
    result,census=model_record(case);_,trace,chi,B,w=fixture()
    replay=R.replay(result,trace,chi,B,w)
    endpoint=R.original_auditor().quality(sparse.eye(2,format='csr',dtype='f8'),np.asarray([-1.,1.]),np.asarray([1.,-1.]),np.asarray([1.,-1.]))
    return dict(case_id=case['case_id'],case=case,status=a.PASS,qualified=True,scientific_attempts=1,
        completed_scientific_outcome=True,full_replay_performed=True,replay=replay,endpoint=endpoint,
        model_ledger=a.verify_model_ledger(result,case,2,census,complete=True),actual_reported_counts=result['counts'])


class Tests(unittest.TestCase):
    def test_closed12_plan_and_no_production_outputs(self):
        plan=prepare.prospective()
        self.assertEqual(plan['case_order'],[c['case_id'] for c in a.CASES]);self.assertEqual(len(a.CASES),12)
        self.assertEqual(set(plan['frames']),{'998','1004','1010','1016'})
        self.assertEqual(plan['online_eta'],1e-6);self.assertEqual(plan['offline_eta'],1e-6)
        self.assertFalse((a.HERE/'plan.json').exists());self.assertFalse((a.HERE/'cases').exists())
        self.assertFalse((a.HERE/'batch-v1').exists())

    def test_both_threshold_scopes_and_saved_intermediate_witness(self):
        result,trace,chi,B,w=fixture();hq=R.add(-chi,R.mul(chi,np.float32(2**-20)));grad=R.add(hq,chi)
        fresh=-R.project(grad,2);eta=R.div(R.norm(fresh),trace['denominator'])
        self.assertGreater(eta,np.float32(5e-7));self.assertLessEqual(eta,np.float32(1e-6))
        for key,value in [('checkpoint_Hq32',hq),('checkpoint_g32',grad),('checkpoint_r_fresh32',fresh)]:trace[key][0]=value
        trace['checkpoint_eta32'][0]=eta;result['checkpoints'][0]['eta_online']=float(eta)
        self.assertEqual(R.replay(result,trace,chi,B,w)['logical_scalar_reductions'],21)
        self.assertEqual(R.ONLINE,R.replay.__globals__['ONLINE']);self.assertEqual(R.XI,np.float32(2**-24))
        strict=a.load(a.STOP,a.STOP_SHA,'strict_test').load_parent().helpers('0'*64).parent('0'*64)
        old=strict.recurrence_helpers(strict.helpers())
        with self.assertRaises(ValueError):old.replay(result,trace,chi,B,w)

    def test_P2_sites_and_corrupt_trace(self):
        result,trace,chi,B,w=fixture();calls=[];scope=R.replay.__globals__;old=scope['project']
        def project(v,passes):calls.append(passes);return old(v,passes)
        with patch.dict(scope,project=project):R.replay(result,trace,chi,B,w)
        self.assertEqual(calls,[2,2,1,2,2,2])
        v=np.asarray([1,2,4],dtype='f4');self.assertNotEqual(old(v,1).tobytes(),old(v,2).tobytes())
        trace['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(result,trace,chi,B,w)

    def test_all12_policy_ledgers_and_wrong_arm(self):
        for case in a.CASES:
            result,census=model_record(case)
            self.assertTrue(a.verify_model_ledger(result,case,2,census,True)['complete_successful_path'])
            result['fullrow_model_calls'][1]['arm']='invalid'
            with self.assertRaises(ValueError):a.verify_model_ledger(result,case,2,census,True)

    def test_pairwise_structural_census_and_counter_mutation(self):
        matrix=sparse.csr_matrix(np.asarray([[1,2,3],[0,1,0]],dtype='f4'))
        c=a.row_census(matrix);self.assertEqual((c['coefficient_terms'],c['pairwise_padded_leaves'],c['pairwise_padding_zeros'],c['pairwise_tree_additions']),(4,5,1,3))
        result,census=model_record(a.CASES[1]);result['counts']['fullrow_pairwise_tree_additions_checkpoint']+=1
        with self.assertRaises(ValueError):a.verify_model_ledger(result,a.CASES[1],2,census,True)

    def test_partial_call_retained_without_full_path_claim(self):
        case=a.CASES[0];result,census=model_record(case)
        record=result['fullrow_model_calls'][1];record['completed']=False
        del record['coefficient_terms'];del record['rows_completed']
        for name in ('fullrow_model_calls_completed_checkpoint','fullrow_naive_products_checkpoint','fullrow_naive_terms_checkpoint','fullrow_rows_completed_checkpoint'):result['counts'][name]=0
        result['counts']['fullrow_model_calls_completed']=1
        self.assertFalse(a.verify_model_ledger(result,case,2,census,False)['complete_successful_path'])
        with self.assertRaises(ValueError):a.verify_model_ledger(result,case,2,census,True)

    def test_summary_denominator_failure_and_cap_preserved(self):
        reports=[report(c) for c in a.CASES];summary=a.summarize(reports,G)
        self.assertEqual(summary['qualified_case_count'],12);self.assertEqual(summary['audited_outcome_count'],12)
        capped=reports[0];capped.update(status='PASS_AUDITED_ITERATION_CAP_OUTCOME',qualified=False)
        summary=a.summarize(reports,G)
        self.assertEqual(summary['audited_outcome_count'],12);self.assertEqual(summary['qualified_case_count'],11)
        self.assertFalse(summary['paired_comparisons'][0]['both_accepted']);self.assertIsNone(summary['paired_comparisons'][0]['candidate_minus_baseline_counts'])
        reports[1]=dict(case_id=a.CASES[1]['case_id'],case=a.CASES[1],status='FAIL_SAVED_CASE_AUDIT',qualified=False)
        summary=a.summarize(reports,G);self.assertEqual(summary['planned_case_count'],12);self.assertEqual(summary['audited_outcome_count'],11)
        with self.assertRaises(ValueError):a.summarize(reports[:-1],G)
        reports[-1]=reports[0]
        with self.assertRaises(ValueError):a.summarize(reports,G)

    def test_missing_replay_endpoint_count_and_wrong_total_fail_closed(self):
        base=report(a.CASES[0]);self.assertTrue(a.audited(base))
        for name in ('replay','endpoint','actual_reported_counts','model_ledger'):
            bad=copy.deepcopy(base);del bad[name];self.assertFalse(a.audited(bad))
        bad=copy.deepcopy(base);bad['actual_reported_counts']['global_scalar_reductions_fp32']+=1;self.assertFalse(a.audited(bad))
        bad=copy.deepcopy(base);bad['endpoint']['offline_joint_pass']=False;bad['status']='FAIL_INDEPENDENT_ENDPOINT_GATES';bad['qualified']=False
        self.assertTrue(a.audited(bad));self.assertFalse(G.qualified(bad))

    def test_frame_input_identity_guard_executes(self):
        case=a.CASES[0];pin=dict(bytes=1,sha256='a'*64);inputs={'frame':'998'}
        plan=dict(inputs=inputs,nnz=2,model_scope='toy')
        result=dict(status='FAILED_BEFORE_SOLVE',scientific_attempts=0,counts={},case_id=case['case_id'],case=case,
            plan=pin,runner=pin,frame=998,cpu_only=True,native_execution=False,native_prediction=False,
            reference_read_by_candidate=False,compiler_invocations=0,performance_claimed=False,
            inner_search_passes=2,inner_residual_passes=2,model_scope='toy',inputs=inputs,zero_start=True,vectors=pin,arrays={})
        intent=dict(case=case,plan=pin,runner=pin,scientific_attempts_max=1,automatic_retry=False,outer_seconds=120,cooperative_seconds=110)
        def read(path):
            parts=Path(path).parts
            if 'cases' in parts:return intent if Path(path).name=='intent.json' else result
            return {}
        with patch.object(P,'read',side_effect=read),patch.object(P,'identity',return_value=pin),patch.object(G,'verify_watchdog',return_value=False),patch.object(P,'verify_model_ledger',return_value={}),patch.object(R,'archive',return_value={}):
            got=P.audit_case(case,plan,G,R,{},{});self.assertEqual(got['status'],'NOT_QUALIFIED_INCOMPLETE_OR_NONACCEPTED_CPU_CASE')
            result['frame']=997;self.assertEqual(P.audit_case(case,plan,G,R,{}, {})['status'],'FAIL_SAVED_CASE_AUDIT')
            result['frame']=998;result['inputs']={'frame':'1004'};self.assertEqual(P.audit_case(case,plan,G,R,{}, {})['status'],'FAIL_SAVED_CASE_AUDIT')
            result['inputs']=inputs;result['zero_start']=False;self.assertEqual(P.audit_case(case,plan,G,R,{}, {})['status'],'FAIL_SAVED_CASE_AUDIT')

    def test_cap_process_boundary_and_no_solver_import(self):
        cap=dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1)
        self.assertTrue(P.complete_process(cap,'ITERATION_CAP',False));cap['failure']='timeout'
        self.assertFalse(P.complete_process(cap,'ITERATION_CAP',False))
        tree=ast.parse(Path(a.__file__).read_bytes());names=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        self.assertNotIn('core',names);self.assertNotIn('model',names)

    def test_actual_frame_reference_inverse_and_preparation_joins(self):
        cohort=a.load(a.COHORT,a.COHORT_SHA,'synthetic_frame_reference')
        n=3000;h=sparse.eye(n,format='csr',dtype='f4');chi=np.tile(np.asarray([1.,-1.],dtype='f4'),1500)
        p=np.roll(np.arange(n,dtype='i8'),17);inverse=np.argsort(p).astype('i8')
        vectors=dict(chi=chi,B=np.ones(n,dtype='f4'),w=np.ones(n,dtype='f4'))
        permutation=dict(new_to_old=p,old_to_new=inverse)
        reference=dict(q_kkt=-chi.astype('f8'),lambda_kkt=np.asarray(0.,dtype='f8'))
        rec=lambda name:dict(path=name,bytes=1,sha256='a'*64)
        inputs={name:rec(name) for name in ('h32_csr.npz','solver-inputs.npz','permutation.npz')}
        refs=dict(frames={'998':dict(preparation_result=rec('prep'),reference_vectors=rec('ref'))})
        prep=dict(status='PASS_REPRESENTED_H32_REFERENCE',timestep=998,failed_gates=[],geometry=dict(n=n,nnz=n),
            outputs={name:dict(bytes=1,sha256='a'*64) for name in ('solver-only/h32_csr.npz','solver-only/solver-inputs.npz','reference/reference-vectors.npz')})
        objects={'solver-inputs.npz':vectors,'permutation.npz':permutation,'ref':reference}
        helper=SimpleNamespace(archive=lambda path:objects[str(path)],original_auditor=R.original_auditor)
        frame=dict(frame=998,n=n,nnz=n,inputs=inputs)
        with patch.object(a,'load',return_value=cohort),patch.object(cohort,'pinned',side_effect=lambda rec:Path(rec['path'])),patch.object(cohort,'read',return_value=prep),patch.object(cohort,'identity',return_value=dict(bytes=1,sha256='a'*64)),patch.object(sparse,'load_npz',return_value=h):
            problem,census=a.frame_problem(a.CASES[0],frame,refs,helper)
            self.assertEqual(census['coefficient_terms'],n);self.assertEqual(problem['kkt_relative_residual'],0)
            self.assertTrue(np.array_equal(problem['vectors']['chi'],chi[p]))
            self.assertTrue(np.array_equal(problem['vectors']['chi'][problem['inverse']],chi))
            prep['outputs']['solver-only/h32_csr.npz']['sha256']='b'*64
            with self.assertRaises(ValueError):a.frame_problem(a.CASES[0],frame,refs,helper)
            prep['outputs']['solver-only/h32_csr.npz']['sha256']='a'*64
            permutation['old_to_new']=np.arange(n,dtype='i8')
            with self.assertRaises(ValueError):a.frame_problem(a.CASES[0],frame,refs,helper)
            permutation['old_to_new']=inverse;reference['q_kkt'][0]+=1e-3
            with self.assertRaises(ValueError):a.frame_problem(a.CASES[0],frame,refs,helper)
            reference['q_kkt'][0]-=1e-3;prep['timestep']=1004
            with self.assertRaises(ValueError):a.frame_problem(a.CASES[0],frame,refs,helper)


if __name__=='__main__':unittest.main(verbosity=2)
