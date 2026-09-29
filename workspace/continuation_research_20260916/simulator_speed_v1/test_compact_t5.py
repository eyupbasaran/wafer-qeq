"""Offline ROI/wire/scope/failure tests. No SSH or SDK import."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

d=load(HERE/'compact_driver_t5.py','compact_under_test')
old=load(HERE/'test_pilot_driver_t2.py','parent_fake')
old.driver=d
INPUT=d.load_input(HERE.parent/'clock_fix_v1/candidate-full-v1/input/arrays.npz')

class Fake(old.Fake):
    def constructor(self,build,**kwargs):
        self.hit('constructor')
        assert kwargs=={'suppress_simfab_trace':True,'simfab_numthreads':5}
        return self
    def memcpy_d2h(self,wire,name,x,y,width,height,extent,**kwargs):
        e,kind=d.SPEC[name]
        region=(49,29,1,1) if name in ('pilot_scalars','pilot_time') else (0,0,50,30)
        assert (x,y,width,height)==region and extent==e
        assert kwargs==dict(streaming=False,data_type=old.Types.MEMCPY_16BIT if kind=='u2' else old.Types.MEMCPY_32BIT,
            order=old.Order.COL_MAJOR,nonblock=False)
        data=self.outputs[name].reshape(30,50,extent)[y:y+height,x:x+width].astype('u4')
        intended=data.ravel(order='F')
        if kind=='u2':intended|=np.uint32(0xface0000)
        wire[:3]=intended[:3]
        self.hit('d2h',name)
        wire[:]=intended

class CompactTests(unittest.TestCase):
    def run_fake(self,root,fake=None):
        fake=fake or Fake(reason=1)
        with contextlib.redirect_stderr(io.StringIO()):
            value=d.run_session(Path('fake-never-compiled'),INPUT,root,fake.loader)
        return value,fake

    def test_all_six_regions_and_omitted_h(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);r,f=self.run_fake(root)
            self.assertEqual(r['status'],'PASS_COMPACT_DEVELOPMENT_READBACK_ONLY')
            self.assertFalse(r['full_capture_qualification_possible'])
            self.assertFalse(r['numerical_correctness_proven'])
            self.assertEqual(r['counters']['d2h_calls'],6)
            self.assertEqual(r['counters']['start_launch_calls'],1)
            with np.load(root/'capture.npz',allow_pickle=False) as cap:
                self.assertNotIn('pilot_h_trace',cap.files)
                for key,(extent,kind) in d.SPEC.items():
                    want=f.outputs[key][-1:] if key in ('pilot_scalars','pilot_time') else f.outputs[key]
                    np.testing.assert_array_equal(cap[key],want)
            meta=json.loads((root/'capture.json').read_text())
            regions={x['symbol']:x['region'] for x in meta['records']}
            self.assertEqual(regions['pilot_time'],dict(x=49,y=29,width=1,height=1))
            self.assertEqual(regions['pilot_vectors'],dict(x=0,y=0,width=50,height=30))

    def test_u16_keeps_original_widened_wire(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.run_fake(root)
            with np.load(root/'raw/pilot_time.npz',allow_pickle=False) as a:
                self.assertTrue(np.all(a['wire_u32']>>16==0xface))
                self.assertEqual(a['values'].dtype,np.dtype('u2'))
                self.assertEqual(a['values'].shape,(1,171))

    def test_partial_read_is_failure_and_stop_still_runs(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);r,f=self.run_fake(root,Fake(failure=('d2h','pilot_vectors')))
            self.assertEqual(r['status'],'FAIL_RESIDENT_PILOT_SESSION')
            self.assertFalse(r['readback_complete'])
            self.assertEqual(r['counters']['stop_calls'],1)
            self.assertTrue((root/'raw/pilot_vectors.npz').is_file())

    def test_stop_failure_is_not_success(self):
        with tempfile.TemporaryDirectory() as name:
            r,_=self.run_fake(Path(name),Fake(failure=('stop',None)))
            self.assertEqual(r['status'],'FAIL_RESIDENT_PILOT_SESSION')
            self.assertFalse(r['sdk_stop_returned'])

    def test_poison_is_not_completion_proof(self):
        with tempfile.TemporaryDirectory() as name:
            fake=Fake();fake.outputs['pilot_vectors'].fill(d.WIRE_POISON)
            r,_=self.run_fake(Path(name),fake)
            self.assertTrue(r['readback_complete'])
            self.assertFalse(r['numerical_correctness_proven'])

    def test_original_full_decoder_rejects_compact(self):
        audit=load(HERE.parent/'grid_pilot_v1/audit_pilot_capture.py','original_full_decoder')
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.run_fake(root);raw=(root/'capture.npz').read_bytes()
            with self.assertRaisesRegex(ValueError,'seven-array'):
                audit.decode_capture_bytes(raw,d.identity(raw)['sha256'])

    def test_exact_input_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name)/'bad.npz';p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'frozen'):d.load_input(p)

    def test_nonempty_output_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'old').touch()
            with self.assertRaisesRegex(ValueError,'fresh'):self.run_fake(root)

    def test_source_is_exact_reviewed_derivation(self):
        builder=load(HERE/'prepare_compact5.py','compact_builder_test')
        self.assertEqual((HERE/'compact_driver_t5.py').read_bytes(),builder.derive())

if __name__=='__main__':unittest.main()
