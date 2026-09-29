"""Independent runner test doubles; never loads a real SDK or starts a process."""
from pathlib import Path
import importlib.util
import hashlib
import io
import json
import tempfile
import types
import unittest
import numpy as np
from test_device_fixture_abi import read_fixture,independent_expected

HERE=Path(__file__).resolve().parent
DRIVER=HERE.parent/'simulator_driver.py'
spec=importlib.util.spec_from_file_location('reviewed_simulator_driver',DRIVER)
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
OUTPUT=None


def independent_col_wire(owners):
    # Explicit SDK [height,width,localword] Fortran-order loop. This checks more
    # than inverse agreement between the runner's two conversion functions.
    a=np.asarray(owners)
    return np.asarray([a[x+2*y,word] for word in range(a.shape[1]) for x in range(2) for y in range(2)],dtype=a.dtype)


def independent_raw(fixture):
    _,_,halos,staged=independent_expected(fixture)
    raw={'halo_bits_history':staged.reshape(4,72),
         'seen_history':np.array([[(1<<(3+len(h)))-1]*3 for h in halos],dtype=np.uint32),
         'error_history':np.zeros((4,24),dtype=np.uint32),
         'config_result':np.tile(np.array([4,0,0],dtype=np.float32),(4,1))}
    status=[]
    for owner in fixture['owners']:
        d=owner['device_arrays'];sc=d['send_count'];rc=d['recv_count']
        status.append([1,3,4,3*sum(x!=0 for x in sc),3*sum(x!=0 for x in rc),3*sum(sc),3*sum(rc),0])
    raw['status']=np.asarray(status,dtype=np.uint32)
    raw['barrier_history']=np.tile(np.array([[4,4*stage,0] for stage in range(1,13)],dtype=np.float32).ravel(),(4,1))
    tx=np.full((4,3,4,9),0xdeadbeef,dtype=np.uint32);rx=np.full_like(tx,0xdeadbeef)
    for e,epoch in enumerate(fixture['epochs']):
        for packet in epoch['packets']:
            s,d=packet['source_owner'],packet['destination_owner'];w=packet['words']
            tx[s,e,d,:len(w)]=w;rx[d,e,s,:len(w)]=w
    raw['tx_history']=tx.reshape(4,108);raw['rx_history']=rx.reshape(4,108)
    return raw


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=read_fixture();cls.expected=independent_raw(cls.fixture)

    def fresh(self,name):
        return Path(tempfile.mkdtemp(prefix=name+'-',dir=OUTPUT or HERE))

    def loader(self,fail=None,no_op=False):
        test=self;fixture=self.fixture;expected=self.expected
        class FakeRuntime:
            latest=None
            def __init__(self,*args,**kwargs):
                FakeRuntime.latest=self;self.calls=[];self.uploads={};self.stopped=0
                test.assertEqual(len(args),1);test.assertEqual(kwargs,{}) # No cmaddr/physical endpoint.
            def load(self):
                self.calls.append('load')
                if fail=='load':raise RuntimeError('injected load failure')
            def run(self):self.calls.append('run')
            def get_id(self,name):return name
            def memcpy_h2d(self,symbol,wire,x,y,w,h,length,**kwargs):
                test.assertIn(symbol,driver.H2D)
                test.assertNotIn(symbol,driver.D2H)
                test.assertEqual(wire.dtype,np.uint32)
                test.assertEqual((x,y,w,h,length),(0,0,2,2,driver.H2D[symbol]))
                test.assertEqual(kwargs,dict(streaming=False,data_type='u32',order='column',nonblock=False))
                target=np.asarray([o['device_arrays'][symbol] for o in fixture['owners']],dtype=np.uint32)
                np.testing.assert_array_equal(wire,independent_col_wire(target))
                self.uploads[symbol]=wire.copy()
                if fail=='h2d':raise RuntimeError('injected h2d failure')
            def launch(self,name,**kwargs):
                test.assertEqual(set(self.uploads),set(driver.H2D))
                test.assertEqual(name,'start');test.assertEqual(kwargs,{'nonblock':False})
                self.calls.append('launch')
                if fail in ('launch','both'):raise RuntimeError('injected launch failure')
            def memcpy_d2h(self,wire,symbol,x,y,w,h,length,**kwargs):
                test.assertIn(symbol,driver.D2H)
                test.assertEqual((x,y,w,h,length),(0,0,2,2,driver.D2H[symbol][0]))
                test.assertEqual(kwargs,dict(streaming=False,data_type='u32',order='column',nonblock=False))
                test.assertEqual(wire.dtype,np.float32 if driver.D2H[symbol][1]=='f4' else np.uint32)
                test.assertTrue(np.all(wire.view(np.uint32)==0xa5a5a5a5),'D2H target must be poisoned, not prefilled with expected results')
                if fail=='d2h':raise RuntimeError('injected d2h failure')
                if fail=='late_d2h' and symbol=='error_history':raise RuntimeError('injected late d2h failure')
                if not no_op:wire[:]=independent_col_wire(expected[symbol])
            def stop(self):
                self.stopped+=1;self.calls.append('stop')
                if fail in ('stop','both'):raise RuntimeError('injected stop failure')
        return lambda:(FakeRuntime,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='column')),FakeRuntime

    def test_to_wire_matches_independent_fortran_loop(self):
        original=np.arange(24,dtype=np.uint32).reshape(4,6)
        np.testing.assert_array_equal(driver.to_wire(original),independent_col_wire(original))

    def test_from_wire_matches_independent_fortran_loop(self):
        original=np.arange(24,dtype=np.uint32).reshape(4,6)
        np.testing.assert_array_equal(driver.from_wire(independent_col_wire(original),6),original)

    def test_device_combined_slot_masks_and_all_reference_outputs(self):
        result=driver.validate(self.fixture,self.expected)
        self.assertEqual(result['status'],'PASS_TINY_SIMULATOR_HALO',result['checks'])

    def test_only_inputs_uploaded_and_success_saved(self):
        loader,runtime=self.loader();output=self.fresh('success')
        raw=driver.run_session(Path('fake-build-no-sdk'),self.fixture,output,sdk_loader=loader)
        self.assertEqual(runtime.latest.stopped,1)
        self.assertEqual(runtime.latest.calls,['load','run','launch','stop'])
        self.assertTrue((output/'raw.npz').is_file())
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'PASS_TINY_SIMULATOR_HALO')
        with np.load(output/'raw.npz',allow_pickle=False) as z:
            self.assertEqual(set(z.files),set(driver.D2H))
            for key in z.files:np.testing.assert_array_equal(z[key],self.expected[key])

    def test_noop_readback_is_not_success(self):
        loader,runtime=self.loader(no_op=True);output=self.fresh('noop')
        raw=driver.run_session(Path('fake-build-no-sdk'),self.fixture,output,sdk_loader=loader)
        result=driver.validate(self.fixture,raw)
        self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')
        self.assertFalse(result['checks']['direct_global_gather_all_bits'])
        self.assertFalse(result['checks']['all_phase_reductions'])
        self.assertEqual(runtime.latest.stopped,1)

    def test_each_output_single_bit_corruption_rejected(self):
        for key in self.expected:
            with self.subTest(key=key):
                raw={name:array.copy() for name,array in self.expected.items()}
                raw[key].view(np.uint32).flat[0]^=1
                self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_returned_bits_really_feed_host_spmv(self):
        raw={name:array.copy() for name,array in self.expected.items()}
        raw['halo_bits_history'][0,0]=np.float32(12345).view(np.uint32)
        result=driver.validate(self.fixture,raw)
        self.assertFalse(result['checks']['host_spmv_owner0_epoch1_s'])

    def test_final_stop_for_load_h2d_launch_and_d2h_failures(self):
        for stage in ('load','h2d','launch','d2h'):
            with self.subTest(stage=stage):
                loader,runtime=self.loader(fail=stage)
                with self.assertRaisesRegex(RuntimeError,'injected '+stage):
                    driver.run_session(Path('fake-build-no-sdk'),self.fixture,self.fresh(stage),sdk_loader=loader)
                self.assertEqual(runtime.latest.stopped,1)

    def test_stop_failure_is_reported_after_raw_capture(self):
        loader,runtime=self.loader(fail='stop');output=self.fresh('stop')
        with self.assertRaisesRegex(RuntimeError,'injected stop'):
            driver.run_session(Path('fake-build-no-sdk'),self.fixture,output,sdk_loader=loader)
        self.assertEqual(runtime.latest.stopped,1);self.assertTrue((output/'raw.npz').exists())

    def test_partial_readbacks_are_saved_before_late_transfer_failure(self):
        loader,runtime=self.loader(fail='late_d2h');output=self.fresh('partial')
        with self.assertRaisesRegex(RuntimeError,'injected late d2h'):
            driver.run_session(Path('fake-build-no-sdk'),self.fixture,output,sdk_loader=loader)
        self.assertEqual(runtime.latest.stopped,1)
        self.assertFalse((output/'raw.npz').exists())
        metadata=json.loads((output/'partial-capture.json').read_text())
        self.assertEqual(metadata['status'],'INCOMPLETE_READBACK')
        self.assertEqual(metadata['completed_symbols'],['halo_bits_history','seen_history'])
        self.assertIn('injected late d2h failure',metadata['error'])
        with np.load(output/'partial-raw.npz',allow_pickle=False) as z:
            self.assertEqual(set(z.files),{'halo_bits_history','seen_history'})
            for key in z.files:np.testing.assert_array_equal(z[key],self.expected[key])

    def test_primary_and_stop_failure_both_preserved(self):
        loader,runtime=self.loader(fail='both')
        with self.assertRaisesRegex(RuntimeError,'Session error:.*injected launch failure.*stop error:.*injected stop failure'):
            driver.run_session(Path('fake-build-no-sdk'),self.fixture,self.fresh('both'),sdk_loader=loader)
        self.assertEqual(runtime.latest.stopped,1)


def main():
    global OUTPUT
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    OUTPUT=a.output;OUTPUT.mkdir(exist_ok=False)
    before=hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(DriverTests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (OUTPUT/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    after=hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    record={'status':'PASS_DRIVER_TEST_DOUBLES' if result.wasSuccessful() and before==after else 'FAIL',
            'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
            'driver_sha256_before':before,'driver_sha256_after':after,'driver_unchanged':before==after,
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Local Python test doubles only; no SDK import, process, remote, compiler or simulator.'}
    with (OUTPUT/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
