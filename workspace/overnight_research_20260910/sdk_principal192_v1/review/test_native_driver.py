"""Independent local native-driver test doubles against the frozen principal192 fixture."""
from pathlib import Path
import argparse
import contextlib
import copy
from fractions import Fraction
import importlib.util
import io
import json
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
spec=importlib.util.spec_from_file_location('native_driver_review',ROOT/'simulator_driver.py')
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
OUT=None


def wire(a):
    a=np.asarray(a);result=np.empty(a.size,dtype=np.uint32 if a.dtype==np.uint16 else a.dtype)
    for y in range(8):
        for x in range(8):result[y+8*x::64]=a[y,x]
    return result


def unpack(a,extent):
    result=np.empty((8,8,extent),dtype=a.dtype)
    for y in range(8):
        for x in range(8):result[y,x]=a[y+8*x::64]
    return result


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mp=ROOT/'host/evidence-v1/manifest.json';bp=mp.parent/'arrays.npz'
        cls.meta,cls.arrays=driver.load_fixture(mp,bp)
        if driver.sha(mp)!='e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1':
            raise AssertionError('Frozen principal192 fixture identity')
        cls.outputs={label:cls.arrays['reference64'][:,rhs].astype(np.float32).reshape(8,8,3)
                     for rhs,label in enumerate(('s','t'))}

    def test_frozen_loader_and_audited_output(self):
        self.assertEqual(len(self.arrays),21)
        self.assertTrue(driver.contract(self.meta,self.arrays))
        for label in ('s','t'):self.assertTrue(driver.numerical(self.outputs[label],self.arrays,label)['accepted'])
        with patch.object(driver,'MANIFEST_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'Frozen manifest'):
                driver.load_fixture(ROOT/'host/evidence-v1/manifest.json',ROOT/'host/evidence-v1/arrays.npz')

    def test_native_rectangle_wire_and_low16_staging(self):
        for kind in ('f4','u2'):
            a=np.arange(8*8*13).reshape(8,8,13).astype(kind)
            np.testing.assert_array_equal(driver.to_wire(a),wire(a))
            np.testing.assert_array_equal(driver.from_wire(wire(a),13),a.astype('u4') if kind=='u2' else a)
        with self.assertRaisesRegex(ValueError,'upper16'):
            driver.to_wire(np.full((8,8,3),65536,dtype=np.uint32))
        with self.assertRaisesRegex(ValueError,'dimensions'):driver.to_wire(np.zeros((9,8,3),dtype=np.float32))
        with self.assertRaisesRegex(ValueError,'dtype'):driver.to_wire(np.zeros((8,8,3),dtype=np.int32))

    def test_u16_echo_retains_but_ignores_upper_bits(self):
        target=self.arrays['input_mat_rows_buf']
        actual=target.astype(np.uint32)|np.uint32(0xabcd0000)
        self.assertTrue(driver.echo_matches(actual,target))
        altered=actual.copy();altered.flat[0]^=np.uint32(1)
        self.assertFalse(driver.echo_matches(altered,target))
        with self.assertRaisesRegex(ValueError,'dtype'):driver.echo_matches(actual.astype(np.int32),target)

    def test_contract_rejects_shapes_types_owner_and_vector_corruption(self):
        for name in ('input_mat_rows_buf','input_mat_vals_buf'):
            arrays=dict(self.arrays);arrays[name]=arrays[name].astype(np.float64)
            with self.assertRaisesRegex(ValueError,'Matrix ABI'):driver.contract(self.meta,arrays)
        for name in ('native_x_global_ids','native_y_global_ids'):
            arrays=dict(self.arrays);arrays[name]=arrays[name].copy();arrays[name].flat[0]+=1
            with self.assertRaisesRegex(ValueError,'owner map'):driver.contract(self.meta,arrays)
        arrays=dict(self.arrays);arrays['input_x_t']=arrays['input_x_t'].copy();arrays['input_x_t'].view(np.uint32).flat[0]^=1
        with self.assertRaisesRegex(ValueError,'vector bits'):driver.contract(self.meta,arrays)
        meta=copy.deepcopy(self.meta);meta['proposed_runtime_sequence']=['s']*4
        with self.assertRaisesRegex(ValueError,'Call sequence'):driver.contract(meta,self.arrays)

    def test_exact_gamma_boundary_and_reporting_reference_independence(self):
        arrays=dict(self.arrays)
        arrays['exact_sum_numerators']=np.full((192,2),'0')
        arrays['abs_sum_numerators']=np.full((192,2),'16777182')
        arrays['product_grid_exponents']=np.zeros((192,2),dtype=np.int32)
        # This exact scale makes gamma34*S precisely34. No decimal tolerance.
        arrays['reference64']=np.full((192,2),1e20,dtype=np.float64)
        for sign in (-1,1):
            actual=np.full((8,8,3),sign*34,dtype=np.float32)
            self.assertTrue(driver.numerical(actual,arrays,'s')['accepted'])
            actual.flat[17]=np.nextafter(np.float32(sign*34),np.float32(sign*np.inf))
            self.assertEqual(driver.numerical(actual,arrays,'s')['failed_rows'],[17])
        arrays['abs_sum_numerators']=np.full((192,2),'0')
        actual=np.zeros((8,8,3),dtype=np.float32);actual.flat[0]=-0.0
        self.assertTrue(driver.numerical(actual,arrays,'t')['accepted'])
        actual.flat[0]=np.float32(2**-126)
        self.assertEqual(driver.numerical(actual,arrays,'t')['failed_rows'],[0])

    def test_numerical_rejects_nan_inf_subnormal_and_bad_types(self):
        for value in (np.nan,np.inf,-np.inf):
            actual=self.outputs['s'].copy();actual.flat[0]=value
            with self.assertRaisesRegex(ValueError,'Nonfinite'):driver.numerical(actual,self.arrays,'s')
        actual=self.outputs['s'].copy();actual.view(np.uint32).flat[0]=1
        with self.assertRaisesRegex(ValueError,'Subnormal'):driver.numerical(actual,self.arrays,'s')
        with self.assertRaisesRegex(ValueError,'ABI'):driver.numerical(self.outputs['s'].astype(np.float64),self.arrays,'s')
        with self.assertRaisesRegex(ValueError,'ABI'):driver.numerical(self.outputs['s'],self.arrays,'wrong')

    def loader(self,fail=None,corrupt=None,noop=False):
        test=self
        class Fake:
            latest=None
            def __init__(self,*args,**kwargs):
                Fake.latest=self;self.stops=0;self.device={};self.uploads=[];self.launches=[];self.sp=0;self.read_counts={}
                test.assertEqual(len(args),1);test.assertEqual(kwargs,{'suppress_simfab_trace':True})
                if fail=='constructor':raise RuntimeError('injected constructor')
            def load(self):
                if fail in ('load','load_stop'):raise RuntimeError('injected load')
            def run(self):
                if fail=='run':raise RuntimeError('injected run')
            def get_id(self,name):
                test.assertIn(name,set(driver.MATRIX)|{'x_tx_buf','y_local_buf'})
                return name
            def params(self,name,coords,params):
                extent,kind=driver.MATRIX.get(name,(3,'f4'))
                test.assertEqual(coords,(0,0,8,8,extent))
                test.assertEqual(params,dict(streaming=False,data_type='16' if kind=='u2' else '32',order='COL',nonblock=False))
                return extent,kind
            def memcpy_h2d(self,name,actual,*coords,**params):
                extent,kind=self.params(name,coords,params)
                test.assertEqual(actual.dtype,np.dtype('u4' if kind=='u2' else 'f4'))
                if kind=='u2':test.assertTrue(np.all((actual&np.uint32(0xffff0000))==0))
                if fail=='h2d':raise RuntimeError('injected h2d')
                if name in driver.MATRIX:
                    expected=test.arrays['input_'+name]
                elif name=='y_local_buf':
                    expected=np.full((8,8,3),-12345.25,dtype=np.float32)
                else:expected=test.arrays['input_x_'+driver.SEQUENCE[self.sp]]
                np.testing.assert_array_equal(actual.view(np.uint32),wire(expected).view(np.uint32))
                self.device[name]=unpack(actual.copy(),extent);self.uploads.append(name)
            def launch(self,name,**params):
                test.assertEqual(params,dict(nonblock=False));self.launches.append(name)
                test.assertIn(name,('f_enable_tsc','f_spmv'))
                if (name=='f_enable_tsc' and fail=='launch_enable') or (name=='f_spmv' and fail=='launch_spmv'):
                    raise RuntimeError('injected launch')
                if name=='f_spmv':
                    label=driver.SEQUENCE[self.sp]
                    np.testing.assert_array_equal(self.device['x_tx_buf'].view(np.uint32),test.arrays['input_x_'+label].view(np.uint32))
                    self.device['y_local_buf']=test.outputs[label].copy();self.sp+=1
            def memcpy_d2h(self,actual,name,*coords,**params):
                extent,kind=self.params(name,coords,params)
                test.assertTrue(np.all(actual.view(np.uint32)==0xffffffff))
                self.read_counts[name]=self.read_counts.get(name,0)+1
                count=self.read_counts[name]
                if (fail=='d2h_initial' and name=='mat_vals_buf') or (fail=='d2h_output' and name=='y_local_buf' and self.sp==1):
                    actual.view(np.uint32).flat[0]=0x12345678
                    raise RuntimeError('injected d2h')
                if noop and name=='mat_vals_buf':return
                result=self.device[name].copy()
                if kind=='u2':result=result.astype(np.uint32)|np.uint32(0xabcd0000)
                if (corrupt=='matrix_initial' and name=='mat_vals_buf' and count==1) or \
                   (corrupt=='matrix_final' and name=='mat_vals_buf' and count==2) or \
                   (corrupt=='x_before' and name=='x_tx_buf' and count==1) or \
                   (corrupt=='x_after' and name=='x_tx_buf' and count==2):
                    result.view(np.uint32).flat[0]^=1
                if corrupt=='output' and name=='y_local_buf' and self.sp==1:result.flat[0]=np.float32(1e20)
                actual[:]=wire(result)
            def stop(self):
                self.stops+=1
                if fail in ('stop','load_stop'):raise RuntimeError('injected stop')
        enum=type('Types',(),{'MEMCPY_16BIT':'16','MEMCPY_32BIT':'32'})
        order=type('Order',(),{'COL_MAJOR':'COL'})
        return lambda:(Fake,enum,order),Fake

    def session(self,name,**options):
        output=OUT/name;output.mkdir()
        loader,fake=self.loader(**options)
        return output,loader,fake

    def test_full_session_sequence_echoes_one_sentinel_and_stop(self):
        out,loader,fake=self.session('success')
        result=driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
        self.assertEqual(result['status'],'PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T')
        self.assertEqual(result['raw_record_count'],31)
        self.assertEqual(result['output_scalars'],768)
        self.assertEqual(result['scalar_calls'],4)
        self.assertEqual(fake.latest.launches,['f_enable_tsc']+['f_spmv']*4)
        self.assertEqual(fake.latest.uploads,list(driver.MATRIX)+['y_local_buf']+['x_tx_buf']*4)
        self.assertEqual(fake.latest.stops,1)
        captured=json.loads((out/'capture.json').read_text())
        self.assertEqual(len(captured['operations']),50)
        self.assertTrue(all(r['complete'] for r in captured['records']))
        self.assertTrue(all(r['status']=='completed' for r in captured['operations']))
        self.assertEqual([c['label'] for c in captured['calls']],list(driver.SEQUENCE))
        for record in captured['records']:
            self.assertEqual(driver.sha(out/record['file']),record['sha256'])
        with np.load(out/'raw/initial-mat_rows_buf.npz',allow_pickle=False) as z:
            self.assertTrue(np.all((z['mat_rows_buf']>>16)==0xabcd))

    def test_noop_initial_readback_is_preserved_and_rejected(self):
        out,loader,fake=self.session('noop',noop=True)
        with self.assertRaisesRegex(ValueError,'Initial matrix echo'):
            driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
        self.assertEqual(fake.latest.stops,1);self.assertEqual(fake.latest.sp,0)
        with np.load(out/'raw/initial-mat_vals_buf.npz',allow_pickle=False) as z:
            self.assertTrue(np.all(z['mat_vals_buf'].view(np.uint32)==0xffffffff))

    def test_matrix_input_output_corruptions_stop_subsequent_calls(self):
        for corrupt in ('matrix_initial','matrix_final','x_before','x_after','output'):
            out,loader,fake=self.session(corrupt,corrupt=corrupt)
            with self.assertRaises(ValueError):driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
            self.assertEqual(fake.latest.stops,1)
            self.assertEqual(fake.latest.sp,4 if corrupt=='matrix_final' else 1 if corrupt in ('output','x_after') else 0)
            self.assertIsNotNone(json.loads((out/'capture.json').read_text())['error'])

    def test_sdk_exceptions_preserve_capture_and_stop_once(self):
        for fail in ('load','run','h2d','launch_enable','launch_spmv','d2h_initial','d2h_output','stop','load_stop'):
            out,loader,fake=self.session(fail,fail=fail)
            with self.assertRaises(RuntimeError):driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
            self.assertEqual(fake.latest.stops,1)
            capture=json.loads((out/'capture.json').read_text())
            self.assertIsNotNone(capture['stop_error'] if fail=='stop' else capture['error'])
            if fail in ('d2h_initial','d2h_output'):
                record=capture['records'][-1];self.assertFalse(record['complete'])
                self.assertEqual(record['label'].endswith('-partial'),True)
                with np.load(out/record['file'],allow_pickle=False) as z:
                    bits=z[record['symbol']].view(np.uint32).ravel(order='F')
                    self.assertEqual(int(bits[0]),0x12345678);self.assertTrue(np.all(bits[1:]==0xffffffff))
            if fail=='load_stop':self.assertIsNotNone(capture['error']);self.assertIsNotNone(capture['stop_error'])

    def test_constructor_and_postconstructor_receipt_failure(self):
        out,loader,fake=self.session('constructor',fail='constructor')
        with self.assertRaisesRegex(RuntimeError,'constructor'):driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
        self.assertEqual(fake.latest.stops,0)
        out,loader,fake=self.session('receipt')
        def broken(name,field=None):
            if name=='constructor_end':raise RuntimeError('injected receipt')
        with patch.object(driver,'stage',broken):
            with self.assertRaisesRegex(RuntimeError,'receipt'):driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
        self.assertEqual(fake.latest.stops,1)


    def test_initial_echo_metadata_first_then_all_nine(self):
        out,loader,fake=self.session('echo_order')
        driver.run_session(Path('mock-build'),self.meta,self.arrays,out,loader)
        capture=json.loads((out/'capture.json').read_text())
        initial=[e['symbol'] for e in capture['operations'] if e['operation']=='d2h' and e['label'].startswith('initial-')]
        expected=['local_nnz','local_nnz_cols','local_nnz_rows','mat_vals_buf','mat_rows_buf',
                  'mat_col_loc_buf','mat_col_len_buf','mat_col_idx_buf','y_rows_init_buf']
        self.assertEqual(initial,expected+['y_local_buf'])
        first_launch=next(i for i,e in enumerate(capture['operations']) if e['operation']=='launch')
        matrix_echoes=[e['symbol'] for e in capture['operations'][:first_launch] if e['operation']=='d2h' and e['symbol'] in driver.MATRIX]
        self.assertEqual(matrix_echoes,expected)
        self.assertEqual(len(set(matrix_echoes)),9)

def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    OUT=parser.parse_args().output.resolve()
    if not OUT.is_relative_to(HERE.resolve()):raise ValueError('Output namespace')
    OUT.mkdir(exist_ok=False);before=driver.sha(ROOT/'simulator_driver.py');log=io.StringIO()
    with (OUT/'mock-stage.stderr').open('x') as stderr,contextlib.redirect_stderr(stderr):
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS_INDEPENDENT_NATIVE_DRIVER_TESTS' if result.wasSuccessful() else 'FAIL_INDEPENDENT_NATIVE_DRIVER_TESTS',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                driver_sha256_before=before,driver_sha256_after=driver.sha(ROOT/'simulator_driver.py'),
                test_script_sha256=driver.sha(Path(__file__)),
                scope='Local mocked SDK and frozen principal192 fixture; coordinate/reference audit is a separate reviewer task. No SDK/SSH/compiler/runtime execution.')
    with (OUT/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (OUT/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())


