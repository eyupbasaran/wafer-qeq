"""Tiny source/saved-vector tests; no source cases, solver core or H model run."""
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
OLD_TEST=a.PARENT.parent/'test_audit_saved.py'
a.need(a.identity(OLD_TEST)['sha256']=='e20fafe87edb11e2d9eb094a1399205f3449169e77fdfcdac8f4f9a6850d993f','Pinned synthetic parent tests')
nodes=[n for n in ast.parse(OLD_TEST.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name in ('fixture','model_record','report')]
scope=dict(np=np,a=a,G=G,R=R,sparse=sparse,ast=ast)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'inherited-tiny-fixtures','exec'),scope)
fixture,model_record,report=(scope[n] for n in ('fixture','model_record','report'))


class Tests(unittest.TestCase):
    def test_exact_six_cases_and_policy_scopes(self):
        self.assertEqual([(c['ordering_label'],c['checkpoint_label']) for c in a.CASES],[(o,l) for o in a.ORDERINGS for l in a.LABELS])
        self.assertEqual(len(a.CASES),6)
        self.assertEqual(R.ONLINE,R.replay.__globals__['ONLINE']);self.assertEqual(R.ONLINE,np.float32(1e-6))
        self.assertEqual(R.XI,np.float32(2**-24))
        self.assertFalse((a.HERE/'plan.json').exists());self.assertFalse((a.HERE/'cases').exists())

    def test_nonselfinverse_coordinates_and_full_sparse_bit_roundtrip(self):
        p=np.asarray([2,0,3,1],dtype='i8');inverse=np.argsort(p)
        self.assertFalse(np.array_equal(p,inverse))
        original=np.asarray([[4,.5,0,0],[.5,5,.25,0],[0,.25,6,.125],[0,0,.125,7]],dtype='f4')
        h=sparse.csr_matrix(original);selected=h[p,:][:,p].tocsr();selected.sort_indices()
        recovered=selected[inverse,:][:,inverse].tocsr();recovered.sort_indices()
        for name in ('data','indices','indptr'):self.assertEqual(getattr(recovered,name).tobytes(),getattr(h,name).tobytes())
        q=np.asarray([1,2,4,8],dtype='f4');qnew=q[p]
        self.assertEqual(qnew[inverse].tobytes(),q.tobytes());self.assertNotEqual(qnew[p].tobytes(),q.tobytes())
        self.assertEqual((selected.astype('f8')@qnew.astype('f8'))[inverse].tobytes(),(h.astype('f8')@q.astype('f8')).tobytes())

    def test_selected_order_guard_rejects_wrong_label_or_input(self):
        case=a.CASES[0];plan=dict(ordering_label='identity',inputs={'permutation':'identity'})
        result=copy.deepcopy(plan);a.verify_selected_order(result,case,plan)
        for bad in (dict(result,ordering_label='seed1'),dict(result,inputs={'permutation':'seed1'})):
            with self.assertRaises(ValueError):a.verify_selected_order(bad,case,plan)

    def test_all_policy_ledgers_and_mutated_arm(self):
        for case in a.CASES:
            result,census=model_record(case)
            self.assertTrue(a.verify_model_ledger(result,case,2,census,True)['recorded_counts_verified'])
            result['fullrow_model_calls'][1]['arm']='wrong'
            with self.assertRaises(ValueError):a.verify_model_ledger(result,case,2,census,True)

    def test_P2_recurrence_trace_and_scalar_counter_mutations(self):
        result,trace,chi,B,w=fixture();calls=[];env=R.replay.__globals__;original=env['project']
        def project(v,passes):calls.append(passes);return original(v,passes)
        with patch.dict(env,project=project):R.replay(result,trace,chi,B,w)
        self.assertEqual(calls,[2,2,1,2,2,2])
        broken=copy.deepcopy(trace);broken['step_q_after'].view('u4')[0,0]^=np.uint32(1)
        with self.assertRaises(ValueError):R.replay(result,broken,chi,B,w)
        result['counts']['global_scalar_reductions_fp32']+=1
        with self.assertRaises(ValueError):R.replay(result,trace,chi,B,w)

    def test_all_six_denominator_caps_and_failures_retained(self):
        reports=[report(c) for c in a.CASES];summary=a.summarize(reports,G)
        self.assertEqual(summary['qualified_case_count'],6);self.assertEqual(summary['audited_outcome_count'],6)
        reports[0].update(status='PASS_AUDITED_ITERATION_CAP_OUTCOME',qualified=False)
        summary=a.summarize(reports,G)
        self.assertEqual(summary['audited_outcome_count'],6);self.assertEqual(summary['qualified_case_count'],5)
        self.assertIsNone(summary['paired_comparisons'][0]['candidate_minus_baseline_counts'])
        reports[1]=dict(case_id=a.CASES[1]['case_id'],case=a.CASES[1],status='FAIL_SAVED_CASE_AUDIT',qualified=False)
        summary=a.summarize(reports,G);self.assertEqual(summary['planned_case_count'],6);self.assertEqual(summary['audited_outcome_count'],5)
        with self.assertRaises(ValueError):a.summarize(reports[:-1],G)
        reports[-1]=reports[0]
        with self.assertRaises(ValueError):a.summarize(reports,G)

    def test_missing_endpoint_replay_and_counts_do_not_qualify(self):
        base=report(a.CASES[0]);self.assertTrue(a.audited(base))
        for name in ('replay','endpoint','actual_reported_counts','model_ledger'):
            bad=copy.deepcopy(base);del bad[name];self.assertFalse(a.audited(bad))
        bad=copy.deepcopy(base);bad['actual_reported_counts']['global_scalar_reductions_fp32']+=1;self.assertFalse(a.audited(bad))

    def test_original_reference_join_under_both_selected_permutations(self):
        cohort=a.M.load(a.M.COHORT,a.M.COHORT_SHA,'ordering_tiny_reference')
        n=3000;h=sparse.eye(n,format='csr',dtype='f4');chi=np.arange(n,dtype='f4')-np.float32(1499.5)
        vectors=dict(chi=chi,B=np.ones(n,dtype='f4'),w=np.ones(n,dtype='f4'))
        reference=dict(q_kkt=-chi.astype('f8'),lambda_kkt=np.asarray(0.,dtype='f8'))
        rec=lambda name:dict(path=name,bytes=1,sha256='a'*64)
        inputs={name:rec(name) for name in ('h32_csr.npz','solver-inputs.npz','permutation.npz')}
        refs=dict(frames={'998':dict(preparation_result=rec('prep'),reference_vectors=rec('ref'))})
        prep=dict(status='PASS_REPRESENTED_H32_REFERENCE',timestep=998,failed_gates=[],geometry=dict(n=n,nnz=n),
            outputs={name:dict(bytes=1,sha256='a'*64) for name in ('solver-only/h32_csr.npz','solver-only/solver-inputs.npz','reference/reference-vectors.npz')})
        for case in (a.CASES[0],a.CASES[3]):
            p,inverse=prepare.permutation(n,case['ordering_label'])
            permutation=dict(new_to_old=p,old_to_new=inverse)
            objects={'solver-inputs.npz':vectors,'permutation.npz':permutation,'ref':reference}
            helper=SimpleNamespace(archive=lambda path:objects[str(path)],original_auditor=R.original_auditor)
            ordering=dict(frame=998,n=n,nnz=n,inputs=inputs,ordering_label=case['ordering_label'])
            with patch.object(a.M,'load',return_value=cohort),patch.object(cohort,'pinned',side_effect=lambda rec:Path(rec['path'])),patch.object(cohort,'read',return_value=prep),patch.object(cohort,'identity',return_value=dict(bytes=1,sha256='a'*64)),patch.object(sparse,'load_npz',return_value=h):
                problem,census=a.frame_problem(case,ordering,refs,helper)
                self.assertEqual(problem['kkt_relative_residual'],0);self.assertEqual(census['coefficient_terms'],n)
                self.assertEqual(problem['vectors']['chi'][problem['inverse']].tobytes(),chi.tobytes())
                permuted_q=reference['q_kkt'][p]
                quality=problem['original'].quality(problem['h64'],problem['chi'],permuted_q[problem['inverse']],problem['reference'])
                self.assertTrue(quality['offline_joint_pass'])
                if case['ordering_label']=='seed1':
                    wrong=problem['original'].quality(problem['h64'],problem['chi'],permuted_q[p],problem['reference'])
                    self.assertFalse(wrong['offline_joint_pass'])
                permutation['old_to_new']=np.roll(inverse,1)
                with self.assertRaises(ValueError):a.frame_problem(case,ordering,refs,helper)

    def test_no_solver_import_or_H_recomputation(self):
        text=Path(a.__file__).read_text();tree=ast.parse(text)
        modules=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        self.assertNotIn('core',modules);self.assertNotIn('model',modules)
        self.assertNotIn('Hproduct(',text);self.assertNotIn('local_partials(',text)
        self.assertTrue(P.complete_process(dict(returncode=2,failure=None,known_terminated=True,passed=False,wall_seconds=1,cpu_seconds=1),'ITERATION_CAP',False))

    def test_actual_frame998_setup_both_new_orders_without_solver(self):
        frame,refs,_=prepare.input_bindings()
        original=sparse.load_npz(frame['inputs']['h32_csr.npz']['path'])
        for case in (a.CASES[0],a.CASES[3]):
            p,inverse=prepare.permutation(3000,case['ordering_label'])
            perm_path=str(a.HERE/'permutations-v1'/(case['ordering_label']+'.npz'))
            def archive(path):
                return dict(new_to_old=p,old_to_new=inverse) if str(path)==perm_path else R.archive(path)
            helper=SimpleNamespace(archive=archive,original_auditor=R.original_auditor)
            inputs=dict(frame['inputs']);inputs['permutation.npz']=dict(path=perm_path)
            ordering=dict(frame,inputs=inputs,ordering_label=case['ordering_label'])
            problem,census=a.frame_problem(case,ordering,refs,helper)
            self.assertLess(problem['kkt_relative_residual'],1e-11)
            self.assertEqual(census['coefficient_terms'],frame['nnz'])
            selected=original[p,:][:,p].tocsr();selected.sort_indices()
            recovered=selected[inverse,:][:,inverse].tocsr();recovered.sort_indices()
            for name in ('data','indices','indptr'):
                self.assertEqual(getattr(recovered,name).tobytes(),getattr(original,name).tobytes())
            for name,value in R.archive(frame['inputs']['solver-inputs.npz']['path']).items():
                self.assertEqual(problem['vectors'][name][problem['inverse']].tobytes(),value.tobytes())


if __name__=='__main__':unittest.main(verbosity=2)
