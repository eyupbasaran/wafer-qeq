"""Synthetic controls for the profile actual-audit entrypoint; no capture read."""
import datetime
import copy
import importlib.util
import io
import json
from pathlib import Path
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('profile_audit_under_test',HERE/'audit.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


class Tests(unittest.TestCase):
    def test_recorded_environment_schema(self):
        value=dict(python='3.11.8 (main, Jan  8 2026, 00:21:07) [GCC 13.3.0]',
                   python_version_info=[3,11,8], machine='x86_64',
                   libc=['glibc','2.38'], packages={'numpy':'1.25.0','scipy':'1.15.3','typing_extensions':'4.15.0'})
        self.assertEqual(audit.validate_environment(value),value)
        for name in value:
            changed=copy.deepcopy(value);del changed[name]
            with self.assertRaises(ValueError):audit.validate_environment(changed)
        for name,replacement in [('python_version_info',[3,11,True]),('machine','aarch64'),
                                 ('libc',['glibc','2.37']),('packages',{'numpy':'1.25.0'})]:
            changed=copy.deepcopy(value);changed[name]=replacement
            with self.assertRaises(ValueError):audit.validate_environment(changed)
        changed=copy.deepcopy(value);changed['import_qualified']=True
        with self.assertRaises(ValueError):audit.validate_environment(changed)

    @classmethod
    def setUpClass(cls):
        cls.common,cls.elf,cls.model,cls.review=audit.helpers()
        cls.profile=audit.load(audit.ROOT/'design/test_profile.py',
                              'c50530508d3092e2b8101ecda19152f3914374396e2ef94e75fce26f346f29b2','independent_profile_synthetic')

    def test_exact_expanded_wire_inventory(self):
        ops,records,stages=audit.expected_session(self.review.meta,self.review.a)
        self.assertEqual((len(ops),len(records),len(stages)),(192,162,392))
        self.assertEqual(sum(row['n']*64 for row in records),171008)
        self.assertEqual(sum(row['name'] in audit.PROFILE_SPEC for row in records),18)
        for epoch in range(1,7):
            labels=[row['label'] for row in records]
            at=labels.index(f'epoch-{epoch:02d}-final_collective')
            self.assertEqual(labels[at+1:at+4],[f'epoch-{epoch:02d}-'+name for name in audit.PROFILE_SPEC])
            self.assertEqual(labels[at+4],f'epoch-{epoch:02d}-owned_bits-after')

    def test_all_six_control_value_and_synthetic_profile_checks(self):
        for epoch,mode,label in audit.SEQUENCE:
            expected=self.review.model(epoch,mode,int(label=='t'))
            raw={k:v.reshape(8,8,-1).copy() for k,v in expected.items()}
            profile,raw['time_words']=self.profile.fixture(mode,epoch)
            old=audit.validate_epoch(raw,expected,self.model,self.review,epoch,mode,label)
            new=self.profile.validate_profile(profile,raw['time_words'],mode)
            self.assertEqual(old['cycles'],new['instrumented_total'])
            self.assertEqual(old['split_reference_bit_differences'],0)

    def test_missing_swapped_endpoint_and_bad_mask_rejected(self):
        for action in ('missing','swapped','mask','signed','nonroot'):
            f,t=self.profile.fixture(1)
            if action=='missing':del f['arithmetic_time_words']
            elif action=='swapped':f['root_phase_time_words'][7,7,6:9]=f['root_phase_time_words'][7,7,3:6]
            elif action=='mask':f['profile_status'][2,3,1]=3
            elif action=='signed':f['arithmetic_time_words']=f['arithmetic_time_words'].astype('i4')
            else:f['root_phase_time_words'][0,0,0]=10
            with self.assertRaises(ValueError):self.profile.validate_profile(f,t,1)

    def test_root_bracket_failure_cannot_be_hidden_by_local_duration(self):
        f,t=self.profile.fixture(1)
        words=f['arithmetic_time_words'][7,7]
        for j in (0,1):words[j*3:j*3+3]=self.profile.encode(self.profile.decode(words[j*3:j*3+3])-5000)
        with self.assertRaisesRegex(ValueError,'brackets'):self.profile.validate_profile(f,t,1)

    def test_noop_must_not_retain_full_call_profile(self):
        f,t=self.profile.fixture(1)
        with self.assertRaises(ValueError):self.profile.validate_profile(f,t,0)

    def test_numerical_corruption_and_clock_rollover_rejected(self):
        expected=self.review.model(2,1,0)
        raw={k:v.reshape(8,8,-1).copy() for k,v in expected.items()}
        _,raw['time_words']=self.profile.fixture(1,2)
        raw['kernel_output'][0,0,0]=0
        with self.assertRaises(ValueError):audit.validate_epoch(raw,expected,self.model,self.review,2,1,'s')
        raw['kernel_output']=expected['kernel_output'].reshape(8,8,3).copy()
        raw['time_words'][7,7,3:]=raw['time_words'][7,7,:3]
        with self.assertRaises(ValueError):audit.validate_epoch(raw,expected,self.model,self.review,2,1,'s')

    def test_source_has_no_driver_validator_or_sdk_import(self):
        source=(HERE/'audit.py').read_text()
        self.assertNotIn('sdkruntimepybind',source)
        self.assertNotIn('subprocess.',source)
        self.assertNotIn('simulator_driver.validate',source)
        self.assertIn('Old output changed under instrumentation',source)


def main():
    out=HERE/('tests-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir(exist_ok=False)
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS_PROFILE_ACTUAL_AUDITOR_SYNTHETIC_CONTROLS' if result.wasSuccessful() else 'FAIL_PROFILE_ACTUAL_AUDITOR_SYNTHETIC_CONTROLS',
                tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),audit_sha256=audit.sha(HERE/'audit.py'),
                test_sha256=audit.sha(Path(__file__)),scope='Synthetic profiles and source oracle only; actual capture not accessed.')
    with (out/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(log.getvalue());print(json.dumps(record,indent=2))
    return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
