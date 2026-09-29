"""Small synthetic comparisons only; no real paired comparison or scientific case."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import compare as c


def meta():
    names=['constructor','load','run']+['d2h']*4+['h2d']*3+['d2h']*3+['launch']+['d2h']*19+['stop']
    ops=[];events=[]
    for j,name in enumerate(names):
        key=None
        if name=='d2h':
            key=('final_input_bits' if j==14 else 'final_global_q_%02d'%j if 25<=j<=32 else 'read_%02d'%j)
        symbol='start' if name=='launch' else key
        op=dict(operation=name,complete=True,host_wall_seconds=1.0)
        if key is not None:op['key']=key
        if symbol is not None:op['symbol']=symbol
        ops.append(op)
        for stage,offset in [('begin',0),('end',1)]:
            events.append(dict(stage=stage,operation=name,key=key,symbol=symbol,elapsed_seconds=2.0*j+offset,
                scope='host orchestration diagnostic, not device performance'))
    return dict(operations=ops,host_events=events,result=dict(total_session_host_wall_seconds=70.0))


def final(arm):
    r=dict(status=c.ARM[arm]['accepted'],native_execution_proven=True,hardware_execution=False,
        full_solver_qualified=False,all_results_acknowledged=True,original_packaged_files_preserved=True,
        complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        execution_environment='Cerebras SDK Fabric Simulator',final_shutdown_requested=False,
        runtime_receipt_sha256=c.BASELINE_RECEIPT if arm=='baseline' else 'b'*64,compile_receipt_sha256='a'*64,
        numerical=dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED',all_cases_pass_screen=True,
            output_bits_sha256=c.OUTPUT_SHA,numerical_thresholds_changed=False,checkpoint_update=55,
            actual_device_online_acceptance_proven=False,cases=[dict(endpoint_joint_pass=True)]))
    if arm=='exact_gather':
        r['bitwise']=dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL',all_3000_output_words_bitwise_equal=True,
            output_words=3000,expected_output_bits_sha256=c.OUTPUT_SHA,observed_output_bits_sha256=c.OUTPUT_SHA,
            baseline_runtime_receipt_sha256=c.BASELINE_RECEIPT,criterion_frozen_before_exact_gather_native_run=True)
    return r


class Tests(unittest.TestCase):
    def test_complete_host_decomposition(self):
        r=c.host_intervals(meta())
        self.assertEqual(r['launch_call_seconds'],1)
        self.assertEqual(r['first_postlaunch_d2h_queued_work_wait_plus_transfer_seconds'],1)
        self.assertEqual(r['launch_begin_to_first_postlaunch_d2h_end_event_seconds'],3)
        self.assertEqual(r['later_d2h_seconds'],18)
        self.assertEqual(r['eight_replica_d2h_seconds'],8)
        self.assertEqual(r['later_nonreplica_d2h_seconds'],10)
        self.assertEqual(r['prelaunch_sdk_call_seconds'],13)
        self.assertEqual(r['all_sdk_call_seconds'],34)
        self.assertEqual(r['whole_driver_session_seconds'],70)
        self.assertFalse(r['pure_compute_time_measured'])

    def test_missing_reordered_nonmonotone_events_fail(self):
        for change in ['missing','reorder','nonmonotone','wrongkey','falsecomplete']:
            x=meta()
            if change=='missing':x['host_events'].pop()
            elif change=='reorder':x['host_events'][0]['stage']='end'
            elif change=='nonmonotone':x['host_events'][4]['elapsed_seconds']=0
            elif change=='wrongkey':x['host_events'][28]['key']='final_output_bits'
            else:x['operations'][0]['complete']=False
            with self.subTest(change=change),self.assertRaises(ValueError):c.host_intervals(x)

    def test_nonfinite_negative_duration_and_wrong_first_boundary_fail(self):
        for bad in (float('nan'),float('inf'),-1,True):
            x=meta();x['operations'][14]['host_wall_seconds']=bad
            with self.subTest(value=bad),self.assertRaises(ValueError):c.host_intervals(x)
        x=meta();x['operations'][14]['key']='final_output_bits'
        with self.assertRaises(ValueError):c.host_intervals(x)
        x=meta();x['result']['total_session_host_wall_seconds']=33
        with self.assertRaises(ValueError):c.host_intervals(x)

    def test_low_launch_duration_not_zero_queued_work(self):
        x=meta();x['operations'][13]['host_wall_seconds']=0.000001
        x['operations'][14]['host_wall_seconds']=1000
        for event in x['host_events'][29:]:event['elapsed_seconds']+=1000
        x['result']['total_session_host_wall_seconds']=1100
        r=c.host_intervals(x)
        self.assertEqual(r['first_postlaunch_d2h_queued_work_wait_plus_transfer_seconds'],1000)
        self.assertFalse(r['pure_compute_time_measured'])

    def test_no_performance_threshold_and_slower_result_kept(self):
        a=dict(numerical={'same':True},samples=[[0,0]],simfab_numthreads=5,root_interval_cycles=100)
        b=copy.deepcopy(a);b['root_interval_cycles']=125
        r=c.summarize(a,b)
        self.assertEqual(r['root_interval']['reduction_percent'],-25)
        self.assertEqual(r['root_interval']['exact_over_baseline'],1.25)
        self.assertFalse(r['performance_threshold_defined'])
        self.assertFalse(r['full_solver_speedup_proven'])

    def test_pair_requires_same_numeric_scope_and_envelope(self):
        a=dict(numerical={'same':True},samples=[[0,0]],simfab_numthreads=5,root_interval_cycles=100)
        for key,value in [('numerical',{'same':False}),('samples',[[1,1]]),('simfab_numthreads',4),('root_interval_cycles',0)]:
            b=copy.deepcopy(a);b[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.summarize(a,b)

    def test_both_final_audits_must_be_accepted_and_acknowledged(self):
        for arm in c.ARM:
            c.admit_final(final(arm),arm)
            for key,value in [('status','FAIL'),('all_results_acknowledged',False),('native_execution_proven',False),('full_solver_qualified',True)]:
                r=final(arm);r[key]=value
                with self.subTest(arm=arm,key=key),self.assertRaises(ValueError):c.admit_final(r,arm)

    def test_bitwise_and_numeric_acceptance_both_required(self):
        for key,value in [('all_3000_output_words_bitwise_equal',False),('observed_output_bits_sha256','0'*64),
                          ('criterion_frozen_before_exact_gather_native_run',False),('output_words',2999)]:
            r=final('exact_gather');r['bitwise'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.admit_final(r,'exact_gather')
        r=final('exact_gather');r['numerical']['all_cases_pass_screen']=False
        with self.assertRaises(ValueError):c.admit_final(r,'exact_gather')

    def test_compute_memory_and_global_io_are_separate(self):
        images=[dict(file='bin/out_%d.elf'%j,low_memory_end=31000+j%2) for j in range(1000)]
        images.append(dict(file='io/helper.elf',low_memory_end=35000))
        m=dict(status='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO',stored_compute_images=1000,
            stored_all_images=1001,sram_limit_bytes=49152,images=images,min_low_memory_end=31000,max_low_memory_end=35000)
        r=c.memory_summary(m)
        self.assertEqual(r['compute_max_bytes'],31001);self.assertEqual(r['all_images_max_bytes'],35000)
        self.assertEqual(r['worst_compute_headroom_after_1KiB_reserve'],48128-31001)
        m['images'][0]['low_memory_end']=48129
        with self.assertRaises(ValueError):c.memory_summary(m)

    def test_missing_future_audit_stops_before_loading_any_run(self):
        with tempfile.TemporaryDirectory() as t,mock.patch.object(c,'BASE',Path(t)),mock.patch.object(c,'helpers') as helper:
            with self.assertRaisesRegex(ValueError,'must already exist'):c.compare('a'*64)
            helper.assert_not_called()

    def test_bounded_json_and_pin_helpers(self):
        with self.assertRaises(ValueError):c.decoded(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):c.decoded(b'{"x":NaN}')
        for pin in (None,'a'*63,'A'*64):
            with self.assertRaises(ValueError):c.sha(pin)
        contract,checker=c.helpers()
        self.assertEqual(len(contract.PLAN),26);self.assertTrue(callable(checker.check_session))

    def test_retained_transfer_schema_requires_later_ack_for_termination(self):
        r=dict(status='PASS_COMPLETE_RETRIEVAL',automatic_retry=False,returncode=0,
            receipt_sha256='a'*64,job='fixed',operation_returncode=0)
        c.admit_transfer(r,'a'*64,'fixed')
        for key,value in [('returncode',1),('receipt_sha256','b'*64),('automatic_retry',True)]:
            bad=dict(r);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.admit_transfer(bad,'a'*64,'fixed')


if __name__=='__main__':unittest.main(verbosity=2)
