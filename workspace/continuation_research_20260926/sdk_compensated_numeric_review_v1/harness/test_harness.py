"""Synthetic protocol tests only. No SDK import, compiler, or device execution."""
import contextlib
import copy
import io
from pathlib import Path
import re
import unittest
import numpy as np
import contract as c
import audit as a
import driver as d

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
FIXTURE = BASE/'sdk_bridge_fixture_v1/fixture-v1'
MATRIX = BASE.parent/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz'


def words(times, kind='u2'):
    t = np.asarray(times,dtype='u8') & np.uint64((1<<48)-1)
    return np.stack([t & np.uint64(65535),(t >> np.uint64(16)) & np.uint64(65535),
                     (t >> np.uint64(32)) & np.uint64(65535)],axis=-1).reshape(*t.shape[:-1],-1).astype('<'+kind)


def synthetic_capture(inputs,matrix,oracle):
    dynamic = c.expected_dynamic(inputs)
    original_bits = oracle['reference64'].astype('<f4').view('<u4')
    seed = original_bits[oracle['seed_new_to_old']]
    output = np.concatenate([seed[:,0].reshape(1000,3),seed[:,1].reshape(1000,3)],axis=1).reshape(25,40,6)
    dynamic['output_history_bits'][:] = output
    dynamic['output_bits'][:] = output[:,:,3:]
    dynamic['y_local_buf'][:] = output[:,:,3:]
    local = np.asarray([100100,100200,101000,102000,140000,180000,215000,260000,320000,395000],dtype='u8')
    local = np.broadcast_to(local,(25,40,10)).copy() + np.arange(1000,dtype='u8').reshape(25,40,1)*3
    dynamic['bridge_time_words'][:] = words(local)
    dynamic['root_time'][24,39] = words([100000,390000])
    dynamic['time_history_words'][24,39] = words([110000,210000,230000,390000],'u4')
    dynamic['time_words'][:] = dynamic['time_history_words'][:,:,6:]
    static = c.static_arrays(matrix)
    capture = {}
    for row in c.plan():
        stage,name = row['key'].split('_',1)
        if stage == 'initial':
            capture[row['key']] = static[name].copy() if name in static else np.zeros((25,40,row['extent']),dtype='<'+row['kind'])
        elif stage == 'prepared':
            capture[row['key']] = inputs[name].copy()
        else:
            capture[row['key']] = (static[name] if name in static else dynamic[name]).copy()
    return capture


def fake_admission():
    """Synthetic metadata, never stored as an actual runtime admission."""
    p = lambda s: dict(bytes=1,sha256=s*64)
    return dict(schema='sdk-parallel-neumaier-two-h-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
                arm='sdk',source_manifest_sha256=c.SOURCE_SHA,fixture_manifest_sha256=c.FIXTURE_SHA,
                input_archive_sha256=c.INPUT_SHA,execution_policy=c.POLICY,fault_model=c.FAULT_MODEL,
                stored_compute_images=1000,initialized_matrix_objects=9000,all_initializers_verified=True,
                all_transpose_plans_verified=True,transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                full_runtime_matrix_persistence_verified=False,compile_ack_verified=True,
                compile_receipt_sha256='a'*64,compile_ack_sha256='b'*64,max_low_memory_end=48000,max_low_load_end=47000,
                build_inventory={'SYNTHETIC':p('c')},source_inventory={'SYNTHETIC':p('d')},
                evidence_files={'SYNTHETIC_RECEIPT':p('a'),'SYNTHETIC_ACK':p('b')})


def mocked_sdk(capture,inputs,fail_read=None,fail_stop=False):
    class Type:
        MEMCPY_16BIT = 16
        MEMCPY_32BIT = 32
    class Order:
        COL_MAJOR = 'F'
    class Runner:
        def __init__(self,build,**kwargs):
            assert kwargs == dict(suppress_simfab_trace=True,simfab_numthreads=5)
            self.index = 0
            self.uploads = []
        def load(self): pass
        def run(self): pass
        def get_id(self,symbol): return symbol
        def memcpy_d2h(self,wire,symbol,x,y,w,h,extent,**kwargs):
            row = c.plan()[self.index]
            self.index += 1
            assert (symbol,x,y,w,h,extent) == (row['symbol'],0,0,40,25,row['extent'])
            assert kwargs == dict(streaming=False,order='F',nonblock=False,data_type=16 if row['kind']=='u2' else 32)
            if row['key'] == fail_read:
                raise RuntimeError('SYNTHETIC READ FAILURE')
            v = capture[row['key']].astype('<u4').ravel(order='F')
            if row['kind'] == 'u2':
                v |= np.uint32(0xabcd0000)
            wire[:] = v
        def memcpy_h2d(self,symbol,wire,x,y,w,h,extent,**kwargs):
            assert symbol == ('input_bits','run_config')[len(self.uploads)]
            assert (x,y,w,h,extent) == (0,0,40,25,inputs[symbol].shape[-1])
            assert kwargs == dict(streaming=False,order='F',nonblock=False,data_type=32)
            assert np.array_equal(wire,inputs[symbol].ravel(order='F'))
            self.uploads.append(symbol)
        def launch(self,symbol,**kwargs):
            assert self.uploads == ['input_bits','run_config'] and symbol == 'start' and kwargs == {'nonblock':False}
        def stop(self):
            if fail_stop:
                raise RuntimeError('SYNTHETIC STOP FAILURE')
    return lambda: (Runner,Type,Order)


class TestHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs,cls.matrix,cls.manifest = c.load_inputs(FIXTURE,MATRIX)
        cls.oracle = a.load_oracle(FIXTURE,cls.manifest)
        cls.capture = synthetic_capture(cls.inputs,cls.matrix,cls.oracle)
        cls.artifacts = HERE/'synthetic-artifacts-v1'
        cls.artifacts.mkdir(exist_ok=False)
        d.save_json(cls.artifacts/'NOTICE.json',dict(synthetic_only=True,native_execution=False,actual_compile_admission=False))
        cls.admission = fake_admission()
        cls.admission_path = cls.artifacts/'SYNTHETIC-admission.json'
        d.save_json(cls.admission_path,cls.admission)

    def fresh(self,name):
        folder = self.artifacts/name
        folder.mkdir(exist_ok=False)
        return folder

    def test_01_source_export_set_and_closed_read_plan(self):
        manifest_raw = c.read(BASE/'sdk_compensated_bridge_v1/candidate-v1/manifest.json')
        self.assertEqual(c.identity(manifest_raw)['sha256'],c.SOURCE_SHA)
        manifest = c.closed_json(manifest_raw)
        self.assertEqual(manifest['execution_policy'],c.POLICY)
        self.assertEqual(manifest['fault_model'],c.FAULT_MODEL)
        raw = c.read(BASE/'sdk_compensated_bridge_v1/candidate-v1/source/kernel.csl')
        exports = re.findall(r'@export_symbol\([^,]+,\s*"([^"]+)"\)',raw.decode())
        self.assertEqual(set(exports),set(c.DYNAMIC)|set(c.MATRIX))
        self.assertEqual(len(exports),49)
        self.assertEqual(len(c.plan()),63)
        self.assertEqual(sum(x['extent'] for x in c.plan()),665)

    def test_02_synthetic_positive_complete_protocol_and_numerics(self):
        v = c.check_capture(self.capture,self.inputs,self.matrix)
        self.assertEqual(v['root_common_bracket_cycles'],290000)
        self.assertFalse(v['full_runtime_matrix_persistence_verified'])
        self.assertFalse(v['unread_static_tail_bytes_observed'])
        v = a.numerical(self.capture['final_output_history_bits'],self.inputs,self.oracle)
        self.assertTrue(v['all6000_exact_gamma117_accepted'])

    def test_03_both_epoch_every_protocol_family_mutations_rejected(self):
        for name in ('native_status_history','wrapper_status_history','body_status_history','transpose_status_history',
                     'transpose_received_history','transpose_phase_history','transpose_init_history','ready_history','done_history',
                     'row_history_bits','x_history_bits'):
            n = c.DYNAMIC[name][0]//2
            for epoch in range(2):
                v = copy.deepcopy(self.capture)
                v['final_'+name][2,3,epoch*n] ^= 1
                with self.subTest(name=name,epoch=epoch),self.assertRaises(ValueError):
                    c.check_capture(v,self.inputs,self.matrix)

    def test_04_all_session_counters_and_diagonal_tags_rejected(self):
        for name in ('bridge_status','bridge_lifecycle'):
            for index in range(c.DYNAMIC[name][0]):
                v = copy.deepcopy(self.capture); v['final_'+name][24,39,index] ^= 1
                with self.subTest(name=name,index=index),self.assertRaises(ValueError):
                    c.check_capture(v,self.inputs,self.matrix)
        for x,y in ((0,0),(39,24),(1,1)):
            v = copy.deepcopy(self.capture); v['final_transpose_received_history'][y,x,0] ^= 1
            with self.assertRaises(ValueError): c.check_capture(v,self.inputs,self.matrix)

    def test_05_all_static_prefix_families_and_input_echo_rejected(self):
        for stage in ('initial','final'):
            for name in c.MATRIX:
                v = copy.deepcopy(self.capture); v[stage+'_'+name][24,39,-1] ^= 1
                with self.subTest(stage=stage,name=name),self.assertRaises(ValueError):
                    c.check_capture(v,self.inputs,self.matrix)
        for stage in ('prepared','final'):
            for name in ('input_bits','run_config'):
                v = copy.deepcopy(self.capture); v[stage+'_'+name][0,0,0] ^= 1
                with self.assertRaises(ValueError): c.check_capture(v,self.inputs,self.matrix)
        v = copy.deepcopy(self.capture); del v['final_local_nnz']
        with self.assertRaises(ValueError): c.check_capture(v,self.inputs,self.matrix)

    def test_06_clock_wrap_and_bad_scope(self):
        v = copy.deepcopy(self.capture)
        for name,kind in (('root_time','u2'),('bridge_time_words','u2'),('time_history_words','u4')):
            raw = v['final_'+name]
            if name == 'bridge_time_words':
                raw[:] = words(c.stamps(raw)+np.uint64((1<<48)-200000),kind)
            else:
                raw[24,39] = words(c.stamps(raw)[24,39]+np.uint64((1<<48)-200000),kind)
        v['final_time_words'][:] = v['final_time_history_words'][:,:,6:]
        self.assertEqual(c.check_capture(v,self.inputs,self.matrix)['root_common_bracket_cycles'],290000)
        for name,index in (('root_time',0),('time_history_words',0)):
            bad = copy.deepcopy(self.capture); bad['final_'+name][0,0,index] = 1
            with self.assertRaises(ValueError): c.check_capture(bad,self.inputs,self.matrix)
        bad = copy.deepcopy(self.capture); bad['final_root_time'][24,39,3] ^= 1
        with self.assertRaises(ValueError): c.check_capture(bad,self.inputs,self.matrix)
        bad = copy.deepcopy(self.capture); bad['final_bridge_time_words'][12,12,3:6] = bad['final_bridge_time_words'][12,12,:3]
        with self.assertRaises(ValueError): c.check_capture(bad,self.inputs,self.matrix)

    def test_07_numeric_mutations_and_mapping_rejected(self):
        for epoch in (0,1):
            bad = self.capture['final_output_history_bits'].copy()
            bad[24,39,epoch*3+2] = 0x7f7fffff
            with self.assertRaises(ValueError): a.numerical(bad,self.inputs,self.oracle)
        bad = np.full((25,40,6),0x7f7fffff,dtype='<u4')
        with self.assertRaises(ValueError): a.numerical(bad,self.inputs,self.oracle)
        for word in (1,0x7fc00000,0x7f800000):
            bad = copy.deepcopy(self.capture); bad['final_output_history_bits'][0,0,0] = word
            with self.assertRaises(ValueError): c.check_capture(bad,self.inputs,self.matrix)
        oracle = dict(self.oracle); oracle['seed_old_to_new'] = np.zeros(3000,dtype='<i8')
        with self.assertRaises(ValueError): a.numerical(self.capture['final_output_history_bits'],self.inputs,oracle)

    def test_08_synthetic_driver_raw_audit_and_closed_operations(self):
        folder = self.fresh('positive-mock-session')
        with contextlib.redirect_stdout(io.StringIO()):
            result = d.run_session('SYNTHETIC-NO-BUILD',self.inputs,self.matrix,folder,self.admission,
                                   mocked_sdk(self.capture,self.inputs))
        d.save_json(folder/'result.json',result)
        self.assertEqual(result['status'],c.STATUS)
        self.assertEqual(c.verify_session(result)['d2h'],63)
        value = a.audit(folder,FIXTURE,MATRIX,self.admission_path,c.identity(c.read(self.admission_path))['sha256'])
        self.assertFalse(value['native_execution_proven'])
        d.save_json(self.artifacts/'SYNTHETIC-audit-result.json',value)
        meta = c.closed_json(c.read(folder/'capture.json'))
        h2d = next(v for v in meta['operations'] if v['operation']=='h2d')
        h2d['extent'] += 1
        with self.assertRaises(ValueError): a.check_operations(meta)
        raw_path = folder/'raw'/'final_output_history_bits.npz'
        pair = c.arrays(c.read(raw_path)); pair['wire_u32'][0] ^= 1
        # Preserve originals; exercise the decoder/aggregate disagreement directly.
        row = next(r for r in c.plan() if r['key']=='final_output_history_bits')
        self.assertFalse(np.array_equal(c.decode(pair['wire_u32'],row),pair['values']))

    def test_09_failed_read_and_stop_never_pass_or_retry(self):
        for name,kwargs in (('read-failure',dict(fail_read='prepared_input_bits')),('stop-failure',dict(fail_stop=True))):
            folder = self.fresh(name)
            with contextlib.redirect_stdout(io.StringIO()):
                result = d.run_session('SYNTHETIC-NO-BUILD',self.inputs,self.matrix,folder,self.admission,
                                       mocked_sdk(self.capture,self.inputs,**kwargs))
            d.save_json(folder/'result.json',result)
            self.assertNotEqual(result['status'],c.STATUS)
            self.assertEqual(result['counters']['constructors'],1)
            self.assertEqual(result['counters']['stops'],1)
            with self.assertRaises(ValueError): c.verify_session(result)

    def test_10_wrong_policy_admission_and_missing_custody_rejected(self):
        c.check_admission(self.admission)
        for key,value in (('source_manifest_sha256','0'*64),('execution_policy','old-natural'),
                          ('fault_model','same as debug'),('initialized_matrix_objects',8999),
                          ('transpose_plan_proof_scope','direct-ELF'),('full_runtime_matrix_persistence_verified',True),
                          ('compile_ack_verified',False),('max_low_memory_end',48129)):
            v = copy.deepcopy(self.admission); v[key] = value
            with self.subTest(key=key),self.assertRaises(ValueError): c.check_admission(v)
        v = copy.deepcopy(self.admission); v['evidence_files'].pop('SYNTHETIC_ACK')
        with self.assertRaises(ValueError): c.check_admission(v)


if __name__ == '__main__':
    unittest.main(verbosity=2)
