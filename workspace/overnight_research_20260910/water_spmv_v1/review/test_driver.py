"""Offline full-water runner test doubles using independently reconstructed output."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import types
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
MANIFEST=ROOT/'host/evidence-v1/manifest.json';BUNDLE=MANIFEST.parent/'arrays.npz'
DRIVER=ROOT/'simulator_driver.py'
spec=importlib.util.spec_from_file_location('water_runner_review',DRIVER)
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
OUTPUT=None

def col_wire(a,w=40,h=25):
    # Independent indexing formula: offset=y+x*h+localword*h*w.
    a=np.asarray(a);result=np.empty(a.size,dtype=a.dtype)
    for y in range(h):
        for x in range(w):result[y+x*h::h*w]=a[x+w*y]
    return result

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta,cls.arrays=driver.load_fixture(MANIFEST,BUNDLE)
        evidence=json.loads((HERE/'bundle-evidence-v1/result.json').read_bytes())
        if evidence['status'] != 'PASS_INDEPENDENT_FULL_WATER_BUNDLE':
            raise AssertionError('Independent bundle audit is not PASS')
        cls.independent=HERE/'bundle-evidence-v1/independent_expected.npz'
        if driver.digest(cls.independent) != evidence['independent_expected_sha256']:
            raise AssertionError('Independent expected-output archive digest mismatch')
        with np.load(cls.independent,allow_pickle=False) as z:
            cls.raw={name:z[name].copy() for name in z.files}
        for name,(extent,kind) in driver.contract(cls.meta)[1].items():
            cls.raw[name]=cls.raw[name].view(np.dtype(kind))

    def fresh(self):return {name:value.copy() for name,value in self.raw.items()}

    def test_authenticated_loader_and_independent_output_pass(self):
        self.assertEqual(len(self.arrays),44)
        result=driver.validate(self.meta,self.arrays,self.raw)
        self.assertEqual(result['status'],'PASS_WATER_PAIRED_SPMV')
        self.assertEqual(result['output_words'],2387000)

    def test_wrong_manifest_identity_fails_before_loading_bundle(self):
        with patch.object(driver,'FIXTURE_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'Manifest digest'):driver.load_fixture(MANIFEST,BUNDLE)

    def test_non_square_transfer_mapping(self):
        for w,h in ((40,25),(3,2)):
            values=np.arange(w*h*7,dtype=np.uint32).reshape(w*h,7)
            np.testing.assert_array_equal(driver.to_wire(values,w,h),col_wire(values,w,h))
            np.testing.assert_array_equal(driver.from_wire(col_wire(values,w,h),7,w,h),values)

    def test_every_output_bit_corruption_fails(self):
        for name in self.raw:
            raw=self.fresh();raw[name].view(np.uint32).flat[0]^=1
            self.assertEqual(driver.validate(self.meta,self.arrays,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_output_shape_dtype_and_symbol_errors_fail(self):
        raw=self.fresh();raw.pop('halo_seen')
        with self.assertRaisesRegex(ValueError,'symbol set'):driver.validate(self.meta,self.arrays,raw)
        for name in self.raw:
            for change in ('shape','dtype'):
                raw=self.fresh();raw[name]=raw[name].ravel() if change=='shape' else raw[name].astype(np.float64)
                with self.assertRaisesRegex(ValueError,'shape/dtype'):driver.validate(self.meta,self.arrays,raw)

    def test_nan_inf_and_actual_fp64_error_are_rejected(self):
        for name in driver.FIELDS:
            for value in (np.nan,np.inf,-np.inf):
                raw=self.fresh();raw[name].flat[0]=value
                self.assertFalse(driver.validate(self.meta,self.arrays,raw)['checks'][name+'_finite_fp64_bound'])
            raw=self.fresh();raw[name].flat[0]=np.float32(1e20)
            arrays=dict(self.arrays);arrays['expected_'+name]=arrays['expected_'+name].copy()
            arrays['expected_'+name].flat[0]=raw[name].view(np.uint32).flat[0]
            self.assertFalse(driver.validate(self.meta,arrays,raw)['checks'][name+'_finite_fp64_bound'])

    def test_invalid_input_type_epoch_and_bound_rejected(self):
        arrays=dict(self.arrays);arrays['input_owned_bits']=arrays['input_owned_bits'].view(np.int32)
        with self.assertRaisesRegex(ValueError,'Input shape/dtype'):driver.validate_fixture_arrays(self.meta,arrays)
        arrays=dict(self.arrays);arrays['input_epoch']=arrays['input_epoch'].copy();arrays['input_epoch'][0,0]=2
        with self.assertRaisesRegex(ValueError,'One epoch'):driver.validate_fixture_arrays(self.meta,arrays)
        arrays=dict(self.arrays);arrays['bound64_local_history']=arrays['bound64_local_history'].copy();arrays['bound64_local_history'][0,0]=-1
        with self.assertRaisesRegex(ValueError,'Invalid numerical'):driver.validate_fixture_arrays(self.meta,arrays)

    def loader(self,fail=None,noop=False):
        test=self
        class Fake:
            latest=None
            def __init__(self,*args,**kwargs):
                Fake.latest=self;self.stops=0;self.launches=0;self.uploaded=set()
                test.assertEqual(len(args),1)
                test.assertEqual(kwargs,{'suppress_simfab_trace':True})
            def load(self):
                if fail=='load':raise RuntimeError('injected load')
            def run(self):pass
            def get_id(self,name):return name
            def memcpy_h2d(self,name,wire,x,y,w,h,n,**kwargs):
                test.assertEqual((x,y,w,h,n),(0,0,40,25,test.arrays['input_'+name].shape[1]))
                test.assertEqual(wire.dtype,np.uint32)
                test.assertEqual(kwargs,dict(streaming=False,data_type='u32',order='col',nonblock=False))
                np.testing.assert_array_equal(wire,col_wire(test.arrays['input_'+name]))
                self.uploaded.add(name)
                if fail=='h2d':raise RuntimeError('injected h2d')
            def launch(self,name,**kwargs):
                test.assertEqual(name,'start');test.assertEqual(kwargs,{'nonblock':False})
                test.assertEqual(self.uploaded,set(driver.contract(test.meta)[0]));self.launches+=1
                if fail in ('launch','both'):raise RuntimeError('injected launch')
            def memcpy_d2h(self,wire,name,x,y,w,h,n,**kwargs):
                test.assertEqual((x,y,w,h,n),(0,0,40,25,test.raw[name].shape[1]))
                test.assertTrue(np.all(wire.view(np.uint32)==0xa5a5a5a5))
                test.assertEqual(wire.dtype,test.raw[name].dtype)
                if fail=='d2h' or (fail=='late' and name=='halo_seen'):raise RuntimeError('injected d2h')
                if not noop:wire[:]=col_wire(test.raw[name])
            def stop(self):
                self.stops+=1
                if fail in ('stop','both'):raise RuntimeError('injected stop')
        return lambda:(Fake,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='col')),Fake

    def test_one_start_inputs_only_poisoned_readback_and_raw_capture(self):
        loader,fake=self.loader();out=OUTPUT/'success';out.mkdir()
        raw=driver.run_session(Path('fake-build'),self.meta,self.arrays,out,sdk_loader=loader)
        self.assertEqual((fake.latest.stops,fake.latest.launches),(1,1))
        with np.load(out/'raw.npz',allow_pickle=False) as saved:
            for name in raw:np.testing.assert_array_equal(saved[name].view(np.uint32),self.raw[name].view(np.uint32))

    def test_noop_readback_preserved_and_rejected(self):
        loader,fake=self.loader(noop=True);out=OUTPUT/'noop';out.mkdir()
        raw=driver.run_session(Path('fake-build'),self.meta,self.arrays,out,sdk_loader=loader)
        self.assertTrue((out/'raw.npz').exists())
        self.assertEqual(driver.validate(self.meta,self.arrays,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_failure_exit_stop_and_partial_capture(self):
        for stage in ('load','h2d','launch','d2h','late','stop','both'):
            loader,fake=self.loader(fail=stage);out=OUTPUT/stage;out.mkdir()
            with self.assertRaises(RuntimeError):driver.run_session(Path('fake-build'),self.meta,self.arrays,out,sdk_loader=loader)
            self.assertEqual(fake.latest.stops,1)
            if stage=='late':
                with np.load(out/'partial-raw.npz',allow_pickle=False) as z:self.assertEqual(z.files,['staged_bits'])
            if stage=='stop':self.assertTrue((out/'raw.npz').exists())

def main():
    global OUTPUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();OUTPUT=args.output;OUTPUT.mkdir(exist_ok=False)
    before=driver.digest(DRIVER);stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    after=driver.digest(DRIVER)
    record=dict(status='PASS_INDEPENDENT_WATER_DRIVER_TESTS' if result.wasSuccessful() and before==after else 'FAIL',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                driver_sha256_before=before,driver_sha256_after=after,manifest_sha256=driver.digest(MANIFEST),
                bundle_sha256=driver.digest(BUNDLE),test_script_sha256=driver.digest(Path(__file__)),
                scope='Offline loader/output checks and mocked SDK. Does not qualify actual trace suppression or remote execution.')
    with (OUTPUT/'tests.txt').open('x',encoding='utf8') as handle:handle.write(stream.getvalue())
    with (OUTPUT/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1

if __name__=='__main__':raise SystemExit(main())
