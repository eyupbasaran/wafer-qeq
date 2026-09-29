"""In-memory synthetic checks only; never invent or write actual native evidence."""
import ast
import copy
from pathlib import Path
import unittest
from unittest import mock
import numpy as np
import audit_native as a


def synthetic_process():
    manifest = dict(namespace='/SYNTHETIC-NO-EXECUTION',files={'admission.json':dict(sha256='a'*64)})
    ns = manifest['namespace']
    status = dict(status='PASS_COMMAND',returncode=0,known_terminated=True,timeout=False,
                  trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
                  simulator_fatal=None,monitor_error=None,termination=None,spawn_error=None,descendants_after_leader_exit=[],
                  args=['/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python','-B',ns+'/driver.py',
                        '--build',ns+'/build','--fixture',ns+'/fixture','--output',ns+'/output',
                        '--admission',ns+'/admission.json','--admission-sha256','a'*64,'--arm','sdk'])
    operation = dict(status='PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY',compile_invocations=0,runtime_sessions_requested=1,
                     known_terminated=True,runtime_returncode=0,simulator_fatal=None,all_input_files_preserved=True,
                     automatic_retry=False,cleanup=False,full_solver_executed=False,native_correctness_proven=False,
                     performance_claimed=False,start_entrypoints_max=1,H_applications_max=2,input_H2D_max=2,
                     numerical_clock_audit_required=True,driver_result_status='PASS_SDK_TWO_H_READBACK_ONLY',geometry=[40,25])
    return status,operation,manifest


def words(values):
    v = np.asarray(values,dtype='u8') & np.uint64((1<<48)-1)
    return np.stack((v & np.uint64(65535),(v >> np.uint64(16)) & np.uint64(65535),
                     (v >> np.uint64(32)) & np.uint64(65535)),axis=-1).reshape(-1).astype('<u2')


class TestNativeAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch('subprocess.run',side_effect=AssertionError('No subprocess')), \
             mock.patch('subprocess.Popen',side_effect=AssertionError('No subprocess')):
            cls.deps = a.dependencies()
        cls.c = cls.deps[0]

    def test_01_authenticated_dependencies_import_without_execution(self):
        self.assertEqual(self.deps[0].SOURCE_SHA,'4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8')
        self.assertEqual(self.deps[2].bounds(3600)['outer_seconds'],3840)
        with mock.patch.dict(a.RUNTIME_PINS,{'sdk_bridge_runtime_tools_v1/provenance.py':'0'*64}):
            with self.assertRaises(ValueError): a.dependencies()

    def test_02_every_process_failure_is_rejected(self):
        status,op,m = synthetic_process()
        a.clean_sdk(status,op,m)
        changes = dict(status='FAIL_COMMAND',returncode=2,known_terminated=False,timeout=True,
                       trace_limit_exceeded=True,simlog_limit_exceeded=True,hostlog_limit_exceeded=True,
                       simulator_fatal={'line':'SYNTHETIC'},monitor_error='failure',termination={},spawn_error='failure',
                       descendants_after_leader_exit=[99],args=['wrong'])
        for key,value in changes.items():
            bad = copy.deepcopy(status); bad[key] = value
            with self.subTest(key=key),self.assertRaises(ValueError): a.clean_sdk(bad,op,m)

    def test_03_operation_semantics_and_old_status_rejected(self):
        s,op,m = synthetic_process()
        for key,value in op.items():
            bad = copy.deepcopy(op)
            if type(value) is bool: bad[key] = not value
            elif type(value) is int: bad[key] = value+1
            elif value is None: bad[key] = 'failure'
            elif isinstance(value,list): bad[key] = [1,1]
            else: bad[key] = 'PASS_MATCHED3000_TWO_H_READBACK_ONLY'
            with self.subTest(key=key),self.assertRaises(ValueError): a.clean_sdk(s,bad,m)
        bad = copy.deepcopy(op); bad['error'] = None
        with self.assertRaises(ValueError): a.clean_sdk(s,bad,m)

    def test_04_ack_requires_exact_captured_receipt_and_flags(self):
        ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job='SYNTHETIC',receipt_sha256='a'*64,
                   shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False)
        a.clean_ack(ack,dict(ack),'SYNTHETIC','a'*64)
        for key,value in dict(status='FAIL',job='other',receipt_sha256='b'*64,shutdown_requested=True,
                              deadline_uptime=100,all_jobs_received=False,remote_evidence_modified=True).items():
            bad = dict(ack); bad[key] = value
            with self.subTest(key=key),self.assertRaises(ValueError): a.clean_ack(bad,bad,'SYNTHETIC','a'*64)
        bad = dict(ack); bad['all_jobs_received'] = 1
        with self.assertRaises(ValueError): a.clean_ack(bad,bad,'SYNTHETIC','a'*64)
        with self.assertRaises(ValueError): a.clean_ack(ack,{},'SYNTHETIC','a'*64)

    def test_05_transport_errors_rejected(self):
        good = dict(automatic_retry=False,ssh_processes_requested=1,returncode=0,ssh_known_terminated=True)
        a.clean_transport(good)
        for key,value in dict(automatic_retry=True,ssh_processes_requested=2,returncode=2,
                              ssh_known_terminated=False,error='failure').items():
            bad = dict(good); bad[key] = value
            with self.subTest(key=key),self.assertRaises(ValueError): a.clean_transport(bad)
        bad = dict(good); bad['returncode'] = False
        with self.assertRaises(ValueError): a.clean_transport(bad)

    def test_06_path_and_duplicate_json_fail_closed(self):
        for path in ('../escape','/absolute','C:/escape','a\\b','a//b','.','a/../b',''):
            with self.subTest(path=path),self.assertRaises(ValueError): a.safe(path)
        with self.assertRaises(ValueError): a.doc('{"a":1,"a":2}')

    def test_07_existing_clearly_synthetic_clock_capture_and_wrap(self):
        capture = self.c.arrays(self.c.read(a.HARNESS/'synthetic-artifacts-v1/positive-mock-session/capture.npz'))
        self.assertTrue(a.root_clock_interleaving(capture,self.c)['same_root_local_and_common_clock_interleaving'])
        for name in ('bridge_time_words','root_time','time_history_words'):
            values = self.c.stamps(capture['final_'+name])[24,39] + np.uint64((1<<48)-200000)
            capture['final_'+name][24,39] = words(values)
        self.assertTrue(a.root_clock_interleaving(capture,self.c)['same_root_local_and_common_clock_interleaving'])

    def test_08_separately_ordered_but_mislabelled_root_stages_rejected(self):
        capture = self.c.arrays(self.c.read(a.HARNESS/'synthetic-artifacts-v1/positive-mock-session/capture.npz'))
        # Still independently ordered, but the first native entry precedes READY.
        local = self.c.stamps(capture['final_bridge_time_words'])[24,39].copy()
        local[4] = 109000
        capture['final_bridge_time_words'][24,39] = words(local)
        with self.assertRaises(ValueError): a.root_clock_interleaving(capture,self.c)
        local[4] = 140000
        local[-1] = 380000
        capture['final_bridge_time_words'][24,39] = words(local)
        with self.assertRaises(ValueError): a.root_clock_interleaving(capture,self.c)

    def test_09_source_has_no_dispatch_and_preack_is_explicit(self):
        tree = ast.parse(a.read(Path(a.__file__)))
        calls = [n for n in ast.walk(tree) if isinstance(n,ast.Call)]
        names = [n.func.attr for n in calls if isinstance(n.func,ast.Attribute)]
        self.assertFalse({'launch','collect','prepare','Popen','run_once','run_session'} & set(names))
        ack = [n for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr == 'acknowledge']
        self.assertEqual(len(ack),1)
        self.assertEqual([(k.arg,k.value.value) for k in ack[0].keywords], [('verify_only',True)])

    def test_10_missing_actual_files_cannot_release(self):
        with self.assertRaises(ValueError):
            a.audit(a.HERE/'DOES-NOT-EXIST',a.HERE/'NO-ACTUAL-ADMISSION.json','a'*64,True)

    def test_11_swapping_close_epoch_outputs_passes_quality_not_identity(self):
        inputs,_,manifest = self.c.load_inputs(a.FIXTURE,a.MATRIX)
        local = self.deps[1]
        oracle = local.load_oracle(a.FIXTURE,manifest)
        capture = self.c.arrays(self.c.read(a.HARNESS/'synthetic-artifacts-v1/positive-mock-session/capture.npz'))
        output = capture['final_output_history_bits']
        swapped = np.concatenate((output[:,:,3:],output[:,:,:3]),axis=2)
        value = local.numerical(swapped,inputs,oracle)
        self.assertTrue(value['all6000_exact_gamma117_accepted'])
        self.assertLess(value['max_error_over_bound'],1.0)
        self.assertFalse(np.array_equal(output,swapped))


if __name__ == '__main__':
    unittest.main(verbosity=2)
