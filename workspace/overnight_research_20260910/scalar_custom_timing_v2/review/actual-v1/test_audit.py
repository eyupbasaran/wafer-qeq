"""Offline negative controls for future actual audit; no captured data access."""
import importlib.util
import io
import json
from pathlib import Path
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('future_scalar_auditor',HERE/'audit.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.common,cls.elf,cls.module,cls.review=audit.helpers()
        cls.expected={}
        for epoch,mode,label in audit.SEQUENCE:
            cls.expected[epoch]=cls.review.model(epoch,mode,int(label=='t'))

    def raw(self,epoch):
        raw={k:v.reshape(8,8,-1).copy() for k,v in self.expected[epoch].items()}
        raw['time_words']=np.zeros((8,8,6),dtype='u4')
        raw['time_words'][7,7]=[65530,2,1,20,3,1]
        return raw

    def validate(self,epoch,raw):
        _,mode,label=audit.SEQUENCE[epoch-1]
        return audit.validate_epoch(raw,self.expected[epoch],self.module,self.review,epoch,mode,label)

    def test_six_valid_abstract_epochs(self):
        for epoch,_,_ in audit.SEQUENCE:
            result=self.validate(epoch,self.raw(epoch))
            self.assertEqual(result['cycles'],26)
            self.assertEqual(result['split_reference_bit_differences'],0)

    def test_init_collective_mismatch_rejected(self):
        for epoch in (1,2,6):
            raw=self.raw(epoch);raw['init_result'][3,4,0]=63
            with self.assertRaisesRegex(ValueError,'init_result'):self.validate(epoch,raw)

    def test_missing_init_rejected(self):
        raw=self.raw(2);del raw['init_result']
        with self.assertRaisesRegex(ValueError,'Every epoch'):self.validate(2,raw)

    def test_body_status_or_duplicate_callback_rejected(self):
        for name,index in [('status',2),('wrapper_status',6),('wrapper_status',8),('cumulative_errors',0)]:
            raw=self.raw(2);raw[name][0,0,index]+=1
            with self.assertRaises(ValueError):self.validate(2,raw)

    def test_halo_and_bitmap_corruptions_rejected(self):
        for name,index in [('staged_bits',0),('halo_seen',0),('recv_group_seen',0),('phase_counters',1),('spmv_counts',0)]:
            raw=self.raw(2);raw[name][0,0,index]^=1
            with self.assertRaises(ValueError):self.validate(2,raw)

    def test_noop_is_no_arithmetic_and_no_halo(self):
        raw=self.raw(1);raw['kernel_output'][0,0,0]=0
        with self.assertRaisesRegex(ValueError,'kernel_output'):self.validate(1,raw)
        raw=self.raw(6);raw['staged_bits'][0,0,3]=0
        with self.assertRaisesRegex(ValueError,'staged_bits'):self.validate(6,raw)

    def test_nonroot_and_invalid_clock_words_rejected(self):
        for at,value in [((0,0,0),1),((7,7,1),65536),((7,7,5),0)]:
            raw=self.raw(2);raw['time_words'][at]=value
            with self.assertRaises(ValueError):self.validate(2,raw)
        raw=self.raw(2);raw['time_words'][7,7,3:]=raw['time_words'][7,7,:3]
        with self.assertRaises(ValueError):self.validate(2,raw)

    def test_shape_unsigned_and_float_dtype_checks(self):
        for name in ('time_words','staged_bits','init_result','kernel_output'):
            raw=self.raw(2);raw[name]=raw[name].astype('f8' if name in ('init_result','kernel_output') else 'i4')
            with self.assertRaises(ValueError):self.validate(2,raw)
        raw=self.raw(2);raw['kernel_output']=raw['kernel_output'].reshape(64,3)
        with self.assertRaises(ValueError):self.validate(2,raw)

    def test_nonfinite_subnormal_and_noop_numerical_values_rejected(self):
        for value in (0x7fc00000,0x7f800000,1,0):
            raw=self.raw(2);raw['kernel_output'].view('u4')[0,0,0]=value
            with self.assertRaises(ValueError):self.validate(2,raw)

    def test_bound_is_authority_bitwise_split_is_diagnostic(self):
        raw=self.raw(2);raw['kernel_output'].view('u4')[0,0,0]^=1
        result=self.validate(2,raw)
        self.assertEqual(result['split_reference_bit_differences'],1)

    def test_operation_record_and_word_counts(self):
        ops,records,stages=audit.expected_session(self.review.meta,self.review.a)
        self.assertEqual(len(ops),174);self.assertEqual(len(records),144);self.assertEqual(len(stages),356)
        self.assertEqual(sum(r['n']*64 for r in records),147968)
        self.assertEqual([r['epoch'] for r in ops if r['operation']=='launch'],list(range(1,7)))
        self.assertEqual(sum(r['name']=='init_result' for r in records),6)


def main():
    out=HERE/'test-evidence-v2';out.mkdir(exist_ok=False)
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    record=dict(status='PASS_OFFLINE_ACTUAL_AUDITOR_CONTROLS' if result.wasSuccessful() else 'FAIL_OFFLINE_ACTUAL_AUDITOR_CONTROLS',
                tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                audit_sha256=audit.sha(HERE/'audit.py'),test_sha256=audit.sha(Path(__file__)),
                scope='Synthetic/model raw values only; no actual capture read or device execution.')
    with (out/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(log.getvalue());print(json.dumps(record,indent=2))
    return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
