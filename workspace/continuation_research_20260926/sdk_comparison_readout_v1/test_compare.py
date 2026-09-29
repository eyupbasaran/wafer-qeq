"""Local tests; synthetic release dictionaries stay in memory, never native paths."""
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
import compare as c

def synthetic_release_in_memory():
    return dict(status='PASS_SDK_ORDINARY_TWO_H_NATIVE_SIMULATOR_RELEASE',arm='sdk',
      native_simulator_execution_proven=True,actual_receipts_and_ACKs_joined=True,actual_ACK_required=False,
      all_dynamic_numerical_status_and_clock_checks_pass=True,observations=1,physical_wafer_execution=False,
      full_solver_executed=False,publication_claim=False,numerical_epoch_identity_proven=False,
      universal_repeated_call_correctness_proven=False,same_partition_as_geometric_pair=False,
      same_row_arithmetic_as_geometric_pair=False,same_instrumentation_as_geometric_pair=False,
      execution_policy='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',
      fault_model='Authenticated immutable matrix and transpose plan; arbitrary post-admission static-memory corruption excluded; all dynamic outputs and lifecycle require independent acceptance',
      audit_source={'bytes':1,'sha256':'a'*64},custody={'actual_runtime_ACK_joined':True,'actual_runtime_ACK':{'actual_ACK_joined':True}},
      local_raw_audit=dict(source_manifest_sha256=c.SOURCE_SHA,
        fixture_manifest_sha256=c.PINS['sdk_bridge_fixture_v1/fixture-v1/manifest.json'],
        all6000_exact_gamma117_accepted=True,entries=6000,bitwise_Neumaier_equivalence_claimed=False,root_common_bracket_cycles=100))

class Tests(unittest.TestCase):
    def test_01_actual_dense_sparse_raw_quality_and_ack_joins(self):
        evidence={}
        pair=c.doc(c.read(c.W/'prevalidated_executor_v1/native_audit/matched-native-pair-v1.json',c.PINS['prevalidated_executor_v1/native_audit/matched-native-pair-v1.json'],evidence))
        oracle_raw=c.read(c.W/'sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz',c.PINS['sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz'],evidence)
        oracle=c.arrays(oracle_raw)
        producer=c.ident(c.read(c.W/'qeq_operator_quality_v1/screen.py',c.PINS['qeq_operator_quality_v1/screen.py'],evidence))
        for arm,cycles in [('dense',792997),('sparse',887739)]:
            metrics,receipt,capture=c.capture_metrics(c.W/'prevalidated_executor_v1'/(arm+'_runtime_v1'),pair['custody'][arm],pair['local_pipeline'][arm],False,oracle,evidence)
            self.assertEqual(metrics['common_root_cycles'],cycles)
            q=c.doc(c.read(c.W/'qeq_operator_quality_v1'/(arm+'-v1.json'),c.PINS['qeq_operator_quality_v1/'+arm+'-v1.json'],evidence))
            c.validate_quality(q,arm,receipt,capture,producer,c.ident(oracle_raw))
            for key,value in [('all_cases_pass_screen',False),('receipt',{}),('capture',{}),('input_words_original_sha256','b'*64),('primary_operator_gate_changed',True),('thresholds',{})]:
                bad=copy.deepcopy(q);bad[key]=value
                with self.subTest(arm=arm,key=key),self.assertRaises(ValueError):c.validate_quality(bad,arm,receipt,capture,producer,c.ident(oracle_raw))

    def test_02_final_release_not_preack_and_limits_required(self):
        r=synthetic_release_in_memory();producer=r['audit_source'];c.validate_release(r,producer)
        for key,value in [('status','PASS_SDK_TWO_H_LOCAL_AUDIT_PENDING_ACTUAL_ACK'),('actual_ACK_required',True),
          ('actual_receipts_and_ACKs_joined',False),('observations',2),('numerical_epoch_identity_proven',True),
          ('publication_claim',True),('fault_model','changed'),('synthetic',True)]:
            bad=copy.deepcopy(r);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate_release(bad,producer)
        for key in ('actual_runtime_ACK_joined',):
            bad=copy.deepcopy(r);bad['custody'][key]=False
            with self.assertRaises(ValueError):c.validate_release(bad,producer)
        bad=copy.deepcopy(r);bad['local_raw_audit']['all6000_exact_gamma117_accepted']=False
        with self.assertRaises(ValueError):c.validate_release(bad,producer)
        with self.assertRaises(ValueError):c.validate_release(r,{'bytes':1,'sha256':'b'*64})

    def test_03_missing_actual_release_produces_no_output(self):
        output=c.HERE/'MUST-NOT-EXIST-synthetic-missing.json'
        self.assertFalse(output.exists())
        args=SimpleNamespace(output=output,sdk_release=c.HERE/'MISSING-ACTUAL-RELEASE.json',sdk_release_sha256='0'*64,
          sdk_runtime_root=c.HERE/'MISSING-ACTUAL-RUNTIME',sdk_quality=c.HERE/'MISSING-ACTUAL-QUALITY.json',sdk_quality_sha256='0'*64)
        with self.assertRaises(ValueError):c.run(args)
        self.assertFalse(output.exists())

    def test_04_ratio_direction_and_wrap(self):
        self.assertEqual(c.ratio(200,100)['sdk_over_arm'],2)
        self.assertEqual(c.ratio(200,100)['arm_cycle_reduction_relative_to_sdk'],0.5)
        self.assertTrue(c.ratio(200,100)['arm_fewer_cycles'])
        self.assertFalse(c.ratio(100,200)['arm_fewer_cycles'])
        for a,b in [(0,1),(1,0),(True,1),(-1,1)]:
            with self.assertRaises(ValueError):c.ratio(a,b)
        self.assertEqual(c.span(5,(1<<48)-5),10)
        with self.assertRaises(ValueError):c.span(1,2)

    def test_05_closed_json_and_original_input_permutation(self):
        for raw in ('{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}'):
            with self.assertRaises(ValueError):c.doc(raw)
        with self.assertRaises(ValueError):c.original_inputs(c.np.zeros((25,40,6),dtype='u4'),c.np.zeros(3000,dtype='i8'))

if __name__=='__main__':unittest.main(verbosity=2)
