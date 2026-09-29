"""Synthetic audit-adapter and all-case aggregation checks; no solver run."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import audit_saved as a

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=a.replay_module()
        path=a.HERE.parent/'single_pass_inner_v1/test_audit_saved.py'
        assert hashlib.sha256(path.read_bytes()).hexdigest()=='9f5f1b4f7f5659f5c7aae3c30b839e89888393166812aecf49b4f240ca7e9803'
        spec=importlib.util.spec_from_file_location('original_synthetic_audit_fixtures',path)
        cls.f=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.f);cls.f.a=cls.m
    def test_one_pass_original_synthetic_trace(self):
        result=self.m.replay(*self.f.fixture(),passes=1)
        self.assertEqual(result['logical_scalar_reductions'],19)
        self.assertFalse(result['all_floating_operations_independently_replayed'])
    def test_two_pass_baseline_ledger_is_distinct(self):
        r,t,chi,B,w=self.f.fixture()
        for k in ('sum32_projection_search','sum32_projection_residual','projection32_search','projection32_residual'):r['counts'][k]=2
        r['counts']['global_scalar_reductions_fp32']=21
        r['checkpoints'][0]['counts_before']['global_scalar_reductions_fp32']=14
        r['checkpoints'][0]['counts_after_online']['global_scalar_reductions_fp32']=21
        seen=[];original=self.m.project
        def tracked(v,passes):seen.append(passes);return original(v,passes)
        with patch.object(self.m,'project',side_effect=tracked):value=self.m.replay(r,t,chi,B,w,passes=2)
        self.assertEqual(seen,[2,2,1,2,2,2])
        self.assertEqual(value['logical_scalar_reductions'],21)
        with self.assertRaises(ValueError):self.m.replay(r,t,chi,B,w,passes=1)
    def test_unreviewed_projection_policy_rejected(self):
        for passes in (0,3,True,1.0):
            with self.assertRaises(ValueError):self.m.replay(*self.f.fixture(),passes=passes)
    def reports(self):
        return {f'frame-{f}-{arm}':dict(case_id=f'frame-{f}-{arm}',frame=f,arm=arm,
            status='PASS_COHORT_CASE_ENDPOINT_AND_REPLAY',attempt_verified=True,endpoint={'offline_joint_pass':True},
            replay=dict(vector_scalar_recurrence_replayed=True,changed_search_and_residual_projections_bitwise_verified=True,
                all_floating_operations_independently_replayed=False,updates=10,checkpoints=1,total_H=11,
                logical_scalar_reductions=111 if arm=='baseline' else 91),
            reported_counts=dict(completed_updates=10,H32_krylov=10,H32_checkpoint=1,global_scalar_reductions_fp32=111 if arm=='baseline' else 91))
            for f in a.FRAMES for arm in a.ARMS}
    def test_all_eight_cases_required(self):
        reports=self.reports();del reports['frame-998-baseline']
        with self.assertRaises(ValueError):a.summarize(reports)
        reports=self.reports();reports['frame-997-candidate']=reports['frame-998-candidate']
        with self.assertRaises(ValueError):a.summarize(reports)
    def test_all_count_totals_include_all_four_pairs(self):
        report=a.summarize(self.reports())
        self.assertEqual(report['totals']['baseline']['reported_scalar_reductions'],444)
        self.assertEqual(report['totals']['candidate']['reported_scalar_reductions'],364)
        self.assertEqual(report['aggregate_logical_reduction_change'],-80)
        self.assertTrue(report['aggregate_comparison_qualified'])
    def test_one_failed_case_prevents_cohort_success_and_is_not_dropped(self):
        reports=self.reports();failed=reports['frame-1016-candidate'];failed['status']='NONACCEPTED_COHORT_CASE';failed['replay']=None
        failed['reported_counts']['global_scalar_reductions_fp32']=700
        result=a.summarize(reports)
        self.assertFalse(result['aggregate_comparison_qualified']);self.assertEqual(result['reported_cases'],8)
        self.assertEqual(result['totals']['candidate']['failed_or_nonaccepted'],1)
        self.assertEqual(result['totals']['candidate']['reported_scalar_reductions'],973)
    def test_pair_identity_cannot_be_relabelled(self):
        reports=self.reports();reports['frame-998-baseline']['frame']=1004
        with self.assertRaises(ValueError):a.summarize(reports)
    def test_claimed_pass_requires_actual_replay_and_count_agreement(self):
        for field,value in [('replay',None),('replay',{}),('endpoint',{'offline_joint_pass':False}),('attempt_verified',False)]:
            reports=self.reports();reports['frame-998-baseline'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):a.summarize(reports)
        reports=self.reports();del reports['frame-998-baseline']['reported_counts']['H32_krylov']
        with self.assertRaises(ValueError):a.summarize(reports)
    def test_nonidempotent_binary32_projection_witness(self):
        value=np.asarray([1e6,1,-1e6],dtype='f4')
        one=self.m.project(value,1);two=self.m.project(value,2)
        self.assertFalse(np.array_equal(one.view('u4'),two.view('u4')))

if __name__=='__main__':unittest.main(verbosity=2)
