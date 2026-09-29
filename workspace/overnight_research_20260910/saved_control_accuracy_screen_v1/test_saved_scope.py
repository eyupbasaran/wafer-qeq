"""Synthetic partial ledger and fake batch only; no source or METIS execution."""
from pathlib import Path
import argparse,copy,io,json,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import inputs as inp
import screen as s
import solver_core as core

def partial():
    cases=[]
    for i,name in enumerate(inp.PARTITION_CASE_IDS[:3]):
        process=dict(wall_seconds=3. if i<2 else inp.PARTITION_SPENT-6.,limit_seconds=120,
            memory_limit=False,output_limit=False,monitor_error=None,termination_error=None,owned_descendants_after_exit=[],
            status='PASS_PROCESS' if i<2 else 'FAIL_PROCESS',returncode=0 if i<2 else 143,timeout=i==2)
        record=dict(case_id=name,process=process)
        if i<2:record['status']='CARDINALITY_INELIGIBLE'
        cases.append(record)
    operation=dict(status='FAIL_SOURCE_CASE',source_cases_started=3,cases=cases,source_case_wall_seconds=inp.PARTITION_SPENT,
        source_case_budget_seconds=900,local_solver_budget_remaining_seconds=900-inp.PARTITION_SPENT)
    audit=dict(status='PASS_INDEPENDENT_PARTIAL_PARTITION_OPERATION_AUDIT',source_partitions_pass=False,
        eligible_completed_cases=0,unrun_case_ids=list(inp.PARTITION_CASE_IDS[3:]),cut_cardinality_histogram={'0':65,'3':740,'4':195},
        cut_label_bitwise_equal=True,source_case_wall_seconds=inp.PARTITION_SPENT,remaining_local_solver_seconds=900-inp.PARTITION_SPENT)
    return operation,audit

class Tests(unittest.TestCase):
    def test_core_and_placement_exact_copies(self):
        original=s.HERE.parent/'standard_partition_solver_v1'
        for name in ('solver_core.py','placement.py'):
            self.assertEqual((s.HERE/name).read_bytes(),(original/name).read_bytes())
    def test_valid_partial_records_are_never_eligible_groups(self):
        records,spent=inp.partial_ledger(*partial())
        self.assertEqual([x['case_id'] for x in records],list(inp.PARTITION_CASE_IDS))
        self.assertEqual(spent,inp.PARTITION_SPENT);self.assertEqual(len(records),6)
        self.assertTrue(all(x['eligible_for_saved_control_screen'] is False and x['solver_status']=='NO_METIS_GROUP_SOLVE' for x in records))
    def test_completed_screen_relabeling_rejected(self):
        op,a=partial();op['status']='PASS_FIXED_PARTITION_SCREEN'
        with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_ineligible_cuts_cannot_be_relabeled_pass(self):
        op,a=partial();op['cases'][0]['status']='PASS_PARTITION_CASE'
        with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_timeout_requires_clean_termination(self):
        for key,val in [('timeout',False),('termination_error','unknown'),('monitor_error','unknown'),('owned_descendants_after_exit',[123]),('memory_limit',True)]:
            op,a=partial();op['cases'][2]['process'][key]=val
            with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_three_unrun_cases_must_remain_unrun(self):
        op,a=partial();a['unrun_case_ids']=a['unrun_case_ids'][1:]
        with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_all_original_spent_time_is_charged(self):
        for key,val in [('source_case_wall_seconds',6.),('local_solver_budget_remaining_seconds',900.)]:
            op,a=partial();op[key]=val
            with self.assertRaises(ValueError):inp.partial_ledger(op,a)
        op,a=partial();op['cases'][2]['process']['wall_seconds']-=1.
        with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_wrong_cardinality_and_seed_duplication_claim_rejected(self):
        for key,val in [('cut_cardinality_histogram',{'3':1000}),('cut_label_bitwise_equal',False),('eligible_completed_cases',1),('source_partitions_pass',True)]:
            op,a=partial();a[key]=val
            with self.assertRaises(ValueError):inp.partial_ledger(op,a)
    def test_partial_custody_failure_prevents_source_preparation(self):
        args=SimpleNamespace(output=OUT/self._testMethodName,partition_root=OUT/'unread',custody=OUT/'unread.json',custody_sha256='0'*64)
        with patch.object(s,'approved_partial_capture',side_effect=ValueError('synthetic custody mismatch')),patch.object(s,'authenticate_source') as source,patch.object(s,'saved_controls') as groups:
            with self.assertRaisesRegex(ValueError,'custody'):s.prepare(args)
        source.assert_not_called();groups.assert_not_called()
        self.assertFalse((args.output/'preparation.json').exists())
    def fake_batch(self,failure=None,clock=None):
        args=SimpleNamespace(output=OUT/self._testMethodName,preparation=OUT/'unread.json',preparation_sha256='a'*64)
        records,spent=inp.partial_ledger(*partial());meta=dict(partition_case_wall_seconds=spent,partition_cases=records)
        groups={name:np.arange(3).reshape(1,3) for name in inp.SAVED_CASE_IDS};calls=[]
        def fake(argv,**kw):
            name=argv[argv.index('--case-id')+1];calls.append((name,kw['timeout']));out=Path(argv[-1]);out.mkdir()
            record=dict(status='PASS_TIGHT_JOINT_GATE',case_id=name,preparation_sha256=args.preparation_sha256)
            if failure=='bad_identity':record['case_id']='unweighted_cut_seed0'
            if failure=='bad_status':record['status']='BREAKDOWN_OR_ERROR'
            core.write_json(out/'result.json',record)
            return SimpleNamespace(returncode=0)
        times=iter(clock or range(100))
        with patch.object(s,'load_preparation',return_value=(meta,groups,None,None)),patch.object(s.subprocess,'run',side_effect=fake),patch.object(s.time,'perf_counter',side_effect=lambda:next(times)):
            rc=s.run_batch(args)
        return rc,calls,json.loads((args.output/'batch.json').read_bytes())
    def test_exactly_four_saved_cases_and_adverse_ledger_preserved(self):
        rc,calls,result=self.fake_batch();self.assertEqual(rc,0)
        self.assertEqual([c[0] for c in calls],list(inp.SAVED_CASE_IDS))
        self.assertEqual(result['status'],'COMPLETE_FOUR_SAVED_CONTROL_SCREEN')
        self.assertFalse(result['standard_partition_comparison_complete'])
        self.assertEqual(result['partition_cases'],inp.partial_ledger(*partial())[0])
        self.assertAlmostEqual(result['shared_budget']['remaining_seconds'],900-inp.PARTITION_SPENT-4.)
    def test_saved_batch_bad_identity_stops(self):
        rc,calls,result=self.fake_batch('bad_identity');self.assertEqual(rc,2);self.assertEqual(len(calls),1)
        self.assertFalse(result['standard_partition_comparison_complete']);self.assertEqual(len(result['partition_cases']),6)
    def test_saved_batch_failed_status_stops(self):
        rc,calls,result=self.fake_batch('bad_status');self.assertEqual(rc,2);self.assertEqual(len(calls),1)
    def test_480_limit_preserves_original_shared_spend(self):
        rc,calls,result=self.fake_batch(clock=[0.,120.,120.,240.,240.,360.,360.,480.])
        self.assertEqual(rc,0);self.assertEqual(len(calls),4);self.assertEqual([x[1] for x in calls],[120.]*4)
        self.assertAlmostEqual(result['shared_budget']['remaining_seconds'],900-inp.PARTITION_SPENT-480.)
    def test_no_approved_complete_adapter_exists_in_fresh_input_module(self):
        self.assertFalse(hasattr(inp,'approved_capture'));self.assertTrue(callable(inp.approved_partial_capture))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();OUT=a.output;OUT.mkdir()
    files=[Path(__file__)]+[s.HERE/name for name in s.SCRIPTS];before={f.name:core.sha(f) for f in files}
    stream=io.StringIO();r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert before=={f.name:core.sha(f) for f in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    core.write_json(OUT/'result.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=len(r.failures),errors=len(r.errors),source_hashes=before,actual_child_processes=0,
        actual_source_preparations=0,actual_source_trajectories=0,actual_metis_calls=0))
    print(stream.getvalue());raise SystemExit(0 if r.wasSuccessful() else 1)
