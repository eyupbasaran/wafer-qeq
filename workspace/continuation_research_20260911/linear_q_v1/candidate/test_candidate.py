"""Tiny analytic initialization and fake 20-frame orchestration, no source data."""
import ast
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import core
import driver
import predictor

HERE=Path(__file__).resolve().parent


def tiny():
    H=sparse.csr_matrix(np.diag(np.array([2.,2.,2.],dtype=np.float32)))
    chi=np.array([2.,0.,-2.],dtype=np.float32);B=np.full(3,.5,dtype=np.float32)
    return H,chi,B,B.copy()


def args(root):
    seq=root/'solver-sequence.json';plan=root/'PLAN.md';plan.write_text('synthetic only')
    record=dict(schema='temporal-previous-charge-inputs-v1',frames=[dict(step=k,manifest_sha256='a'*64) for k in driver.STEPS])
    seq.write_text(json.dumps(record))
    return SimpleNamespace(sequence=seq,sequence_sha256=driver.sha(seq),plan=plan,plan_sha256=driver.sha(plan),output=root/'output',allowance=110.)


class Tests(unittest.TestCase):
    def test_zero_update_and_paid_zero_start(self):
        H,chi,B,w=tiny();qstar=np.array([-1.,0.,1.],dtype=np.float32)
        for incoming,updates,checks in ((qstar,0,1),(qstar+np.float32(4),0,1),(np.zeros(3,dtype=np.float32),1,2)):
            q,stop,state=core.iterate(H,chi,B,w,'kahan_hq',incoming)
            self.assertEqual(stop['status'],'ONLINE_CANDIDATE_RETURNED')
            np.testing.assert_array_equal(q,qstar)
            self.assertEqual(state['counts']['completed_updates'],updates)
            self.assertEqual(state['counts']['initial_paid_checkpoints'],1)
            self.assertEqual(state['counts']['H32_checkpoint'],checks)
            self.assertEqual(state['counts']['H32_krylov'],updates)
            self.assertEqual(state['counts']['kahan_add_sub_operations_checkpoint'],4*H.nnz*checks)
            self.assertEqual(state['checkpoints'][0]['reasons'],['INITIAL_PAID_CHECKPOINT'])
            self.assertIsNone(state['checkpoints'][0]['recursive_eta'])
            self.assertFalse(state['checkpoints'][0]['restart'])
            self.assertEqual(len(state['preconditioners']),updates)
            if not updates:self.assertFalse(any(name.startswith('step_') for name in core.arrays(state)))

    def test_warm_residual_fixed_denominator_and_input_immutable(self):
        H,chi,B,w=tiny();incoming=np.array([-.5,0,.5],dtype=np.float32);before=incoming.copy()
        _,_,state=core.iterate(H,chi,B,w,'kahan_hq',incoming)
        np.testing.assert_array_equal(incoming,before)
        np.testing.assert_array_equal(state['trace']['initial_r'][0],np.array([-1.,0.,1.],dtype=np.float32))
        np.testing.assert_array_equal(state['trace']['initial_projected_rhs'][0],-chi)
        self.assertEqual(state['denominator'],np.float32(np.sqrt(np.float32(8))))
        self.assertEqual(state['checkpoints'][0]['eta_online'],.5)

    def test_initial_validation_and_guard(self):
        H,chi,B,w=tiny()
        for bad in (np.zeros(3),np.zeros(2,dtype=np.float32),np.array([np.nan,0,0],dtype=np.float32)):
            with self.assertRaises(ValueError):core.iterate(H,chi,B,w,'kahan_hq',bad)
        with self.assertRaises(TimeoutError):
            core.iterate(H,chi,B,w,'kahan_hq',np.zeros(3,dtype=np.float32),guard=lambda:(_ for _ in ()).throw(TimeoutError('synthetic')))

    def test_recurrence_and_model_source_preserved(self):
        old=Path(__file__).resolve().parents[2]/'warm_start_v1/candidate'
        new=Path(__file__).resolve().parent
        for name in ('core.py','kahan_model.py','blocked_model.py'):
            self.assertEqual((old/name).read_bytes(),(new/name).read_bytes())
        def parts(path):
            tree=ast.parse(path.read_text());func=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='iterate')
            loop=next(n for n in func.body if isinstance(n,ast.For))
            ops=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Ops')
            return ast.dump(loop,include_attributes=False),ast.dump(ops,include_attributes=False)
        self.assertEqual(parts(old/'core.py'),parts(new/'core.py'))

    def test_sequence_closed_schema_and_reference_key_rejection(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            a=args(Path(tmp));good=driver.load_sequence(a.sequence,a.sequence_sha256)
            bads=[dict(good,reference='forbidden'),dict(good,frames=good['frames'][::-1]),
                  dict(good,frames=good['frames'][:-1])]
            for bad in bads:
                a.sequence.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):driver.load_sequence(a.sequence,driver.sha(a.sequence))

    def test_full_fake_sequence_owns_history_and_zero_return(self):
        H,chi,B,w=tiny();loaded=[]
        def load(path,pin,step):
            loaded.append((path.name,path.parent.name,step));return H,dict(chi=chi,B=B,w=w),dict(n=3,nnz=3)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            a=args(Path(tmp))
            with patch.object(driver,'load_bundle',side_effect=load),patch.object(driver,'verify_bundle',return_value={}),patch.object(driver,'rss',return_value=0),patch.object(driver,'SEQUENCE_SHA',a.sequence_sha256):
                self.assertEqual(driver.run(a),0)
            result=json.loads((a.output/'result.json').read_text())
            self.assertEqual(result['status'],'COMPLETE_ONLINE_CANDIDATE_SEQUENCE')
            self.assertEqual(result['candidate_invocations_started'],20)
            self.assertEqual(result['aggregate_counts']['all']['completed_updates'],1)
            self.assertEqual(result['aggregate_counts']['all']['H32_checkpoint'],21)
            self.assertEqual(result['aggregate_counts']['evaluation'].get('completed_updates',0),0)
            self.assertEqual(result['aggregate_predictor_counts']['all'],dict(fp32_multiplies=54,fp32_subtracts=54,
                input_copy_elements=3,input_copy_bytes=12,zero_initialization_elements=3,history_copy_elements=60,history_copy_bytes=240))
            previous=[]
            for step in driver.STEPS:
                with np.load(a.output/f'frame-{step}'/'vectors.npz') as h:
                    incoming=h['initial_q_input'][0]
                    expected=np.zeros(3,dtype=np.float32) if not previous else previous[-1] if len(previous)==1 else np.subtract(np.multiply(np.float32(2),previous[-1],dtype=np.float32),previous[-2],dtype=np.float32)
                    np.testing.assert_array_equal(incoming.view('u4'),expected.view('u4'))
                    previous=(previous+[h['last_q'].copy()])[-2:]
                report=json.loads((a.output/f'frame-{step}/result.json').read_text())
                self.assertEqual(report['history_commit']['algorithm_history_vectors_after'],min(step-996,2))
                self.assertEqual(report['history_commit']['history_copy_elements'],3)
                self.assertEqual(report['predictor']['incoming_charge_sha256'],hashlib.sha256(expected.tobytes()).hexdigest())
            self.assertEqual(loaded,[('solver-only',f'frame-{k}',k) for k in driver.STEPS])
            with self.assertRaises(FileExistsError):driver.run(a)

    def test_numerical_stop_no_followup_and_partial_failure(self):
        H,chi,B,w=tiny()
        for disposition in ('ITERATION_CAP','NUMERICAL_BREAKDOWN','CONTRACT_ERROR'):
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                a=args(Path(tmp));calls=[]
                def fake(*args,**kwargs):
                    calls.append(1);state=kwargs['state'];state['last_q']=np.zeros(3,dtype=np.float32)
                    state['counts']={'initial_paid_checkpoints':1}
                    if disposition=='NUMERICAL_BREAKDOWN':raise core.NumericalBreakdown('synthetic curvature')
                    if disposition=='CONTRACT_ERROR':raise ValueError('synthetic schema')
                    return state['last_q'],dict(status=disposition),state
                with patch.object(driver,'load_bundle',return_value=(H,dict(chi=chi,B=B,w=w),dict(n=3))),patch.object(driver,'verify_bundle',return_value={}),patch.object(driver,'rss',return_value=0),patch.object(core,'iterate',side_effect=fake),patch.object(driver,'SEQUENCE_SHA',a.sequence_sha256):
                    rc=driver.run(a)
                self.assertEqual(len(calls),1)
                self.assertEqual(rc,2 if disposition=='CONTRACT_ERROR' else 0)
                self.assertTrue((a.output/'frame-997/vectors.npz').is_file())
                self.assertFalse((a.output/'frame-998').exists())
                result=json.loads((a.output/'result.json').read_text())
                self.assertEqual(result['status'],'FAIL_INFRASTRUCTURE_OR_EVIDENCE' if disposition=='CONTRACT_ERROR' else 'STOPPED_NUMERICAL_CAP_OR_BREAKDOWN')
                frame=json.loads((a.output/'frame-997/result.json').read_text())
                self.assertFalse(frame['history_commit']['committed'])
                self.assertEqual(frame['history_commit']['history_copy_elements'],0)

    def test_predictor_own_history_no_alias_exact_bits_and_invalid(self):
        history=predictor.ChargeHistory(3);zero,meta=history.prepare(997)
        np.testing.assert_array_equal(zero,np.zeros(3,dtype=np.float32))
        old=np.array([.125,-.75,-0.],dtype=np.float32);history.commit(997,old)
        original=old.copy();old.fill(12.)
        incoming,_=history.prepare(998);np.testing.assert_array_equal(incoming.view('u4'),original.view('u4'))
        incoming.fill(77.)
        newer=np.array([.25,-.5,0.],dtype=np.float32);history.commit(998,newer)
        predicted,meta=history.prepare(999)
        expected=np.subtract(np.multiply(np.float32(2),newer,dtype=np.float32),original,dtype=np.float32)
        np.testing.assert_array_equal(predicted.view('u4'),expected.view('u4'))
        self.assertEqual(meta['algorithm_history_vectors_before'],2)
        self.assertEqual(meta['algorithm_history_bytes_before'],24)
        self.assertEqual(meta['fp32_multiplies'],3);self.assertEqual(meta['fp32_subtracts'],3)
        for bad in (np.zeros(3),np.zeros(2,dtype=np.float32),np.array([np.nan,0.,0.],dtype=np.float32)):
            with self.assertRaises(ValueError):history.commit(999,bad)
        with self.assertRaises(ValueError):history.prepare(1000)
        history.commit(999,expected)

    def test_predictor_overflow_stops_before_candidate(self):
        H,chi,B,w=tiny();big=np.full(3,np.finfo(np.float32).max,dtype=np.float32)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            a=args(Path(tmp));calls=[]
            def fake(*pos,**kw):
                calls.append(1);state=kw['state'];state.update(last_q=big.copy(),counts={'completed_updates':0})
                return big.copy(),dict(status='ONLINE_CANDIDATE_RETURNED'),state
            with patch.object(driver,'load_bundle',return_value=(H,dict(chi=chi,B=B,w=w),dict(n=3))),patch.object(driver,'verify_bundle',return_value={}),patch.object(driver,'rss',return_value=0),patch.object(driver,'SEQUENCE_SHA',a.sequence_sha256),patch.object(core,'iterate',side_effect=fake):
                self.assertEqual(driver.run(a),2)
            self.assertEqual(len(calls),2)
            result=json.loads((a.output/'result.json').read_text())
            self.assertEqual(result['candidate_invocations_started'],2)
            self.assertFalse((a.output/'frame-1000').exists())
            failure=json.loads((a.output/'frame-999/result.json').read_text())
            self.assertEqual(failure['failure_stage'],'predictor_preparation')
            self.assertIn('FloatingPointError',failure['error'])

    def test_final_serialization_resource_failure_invalidates_result(self):
        H,chi,B,w=tiny();base_save=driver.save
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            a=args(Path(tmp));finished=[False]
            def save(path,record):
                base_save(path,record)
                if path==a.output/'result.json':finished[0]=True
            with patch.object(driver,'load_bundle',return_value=(H,dict(chi=chi,B=B,w=w),dict(n=3))),patch.object(driver,'verify_bundle',return_value={}),patch.object(driver,'rss',side_effect=lambda:driver.CAP+1 if finished[0] else 0),patch.object(driver,'SEQUENCE_SHA',a.sequence_sha256),patch.object(driver,'save',side_effect=save):
                self.assertEqual(driver.run(a),2)
            self.assertTrue((a.output/'final_resource_failure.json').exists())


if __name__=='__main__':unittest.main()
