"""Bounded mock SDK and raw/terminal integration tests; no native execution."""
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
sys.dont_write_bytecode=True
import numpy as np
import contract as c
import driver as d
import check_session as s
import finalize
import prepare_fixture

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
spec=importlib.util.spec_from_file_location('abi5_synthetic_terminals',HERE/'test_audit.py')
synthetic=importlib.util.module_from_spec(spec);spec.loader.exec_module(synthetic)


def inputs_and_capture(reason=1):
    terminal,problem=synthetic.fixture(reason=reason,K=200 if reason==2 else 1,C=13 if reason==2 else 1)
    terminal={n:v.reshape(25,40,v.shape[-1]) for n,v in terminal.items()}
    fixture={n:terminal[n].copy() for n in c.FIXTURE}
    capture={r['key']:np.zeros((25,40,r['extent']),dtype=r['kind']) for r in c.PLAN}
    for n in c.PREFIX:capture['initial_'+n]=fixture[n].copy()
    capture['prepared_pilot_input_bits']=fixture['pilot_input_bits'].copy()
    for n in c.TERMINAL:capture['final_'+n]=terminal[n].copy()
    provenance=dict(candidate_manifest_sha256=c.CANDIDATE_SHA,compile_receipt_sha256='a'*64)
    return fixture,capture,problem,provenance


def mock_session(path,fixture,capture,provenance,fail_at=None):
    reads=iter(c.PLAN);calls=[]
    class Fake:
        def __init__(self,*args,**kwargs):calls.append('constructor')
        def load(self):calls.append('load')
        def run(self):calls.append('run')
        def get_id(self,n):return n
        def memcpy_h2d(self,n,wire,x,y,w,h,e,**kwargs):
            calls.append('h2d:'+n)
            c.need(n=='pilot_input_bits' and (x,y,w,h,e)==(0,0,40,25,6),'Only chi/B writes')
            np.testing.assert_array_equal(wire,fixture[n].ravel(order='F'))
        def memcpy_d2h(self,wire,n,x,y,w,h,e,**kwargs):
            row=next(reads);calls.append('d2h:'+row['key'])
            if row['key']==fail_at:raise RuntimeError('Synthetic transfer failure')
            c.need((n,x,y,w,h,e)==tuple(row[k] for k in ('symbol','x','y','width','height','extent')),'Exact SDK rectangle')
            wire[:]=capture[row['key']].astype('u4').ravel(order='F')
            if row['kind']=='u2':wire|=np.uint32(0xa5a50000)
        def launch(self,n,**kwargs):c.need(n=='start','Single entrypoint');calls.append('launch')
        def stop(self):calls.append('stop')
    class Type:MEMCPY_16BIT=16;MEMCPY_32BIT=32
    class Order:COL_MAJOR=1
    result=d.run_session(Path('unused'),fixture,path,provenance,lambda:(Fake,Type,Order))
    d.write_json(path/'result.json',result)
    return result,calls


class Tests(unittest.TestCase):
    def setUp(self):self.fixture,self.capture,self.problem,self.provenance=inputs_and_capture()

    def test_exact_readback_plan_and_no_q_fixture(self):
        self.assertEqual(len(c.PLAN),27);self.assertEqual(len(c.TERMINAL),18)
        self.assertEqual(c.D2H_WIRE_BYTES,968000);self.assertEqual(c.H2D_WIRE_BYTES,24000)
        self.assertEqual(set(c.TERMINAL),set(synthetic.a.SPEC))
        self.assertNotIn('global_q',c.TERMINAL)
        terminal,proof=c.check_capture(self.capture,self.fixture)
        self.assertEqual(set(terminal),set(c.TERMINAL));self.assertFalse(proof['native_execution_proven'])

    def test_synthetic_one_start_raw_and_independent_terminal_join(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t);result,calls=mock_session(path,self.fixture,self.capture,self.provenance)
            joined=finalize.audit_saved_output(path,{k:result['capture'][k] for k in ('bytes','sha256')},
                self.fixture,self.provenance,self.problem)
            self.assertEqual(result['status'],'PASS_ABI6_TERMINAL_READBACK_ONLY')
            self.assertEqual(calls.count('launch'),1);self.assertEqual(calls.count('h2d:pilot_input_bits'),1)
            self.assertTrue(joined['native_endpoint_candidate_pending_custody'])
            self.assertFalse(joined['native_execution_proven']);self.assertFalse(joined['full_solver_qualified'])
            self.assertEqual(joined['terminal_outcome'],'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT')

    def test_cap_is_valid_returned_nonacceptance(self):
        fixture,capture,problem,provenance=inputs_and_capture(reason=2)
        with tempfile.TemporaryDirectory() as t:
            path=Path(t);result,_=mock_session(path,fixture,capture,provenance)
            joined=finalize.audit_saved_output(path,{k:result['capture'][k] for k in ('bytes','sha256')},fixture,provenance,problem)
            self.assertEqual(joined['terminal_outcome'],'AUDITED_ITERATION_CAP_OUTCOME')
            self.assertFalse(joined['native_endpoint_candidate_pending_custody'])

    def test_partial_transfer_preserved_no_retry_stop_once(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t);result,calls=mock_session(path,self.fixture,self.capture,self.provenance,'final_pilot_vectors')
            self.assertEqual(result['status'],'FAIL_ABI6_SESSION')
            self.assertEqual(calls.count('launch'),1);self.assertEqual(calls.count('stop'),1)
            self.assertTrue((path/'raw/final_pilot_vectors.npz').is_file())
            with self.assertRaises(ValueError):s.check_session(path,{k:result['capture'][k] for k in ('bytes','sha256')},self.fixture,self.provenance)

    def test_prestart_control_or_upload_mismatch_never_launches(self):
        for key in ('initial_operator_lifecycle','initial_pilot_status','prepared_pilot_input_bits'):
            bad=copy.deepcopy(self.capture);bad[key][0,0,0]^=1
            with self.subTest(key=key),tempfile.TemporaryDirectory() as t:
                result,calls=mock_session(Path(t),self.fixture,bad,self.provenance)
                self.assertEqual(result['entrypoint_calls'],0);self.assertNotIn('launch',calls)
                self.assertEqual(calls.count('stop'),1)

    def test_raw_tamper_extra_file_and_wrong_provenance_reject(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t);result,_=mock_session(path,self.fixture,self.capture,self.provenance)
            expected={k:result['capture'][k] for k in ('bytes','sha256')}
            wrong=dict(self.provenance,compile_receipt_sha256='b'*64)
            with self.assertRaisesRegex(ValueError,'provenance'):s.check_session(path,expected,self.fixture,wrong)
            (path/'extra').write_bytes(b'synthetic')
            with self.assertRaisesRegex(ValueError,'inventory'):s.check_session(path,expected,self.fixture,self.provenance)

    def test_closed_capture_and_native_word_dtype(self):
        bad=copy.deepcopy(self.capture);bad['extra']=np.zeros(1,dtype='u4')
        with self.assertRaisesRegex(ValueError,'Closed'):c.check_capture(bad,self.fixture)
        bad=copy.deepcopy(self.capture);bad['final_pilot_time']=bad['final_pilot_time'].astype('u4')
        with self.assertRaisesRegex(ValueError,'Capture ABI'):c.check_capture(bad,self.fixture)
        for row in c.PLAN:
            arr=self.capture[row['key']];wire=arr.astype('u4').ravel(order='F')
            if row['kind']=='u2':wire|=np.uint32(0xa5a50000)
            np.testing.assert_array_equal(c.decode(wire,row),arr)

    def test_compile_admission_requires_explicit_actual_receipt(self):
        for sha in ('','fake',None):
            with self.assertRaises((ValueError,TypeError)):
                d.preflight('unused','unused','unused',sha)
        candidate=HERE.parent/'constraint_residual_update_native_v1/candidate-v1/manifest.json'
        with tempfile.TemporaryDirectory() as t:
            receipt=Path(t)/'receipt.json';receipt.write_bytes(b'{"returncode": 0, "files": {}}')
            pin=c.identity(receipt.read_bytes())['sha256']
            with self.assertRaises((ValueError,KeyError)):d.preflight('unused',candidate,receipt,pin)

    def test_fixture_preparation_input_only_and_no_native(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'fixture'
            toy=dict(self.problem,source_identities={n:{} for n in ('h32','chi','permutation')},matrix_archive={})
            with mock.patch.object(prepare_fixture,'load_auditor') as load:
                load.return_value.load_problem.return_value=toy
                meta=prepare_fixture.prepare(path)
            pin=c.identity((path/'manifest.json').read_bytes())['sha256']
            arrays,loaded=c.load_fixture(path,pin)
            self.assertEqual(set(arrays),set(c.FIXTURE));self.assertFalse(meta['expected_outputs_in_archive'])
            self.assertFalse(meta['reference_material_packaged']);self.assertFalse(meta['source_execution'])
            self.assertEqual(meta,loaded)
            with self.assertRaises(ValueError):prepare_fixture.prepare(path)

    def test_independent_problem_input_binding(self):
        wrong=copy.deepcopy(self.fixture);wrong['pilot_input_bits'][0,0,0]^=1
        with self.assertRaisesRegex(ValueError,'independent cold'):
            finalize.audit_saved_output('unused',{},wrong,self.provenance,self.problem)


if __name__=='__main__':unittest.main(verbosity=2)
