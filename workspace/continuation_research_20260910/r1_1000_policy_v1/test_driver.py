"""Tiny driver binding/guard tests; fake core and synthetic arrays only."""
import time
START=time.perf_counter()
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse
from contextlib import ExitStack
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
import driver

ROOT=None


class FakeNPZ:
    def __init__(self,values):self.values=values;self.files=list(values)
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def __getitem__(self,key):return self.values[key]


class Tests(unittest.TestCase):
    def make_bundle(self,name):
        bundle=ROOT/name;bundle.mkdir()
        for filename in driver.DATA_NAMES:
            (bundle/filename).write_bytes(b'synthetic placeholder, never loaded')
        manifest=dict(schema='r1-1000-fp32-solver-only-v1',case_id='R1_1000',
            files={n:driver.sha(bundle/n) for n in driver.DATA_NAMES},n=3000,nnz=3001,
            vector_names=['chi','B','w'],vector_dtype='float32')
        driver.write_json(bundle/'manifest.json',manifest)
        return bundle,driver.sha(bundle/'manifest.json'),manifest

    def args(self,name,arm='csr'):
        plan=ROOT/(name+'-PLAN.md');plan.write_bytes(b'only a synthetic plan')
        return SimpleNamespace(output=ROOT/name,arm=arm,bundle=ROOT/'unused-bundle',bundle_sha256='a'*64,
            plan=plan,plan_sha256=driver.sha(plan),allowance=120.)

    def test_actual_source_pins_and_no_old_cutoff(self):
        pins=driver.source_pins()
        self.assertEqual(pins['core.py'],driver.CORE_SHA)
        self.assertEqual(pins['blocked_model.py'],driver.MODEL_SHA)
        source=Path(driver.__file__).read_text()
        for forbidden in ('CUTOFF','prior_wall','prior_cpu','1259866','8322ff51'):
            self.assertNotIn(forbidden,source)

    def test_closed_bundle_hash_and_schema(self):
        bundle,wanted,manifest=self.make_bundle('bundle')
        self.assertEqual(driver.verify_bundle(bundle,wanted),manifest)
        with self.assertRaises(ValueError):driver.verify_bundle(bundle,'0'*64)
        (bundle/'q_reference.npz').write_bytes(b'forbidden')
        with self.assertRaises(ValueError):driver.verify_bundle(bundle,wanted)

    def test_arrays_new_nnz_no_oracle_keys(self):
        H=SimpleNamespace(format='csr',shape=(3000,3000),dtype=np.dtype('f4'),has_canonical_format=True,
            has_sorted_indices=True,nnz=3001,data=np.ones(1,dtype='f4'))
        arrays={k:np.ones(3000,dtype='f4') for k in ('chi','B','w')}
        manifest={'nnz':3001}
        with patch.object(driver,'verify_bundle',return_value=manifest),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(arrays)):
            self.assertEqual(driver.load_bundle(ROOT,'a'*64)[2],manifest)
        for key,value in [('chi',np.ones(3,dtype='f4')),('B',np.ones(3000,dtype='f8')),('w',np.full(3000,2,dtype='f4')),('q_reference',np.zeros(3))]:
            bad=dict(arrays);bad[key]=value
            with patch.object(driver,'verify_bundle',return_value=manifest),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(bad)):
                with self.assertRaises(ValueError):driver.load_bundle(ROOT,'a'*64)
        with patch.object(driver,'verify_bundle',return_value={'nnz':3002}),patch.object(driver.sparse,'load_npz',return_value=H),patch.object(driver.np,'load',return_value=FakeNPZ(arrays)):
            with self.assertRaises(ValueError):driver.load_bundle(ROOT,'a'*64)

    def fake_run(self,name,arm,status):
        args=self.args(name,arm)
        def iterate(H,chi,B,w,chosen,maxiter,state,guard):
            self.assertEqual((chosen,maxiter),(arm,200))
            state.update(trace={'initial_r':[np.zeros(3,dtype='f4')]},counts={'completed_updates':1},steps=[{'step':1}],
                checkpoints=[],preconditioners=[],last_q=np.zeros(3,dtype='f4'))
            if arm=='blocked':state['op']=SimpleNamespace(arm='blocked',partial_history=[np.zeros((3,40),dtype='f4')])
            if status=='numeric':raise driver.core.NumericalBreakdown('synthetic curvature failure')
            if status=='contract':raise ValueError('synthetic invalid contract')
            if status=='floating':raise FloatingPointError('synthetic overflow')
            return state['last_q'],dict(status=status,reason='synthetic'),state
        with ExitStack() as stack:
            stack.enter_context(patch.object(driver,'load_bundle',return_value=(None,{k:None for k in ('chi','B','w')},{'nnz':3001})))
            stack.enter_context(patch.object(driver,'verify_bundle'))
            stack.enter_context(patch.object(driver,'rss',return_value=0))
            call=stack.enter_context(patch.object(driver.core,'iterate',side_effect=iterate))
            with patch('sys.stdout',io.StringIO()):rc=driver.run(args)
            self.assertEqual(call.call_count,1)
        result=json.loads((args.output/'result.json').read_bytes())
        with np.load(args.output/'vectors.npz',allow_pickle=False) as saved:
            self.assertIn('last_q',saved.files)
            self.assertEqual('checkpoint_block_partials' in saved.files,arm=='blocked')
        self.assertTrue(result['no_reference_inputs']);self.assertIsNone(result['performance_result'])
        self.assertEqual(result['candidate_invocations_started'],1)
        self.assertEqual(result['child_processes_launched'],0)
        self.assertEqual(result['arm'],arm);self.assertEqual(result['case_id'],'R1_1000')
        return rc,result

    def test_one_selected_arm_and_all_dispositions(self):
        for arm in driver.ARMS:
            rc,result=self.fake_run('return-'+arm,arm,'ONLINE_CANDIDATE_RETURNED')
            self.assertEqual(rc,0);self.assertEqual(result['stop']['status'],'ONLINE_CANDIDATE_RETURNED')
        self.assertEqual(self.fake_run('cap','csr','ITERATION_CAP')[0],0)
        for status in ('numeric','floating'):
            self.assertEqual(self.fake_run(status,'pairwise',status)[1]['status'],'NUMERICAL_BREAKDOWN')
        self.assertEqual(self.fake_run('contract','blocked','contract')[0],2)
        self.assertEqual(self.fake_run('unknown','csr','invented')[0],2)

    def test_resource_plan_and_thread_preload_guards(self):
        for mode in ('rss','output','wall','cpu','allowance','plan','threads'):
            args=self.args('guard-'+mode)
            if mode=='allowance':args.allowance=121
            if mode=='plan':args.plan_sha256='0'*64
            with ExitStack() as stack:
                load=stack.enter_context(patch.object(driver,'load_bundle'))
                stack.enter_context(patch.object(driver,'rss',return_value=driver.CAP+1 if mode=='rss' else 0))
                stack.enter_context(patch.object(driver,'tree_bytes',return_value=driver.CAP+1 if mode=='output' else 0))
                if mode=='wall':stack.enter_context(patch.object(driver.time,'perf_counter',return_value=driver.START+121))
                if mode=='cpu':stack.enter_context(patch.object(driver.time,'process_time',return_value=121))
                if mode=='threads':stack.enter_context(patch.dict(os.environ,OMP_NUM_THREADS='2'))
                with patch('sys.stdout',io.StringIO()):self.assertEqual(driver.run(args),2)
                load.assert_not_called()
            result=json.loads((args.output/'result.json').read_bytes())
            self.assertEqual(result['status'],'FAIL_INFRASTRUCTURE_OR_EVIDENCE')
            self.assertEqual(result['candidate_invocations_started'],0)

    def test_cli_and_exclusive_output(self):
        args=['driver.py','--bundle','new-bundle','--bundle-sha256','a'*64,'--plan','new-plan','--plan-sha256','b'*64,
              '--arm','blocked','--output','fresh-output','--allowance','120']
        with patch('sys.argv',args),patch.object(driver,'run',return_value=7) as run:
            self.assertEqual(driver.main(),7)
            parsed=run.call_args.args[0];self.assertEqual(parsed.arm,'blocked');self.assertEqual(parsed.allowance,120)
        existing=ROOT/'existing';existing.mkdir()
        with self.assertRaises(FileExistsError):driver.run(SimpleNamespace(output=existing))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    ROOT=args.output;ROOT.mkdir();stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',groups=result.testsRun,
        active_wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time(),transcript=stream.getvalue(),
        driver_sha256=driver.sha(Path(driver.__file__)),scope='Tiny arrays and mocked core only; no real policy, large matrix, source or reference reads')
    driver.write_json(ROOT/'receipt.json',record);print(json.dumps(record,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
