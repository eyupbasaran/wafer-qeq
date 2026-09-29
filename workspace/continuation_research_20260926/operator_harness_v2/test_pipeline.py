"""Full synthetic pipeline, plus independent actual source compatibility checks."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
import contract as c
import driver
import pipeline as p
from test_runtime import MockSdk,FIXTURE

HERE=Path(__file__).resolve().parent

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs,cls.init,cls.manifest=c.load_inputs(FIXTURE)
        cls.oracle=c.arrays(c.read(FIXTURE/'oracle-LOCAL-ONLY.npz'))
    def run_case(self,arm,variant='explicit'):
        temp=tempfile.TemporaryDirectory(prefix='pipeline-SYNTHETIC-',dir=HERE);self.addCleanup(temp.cleanup)
        root=Path(temp.name);capture=root/'capture';capture.mkdir()
        folder=HERE.parent/'operator_source_v1'
        if variant=='natural':folder=folder/'natural_arithmetic_preview_v1'
        path=folder/'candidate-v1'/arm/'manifest.json';raw=c.read(path);candidate=c.closed_json(raw)
        admission=dict(schema='matched-geometric-two-H-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
            synthetic_only=True,arm=arm,fixture_manifest_sha256=c.FIXTURE_SHA,initializer_archive_sha256=c.INITIALIZER_SHA,
            all_initializers_verified=True,stored_compute_images=1000,compile_ack_verified=True,max_low_memory_end=40000,max_low_load_end=40000,
            source_manifest_sha256=c.identity(raw)['sha256'],source_inventory=candidate['sources'],evidence_files={str(path):c.identity(raw)})
        driver.save_json(root/'synthetic-admission.json',admission)
        sha=c.identity(c.read(root/'synthetic-admission.json'))['sha256']
        mock=MockSdk(self.inputs,self.init,self.oracle,arm)
        with redirect_stdout(io.StringIO()):
            result=driver.run_session('SYNTHETIC',self.inputs,self.init,capture,arm,admission,mock.loader)
        driver.save_json(capture/'result.json',result)
        return root,capture,root/'synthetic-admission.json',sha
    def test_full_paired_pipeline(self):
        _,dc,da,ds=self.run_case('dense');_,sc,sa,ss=self.run_case('sparse')
        d,dv=p.joined_audit(dc,FIXTURE,'dense',da,ds);s,sv=p.joined_audit(sc,FIXTURE,'sparse',sa,ss)
        result=p.pair(d,s,dv,sv)
        self.assertFalse(result['native_execution_proven'])
        self.assertFalse(result['performance_claim_admitted'])
        self.assertFalse(result['clock_comparison']['two_use_paid_common_bracket_win'])
        self.assertEqual(d['root_common_bracket_cycles'],9150)
        self.assertFalse(s['full_runtime_metadata_persistence_verified'])
    def test_wrong_admission_hash_rejected(self):
        _,capture,admission,_=self.run_case('dense')
        with self.assertRaisesRegex(ValueError,'admission SHA'):p.joined_audit(capture,FIXTURE,'dense',admission,'0'*64)
    def test_actual_natural_manifest_ABI_compatible(self):
        for arm in ('dense','sparse'):
            _,capture,admission,sha=self.run_case(arm,'natural')
            got,_=p.joined_audit(capture,FIXTURE,arm,admission,sha)
            self.assertEqual(got['arithmetic_variant'],'natural-csl-checked-v1')
    def test_mixed_variants_rejected(self):
        _,dc,da,ds=self.run_case('dense');_,sc,sa,ss=self.run_case('sparse','natural')
        d,dv=p.joined_audit(dc,FIXTURE,'dense',da,ds);s,sv=p.joined_audit(sc,FIXTURE,'sparse',sa,ss)
        with self.assertRaisesRegex(ValueError,'mixed-arithmetic'):p.pair(d,s,dv,sv)
    def test_raw_corruption_rejected(self):
        _,capture,admission,sha=self.run_case('dense')
        path=capture/'raw/final_output_bits.npz';raw=bytearray(path.read_bytes());raw[-1]^=1
        path.write_bytes(raw) # Synthetic test-owned output only.
        with self.assertRaisesRegex(ValueError,'Raw identity'):p.joined_audit(capture,FIXTURE,'dense',admission,sha)
    def test_independent_helper_exact_shape(self):
        with self.assertRaises(ValueError):p.cost_helper().summarize(__import__('numpy').zeros((25,40,30),dtype='u4'))

if __name__=='__main__':unittest.main()
