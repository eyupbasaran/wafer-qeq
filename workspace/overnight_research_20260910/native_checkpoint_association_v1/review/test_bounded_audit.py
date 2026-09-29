"""Synthetic-only final receipt and one-child wrapper gates; no source arrays."""
import time
START = time.perf_counter()
import ast
import copy
import json
from pathlib import Path
import unittest
import audit_actual_v2 as audit
import launch_audit_once as wrapper


class Gates(unittest.TestCase):
    def production(self):
        return dict(status='COMPLETE_ONE_SAVED_ASSOCIATION_EVALUATION', no_retries=True,
                    child=dict(accepted=True, termination_ambiguous=False, returncode=0),
                    producer_result_sha256=wrapper.RESULT_SHA,
                    aggregate_wall_seconds=8.974122100000386, aggregate_cpu_seconds=9.0)

    def budget(self):
        return dict(prior_wall_seconds=8., prior_cpu_seconds=8., cap_seconds=30.,
                    cutoff_utc='2026-09-10T04:30:00+00:00', aggregate_wall_seconds=8.8,
                    aggregate_cpu_seconds=8.7, new_active_wall_seconds=.8,
                    new_process_cpu_seconds=.7, checks=8)

    def test_prior_binding_and_negative_captures(self):
        p=self.production()
        self.assertEqual(wrapper.approved_prior(p), (9.974122100000386, 10.))
        for key,value in [('status','PARTIAL'),('no_retries',False),
                          ('producer_result_sha256','wrong'),
                          ('aggregate_wall_seconds',float('nan')),
                          ('aggregate_cpu_seconds',29.)]:
            q=copy.deepcopy(p);q[key]=value
            with self.assertRaises(AssertionError):wrapper.approved_prior(q)
        for key,value in [('accepted',False),('termination_ambiguous',True),('returncode',2)]:
            q=copy.deepcopy(p);q['child'][key]=value
            with self.assertRaises(AssertionError):wrapper.approved_prior(q)

    def test_allowance_reserves_cleanup_and_finalization(self):
        self.assertAlmostEqual(wrapper.child_allowance(10.,10.,.25,.125,60.),8.75)
        self.assertAlmostEqual(wrapper.child_allowance(10.,10.,.25,.125,12.),1.)
        self.assertLessEqual(wrapper.child_allowance(20.,20.,0.,0.,60.),0.)
        for bad in (float('nan'),float('inf'),-1.):
            with self.assertRaises(AssertionError):wrapper.child_allowance(bad,10.,0.,0.,60.)

    def test_child_acceptance_rejects_ambiguous_or_error(self):
        good=dict(accepted=True,termination_ambiguous=False,returncode=0)
        wrapper.child_status(good)
        for key,value in [('accepted',False),('termination_ambiguous',True),('returncode',2),
                          ('error','bad'),('kill_error','bad'),('termination_error','bad'),
                          ('termination_probe_error','bad')]:
            q=dict(good);q[key]=value
            with self.assertRaises(AssertionError):wrapper.child_status(q)

    def test_final_receipt_exact_closure_and_progression(self):
        b=self.budget();f=dict(b,aggregate_wall_seconds=8.9,aggregate_cpu_seconds=8.8,
                              new_active_wall_seconds=.9,new_process_cpu_seconds=.8,checks=9)
        r=dict(status='EVALUATION_RETURN_READY',result_sha256='pinned',budget=f)
        self.assertIs(audit.check_final_receipt(r,'pinned',b),f)
        for key,value in [('status','PARTIAL'),('result_sha256','wrong'),('extra',1)]:
            q=copy.deepcopy(r);q[key]=value
            with self.assertRaises(AssertionError):audit.check_final_receipt(q,'pinned',b)
        for key,value in [('aggregate_wall_seconds',8.7),('aggregate_cpu_seconds',30.),
                          ('prior_wall_seconds',9.),('checks',7),('cap_seconds',31.),
                          ('new_process_cpu_seconds',float('nan'))]:
            q=copy.deepcopy(r);q['budget'][key]=value
            with self.assertRaises(AssertionError):audit.check_final_receipt(q,'pinned',b)
        for key in ('status','result_sha256','budget'):
            q=copy.deepcopy(r);del q[key]
            with self.assertRaises(AssertionError):audit.check_final_receipt(q,'pinned',b)

    def test_v2_numerical_helpers_identical_and_final_closure(self):
        here=Path(__file__).parent
        a=ast.parse((here/'audit_actual.py').read_text())
        b=ast.parse((here/'audit_actual_v2.py').read_text())
        for name in ('expected_counts','verify_arrays'):
            fa=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name)
            fb=next(n for n in b.body if isinstance(n,ast.FunctionDef) and n.name==name)
            self.assertEqual(ast.dump(fa),ast.dump(fb))
        source=(here/'audit_actual_v2.py').read_text()
        self.assertIn("'final-receipt.json'",source)
        self.assertEqual(audit.PINS['execution_contract'],audit.CONTRACT_SHA)
        self.assertIn('args.prior_wall+time.perf_counter()-START',source)
        self.assertIn('args.prior_cpu+time.process_time()',source)

    def test_exactly_one_helper_call_no_retry_or_source_loader(self):
        source=Path(wrapper.__file__).read_text();tree=ast.parse(source)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and n.func.attr=='run_child']
        self.assertEqual(len(calls),1)
        self.assertFalse(any(isinstance(n,(ast.While,ast.AsyncFor)) for n in ast.walk(tree)))
        self.assertNotIn('numpy',source);self.assertNotIn('scipy',source)
        self.assertNotIn('helper.launch(',source)
        self.assertEqual(wrapper.SOURCES['audit_actual_v2.py'],wrapper.sha(Path(audit.__file__)))
        self.assertEqual(wrapper.HELPER_SHA,wrapper.sha(wrapper.ROOT/'launch_once.py'))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Gates))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
                 failures=len(result.failures),errors=len(result.errors),source_array_reads=0,
                 real_child_launches=0,wall_seconds=time.perf_counter()-START,
                 whole_process_cpu_seconds=time.process_time())
    with (args.output/'result.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
