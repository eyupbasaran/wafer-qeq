"""Synthetic 2x2 driver custody/lifecycle controls; no actual input loader calls."""
import argparse
from collections import Counter
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import driver as d

HERE=Path(__file__).resolve().parent
F=np.float32
CORE_PATH=HERE.parent/'linear_q_v1/candidate/core.py'
CORE_SHA='0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a'


def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


if digest(CORE_PATH)!=CORE_SHA:raise AssertionError('Qualified core source identity')
sys.path.insert(0,str(CORE_PATH.parent))
spec=importlib.util.spec_from_file_location('synthetic_driver_checked_core',CORE_PATH)
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)


def read(path):return json.loads(path.read_bytes())


def load(path):
    with np.load(path,allow_pickle=False) as values:return {k:values[k].copy() for k in values.files}


class FakeIO:
    def __init__(self,force_first_online_failure=False,late_rss_failure=False,changed_sequence=False):
        self.loaded=[];self.verified=[];self.sequence_calls=0;self.rss_calls=0
        self.late_rss_failure=late_rss_failure;self.changed_sequence=changed_sequence
        self.sequence=dict(schema='synthetic-only',frames=[dict(step=k,manifest_sha256=f'{k:064x}') for k in range(997,1017)])
        self.core=core
        if force_first_online_failure:
            class ForcedFirstFailure(core.Ops):
                calls=0
                def online(self,*args):
                    result=list(super().online(*args));type(self).calls+=1
                    if type(self).calls==1:result[3]=F(1)
                    return tuple(result)
            self.core=types.SimpleNamespace(Ops=ForcedFirstFailure)
    def load_sequence(self,path,pin):
        if path!=d.INPUTS/'solver-sequence.json' or pin!=d.SEQ_SHA:raise AssertionError('Exact loader call')
        self.sequence_calls+=1;result=copy.deepcopy(self.sequence)
        if self.changed_sequence and self.sequence_calls==2:result['frames'][-1]['manifest_sha256']='0'*64
        return result
    def load_bundle(self,path,pin,step):
        if path!=d.INPUTS/f'frame-{step}'/'solver-only' or pin!=f'{step:064x}':raise AssertionError('Fixed mock bundle call')
        self.loaded.append(step)
        H=sparse.eye(2,format='csr',dtype=F)*F(2)
        shift=F((step-997)/16)
        z=dict(chi=np.array([F(2)+shift,F(6)-shift],dtype=F),B=np.full(2,.5,dtype=F),w=np.full(2,.5,dtype=F))
        return H,z,dict(schema='synthetic-two-row-only',step=step,n=2,nnz=2)
    def verify_bundle(self,path,pin,step):
        if path!=d.INPUTS/f'frame-{step}'/'solver-only' or pin!=f'{step:064x}':raise AssertionError('Fixed mock verification')
        self.verified.append(step)
    def rss(self):
        self.rss_calls+=1
        return 2*1024**3+1 if self.late_rss_failure and len(self.verified)>=40 else 1024


class Tests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='synthetic-driver-',dir=HERE)
        self.root=Path(self.temporary.name).resolve()
        self.assertEqual(self.root.parent,HERE.resolve())
        self.addCleanup(self.temporary.cleanup)
    def args(self,name):
        return argparse.Namespace(output=self.root/name,plan_sha256=digest(HERE/'PLAN.md'),
            kernel_sha256=digest(HERE/'kernel.py'),driver_sha256=digest(HERE/'driver.py'))
    def invoke(self,name,loader=None,fail_solve=None,changes=None):
        loader=loader or FakeIO();args=self.args(name)
        for k,v in (changes or {}).items():setattr(args,k,v)
        actual_solve=d.kernel.solve;calls=[]
        def observed_solve(H,b,B,x0,**kwargs):
            calls.append(dict(b=b.copy(),x0=x0.copy()))
            if fail_solve==('error',len(calls)):
                kwargs['state'].update(trace={'x':[x0.copy()]},Hx0=np.zeros(2,dtype=F))
                raise ValueError('Synthetic second auxiliary failure')
            result=actual_solve(H,b,B,x0,**kwargs)
            if fail_solve==('cap',len(calls)):result['status']='ITERATION_CAP'
            return result
        with patch.object(d,'shared',return_value=loader) as shared,patch.object(d.kernel,'solve',side_effect=observed_solve),\
             patch.object(d,'START',0.),patch.object(d,'CPU',time.process_time()),patch.object(d.time,'perf_counter',return_value=.1),\
             contextlib.redirect_stdout(io.StringIO()):
            rc=d.run(args)
        return rc,args.output,read(args.output/'result.json'),loader,calls,shared.call_count

    def test_full_twenty_owned_histories_literal_copies_and_all_counts(self):
        rc,out,result,loader,calls,shared_calls=self.invoke('complete')
        self.assertEqual(rc,0);self.assertEqual(result['status'],'COMPLETE_SOURCE_SCREEN')
        self.assertEqual(loader.loaded,list(range(997,1017)));self.assertEqual(len(calls),40);self.assertEqual(shared_calls,2)
        self.assertEqual(loader.sequence_calls,2);self.assertEqual(len(loader.verified),40)
        self.assertEqual(result['reference_reads'],0);self.assertEqual(result['child_processes'],0)
        sh=np.zeros((4,2),dtype=F);th=np.zeros_like(sh);all_aux=Counter();all_check=Counter();all_extra=Counter()
        for step in range(997,1017):
            folder=out/f'frame-{step}';record=read(folder/'result.json');incoming=load(folder/'incoming.npz')
            np.testing.assert_array_equal(incoming['sh'].view('u4'),sh.view('u4'))
            np.testing.assert_array_equal(incoming['th'].view('u4'),th.view('u4'))
            self.assertEqual(record['own_history_steps'],list(range(max(997,step-4),step))[::-1])
            s=load(folder/'s.npz')['x'][-1];t=load(folder/'t.npz')['x'][-1]
            sh=np.concatenate((s[None,:],sh[:3]),axis=0);th=np.concatenate((t[None,:],th[:3]),axis=0)
            after=load(folder/'history-after.npz')
            np.testing.assert_array_equal(after['sh'].view('u4'),sh.view('u4'))
            np.testing.assert_array_equal(after['th'].view('u4'),th.view('u4'))
            self.assertEqual(record['extra_counts']['history_copy_elements'],16)
            self.assertEqual(record['extra_counts']['history_copy_bytes'],64)
            self.assertEqual(record['extra_counts']['endpoint_copy_elements'],4)
            self.assertTrue(record['online_pass']);self.assertTrue(record['quality_chain_eligible'])
            for label in ('s','t'):all_aux.update(record['auxiliary'][label]['counts'])
            all_check.update(record['check_counts']);all_extra.update({k:v for k,v in record['extra_counts'].items() if k!='history_persistent_bytes'})
        self.assertEqual(result['aggregate']['all'],dict(auxiliary=dict(all_aux),check=dict(all_check),extra=dict(all_extra),frames=20))
        self.assertEqual(all_extra['history_copy_elements'],320);self.assertEqual(all_extra['endpoint_copy_elements'],80)
        self.assertEqual(all_extra['history_zero_initialization_elements'],16)
        self.assertIsNone(result['first_online_failure_step'])

    def test_online_failure_does_not_change_history_refine_or_retry(self):
        _,good,_,_,gc,_=self.invoke('good')
        rc,bad,result,loader,bc,_=self.invoke('failed-check',FakeIO(force_first_online_failure=True))
        self.assertEqual(rc,0);self.assertEqual(result['status'],'COMPLETE_SOURCE_SCREEN')
        self.assertEqual(result['first_online_failure_step'],997);self.assertEqual(len(gc),len(bc));self.assertEqual(len(bc),40)
        for step in range(997,1017):
            r=read(bad/f'frame-{step}/result.json')
            self.assertEqual(r['online_pass'],step!=997);self.assertFalse(r['quality_chain_eligible'])
            for name in ('incoming.npz','history-after.npz','s.npz','t.npz'):
                a=load(good/f'frame-{step}'/name);b=load(bad/f'frame-{step}'/name)
                self.assertEqual(set(a),set(b))
                for key in a:np.testing.assert_array_equal(a[key].view('u4'),b[key].view('u4'))

    def test_first_or_second_auxiliary_cap_stops_and_preserves_paid_extras(self):
        for call in (1,2):
            with self.subTest(call=call):
                rc,out,result,loader,calls,_=self.invoke('cap-'+str(call),fail_solve=('cap',call))
                self.assertEqual(rc,0);self.assertEqual(result['status'],'STOPPED_AUXILIARY_CAP')
                self.assertEqual(len(calls),call);self.assertEqual(loader.loaded,[997]);self.assertEqual(len(result['frames']),1)
                f=read(out/'frame-997/result.json');self.assertEqual(len(f['auxiliary']),call)
                self.assertFalse((out/'frame-997/history-after.npz').exists());self.assertFalse((out/'frame-997/endpoint.npz').exists())
                self.assertFalse((out/'frame-998').exists())
                self.assertEqual(f['extra_counts']['predictor_multiplies'],6)
                self.assertEqual(f['extra_counts']['history_zero_initialization_elements'],16)
                self.assertEqual(f['extra_counts']['initial_x_copy_elements'],2*call)
                self.assertEqual(f['extra_counts']['endpoint_copy_elements'],2*call)
                self.assertEqual(f['extra_counts']['history_copy_elements'],0)
                self.assertEqual(f['extra_counts']['reconstruction_reductions'],0)
                self.assertEqual(result['aggregate']['all']['extra']['endpoint_copy_elements'],2*call)

    def test_second_auxiliary_error_preserves_first_and_partial_without_retry(self):
        rc,out,result,loader,calls,_=self.invoke('error',fail_solve=('error',2))
        self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN');self.assertEqual(len(calls),2)
        self.assertEqual(loader.loaded,[997]);f=read(out/'frame-997/result.json')
        self.assertEqual(f['status'],'FAILED_FRAME');self.assertTrue(f['partial_costs_not_certified'])
        self.assertEqual(set(f['auxiliary']),{'s'});self.assertTrue((out/'frame-997/s.npz').exists())
        self.assertTrue((out/'frame-997/partial.npz').exists());self.assertFalse((out/'frame-998').exists())
        self.assertFalse((out/'frame-997/history-after.npz').exists())

    def test_bad_plan_kernel_or_driver_identity_prevents_any_loader_or_solve(self):
        for key in ('plan_sha256','kernel_sha256','driver_sha256'):
            with self.subTest(key=key):
                rc,out,result,loader,calls,shared_calls=self.invoke(key,changes={key:'0'*64})
                self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN')
                self.assertEqual(shared_calls,0);self.assertEqual(calls,[]);self.assertEqual(loader.loaded,[])
                self.assertFalse((out/'intent.json').exists())

    def test_shared_bad_pin_fails_before_dynamic_import(self):
        with patch.object(d,'sha',return_value='0'*64),patch.object(d.importlib.util,'spec_from_file_location') as spec:
            with self.assertRaises(ValueError):d.shared()
            spec.assert_not_called()

    def test_sequence_postcheck_failure_is_preserved_not_retried(self):
        rc,out,result,loader,calls,shared_calls=self.invoke('changed-sequence',FakeIO(changed_sequence=True))
        self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN');self.assertEqual(len(calls),40)
        self.assertEqual(len(result['frames']),20);self.assertEqual(loader.sequence_calls,2);self.assertEqual(shared_calls,2)
        self.assertIn('Immutable sequence',result['error']);self.assertFalse((out/'frame-1017').exists())

    def test_forced_final_rss_sample_cannot_return_success(self):
        rc,out,result,loader,calls,_=self.invoke('final-rss',FakeIO(late_rss_failure=True))
        self.assertEqual(len(calls),40);self.assertEqual(rc,2);self.assertEqual(result['status'],'COMPLETE_SOURCE_SCREEN')
        self.assertEqual(loader.rss_calls,2);self.assertTrue((out/'final_resource_failure.json').exists())
        self.assertIn('2GiB',read(out/'final_resource_failure.json')['error'])

    def test_existing_output_is_not_overwritten(self):
        args=self.args('exists');args.output.mkdir();sentinel=args.output/'preserve.txt'
        sentinel.write_text('old synthetic evidence',encoding='utf8')
        with patch.object(d,'shared') as shared,self.assertRaises(FileExistsError):d.run(args)
        shared.assert_not_called();self.assertEqual(sentinel.read_text(encoding='utf8'),'old synthetic evidence')


if __name__=='__main__':
    pins={name:digest(HERE/name) for name in ('kernel.py','driver.py','test_driver.py')}
    start=time.perf_counter()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if pins!={name:digest(HERE/name) for name in pins}:raise AssertionError('Tested sources changed')
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),wall_seconds=time.perf_counter()-start,
        process_cpu_seconds=time.process_time(),source_pins=pins,qualified_core_sha256=CORE_SHA,
        scientific_input_reads=0,reference_reads=0,source_case_invocations=0,maximum_matrix_rows=2)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
