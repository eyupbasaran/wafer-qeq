"""Independent tiny tests for the candidate-owned predictor; no source arrays.

Prepared for parent review. Do not execute before parent authorization.
"""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import hashlib
import importlib.util
from pathlib import Path
import struct
import unittest
import numpy as np


def load_subject():
    path=Path(__file__).resolve().parent/'candidate'/'predictor.py'
    spec=importlib.util.spec_from_file_location('independent_predictor_subject',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def rounded(value):
    return struct.unpack('<f',struct.pack('<f',float(value)))[0]


def oracle(previous,older):
    # Two binary32 operands are represented exactly in Python binary64; their
    # multiplication by2 and subtraction are separately rounded to binary32.
    return np.array([rounded(rounded(2.*float(p))-float(o)) for p,o in zip(previous,older)],dtype=np.float32)


def same(test,a,b):
    test.assertEqual(a.dtype,np.float32);test.assertEqual(a.shape,b.shape)
    test.assertEqual(a.tobytes(),b.tobytes())


class IndependentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.subject=load_subject()

    def test_exact_start_then_two_returned_states(self):
        history=self.subject.ChargeHistory(3)
        incoming,_=history.prepare(997);same(self,incoming,np.zeros(3,dtype=np.float32))
        q0=np.array([1.,-2.,3.],dtype=np.float32);history.commit(997,q0)
        incoming,_=history.prepare(998);same(self,incoming,q0)
        q1=np.array([4.,-7.,10.],dtype=np.float32);history.commit(998,q1)
        incoming,_=history.prepare(999);same(self,incoming,oracle(q1,q0))
        q2=np.array([9.,-13.,19.],dtype=np.float32);history.commit(999,q2)
        incoming,_=history.prepare(1000);same(self,incoming,oracle(q2,q1))

    def test_history_copies_returned_buffers_and_prepared_input(self):
        history=self.subject.ChargeHistory(3);history.prepare(997)
        reusable=np.array([1.,2.,3.],dtype=np.float32);first=reusable.copy();history.commit(997,reusable)
        reusable[:]=[4.,7.,10.]
        incoming,_=history.prepare(998);same(self,incoming,first)
        incoming[:]=1000.  # A later caller mutation must not rewrite history.
        second=reusable.copy();history.commit(998,reusable);reusable[:]=999.
        predicted,_=history.prepare(999);same(self,predicted,oracle(second,first))

    def test_scalar_rounding_signed_zero_and_cancellation(self):
        cases=[(np.array([-0.,0.,.5],dtype=np.float32),np.array([0.,-0.,1.],dtype=np.float32)),
               (np.array([1.0000001192092896,2.**-80,2.**80],dtype=np.float32),
                np.array([2.,2.**-79,2.**81],dtype=np.float32))]
        for previous,older in cases:
            history=self.subject.ChargeHistory(3);history.prepare(997);history.commit(997,older)
            history.prepare(998);history.commit(998,previous)
            incoming,_=history.prepare(999);same(self,incoming,oracle(previous,older))

    def test_no_widened_or_fused_overflow_fallback(self):
        history=self.subject.ChargeHistory(1);history.prepare(997)
        q=np.array([2.e38],dtype=np.float32);history.commit(997,q)
        history.prepare(998);history.commit(998,q)
        # 2*q-q would fit if evaluated in one wider expression, but the frozen
        # binary32 multiplication overflows before subtraction and must fail.
        with np.errstate(over='raise',invalid='raise',divide='raise'):
            with self.assertRaises((FloatingPointError,ValueError)):history.prepare(999)

    def test_consecutive_guard_and_bad_commit(self):
        for badstep in (996,998,1017):
            with self.assertRaises(ValueError):self.subject.ChargeHistory(3).prepare(badstep)
        for bad in (np.zeros(3),np.zeros(2,dtype=np.float32),np.array([np.nan,0,0],dtype=np.float32)):
            history=self.subject.ChargeHistory(3);history.prepare(997)
            with self.assertRaises(ValueError):history.commit(997,bad)
        history=self.subject.ChargeHistory(3)
        with self.assertRaises(ValueError):history.commit(997,np.zeros(3,dtype=np.float32))
        history.prepare(997);history.commit(997,np.zeros(3,dtype=np.float32))
        with self.assertRaises(ValueError):history.prepare(999)

    def test_fixed_twenty_frame_arithmetic_and_retained_history_counts(self):
        history=self.subject.ChargeHistory(3);totals=dict(mult=0,sub=0,input_copy=0,history_copy=0,zero=0)
        previous=[]
        for index,step in enumerate(range(997,1017)):
            incoming,meta=history.prepare(step)
            expected=np.zeros(3,dtype=np.float32) if index==0 else previous[-1] if index==1 else oracle(previous[-1],previous[-2])
            same(self,incoming,expected)
            self.assertEqual(meta['incoming_charge_sha256'],hashlib.sha256(incoming.tobytes()).hexdigest())
            self.assertEqual(meta['fp32_multiplies'],3 if index>=2 else 0)
            self.assertEqual(meta['fp32_subtracts'],3 if index>=2 else 0)
            totals['mult']+=meta['fp32_multiplies'];totals['sub']+=meta['fp32_subtracts']
            totals['input_copy']+=meta['input_copy_elements'];totals['zero']+=meta['zero_initialization_elements']
            q=np.array([(index+1)**2,-(index+1)**2,index+1],dtype=np.float32)
            committed=history.commit(step,q);previous.append(q.copy())
            self.assertTrue(committed['committed']);self.assertEqual(committed['history_copy_elements'],3)
            self.assertEqual(committed['returned_charge_sha256'],hashlib.sha256(q.tobytes()).hexdigest())
            self.assertEqual(committed['retained_steps'],list(range(max(997,step-1),step+1)))
            totals['history_copy']+=committed['history_copy_elements']
        self.assertEqual(totals,dict(mult=54,sub=54,input_copy=3,history_copy=60,zero=3))


if __name__=='__main__':unittest.main()
