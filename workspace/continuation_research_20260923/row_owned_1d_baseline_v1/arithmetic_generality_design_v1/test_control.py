"""Bounded source/mock tests only; production plan and cohort are never executed."""
import ast
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock
import numpy as np
from scipy import sparse
import adapter
import derive
import prepare as p
import run_case as r
import run_batch as batch


class Tests(unittest.TestCase):
    def test_runner_derivation_and_only_original_policy_mutation(self):
        raw=(p.HERE/'run_case.py').read_bytes();self.assertEqual(raw,derive.source())
        core=(p.CPU/'code/core.py').read_bytes();self.assertEqual(derive.hashlib.sha256(core).hexdigest(),p.CORE_PINS['core.py'])
        self.assertIn(b"p = op.project(p, 'search', 2)",core);self.assertIn(b"'residual', 2)",core)
        attrs=[]
        for n in ast.walk(ast.parse(raw)):
            if isinstance(n,ast.Assign):
                for t in n.targets:
                    if isinstance(t,ast.Attribute) and isinstance(t.value,ast.Name) and t.value.id=='core':attrs.append(t.attr)
        self.assertEqual(attrs,['ONLINE_TOL','Ops'])
        self.assertEqual(raw.count(b'core.iterate('),1)
        self.assertNotIn(b'reference-vectors',raw);self.assertNotIn(b'audit-inputs.json',raw)

    def test_fixed_twelve_cases_and_frame_binding(self):
        self.assertEqual([c['case_id'] for c in p.CASES],[f'frame-{f}-{a}' for f in (998,1004,1010,1016) for a in ('ordinary','pairwise','neumaier')])
        frames,refs=p.input_bindings();self.assertEqual(set(frames),set(refs['frames']))
        self.assertEqual([frames[str(f)]['nnz'] for f in p.FRAMES],[1259622,1259758,1259834,1259746])
        self.assertEqual(len({frames[str(f)]['inputs']['permutation.npz']['sha256'] for f in p.FRAMES}),1)
        self.assertEqual(len({frames[str(f)]['inputs']['h32_csr.npz']['sha256'] for f in p.FRAMES}),4)
        self.assertFalse(refs['solver_may_read'])

    def test_case_selection_rejects_subset_reorder_or_unknown(self):
        plan={'cases':list(p.CASES)}
        self.assertEqual(r.select_case(plan,p.CASES[0]['case_id']),p.CASES[0])
        for cases in (list(p.CASES[:-1]),list(reversed(p.CASES))):
            with self.assertRaises(ValueError):r.select_case({'cases':cases},p.CASES[0]['case_id'])
        with self.assertRaises(ValueError):r.select_case(plan,'frame-997-ordinary')

    def test_unchanged_adapter_dispatch_with_toy_calls(self):
        class Base:
            def __init__(self):self.H=sparse.eye(2,format='csr',dtype='f4');self.count=Counter()
        for case in p.CASES[:3]:
            calls=[]
            def toy(h,q,arm):calls.append(arm);return q.copy(),np.ones(2,dtype='i4')
            op=adapter.make_ops(Base,toy,case['arm'],lambda:None)()
            for purpose in ('krylov','checkpoint'):op.Hproduct(np.ones(2,dtype='f4'),purpose)
            self.assertEqual(calls,['naive',case['checkpoint_arm']]);self.assertEqual(op.count['H32_checkpoint'],1)
            self.assertEqual(op.fullrow_model_calls[1]['arm'],case['checkpoint_arm'])
            self.assertEqual(op.fullrow_model_calls[1]['accumulation_order'], 'adjacent_pairtree_zero_padded' if case['checkpoint_arm']=='pairwise' else 'increasing_column')
        with self.assertRaises(ValueError):adapter.make_ops(Base,None,'invented',None)

    def test_threshold_feeds_loaded_core_before_any_solve(self):
        plan=dict(core_modules={n:p.pin(p.CPU/'code'/n,pin) for n,pin in p.CORE_PINS.items()},
            dependencies={n:p.pin(path,pin) for n,(path,pin) in p.DEPENDENCIES.items()})
        for case in p.CASES[:3]:
            core,model,selected=r.load_numerics(plan,case)
            self.assertEqual(core.ONLINE_TOL,np.float32(5e-7));self.assertEqual(core.reasons(1,np.float32(2**-20),200),[])
            core.ONLINE_TOL=np.float32(1e-6)
            self.assertEqual(core.reasons(1,np.float32(2**-20),200),['RECURSIVE_CANDIDATE'])
            self.assertEqual(core.PERIOD,16);self.assertEqual(core.MAXITER,200)
            self.assertEqual(core.U32,np.float32(2**-24))

    def test_reference_free_runner_mock_cap_is_retained(self):
        # The only iterate here is a mock; no genuine matrix-vector product or solve runs.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);v=root/'v.npz';perm=root/'p.npz'
            np.savez(v,chi=np.zeros(3000,dtype='f4'),B=np.ones(3000,dtype='f4'),w=np.ones(3000,dtype='f4'))
            np.savez(perm,new_to_old=np.arange(3000,dtype='i8'),old_to_new=np.arange(3000,dtype='i8'))
            case=p.CASES[0];inputs={'h32_csr.npz':{'path':'synthetic'},'solver-inputs.npz':{'path':str(v)},'permutation.npz':{'path':str(perm)}}
            plan=dict(schema='temporal-fullrow-P2-arithmetic-online1e6-v1',n=3000,frames_order=list(p.FRAMES),
                frames={'998':dict(frame=998,n=3000,nnz=3000,inputs=inputs)},cases=list(p.CASES),maxiter=200,period=16,
                scientific_attempts_total=12,scientific_attempts_per_case=1,outer_seconds=120,cooperative_seconds=110,
                automatic_retry=False,online_eta=1e-6,parent_online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,
                neutrality=2**-24,model_scope='Synthetic no-solve mock')
            path=root/'plan.json';path.write_text(json.dumps(plan));pin=r.identity(path)['sha256']
            core=types.SimpleNamespace(PERIOD=16,MAXITER=200,ONLINE_TOL=np.float32(5e-7),U32=np.float32(2**-24),Ops=object)
            def iterate(*args,**kwargs):
                self.assertEqual(core.ONLINE_TOL,np.float32(1e-6));self.assertEqual(kwargs['maxiter'],200)
                state=kwargs['state'];state.update(counts={'completed_updates':200});return None,{'status':'ITERATION_CAP'},state
            core.iterate=mock.Mock(side_effect=iterate);core.arrays=lambda s:{'last_q':np.zeros(3000,dtype='f4')}
            fake_adapter=types.SimpleNamespace(make_ops=lambda *x:object);model=types.SimpleNamespace(modeled_spmv=None)
            with mock.patch.object(r,'HERE',root),mock.patch.object(r,'check_pins'),mock.patch.object(r,'load_numerics',return_value=(core,model,fake_adapter)),mock.patch('scipy.sparse.load_npz',return_value=sparse.eye(3000,format='csr',dtype='f4')):
                self.assertEqual(r.main(pin,case['case_id']),2)
                with self.assertRaises(FileExistsError):r.main(pin,case['case_id'])
            self.assertEqual(core.iterate.call_count,1)
            saved=json.loads((root/'cases'/case['case_id']/'result.json').read_bytes())
            self.assertEqual(saved['status'],'ITERATION_CAP');self.assertEqual(saved['scientific_attempts'],1)
            self.assertEqual(saved['frame'],998);self.assertFalse(saved['reference_read_by_candidate'])

    def test_no_production_outputs_and_exclusive_preparer(self):
        for n in ('plan.json','audit-inputs.json','cases','batch-v1'):self.assertFalse((p.HERE/n).exists())
        with tempfile.TemporaryDirectory() as t,mock.patch.object(p,'HERE',Path(t)):
            (Path(t)/'plan.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Fresh production'):p.prepare()

    def test_batch_keeps_caps_and_never_retries(self):
        text=(p.HERE/'run_batch.py').read_text()
        self.assertEqual(text.count('local.main()'),1)
        self.assertIn("max_scientific_attempts=12",text)
        self.assertIn("'--limit','120'",text)
        self.assertIn("started<=1320",text);self.assertIn("started<=1440",text)
        self.assertNotIn("rc.need(cap['passed']",text)
        self.assertIn("cap['known_terminated'] and cap['failure'] is None",text)


if __name__=='__main__':unittest.main(verbosity=2)
