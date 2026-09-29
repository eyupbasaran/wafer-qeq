"""Synthetic SDK/source tests; never import SDK or execute a scientific case."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import prepare as p
import probe_driver as d
import native_reduce_model as reduce
import protocol_adapter as adapter

class Types:
    MEMCPY_16BIT='16';MEMCPY_32BIT='32'
class Order:COL_MAJOR='column'

class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=d.load_input(p.HERE/'fixture-v1/native-inputs.npz')
        cls.manifest=json.loads((p.SOURCE/'manifest.json').read_bytes())
    def session(self,path,fail_read=None,fail_stop=False):
        calls=[];arrays={n:np.arange(1000*e,dtype='u4').reshape(25,40,e) for n,(e,k) in d.SPEC.items()}
        arrays['pilot_input_bits']=self.inputs.copy();arrays['pilot_status'][:,:,6]=5
        arrays['pilot_time']|=np.uint32(0xcafe0000)
        inputs=self.inputs
        class SDK:
            def __init__(self,build,**kw):calls.append(('constructor',kw))
            def get_id(self,n):return n
            def load(self):calls.append(('load',))
            def run(self):calls.append(('run',))
            def launch(self,n,**kw):
                self_check(n=='start' and kw==dict(nonblock=False));calls.append(('launch',))
            def memcpy_h2d(self,n,w,*geo,**kw):
                self_check(n=='pilot_input_bits' and geo==(0,0,40,25,6))
                self_check(np.array_equal(w,inputs.ravel(order='F')));calls.append(('h2d',))
            def memcpy_d2h(self,w,n,*geo,**kw):
                e,k=d.SPEC[n];self_check(geo==(0,0,40,25,e))
                self_check(kw['data_type']==('16' if k=='u2' else '32'))
                w[:]=arrays[n].ravel(order='F');calls.append(('d2h',n))
                if n==fail_read:raise ValueError('injected read failure')
            def stop(self):
                calls.append(('stop',))
                if fail_stop:raise ValueError('injected stop failure')
        def self_check(v):
            if not v:raise AssertionError('Synthetic SDK contract')
        path.mkdir()
        with contextlib.redirect_stderr(io.StringIO()):
            result=d.run_session(Path('FAKE_BUILD'),self.inputs,path,dict(synthetic=True),lambda:(SDK,Types,Order))
        return result,calls,arrays
    def test_exact_driver_derivation_and_fixture(self):
        pin=d.file_identity(p.HERE/'fixture-v1/native-inputs.npz')
        self.assertEqual(p.driver(p.read(p.OLD,p.OLD_SHA),pin),(p.HERE/'probe_driver.py').read_bytes())
        self.assertEqual(p.reduction(p.read(p.REDUCE,p.REDUCE_SHA)),(p.HERE/'native_reduce_model.py').read_bytes())
        self.assertEqual(p.fixture()[0],(p.HERE/'fixture-v1/native-inputs.npz').read_bytes())
        self.assertEqual(self.inputs.shape,(25,40,6));d.validate_input(self.inputs)
    def test_one_start_full_terminal_capture_no_numerical_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run';r,c,a=self.session(out)
            self.assertEqual(r['status'],'PASS_TERMINAL_READBACK_ONLY')
            self.assertEqual([x[0] for x in c],['constructor','load','run','h2d','launch']+['d2h']*len(d.SPEC)+['stop'])
            self.assertEqual(r['counters']['start_launch_calls'],1);self.assertEqual(r['counters']['h2d_calls'],1)
            self.assertFalse(r['numerical_correctness_proven']);self.assertFalse(r['full_solver_qualified'])
            with np.load(out/'capture.npz',allow_pickle=False) as z:
                self.assertEqual(set(z.files),set(d.SPEC))
                for n,(e,k) in d.SPEC.items():
                    expected=a[n].reshape(1000,e)
                    if k=='u2':expected=(expected&65535).astype('u2')
                    self.assertTrue(np.array_equal(z[n],expected),n);self.assertEqual(z[n].dtype,np.dtype(k))
            with np.load(out/'raw/pilot_time.npz',allow_pickle=False) as z:
                self.assertTrue(np.all(z['wire_u32']>=0xcafe0000))
    def test_failed_read_saved_no_retry_stop_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run';r,c,_=self.session(out,fail_read='pilot_status')
            self.assertEqual(r['status'],'FAIL_CHECKPOINT_PROBE_SESSION')
            self.assertEqual(r['counters']['d2h_calls'],2);self.assertEqual(r['counters']['stop_calls'],1)
            self.assertTrue((out/'raw/pilot_status.npz').is_file())
            self.assertFalse(json.loads((out/'capture.json').read_bytes())['records'][-1]['complete'])
    def test_stop_failure_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            r,_,_=self.session(Path(tmp)/'run',fail_stop=True)
            self.assertEqual(r['status'],'FAIL_CHECKPOINT_PROBE_SESSION');self.assertFalse(r['sdk_stop_returned'])
    def test_wrong_geometry_and_bits_fail_closed(self):
        bad=self.inputs.copy();bad[0,0,3]=0
        with self.assertRaises(ValueError):d.validate_input(bad)
        with self.assertRaises(ValueError):d.validate_input(self.inputs[:,:,:4])
        with self.assertRaises(ValueError):d.from_wire(np.zeros(10,'u4'),6,'u2')
        with self.assertRaises(ValueError):d.safe_relative('build/../escape')
    def test_candidate_contract_rejects_wrong_abi_or_mode(self):
        d.check_candidate(self.manifest)
        for key,value in [('abi_version',3),('physical_H_sequence',[0,1,0]),('external_starts_max',2)]:
            bad=copy.deepcopy(self.manifest);bad[key]=value
            with self.assertRaises(ValueError):d.check_candidate(bad)
    def test_future_compile_receipt_binding_before_SDK(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);build=root/'build';build.mkdir()
            (build/'out.json').write_text(json.dumps(dict(params=d.PARAMS)))
            for i in range(1000):(build/('fake-%d.elf'%i)).write_bytes(b'SYNTHETIC_NOT_ELF')
            files={'build/'+f.name:d.file_identity(f) for f in build.iterdir()}
            files.update({'source/'+n:pin for n,pin in self.manifest['sources'].items()})
            files['candidate-manifest.json']=d.file_identity(p.SOURCE/'manifest.json')
            receipt=root/'receipt.json';receipt.write_text(json.dumps(dict(returncode=0,files=files)))
            sha=d.file_identity(receipt)['sha256']
            checked=d.preflight(build,p.SOURCE/'manifest.json',p.CANDIDATE_SHA,receipt,sha)
            self.assertTrue(checked['compiled_build']['independent_elf_qualification_required'])
            with self.assertRaises(ValueError):d.preflight(build,p.SOURCE/'manifest.json',p.CANDIDATE_SHA,receipt,'0'*64)
            (build/'extra').write_bytes(b'unexpected')
            with self.assertRaises(ValueError):d.verify_build(build,dict(files=files))
    def test_exact_collective_source_and_rounding(self):
        reduce.authenticate_sources(p.SOURCE/'source')
        one=int(np.asarray([1],dtype='f4').view('u4')[0]);self.assertEqual(reduce.native_reduce(np.ones(1000,'f4')),np.float32(1000))
        self.assertEqual(reduce.add_words(one,0),one)
        self.assertEqual(reduce.add_words(0x80000000,0x80000000),0x80000000)
        with self.assertRaises(ValueError):reduce.add_words(1,one)
        # Rightmost own value starts each row, followed by x0..38; no implicitzero.
        a=np.zeros((25,40),dtype='f4');a[0,39]=2**25;a[0,0]=-2**25;a[0,1]=1
        self.assertEqual(reduce.native_reduce(a.reshape(1000)),np.float32(1))
        a[0,0]=1;a[0,1]=-2**25
        self.assertEqual(reduce.native_reduce(a.reshape(1000)),np.float32(0))
    def test_protocol_accepts_exact_terminal_native_aliases(self):
        m=adapter.module();a={n:np.zeros((1000,e),dtype=k) for n,(e,k) in adapter.capture_abi().items()}
        v=np.arange(1,3001,dtype='f4').view('u4');q=np.full((1000,3),np.float32(2)).view('u4')
        with np.load(p.ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz',allow_pickle=False) as z:
            nnz=z['input_local_nnz'].copy()
        raw={n:np.zeros((25,40,e),dtype=k) for n,(e,k) in m.SPEC.items()}
        raw.update(m.expected_fields(v,nnz,3));raw['output_bits']=q.reshape(25,40,3);raw['y_local_buf']=q.view('f4').reshape(25,40,3)
        raw['time_words'][24,39]=[1,0,0,2,0,0]
        for n,(e,k) in m.SPEC.items():a[n]=raw[n].view('u4').reshape(1000,e)
        a['local_nnz']=nnz.reshape(1000,1);a['pilot_status'][:,3]=3;a['pilot_status'][:,6]=5
        a['pilot_vectors'][:,6:9]=v.reshape(1000,3);a['pilot_vectors'][:,9:12]=q
        checked=adapter.check_protocol(a);self.assertFalse(checked['performance_claimed'])
        a['q_column_bits'][2,4]=0
        with self.assertRaises(ValueError):adapter.check_protocol(a)
    def test_preparation_no_clobber(self):
        with self.assertRaises(ValueError):p.prepare()

if __name__=='__main__':unittest.main(verbosity=2)
