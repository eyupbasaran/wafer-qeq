"""Synthetic predictor/custody tests; no candidate import or source data read."""
import ast
from collections import Counter
import copy
import json
from pathlib import Path
import struct
import time
import unittest
START=time.perf_counter()
import numpy as np
from predictor_contract import expected_prediction,expected_commit,external_counts,exact,digest,distinguishing_metrics
from audit_saved import sequence_summary

F=np.float32


def scalar32(value):
    return struct.unpack('<f',struct.pack('<f',value))[0]


def scalar_prediction(previous,older):
    return np.array([scalar32(scalar32(2.0*float(a))-float(b)) for a,b in zip(previous,older)],dtype=F)


class Tests(unittest.TestCase):
    def test_zero_exact_metadata(self):
        q,m=expected_prediction(997,[],3)
        self.assertEqual(q.view('u4').tolist(),[0,0,0])
        exact(m,dict(kind='zero',predecessors=[],fp32_multiplies=0,fp32_subtracts=0,
            input_copy_elements=0,input_copy_bytes=0,zero_initialization_elements=3,
            algorithm_history_vectors_before=0,algorithm_history_bytes_before=0,
            algorithm_history_capacity_vectors=2,algorithm_history_capacity_bytes=24,temporary_input_bytes=12,
            incoming_charge_sha256=digest(q)),'zero fixture')

    def test_previous_signed_zero_and_independent_copy(self):
        old=np.array([0x80000000,0x3f800001,0x00000001],dtype='u4').view(F)
        q,m=expected_prediction(998,[(997,old)],3)
        self.assertTrue(np.array_equal(q.view('u4'),old.view('u4')))
        self.assertFalse(np.shares_memory(q,old));q[1]=9
        self.assertEqual(int(old.view('u4')[1]),0x3f800001)
        self.assertEqual(m['input_copy_elements'],3);self.assertEqual(m['input_copy_bytes'],12)
        self.assertEqual(m['predecessors'],[dict(step=997,charge_sha256=digest(old))])

    def test_two_separate_operations_against_scalar_rounder(self):
        newer=np.array([0x3f800001,0xbf800001,1,0x00800000,0x80000000,0x4b000001],dtype='u4').view(F)
        older=np.array([0x40000001,0xc0000001,1,0x007fffff,0,0x4b800000],dtype='u4').view(F)
        q,m=expected_prediction(999,[(997,older),(998,newer)],6)
        self.assertTrue(np.array_equal(q.view('u4'),scalar_prediction(newer,older).view('u4')))
        self.assertEqual(m['fp32_multiplies'],6);self.assertEqual(m['fp32_subtracts'],6)
        self.assertEqual(m['predecessors'],[dict(step=997,charge_sha256=digest(older)),dict(step=998,charge_sha256=digest(newer))])
        self.assertFalse(np.shares_memory(q,newer));self.assertFalse(np.shares_memory(q,older))

    def test_illegal_history_and_float_domain(self):
        good=np.ones(2,dtype=F)
        for step,history in [(997,[(996,good)]),(998,[]),(999,[(998,good),(997,good)]),
                             (1000,[(997,good),(999,good)]),(1017,[(1015,good),(1016,good)])]:
            with self.subTest(step=step,history=history),self.assertRaises(ValueError):expected_prediction(step,history,2)
        for value in (good.astype('f8'),np.ones((1,2),dtype=F),np.array([1,np.nan],dtype=F)):
            with self.assertRaises(ValueError):expected_prediction(998,[(997,value)],2)
        with self.assertRaises(ValueError):expected_prediction(True,[],2)

    def test_intermediate_overflow_cannot_be_hidden_by_widening(self):
        value=np.array([3e38],dtype=F)
        self.assertTrue(np.isfinite(F(2.0*float(value[0])-float(value[0]))))
        with self.assertRaises(FloatingPointError):expected_prediction(999,[(997,value),(998,value)],1)

    def test_strict_metadata_rejects_every_mutated_lane(self):
        _,meta=expected_prediction(999,[(997,np.ones(2,dtype=F)),(998,np.full(2,2,dtype=F))],2)
        for key,value in meta.items():
            bad=copy.deepcopy(meta)
            if type(value) is int:bad[key]=value+1
            elif isinstance(value,str):bad[key]=value+'wrong'
            else:bad[key]=list(reversed(value))
            with self.subTest(key=key),self.assertRaises(ValueError):exact(bad,meta,'metadata')
        for bad in [dict(meta,extra=0),dict(meta,fp32_multiplies=True)]:
            with self.assertRaises(ValueError):exact(bad,meta,'metadata')

    def test_commit_rotation_failure_and_external_totals(self):
        history=[];total=Counter();all_returned=[]
        for step in range(997,1017):
            incoming,pred=expected_prediction(step,history,3)
            returned=np.array([step,-step,.25],dtype=F);all_returned.append(returned)
            history,commit=expected_commit(step,history,returned,'ONLINE_CANDIDATE_RETURNED',3)
            self.assertEqual(commit['retained_steps'],list(range(max(997,step-1),step+1)))
            self.assertFalse(np.shares_memory(history[-1][1],returned))
            self.assertEqual(commit['history_copy_bytes'],12)
            total.update(external_counts(pred,commit))
        self.assertEqual(dict(total),dict(fp32_multiplies=54,fp32_subtracts=54,input_copy_elements=3,input_copy_bytes=12,
            zero_initialization_elements=3,history_copy_elements=60,history_copy_bytes=240))
        for status in ('ITERATION_CAP','NUMERICAL_BREAKDOWN','ZERO_RHS_ONLINE_CHECK_FAIL'):
            after,meta=expected_commit(1017,history,None,status,3)
            self.assertIs(after,history);self.assertFalse(meta['committed']);self.assertIsNone(meta['returned_charge_sha256'])
            self.assertEqual(meta['history_copy_elements'],0);self.assertEqual(meta['retained_steps'],[1015,1016])

    def test_verified_diagnostic_fields_and_initial_acceptance(self):
        r=dict(checkpoints=[dict(step=0,reasons=['INITIAL_PAID_CHECKPOINT'],eta_online=.1),
                            dict(step=16,reasons=['PERIOD16']),dict(step=20,reasons=['RECURSIVE_CANDIDATE']),
                            dict(step=23,reasons=['RECURSIVE_CANDIDATE'])])
        t=dict(updates=23,checkpoint_quality=[dict(step=0,eta_true=.2)])
        self.assertEqual(distinguishing_metrics(r,t),dict(first_recursive_candidate_step=20,
            updates_after_first_recursive_candidate=3,initial_eta_true=.2,initial_eta_online=.1))
        r['checkpoints']=r['checkpoints'][:1];t['updates']=0
        self.assertIsNone(distinguishing_metrics(r,t)['updates_after_first_recursive_candidate'])

    def test_false_acceptance_cannot_restore_sequence_validity(self):
        frames=[dict(step=s,source_status='ONLINE_CANDIDATE_RETURNED',complete_trace_verified=True,
            trace=dict(endpoint_quality=dict(joint_pass=s!=999),updates=0,initial_checkpoint_accepted=True),
            counts={'initial_paid_checkpoints':1}) for s in range(997,1017)]
        r=sequence_summary(frames)
        self.assertFalse(r['scientific_gate_pass']);self.assertEqual(r['first_invalid_step'],999)
        self.assertEqual(r['invalid_dependent_steps'],list(range(1000,1017)))
        self.assertEqual(r['groups']['all']['all_attempted_counts'],{'initial_paid_checkpoints':20})

    def test_no_producer_import_and_all_entrypoint_syntax(self):
        here=Path(__file__).resolve().parent
        for name in ('audit_saved.py','predictor_contract.py','audit_common.py','audit_trace.py','trace_contract.py',
                     'independent_association.py','check_equations.py'):
            tree=ast.parse((here/name).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):modules=[a.name for a in node.names]
                elif isinstance(node,ast.ImportFrom):modules=[node.module or '']
                else:continue
                self.assertFalse(any(m in ('predictor','core','driver') or 'candidate' in m for m in modules),name)


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),wall_seconds=time.perf_counter()-START,
        process_cpu_seconds=time.process_time(),actual_source_inputs=False,reference_factorizations=0,candidate_invocations=0)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
