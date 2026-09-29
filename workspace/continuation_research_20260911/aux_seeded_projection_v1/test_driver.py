"""Synthetic-only hybrid handoff/lifecycle tests; all scientific loaders mocked."""
import argparse
from collections import Counter
import contextlib
import copy
import hashlib
import io as textio
import json
from pathlib import Path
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
# Verified code imports only. Neither this call nor any test uses real loaders.
AUX,REAL_IO=d.dependencies()
CORE=REAL_IO.core


def read(path):return json.loads(path.read_bytes())


def load(path):
    with np.load(path,allow_pickle=False) as values:return {k:values[k].copy() for k in values.files}


class FakeIO:
    def __init__(self,late_rss=False,changed_sequence=False):
        self.core=CORE;self.loaded=[];self.verified=[];self.sequence_calls=0;self.rss_calls=0
        self.late_rss=late_rss;self.changed_sequence=changed_sequence
        self.sequence=dict(schema='synthetic-only',frames=[dict(step=k,manifest_sha256=f'{k:064x}') for k in range(997,1017)])
    def load_sequence(self,path,pin):
        if path!=d.INPUTS/'solver-sequence.json' or pin!=d.SEQ_SHA:raise AssertionError('Exact mocked sequence call')
        self.sequence_calls+=1;value=copy.deepcopy(self.sequence)
        if self.changed_sequence and self.sequence_calls==2:value['frames'][-1]['manifest_sha256']='0'*64
        return value
    def load_bundle(self,path,pin,step):
        if path!=d.INPUTS/f'frame-{step}/solver-only' or pin!=f'{step:064x}':raise AssertionError('Exact mocked input call')
        self.loaded.append(step)
        H=sparse.eye(2,format='csr',dtype=F)*F(2);shift=F((step-997)/16)
        z=dict(chi=np.array([F(2)+shift,F(6)-shift],dtype=F),B=np.full(2,.5,dtype=F),w=np.full(2,.5,dtype=F))
        return H,z,dict(schema='synthetic-two-row',n=2,nnz=2,step=step)
    def verify_bundle(self,path,pin,step):
        if path!=d.INPUTS/f'frame-{step}/solver-only' or pin!=f'{step:064x}':raise AssertionError('Exact mocked verification')
        self.verified.append(step)
    def capture(self,path,state,record):return REAL_IO.capture(path,state,record)
    def rss(self):
        self.rss_calls+=1
        return 2*1024**3+1 if self.late_rss and len(self.verified)>=40 else 1024


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-hybrid-',dir=HERE)
        self.root=Path(self.temp.name).resolve();self.assertEqual(self.root.parent,HERE.resolve())
        self.addCleanup(self.temp.cleanup)
    def args(self,name):
        return argparse.Namespace(output=self.root/name,plan_sha256=d.sha(HERE/'PLAN.md'),
            kernel_sha256=d.KERNEL_SHA,driver_sha256=d.sha(HERE/'driver.py'))
    def invoke(self,name,loader=None,auxiliary_failure=None,correction_failure=None,perturb_seed=False,perturb_neutral_seed=False,changes=None):
        loader=loader or FakeIO();args=self.args(name)
        for key,value in (changes or {}).items():setattr(args,key,value)
        acalls=[];ccalls=[];checks=[];seeds=[]
        real_solve=AUX.solve;real_correct=CORE.iterate;real_online=CORE.Ops.online
        def aux_solve(H,b,B,x0,**kwargs):
            acalls.append(dict(b=b.copy(),x0=x0.copy(),imax=kwargs['imax'],tol=kwargs['tol']))
            if auxiliary_failure==('error',len(acalls)):
                kwargs['state'].update(trace={'x':[x0.copy()]},Hx0=np.zeros(2,dtype=F))
                raise ValueError('Synthetic auxiliary failure')
            result=real_solve(H,b,B,x0,**kwargs)
            if auxiliary_failure==('cap',len(acalls)):result['status']='ITERATION_CAP'
            return result
        def reconstruction(s,t):
            q,u,ss,tt=AUX.reconstruct(s,t)
            if perturb_seed:q=np.add(q,F(.125),dtype=F)
            if perturb_neutral_seed:q=np.add(q,np.asarray([.125,-.125],dtype=F),dtype=F)
            seeds.append(q.copy());return q,u,ss,tt
        def correction(H,chi,B,w,arm,q0,**kwargs):
            ccalls.append(dict(q0=q0.copy(),arm=arm,maxiter=kwargs['maxiter']))
            result=real_correct(H,chi,B,w,arm,q0,**kwargs)
            if correction_failure=='cap':
                q,stop,state=result;return q,dict(status='ITERATION_CAP',reason='SYNTHETIC_CAP'),state
            if correction_failure=='breakdown':raise CORE.NumericalBreakdown('Synthetic correction breakdown')
            if correction_failure=='error':raise RuntimeError('Synthetic correction infrastructure failure')
            return result
        def online(op,*args):
            checks.append(1);return real_online(op,*args)
        fake_aux=types.SimpleNamespace(predict=AUX.predict,solve=aux_solve,reconstruct=reconstruction,counts=AUX.counts)
        with patch.object(d,'dependencies',return_value=(fake_aux,loader)) as deps,\
             patch.object(CORE,'iterate',side_effect=correction),patch.object(CORE.Ops,'online',new=online),\
             patch.object(d,'START',0.),patch.object(d,'CPU',time.process_time()),\
             patch.object(d.time,'perf_counter',return_value=.1),contextlib.redirect_stdout(textio.StringIO()):
            rc=d.run(args)
        return rc,args.output,read(args.output/'result.json'),loader,acalls,ccalls,checks,seeds,deps.call_count

    def test_twenty_frames_raw_seed_handoff_single_paid_check_and_histories(self):
        rc,out,result,loader,acalls,ccalls,checks,seeds,deps=self.invoke('complete')
        self.assertEqual(rc,0);self.assertEqual(result['status'],'COMPLETE_AUXILIARY_SEEDED_SEQUENCE')
        self.assertEqual((len(acalls),len(ccalls),len(checks),deps),(40,20,20,1))
        self.assertEqual(result['auxiliary_invocations_started'],40);self.assertEqual(result['correction_invocations_started'],20)
        self.assertEqual(result['standalone_charge_check_invocations'],0);self.assertEqual(result['uncompleted_steps'],[])
        self.assertEqual(result['reference_reads'],result['child_processes']);self.assertEqual(result['reference_reads'],0)
        self.assertEqual(loader.loaded,list(range(997,1017)));self.assertEqual(loader.sequence_calls,2)
        sh=np.zeros((4,2),dtype=F);th=np.zeros_like(sh);aux=Counter();corr=Counter();extra=Counter()
        for index,step in enumerate(range(997,1017)):
            folder=out/f'frame-{step}';record=read(folder/'result.json');incoming=load(folder/'incoming.npz')
            np.testing.assert_array_equal(incoming['sh'].view('u4'),sh.view('u4'))
            np.testing.assert_array_equal(incoming['th'].view('u4'),th.view('u4'))
            s=load(folder/'s.npz')['x'][-1];t=load(folder/'t.npz')['x'][-1]
            seed=load(folder/'seed.npz');c=read(folder/'correction/result.json');v=load(folder/'correction/vectors.npz')
            self.assertEqual(set(seed),{'qraw','u','sum_s','sum_t'})
            np.testing.assert_array_equal(seed['qraw'].view('u4'),ccalls[index]['q0'].view('u4'))
            np.testing.assert_array_equal(seed['qraw'].view('u4'),v['initial_q_input'][0].view('u4'))
            self.assertEqual(c['checkpoints'][0]['step'],0);self.assertEqual(c['checkpoints'][0]['reasons'],['INITIAL_PAID_CHECKPOINT'])
            self.assertEqual(c['counts']['H32_checkpoint'],1);self.assertEqual(c['counts']['initial_paid_checkpoints'],1)
            self.assertEqual(c['counts'].get('completed_updates',0),0)
            self.assertEqual(record['correction']['result_sha256'],d.sha(folder/'correction/result.json'))
            self.assertEqual(record['extra_counts']['seed_to_core_copy_elements'],2)
            self.assertEqual(record['extra_counts']['seed_to_core_copy_bytes'],8)
            self.assertEqual(record['extra_counts']['endpoint_copy_elements'],4)
            self.assertTrue(record['history_committed']);self.assertEqual(record['extra_counts']['history_copy_elements'],16)
            sh=np.concatenate((s[None,:],sh[:3]),axis=0);th=np.concatenate((t[None,:],th[:3]),axis=0)
            history=load(folder/'history-after.npz')
            np.testing.assert_array_equal(history['sh'].view('u4'),sh.view('u4'))
            np.testing.assert_array_equal(history['th'].view('u4'),th.view('u4'))
            self.assertFalse(np.array_equal(sh[0].view('u4'),v['last_q'].view('u4')))
            for a in record['auxiliary'].values():aux.update(a['counts'])
            corr.update(c['counts']);extra.update({k:v for k,v in record['extra_counts'].items() if k!='history_persistent_bytes'})
        self.assertEqual(result['aggregate']['all'],dict(auxiliary=dict(aux),correction=dict(corr),extra=dict(extra),frames=20,complete_cost_ledger=True))
        self.assertEqual(extra['seed_to_core_copy_elements'],40);self.assertEqual(extra['history_copy_elements'],320)
        self.assertTrue(all(v['imax']==400 and v['tol']==F(1e-6) for v in acalls))
        self.assertTrue(all(v['maxiter']==200 and v['arm']=='kahan_hq' for v in ccalls))

    def test_non_neutral_raw_seed_is_not_preprojected_or_checked_twice(self):
        rc,out,result,_,_,ccalls,checks,seeds,_=self.invoke('unprojected',perturb_seed=True)
        self.assertEqual(rc,0);self.assertEqual(len(checks),20)
        for index,step in enumerate(range(997,1017)):
            v=load(out/f'frame-{step}/correction/vectors.npz');seed=seeds[index]
            self.assertNotEqual(float(np.sum(seed,dtype=F)),0.)
            np.testing.assert_array_equal(ccalls[index]['q0'].view('u4'),seed.view('u4'))
            np.testing.assert_array_equal(v['initial_q_input'][0].view('u4'),seed.view('u4'))
            self.assertFalse(np.array_equal(v['checkpoint_q_after'][0].view('u4'),seed.view('u4')))

    def test_nonzero_correction_uses_two_paid_checkpoints(self):
        rc,out,result,_,acalls,ccalls,checks,_,_=self.invoke('nonzero',perturb_neutral_seed=True)
        self.assertEqual(rc,0);self.assertEqual(result['status'],'COMPLETE_AUXILIARY_SEEDED_SEQUENCE')
        self.assertEqual((len(acalls),len(ccalls),len(checks)),(40,20,40))
        for step in range(997,1017):
            rec=read(out/f'frame-{step}/correction/result.json')
            self.assertEqual(rec['counts']['completed_updates'],1)
            self.assertEqual(rec['counts']['H32_checkpoint'],2)
            self.assertEqual(rec['counts']['H32_krylov'],1)
            self.assertEqual(rec['stop']['reason'],'FP32_ONLINE_GATE')
        self.assertEqual(result['uncompleted_steps'],[])

    def test_auxiliary_cap_prevents_seed_correction_and_history_commit(self):
        for call in (1,2):
            with self.subTest(call=call):
                rc,out,result,loader,acalls,ccalls,checks,_,_=self.invoke('aux-cap-'+str(call),auxiliary_failure=('cap',call))
                self.assertEqual(rc,0);self.assertEqual(result['status'],'STOPPED_AUXILIARY_CAP')
                self.assertEqual(len(acalls),call);self.assertEqual(ccalls,[]);self.assertEqual(checks,[])
                self.assertEqual(loader.loaded,[997]);f=read(out/'frame-997/result.json')
                self.assertEqual(result['uncompleted_steps'],list(range(997,1017)))
                self.assertFalse(f['history_committed']);self.assertFalse((out/'frame-997/seed.npz').exists())
                self.assertFalse((out/'frame-997/correction').exists());self.assertFalse((out/'frame-998').exists())
                self.assertEqual(f['extra_counts']['seed_to_core_copy_elements'],0)
                self.assertEqual(f['extra_counts']['endpoint_copy_elements'],2*call)

    def test_correction_cap_or_breakdown_stops_before_history_commit(self):
        for failure in ('cap','breakdown'):
            with self.subTest(failure=failure):
                rc,out,result,loader,acalls,ccalls,checks,_,_=self.invoke('correct-'+failure,correction_failure=failure)
                self.assertEqual(rc,0);self.assertEqual(result['status'],'STOPPED_CORRECTION_CAP_OR_BREAKDOWN')
                self.assertEqual((len(acalls),len(ccalls),len(checks)),(2,1,1));self.assertEqual(loader.loaded,[997])
                f=read(out/'frame-997/result.json');self.assertFalse(f['history_committed'])
                self.assertEqual(result['uncompleted_steps'],list(range(997,1017)))
                self.assertFalse((out/'frame-997/history-after.npz').exists());self.assertFalse((out/'frame-998').exists())
                self.assertTrue((out/'frame-997/correction/vectors.npz').exists())
                self.assertEqual(f['extra_counts']['history_copy_elements'],0);self.assertEqual(f['extra_counts']['seed_to_core_copy_elements'],2)
                self.assertEqual(result['aggregate']['all']['complete_cost_ledger'],failure=='cap')

    def test_auxiliary_and_correction_exceptions_preserve_partial_evidence(self):
        for which in ('auxiliary','correction'):
            kwargs={'auxiliary_failure':('error',2)} if which=='auxiliary' else {'correction_failure':'error'}
            rc,out,result,loader,acalls,ccalls,checks,_,_=self.invoke('error-'+which,**kwargs)
            self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN');self.assertEqual(loader.loaded,[997])
            f=read(out/'frame-997/result.json');self.assertEqual(f['status'],'FAILED_FRAME');self.assertTrue(f['partial_costs_not_certified'])
            self.assertFalse(f['history_committed']);self.assertFalse((out/'frame-998').exists());self.assertEqual(len(acalls),2)
            self.assertTrue((out/'frame-997/s.npz').exists())
            self.assertTrue((out/'frame-997/partial-auxiliary.npz').exists() if which=='auxiliary' else (out/'frame-997/correction/vectors.npz').exists())
            self.assertFalse(result['aggregate']['all']['complete_cost_ledger'])

    def test_bad_plan_driver_kernel_pins_stop_before_dependency_loader(self):
        for key in ('plan_sha256','driver_sha256','kernel_sha256'):
            rc,_,result,loader,acalls,ccalls,checks,_,deps=self.invoke('bad-'+key,changes={key:'0'*64})
            self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN');self.assertEqual(deps,0)
            self.assertEqual(loader.loaded,[]);self.assertEqual(acalls,[]);self.assertEqual(ccalls,[]);self.assertEqual(checks,[])

    def test_sequence_postcheck_failure_does_not_retry(self):
        rc,_,result,loader,acalls,ccalls,_,_,_=self.invoke('changed',FakeIO(changed_sequence=True))
        self.assertEqual(rc,2);self.assertEqual(result['status'],'FAILED_SCREEN')
        self.assertEqual((len(acalls),len(ccalls),loader.sequence_calls),(40,20,2));self.assertIn('Immutable sequence',result['error'])

    def test_final_rss_guard_rejects_otherwise_complete_capture(self):
        rc,out,result,loader,acalls,ccalls,_,_,_=self.invoke('rss',FakeIO(late_rss=True))
        self.assertEqual(rc,2);self.assertEqual(result['status'],'COMPLETE_AUXILIARY_SEEDED_SEQUENCE')
        self.assertEqual((len(acalls),len(ccalls),loader.rss_calls),(40,20,2))
        self.assertTrue((out/'final_resource_failure.json').exists())

    def test_dependency_pin_gate_precedes_import_and_outputs_are_exclusive(self):
        with patch.object(d,'sha',return_value='0'*64),patch.object(d.importlib.util,'spec_from_file_location') as spec:
            with self.assertRaises(ValueError):d.dependencies()
            spec.assert_not_called()
        args=self.args('existing');args.output.mkdir()
        with patch.object(d,'dependencies') as deps,self.assertRaises(FileExistsError):d.run(args)
        deps.assert_not_called()


if __name__=='__main__':
    pins={str(path):d.sha(path) for path in (HERE/'driver.py',HERE/'test_driver.py',d.KERNEL,*[d.SHARED/k for k in d.PINS])}
    start=time.perf_counter()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if pins!={path:d.sha(Path(path)) for path in pins}:raise AssertionError('Tested source changed')
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),test_wall_seconds=time.perf_counter()-start,
        process_cpu_seconds=time.process_time(),source_pins=pins,scientific_input_reads=0,reference_reads=0,
        source_case_invocations=0,maximum_matrix_rows=2)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
