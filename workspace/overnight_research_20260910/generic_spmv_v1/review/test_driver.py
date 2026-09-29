"""Independent generic ABI/output/failure tests; no SDK or remote process."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import types
import unittest
import numpy as np
import independent_reference as reference

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
FIXTURE=ROOT/'host/evidence-v1/fixture.json'
DRIVER=ROOT/'simulator_driver.py'
spec=importlib.util.spec_from_file_location('tested_generic_driver',DRIVER)
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
OUTPUT=None

def col_wire(a,width,height):
    a=np.asarray(a)
    return np.asarray([a[x+width*y,k] for k in range(a.shape[1]) for x in range(width) for y in range(height)],dtype=a.dtype)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads(FIXTURE.read_bytes())
        cls.raw,cls.inputs,cls.inventory=reference.build(cls.fixture)

    def fresh(self):return {k:v.copy() for k,v in self.raw.items()}

    def test_source_reconstruction_and_all_outputs(self):
        self.assertEqual(self.inventory['numerical_scalars_checked'],1536)
        self.assertEqual(driver.validate(self.fixture,self.raw)['status'],'PASS_GENERIC_PAIRED_SPMV')
        self.assertEqual(self.inventory['output_words'],20032)

    def test_rectangular_wire_mapping_independent_loops(self):
        for width,height in ((3,2),(8,8),(5,3)):
            a=np.arange(width*height*7,dtype=np.uint32).reshape(width*height,7)
            np.testing.assert_array_equal(driver.to_wire(a,width,height),col_wire(a,width,height))
            np.testing.assert_array_equal(driver.from_wire(col_wire(a,width,height),7,width,height),a)

    def test_all_h2d_arrays_equal_independent_reconstruction(self):
        actual=driver.uploads(self.fixture)
        for name in actual:
            values=np.asarray([owner[name] for owner in self.inputs],dtype=np.uint32)
            np.testing.assert_array_equal(actual[name],col_wire(values,8,8))

    def test_each_output_single_bit_corruption_fails(self):
        for name in self.raw:
            with self.subTest(name=name):
                raw=self.fresh();raw[name].view(np.uint32).flat[0]^=1
                self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_output_symbol_shape_and_dtype_are_strict(self):
        raw=self.fresh();raw.pop('halo_seen')
        with self.assertRaisesRegex(ValueError,'Output symbol set'):driver.validate(self.fixture,raw)
        for name in self.raw:
            for change in ('shape','dtype'):
                raw=self.fresh()
                raw[name]=raw[name].ravel() if change=='shape' else raw[name].astype(np.float64)
                with self.assertRaisesRegex(ValueError,'Output shape/dtype'):driver.validate(self.fixture,raw)

    def test_arithmetic_nan_inf_and_wrong_order_fail(self):
        for name in reference.FIELDS:
            for value in (np.nan,np.inf,-np.inf):
                raw=self.fresh();raw[name].flat[0]=value
                self.assertFalse(driver.validate(self.fixture,raw)['checks'][name+'_finite_fp64_bound'])
        raw=self.fresh();raw['combined_history']=raw['csr_order_history'].copy()
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_fp64_gate_checks_actual_values_even_if_bits_reference_is_mutated(self):
        for name in reference.FIELDS:
            fixture=copy.deepcopy(self.fixture);raw=self.fresh();raw[name].flat[0]=np.float32(1e20)
            fixture['spmv_reference']['expected_bits'][name][0][0]=int(raw[name].view(np.uint32).flat[0])
            self.assertFalse(driver.validate(fixture,raw)['checks'][name+'_finite_fp64_bound'])

    def test_bad_unsigned_uploads_rejected(self):
        for value in (-1,2**32,1.25):
            fixture=copy.deepcopy(self.fixture);fixture['owners'][0]['device_arrays']['owned_bits'][0]=value
            with self.assertRaisesRegex(ValueError,'unsigned32'):driver.uploads(fixture)

    def loader(self,fail=None,noop=False):
        test=self
        class Fake:
            latest=None
            def __init__(self,*args,**kwargs):
                self.stops=0;self.launches=0;self.h2d=set();Fake.latest=self
                test.assertEqual(len(args),1);test.assertEqual(kwargs,{})
            def load(self):
                if fail=='load':raise RuntimeError('injected load')
            def run(self):pass
            def get_id(self,name):return name
            def memcpy_h2d(self,name,wire,x,y,w,h,n,**kwargs):
                expected=np.asarray([owner[name] for owner in test.inputs],dtype=np.uint32)
                np.testing.assert_array_equal(wire,col_wire(expected,8,8))
                test.assertEqual((x,y,w,h,n),(0,0,8,8,expected.shape[1]))
                test.assertEqual(kwargs,dict(streaming=False,data_type='u32',order='col',nonblock=False))
                self.h2d.add(name)
                if fail=='h2d':raise RuntimeError('injected h2d')
            def launch(self,name,**kwargs):
                test.assertEqual(name,'start');test.assertEqual(kwargs,{'nonblock':False})
                test.assertEqual(self.h2d,set(test.inputs[0]));self.launches+=1
                if fail in ('launch','both'):raise RuntimeError('injected launch')
            def memcpy_d2h(self,wire,name,x,y,w,h,n,**kwargs):
                test.assertTrue(np.all(wire.view(np.uint32)==0xa5a5a5a5))
                test.assertEqual((x,y,w,h,n),(0,0,8,8,test.raw[name].shape[1]))
                test.assertEqual(wire.dtype,test.raw[name].dtype)
                if fail=='d2h' or (fail=='late' and name=='halo_seen'):raise RuntimeError('injected d2h')
                if not noop:wire[:]=col_wire(test.raw[name],8,8)
            def stop(self):
                self.stops+=1
                if fail in ('stop','both'):raise RuntimeError('injected stop')
        return lambda:(Fake,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='col')),Fake

    def test_runtime_readback_and_saved_arrays(self):
        loader,fake=self.loader();output=OUTPUT/'success';output.mkdir()
        raw=driver.run_session(Path('fake-build'),self.fixture,output,sdk_loader=loader)
        self.assertEqual((fake.latest.stops,fake.latest.launches),(1,1))
        with np.load(output/'raw.npz',allow_pickle=False) as captured:
            for name in raw:np.testing.assert_array_equal(captured[name].view(np.uint32),self.raw[name].view(np.uint32))

    def test_noop_d2h_saved_then_rejected(self):
        loader,fake=self.loader(noop=True);output=OUTPUT/'noop';output.mkdir()
        raw=driver.run_session(Path('fake-build'),self.fixture,output,sdk_loader=loader)
        self.assertTrue((output/'raw.npz').exists())
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_failures_stop_once_and_preserve_partial_or_full_capture(self):
        for stage in ('load','h2d','launch','d2h','late','stop','both'):
            loader,fake=self.loader(fail=stage);output=OUTPUT/stage;output.mkdir()
            with self.assertRaises(RuntimeError):driver.run_session(Path('fake-build'),self.fixture,output,sdk_loader=loader)
            self.assertEqual(fake.latest.stops,1)
            if stage=='late':
                self.assertTrue((output/'partial-raw.npz').exists())
                with np.load(output/'partial-raw.npz',allow_pickle=False) as capture:
                    self.assertEqual(capture.files,['staged_bits'])
            if stage=='stop':self.assertTrue((output/'raw.npz').exists())

def main():
    global OUTPUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();OUTPUT=args.output;OUTPUT.mkdir(exist_ok=False)
    before=hashlib.sha256(DRIVER.read_bytes()).hexdigest();stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    after=hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    record=dict(status='PASS_INDEPENDENT_GENERIC_DRIVER' if result.wasSuccessful() and before==after else 'FAIL',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                driver_sha256_before=before,driver_sha256_after=after,
                fixture_sha256=hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                independent_reference_sha256=hashlib.sha256(Path(reference.__file__).read_bytes()).hexdigest(),
                test_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                inventory=Tests.inventory,
                scope='Independent full-source slice/packed ABI/rational numerical reconstruction and local SDK test doubles only.')
    with (OUTPUT/'tests.txt').open('x',encoding='utf8') as handle:handle.write(stream.getvalue())
    with (OUTPUT/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1

if __name__=='__main__':raise SystemExit(main())
