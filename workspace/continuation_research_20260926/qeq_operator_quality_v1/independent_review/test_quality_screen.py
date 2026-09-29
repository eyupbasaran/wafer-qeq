"""Independent coordinate/scope tests; no active native capture or VM reads."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parents[1]
ROOT=WINDOW.parent
SCREEN=HERE.parent/'screen.py'
SCREEN_SHA='018eac8e788833e2542c089189d6a0355541725fd1fd2149fea4655844c89217'
PINS={
 'oracle':(WINDOW/'sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz','54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e'),
 'geo_init':(WINDOW/'operator_harness_v1/fixture-v1/initialization.npz','a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
 'geo_input':(WINDOW/'operator_harness_v1/fixture-v1/inputs.npz','649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137'),
 'sdk_input':(WINDOW/'sdk_bridge_fixture_v1/fixture-v1/inputs.npz','b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'),
 'seed':(ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz','0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
 'checkpoint':(ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz','96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df')}

def arrays(path):
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def independent_scatter(bits,new_to_old):
    out=np.empty((3000,2),dtype='<u4')
    for y in range(25):
        for x in range(40):
            for local in range(3):
                old=int(new_to_old[3*(40*y+x)+local])
                out[old,0]=bits[y,x,local]
                out[old,1]=bits[y,x,3+local]
    return out

class QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if hashlib.sha256(SCREEN.read_bytes()).hexdigest()!=SCREEN_SHA:raise ValueError('Reviewed screen source changed')
        spec=importlib.util.spec_from_file_location('reviewed_secondary_screen',SCREEN)
        cls.screen=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.screen)
        cls.data={}
        for name,(path,digest) in PINS.items():
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Pinned input changed '+name)
            cls.data[name]=arrays(path)

    def test_geometric_all6000_word_scatter(self):
        d=self.data;g=d['geo_init'];bits=d['geo_input']['input_bits']
        want=independent_scatter(bits,g['permutation_new_to_old'])
        actual=self.screen.original_bits(bits,g['permutation_old_to_new'])
        np.testing.assert_array_equal(actual,want)
        np.testing.assert_array_equal(actual,d['oracle']['source_original_raw_bits'])
        np.testing.assert_array_equal(g['permutation_old_to_new'],d['oracle']['geometric_old_to_new'])

    def test_sdk_all6000_word_scatter(self):
        d=self.data;s=d['seed'];bits=d['sdk_input']['input_bits']
        want=independent_scatter(bits,s['new_to_old'])
        actual=self.screen.original_bits(bits,s['old_to_new'])
        np.testing.assert_array_equal(actual,want)
        np.testing.assert_array_equal(actual,d['oracle']['source_original_raw_bits'])
        np.testing.assert_array_equal(s['old_to_new'],d['oracle']['seed_old_to_new'])

    def test_exact_q55_q48_checkpoint_and_helper_reordering(self):
        d=self.data;original=d['oracle']['source_original_raw_bits'];seed=d['seed']
        expected=np.column_stack((d['checkpoint']['q55'],d['checkpoint']['q48']))
        np.testing.assert_array_equal(original[seed['new_to_old']],expected)
        helper_input=original.view('<f4')[seed['new_to_old']].T.copy()
        np.testing.assert_array_equal(helper_input[:,seed['old_to_new']].T.view('<u4'),original)

    def test_epoch_or_coordinate_swap_is_observable(self):
        d=self.data;bits=d['geo_input']['input_bits'];inverse=d['geo_init']['permutation_old_to_new']
        expected=d['oracle']['source_original_raw_bits']
        swapped=bits[:,:,[3,4,5,0,1,2]]
        self.assertFalse(np.array_equal(self.screen.original_bits(swapped,inverse),expected))
        self.assertFalse(np.array_equal(self.screen.original_bits(bits,d['geo_init']['permutation_new_to_old']),expected))
        wrong=inverse.copy();wrong[[0,1]]=wrong[[1,0]]
        self.assertFalse(np.array_equal(self.screen.original_bits(bits,wrong),expected))

    def test_bad_abi_and_nonbijection_rejected(self):
        bits=self.data['geo_input']['input_bits'];inverse=self.data['geo_init']['permutation_old_to_new']
        for bad in (bits.astype('<u8'),bits[:,:,:3],bits.reshape(1000,6)):
            with self.assertRaises(ValueError):self.screen.original_bits(bad,inverse)
        bad=inverse.copy();bad[0]=bad[1]
        for inv in (bad,inverse.astype('<i4'),inverse[:-1]):
            with self.assertRaises(ValueError):self.screen.original_bits(bits,inv)

    def run_synthetic(self,arm,mutation=None):
        d=self.data;bits=d['sdk_input' if arm=='sdk' else 'geo_input']['input_bits'].copy()
        capture=dict(final_input_bits=bits,**{('final_output_history_bits' if arm=='sdk' else 'final_output_bits'):bits.copy()})
        if mutation=='swap_inputs':capture['final_input_bits']=bits[:,:,[3,4,5,0,1,2]].copy()
        if mutation=='nonfinite_output':capture[next(k for k in capture if k!='final_input_bits')][0,0,0]=np.uint32(0x7f800000)
        original=d['oracle']['source_original_raw_bits'].view('<f4')
        problem=dict(q_original=np.stack((original[:,1],np.zeros(3000,dtype='<f4'),original[:,0])),
            p=d['seed']['new_to_old'],source_identities={'test':'synthetic-no-native-read'})
        calls=[]
        def audit_arrays(given,steps,products):
            self.assertIs(given,problem);np.testing.assert_array_equal(steps,[55,48])
            np.testing.assert_array_equal(products[:,d['seed']['old_to_new']].T.view('<u4'),original.view('<u4'))
            calls.append(True)
            return dict(all_cases_pass_screen=True,cases=[dict(checkpoint_update=s,true_projected_relative_residual=0.,
                host_fp64_proxy_residual=0.,projected_product_error_relative=0.,decision='SYNTHETIC') for s in (55,48)],
                native_custody_proven=False,full_solver_qualified=False,performance_claimed=False,
                actual_device_online_acceptance_proven=False,general_spmv_correctness_qualified=False)
        numeric=SimpleNamespace(STEPS=(48,54,55),load_problem=lambda:problem,audit_arrays=audit_arrays)
        with tempfile.TemporaryDirectory(prefix='qeq-quality-synthetic-') as folder:
            root=Path(folder);retrieved=root/'retrieved';outfolder=root/'diagnostics';outfolder.mkdir()
            (retrieved/'output').mkdir(parents=True);(retrieved/'logs').mkdir()
            with (retrieved/'output/capture.npz').open('xb') as f:np.savez(f,**capture)
            capture_raw=(retrieved/'output/capture.npz').read_bytes()
            session=dict(arm=arm,error=None,stop_error=None,sdk_stop_returned=True,readback_complete=True,capture=identity(capture_raw))
            if mutation=='bad_capture_hash':session['capture']['sha256']='0'*64
            content={'output/capture.npz':capture_raw,'output/result.json':json.dumps(session).encode(),
                'operation.json':b'{"synthetic":true}',
                'logs/runtime.status.json':json.dumps(dict(returncode=0,known_terminated=True,timeout=False)).encode()}
            receipt=dict(returncode=0,files={n:identity(v) for n,v in content.items()})
            for name,value in content.items():(retrieved/name).write_bytes(value)
            receipt_raw=json.dumps(receipt).encode();(retrieved/'retrieval-manifest.json').write_bytes(receipt_raw)
            if mutation=='changed_capture':(retrieved/'output/capture.npz').write_bytes(capture_raw+b'altered')
            output=outfolder/'report.json'
            with patch.object(self.screen,'HERE',outfolder),patch.object(self.screen,'load_numerics',return_value=numeric),contextlib.redirect_stdout(io.StringIO()):
                self.screen.run(arm,retrieved,identity(receipt_raw)['sha256'],output)
            report=json.loads(output.read_bytes())
            self.assertEqual(calls,[True]);return report

    def test_actual_run_path_secondary_scope_preserved(self):
        for arm in ('dense','sparse','sdk'):
            with self.subTest(arm=arm):
                report=self.run_synthetic(arm)
                self.assertTrue(report['secondary_analysis'])
                self.assertTrue(report['external_full_native_audit_and_actual_ACK_required'])
                self.assertFalse(report['primary_operator_gate_changed'])
                for flag in ('native_custody_proven','full_solver_qualified','performance_claimed','actual_device_online_acceptance_proven','general_spmv_correctness_qualified'):
                    self.assertFalse(report[flag])

    def test_actual_run_path_mutations_rejected(self):
        for arm in ('dense','sdk'):
            for mutation in ('swap_inputs','nonfinite_output','bad_capture_hash','changed_capture'):
                with self.subTest(arm=arm,mutation=mutation):
                    with self.assertRaises(ValueError):self.run_synthetic(arm,mutation)

    def test_unchanged_helper_thresholds_and_scope(self):
        numeric=self.screen.load_numerics()
        self.assertEqual(numeric.STEPS,(48,54,55))
        self.assertEqual(numeric.ONLINE,5e-7);self.assertEqual(numeric.RESIDUAL,1e-6)
        self.assertEqual(numeric.BUDGET,5e-7)
        self.assertEqual(numeric.NEUTRALITY,2**-24)

if __name__=='__main__':unittest.main()
