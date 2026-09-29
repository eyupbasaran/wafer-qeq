import time
START = time.perf_counter()
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
import driver

ROOT = None


class FakeNPZ:
    def __init__(self, arrays): self.arrays=arrays; self.files=list(arrays)
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def __getitem__(self,key): return self.arrays[key]


class DriverTests(unittest.TestCase):
    def path(self, name):
        path=ROOT/name; path.mkdir(); return path

    def test_bundle_schema_no_oracle(self):
        root=self.path('bundle')
        m=dict(schema='resident-fp32-solver-only-v1',files=driver.FILES,scripts=driver.OLD_SCRIPTS,
            cases=['jacobi_csr_checkpoint','jacobi_pairwise_checkpoint'],maxiter=200,online_tol=5e-7,period=16,neutrality_scaled=2**-24)
        driver.write_json(root/'manifest.json',m)
        for n in driver.FILES:
            with (root/n).open('xb') as f: f.write(b'synthetic placeholder, never parsed')
        def fake_sha(path): return driver.BUNDLE_SHA if Path(path).name=='manifest.json' else driver.FILES[Path(path).name]
        with patch.object(driver,'BUNDLE',root),patch.object(driver,'sha',side_effect=fake_sha):
            driver.verify_bundle()
            with (root/'q_reference.npz').open('xb') as f: f.write(b'forbidden extra')
            with self.assertRaises(ValueError): driver.verify_bundle()
        with patch.object(driver,'BUNDLE',root),patch.object(driver,'sha',return_value='bad'):
            with self.assertRaises(ValueError): driver.verify_bundle()

    def test_array_shape_dtype_and_keys(self):
        H=SimpleNamespace(shape=(3000,3000),dtype=np.dtype('f4'),has_canonical_format=True,has_sorted_indices=True,
            nnz=1259866,data=np.ones(1,dtype='f4'))
        arrays={k:np.ones(3000,dtype='f4') for k in ('chi','B','w')}
        with patch.object(driver,'verify_bundle'),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(arrays)):
            self.assertIs(driver.load_bundle()[0],H)
        for key,value in [('chi',np.ones(3,dtype='f4')),('B',np.ones(3000,dtype='f8')),('w',np.full(3000,2,dtype='f4'))]:
            bad=dict(arrays);bad[key]=value
            with patch.object(driver,'verify_bundle'),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(bad)):
                with self.assertRaises(ValueError):driver.load_bundle()
        bad=dict(arrays,q_reference=np.zeros(3000))
        with patch.object(driver,'verify_bundle'),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(bad)):
            with self.assertRaises(ValueError):driver.load_bundle()

    def run_fake(self, name, mode):
        out=ROOT/name
        args=SimpleNamespace(output=out,allowance=30.,prior_wall=0.,prior_cpu=0.)
        def fake_iterate(H,chi,B,w,arm,maxiter,state,guard):
            self.assertEqual((arm,maxiter),('blocked',200))
            state.update(trace={},counts={'completed_updates':1},steps=[{'step':1}],checkpoints=[],preconditioners=[],last_q=np.zeros(3,dtype='f4'))
            if mode=='numeric': raise driver.core.NumericalBreakdown('synthetic curvature')
            if mode=='contract': raise ValueError('synthetic contract')
            return state['last_q'],{'status':mode},state
        with ExitStack() as stack:
            stack.enter_context(patch.object(driver,'source_pins',return_value={'fake':'fixed'}))
            stack.enter_context(patch.object(driver,'load_bundle',return_value=(None,{k:None for k in ('chi','B','w')})))
            stack.enter_context(patch.object(driver,'verify_bundle'))
            stack.enter_context(patch.object(driver,'rss',return_value=0))
            stack.enter_context(patch.object(driver.core,'iterate',side_effect=fake_iterate))
            rc=driver.run(args)
        result=json.loads((out/'result.json').read_bytes())
        self.assertTrue((out/'vectors.npz').is_file())
        self.assertEqual(result['case_id'],driver.CASE)
        self.assertTrue(result['no_reference_inputs'])
        self.assertIsNone(result['performance_result'])
        return rc,result

    def test_preservation_and_disposition(self):
        self.assertEqual(self.run_fake('cap','ITERATION_CAP')[0],0)
        self.assertEqual(self.run_fake('numeric','numeric')[1]['status'],'NUMERICAL_BREAKDOWN')
        self.assertEqual(self.run_fake('contract','contract')[0],2)
        self.assertEqual(self.run_fake('unknown','invented_status')[0],2)

    def test_cli_and_no_clobber(self):
        with patch('sys.argv',['driver.py','--output',str(ROOT/'cli'),'--allowance','30','--prior-wall','1','--prior-cpu','2']),patch.object(driver,'run',return_value=7) as run:
            self.assertEqual(driver.main(),7)
            a=run.call_args.args[0]
            self.assertEqual((a.allowance,a.prior_wall,a.prior_cpu),(30.,1.,2.))
        out=self.path('existing')
        with self.assertRaises(FileExistsError):driver.run(SimpleNamespace(output=out))

    def test_preload_resource_guards(self):
        for name,rss_bytes,output_bytes,prior in (
            ('rss_limit',driver.CAP+1,0,0.),
            ('output_limit',0,driver.CAP+1,0.),
            ('aggregate_exhausted',0,0,180.),
        ):
            out=ROOT/name
            args=SimpleNamespace(output=out,allowance=30.,prior_wall=prior,prior_cpu=prior)
            with patch.object(driver,'source_pins',return_value={'fake':'fixed'}), \
                 patch.object(driver,'rss',return_value=rss_bytes), \
                 patch.object(driver,'tree_bytes',return_value=output_bytes), \
                 patch.object(driver,'load_bundle') as load:
                self.assertEqual(driver.run(args),2)
                load.assert_not_called()
            saved=json.loads((out/'result.json').read_bytes())
            self.assertEqual(saved['status'],'FAIL_INFRASTRUCTURE_OR_EVIDENCE')
            self.assertFalse((out/'vectors.npz').exists())

    def test_new_path_and_source_identity(self):
        expected=Path(__file__).resolve().parents[2]/'overnight_research_20260910/resident_fp32_stopping_v1/preparation-v1/solver-only'
        self.assertEqual(driver.BUNDLE,expected)
        self.assertEqual(driver.CUTOFF.isoformat(),'2026-09-10T12:00:00+00:00')
        self.assertEqual(driver.BUNDLE_SHA,'8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3')


def main():
    global ROOT
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    ROOT=a.output;ROOT.mkdir(parents=True,exist_ok=False)
    with (ROOT/'unittest.txt').open('x',encoding='utf8') as f:
        result=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DriverTests))
    driver.write_json(ROOT/'receipt.json',dict(status='PASS_INDEPENDENT_DRIVER_FAKES' if result.wasSuccessful() else 'FAIL_INDEPENDENT_DRIVER_FAKES',
        tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),active_wall_seconds=time.perf_counter()-START,
        process_cpu_seconds=time.process_time(),driver_sha256=hashlib.sha256(Path(driver.__file__).read_bytes()).hexdigest(),
        scope='Synthetic schema/arrays and fake core only; no actual solver-only/reference/source data read'))
    return 0 if result.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
