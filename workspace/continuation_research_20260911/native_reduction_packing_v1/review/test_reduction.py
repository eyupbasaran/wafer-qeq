"""Synthetic association, arithmetic-domain and all-PE capture controls only."""
import contextlib
import io
import json
from pathlib import Path
import struct
import time
import unittest
import numpy as np
import binary32 as b
import reduction_oracle as r


def as_bits(value):
    return struct.unpack('<I',struct.pack('<f',value))[0]


def scalar_add(a,c):
    # Independent test-only double-to-binary32 operation, never np.sum.
    x=struct.unpack('<f',struct.pack('<I',a))[0]
    y=struct.unpack('<f',struct.pack('<I',c))[0]
    return as_bits(x+y)


def analytic_inputs():
    values=np.zeros((8,8,3),dtype=np.uint32)
    for y in range(8):
        for x in range(8):
            values[y,x]=[as_bits(1/64),as_bits(1 if (x+y)%2 else -1),as_bits(1)]
    return values


def probe_inputs():
    values=np.zeros((8,8,3),dtype=np.uint32)
    values[:,:,0]=b.SIGN
    values[7,7,1]=as_bits(2**24);values[7,0,1]=as_bits(1);values[7,1,1]=as_bits(-2**24)
    values[7,7,2]=as_bits(2**24);values[0,7,2]=as_bits(1);values[1,7,2]=as_bits(-2**24)
    return values


def raw_capture(inputs,epoch,mode):
    value=r.native_sum_bits(inputs)['result_bits'] if mode else np.full(3,r.POISON,dtype=np.uint32)
    raw={name:np.zeros((8,8,n),dtype=np.uint32) for name,n in r.U32_EXTENTS.items()}
    raw.update({name:np.zeros((8,8,n),dtype=np.float32) for name,n in r.F32_EXTENTS.items()})
    raw['input_bits'][:]=inputs;raw['input_echo_bits'][:]=inputs
    raw['arithmetic_status'][:,:,1]=1
    for name in ('directional_history','owner_arrivals','owner_final_state'):
        raw[name][:]=r.POISON
    raw['run_config'][:]=[epoch,mode];raw['output_bits'][:]=value
    calls={0:0,1:3,2:1}[mode]
    raw['body_status'][:]=[1,mode,calls,calls,3*int(mode!=0),1,0,1]
    raw['lane_status'][:]=np.asarray([[epoch,mode,int(mode!=0),v] for v in value],dtype=np.uint32).reshape(12)
    raw['wrapper_status'][:]=[1,epoch,2,0,0,0,1,1,1,mode,epoch,epoch]
    raw['wrapper_status'][7,7,4:6]=1
    raw['time_words'][7,7]=[0xfffe,3,1,0x1000,4,1]
    raw['precheck_result'][:]=[epoch,mode,0]
    raw['ready_result'][:]=[64,64*epoch,0];raw['done_result'][:]=[64,64*epoch,0]
    return raw


class Tests(unittest.TestCase):
    def test_analytic_total_and_operation_ledger(self):
        result=r.native_sum_bits(analytic_inputs())
        np.testing.assert_array_equal(result['result_bits'],[as_bits(1),0,as_bits(64)])
        self.assertEqual(result['all_pe_additions'],336)
        self.assertEqual(result['final_root_dependency_additions'],189)
        self.assertEqual(result['maximum_contribution_add_depth'],14)

    def test_east_seed_and_south_seed_cancellation(self):
        values=probe_inputs();result=r.native_sum_bits(values)
        np.testing.assert_array_equal(result['result_bits'],[b.SIGN,0,0])
        # A conventional ascending row fold would yield1 on the crafted row.
        ordinary=b.fold_seeded([int(v) for v in values[7,:,1]])
        self.assertEqual(ordinary,as_bits(1))
        conventional_column=b.fold_seeded([int(v) for v in result['row_east_bits'][:,2]])
        self.assertEqual(conventional_column,as_bits(1))

    def test_ties_signs_and_exact_cancellation(self):
        self.assertEqual(b.add(as_bits(1),as_bits(2**-24)),as_bits(1))
        self.assertEqual(b.add(0x3f800001,as_bits(2**-24)),0x3f800002)
        self.assertEqual(b.add(as_bits(-1),as_bits(-2**-24)),as_bits(-1))
        self.assertEqual(b.add(as_bits(1),as_bits(-1)),0)
        self.assertEqual(b.add(b.SIGN,b.SIGN),b.SIGN)
        self.assertEqual(b.add(0,b.SIGN),0)
        self.assertEqual(b.fold_seeded([b.SIGN]),b.SIGN)

    def test_independent_scalar_arithmetic_crosscheck(self):
        words=[0,b.SIGN,1<<23,0x80800000,as_bits(1),as_bits(-1),0x3f800001,
               as_bits(2**24),as_bits(-2**24),as_bits(2**-24),as_bits(-2**-24),as_bits(123.5)]
        for left in words:
            for right in words:
                with self.subTest(left=left,right=right):
                    self.assertEqual(b.add(left,right),scalar_add(left,right))

    def test_reject_unqualified_domains(self):
        for a,c in [(1,0),(0x7f800000,0),(0x7fc00001,0),(0x7f7fffff,0x7f7fffff),
                    (0x00800001,0x80800000),(True,0),(-1,0),(1<<32,0)]:
            with self.subTest(a=a,c=c),self.assertRaises(ValueError):b.add(a,c)
        self.assertEqual(b.add(0x00800001,0x80800000,normal_only=False),1)

    def test_lane_independence_and_mutating_inputs_forbidden(self):
        values=analytic_inputs();before=values.copy();combined=r.native_sum_bits(values)['result_bits']
        for lane in range(3):
            singleton=np.zeros_like(values);singleton[:,:,lane]=values[:,:,lane]
            self.assertEqual(r.native_sum_bits(singleton)['result_bits'][lane],combined[lane])
        np.testing.assert_array_equal(values,before)
        for bad in [values.astype(np.int32),values.astype(np.float32),values[:,:7],values[:,:,0]]:
            with self.assertRaises(ValueError):r.native_sum_bits(bad)

    def test_all64_outputs_exact_bits_and_repeats(self):
        A=analytic_inputs();B=probe_inputs();Z=np.zeros_like(A)
        fixtures=[A,A,A,B,B,Z,Z,A,A,A];modes=[0,1,2,1,2,1,2,1,2,0]
        records=[(value,raw_capture(value,i+1,mode),i+1,mode) for i,(value,mode) in enumerate(zip(fixtures,modes))]
        result=r.audit_repeats(records)
        self.assertEqual(len(result),10)
        self.assertEqual(sum(v['checked_output_words'] for v in result),1920)
        self.assertEqual(result[0]['output_bits'],[r.POISON]*3)
        self.assertEqual(result[3]['output_bits'],[b.SIGN,0,0])
        self.assertEqual(result[1]['output_bits'],result[2]['output_bits'])
        self.assertEqual(result[1]['output_bits'],result[7]['output_bits'])
        self.assertGreater(result[0]['root_clock']['cycles'],0)

    def test_single_bit_and_status_mutations_rejected(self):
        values=analytic_inputs()
        for mode in (0,1,2):
            for name in r.U32_EXTENTS:
                raw=raw_capture(values,1,mode);raw[name][2,4,0]^=np.uint32(1)
                with self.subTest(mode=mode,name=name),self.assertRaises(ValueError):r.audit_epoch(values,raw,1,mode)
            for name in r.F32_EXTENTS:
                raw=raw_capture(values,1,mode);raw[name].view(np.uint32)[2,4,0]^=np.uint32(1)
                with self.subTest(mode=mode,name=name),self.assertRaises(ValueError):r.audit_epoch(values,raw,1,mode)
        values=probe_inputs();raw=raw_capture(values,1,1);raw['output_bits'][1,2,0]=0
        with self.assertRaises(ValueError):r.audit_epoch(values,raw,1,1)

    def test_complete_abi_and_clock_guards(self):
        values=analytic_inputs()
        for kind in ('missing','extra','signed','shape','rootzero','overflow16','backwards','nan'):
            raw=raw_capture(values,1,1)
            if kind=='missing':del raw['output_bits']
            if kind=='extra':raw['unverified']=np.zeros(1,dtype=np.uint32)
            if kind=='signed':raw['output_bits']=raw['output_bits'].astype(np.int32)
            if kind=='shape':raw['output_bits']=raw['output_bits'][:7]
            if kind=='rootzero':raw['time_words'][7,7]=0
            if kind=='overflow16':raw['time_words'][7,7,0]=65536
            if kind=='backwards':raw['time_words'][7,7,3:]=raw['time_words'][7,7,:3]
            if kind=='nan':raw['ready_result'][0,0,0]=np.nan
            with self.subTest(kind=kind),self.assertRaises(ValueError):r.audit_epoch(values,raw,1,1)


if __name__=='__main__':
    start=time.perf_counter();result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(passed=result.wasSuccessful(),groups=result.testsRun,
        wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time(),scope='Synthetic arrays only; no source cases or device runs')))
    raise SystemExit(0 if result.wasSuccessful() else 2)
