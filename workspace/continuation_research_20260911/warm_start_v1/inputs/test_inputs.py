"""Tiny synthetic references/custody and exact source reuse; no temporal arrays."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import generate_window as g
import reference_math as ref

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[2]/'continuation_research_20260910/r1_1000_qeq_v1/reference/generate_reference.py'


def tiny():
    H=sparse.csr_matrix(np.array([[4.,-1.,0.],[-1.,5.,-.5],[0.,-.5,6.]],dtype=np.float64))
    raw=np.zeros((3,13),dtype=np.float64);raw[:,0]=[1.,2.,4.];raw[:,1]=H.diagonal()
    raw[:,2]=1.;raw[:,6]=-raw[:,0];raw[:,7]=-1.
    return H,raw


def fake_window(root):
    root.mkdir();(root.parent/'launch-v1').mkdir()
    frames=[dict(timestep=s,status='PASS_SOURCE_FRAME',failed_gates=[],
                 validation_sha256='1'*64,source_nnz=7) for s in g.STEPS]
    result=dict(status='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES',frames=frames,
        confirmed_completed_validator_H_applications=100,potential_unconfirmed_H_applications=0,
        reference_solves=0,source_or_candidate_runs=0)
    outer=dict(passed=True,known_terminated=True,processes=1,returncode=0,failure=None,
               cpu_seconds=1.,wall_seconds=1.)
    g.save(root/'result.json',result);g.save(root.parent/'launch-v1/result.json',outer)
    return result,outer


class Tests(unittest.TestCase):
    def test_exact_math_and_guard_reuse(self):
        old=OLD.read_text();new=(HERE/'reference_math.py').read_text()
        tree_old=ast.parse(old);tree_new=ast.parse(new)
        funcs_old={x.name:x for x in tree_old.body if isinstance(x,ast.FunctionDef)}
        funcs_new={x.name:x for x in tree_new.body if isinstance(x,ast.FunctionDef)}
        self.assertEqual(set(funcs_new),{'require','p64','represented_inputs','reference_metrics','compute_reference'})
        for name,node in funcs_new.items():
            self.assertEqual(ast.dump(node),ast.dump(funcs_old[name]))
            self.assertEqual(ast.get_source_segment(new,node),ast.get_source_segment(old,funcs_old[name]))
        self.assertEqual(g.sha(HERE/'reference_math.py'),g.MATH_SHA)
        for name,value in (('AUX_RTOL',1e-11),('ETA_LIMIT',1e-11),('NEUTRAL_LIMIT',1e-10),('CROSS_Q_SCALE',1e-10)):
            self.assertEqual(getattr(ref,name),value)
        original=ast.parse((HERE.parents[1]/'temporal_source_v1/validation_v2/qualify_window.py').read_text())
        current=ast.parse((HERE/'generate_window.py').read_text())
        a={x.name:x for x in original.body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
        b={x.name:x for x in current.body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
        for name in ('regular','output_bytes','rss_bytes','Guard'):self.assertEqual(ast.dump(a[name]),ast.dump(b[name]))

    def test_tiny_reference_equations_counts_and_corruption(self):
        H,raw=tiny();h,inputs,quant=ref.represented_inputs(H,raw,expected_n=3)
        counter={};arrays,metrics,gates=ref.compute_reference(h,inputs['chi'],counts=counter)
        self.assertTrue(all(gates.values()))
        self.assertFalse(quant['H64_charge_reference_computed'])
        self.assertEqual(counter,dict(factorizations_started=2,factorizations_completed=2,
            solve_calls_started=2,solve_calls_completed=2,scalar_rhs_solutions_completed=3,
            validation_scalar_H_applications=4))
        for key in ('aux_s','q_aux','q_kkt','lambda_kkt'):
            bad={k:v.copy() for k,v in arrays.items()};bad[key]+=1e-3
            _,invalid=ref.reference_metrics(h,inputs['chi'],bad)
            self.assertFalse(all(invalid.values()),key)
        np.testing.assert_array_equal(inputs['B'],(1/H.diagonal()).astype(np.float32))
        np.testing.assert_array_equal(inputs['w'],inputs['B'])

    def test_cast_preserves_coordinates_and_invalid_inputs_fail(self):
        H,raw=tiny();h,inputs,_=ref.represented_inputs(H,raw,3)
        np.testing.assert_array_equal(h.data,H.data.astype(np.float32))
        np.testing.assert_array_equal(h.indices,H.indices)
        np.testing.assert_array_equal(h.indptr,H.indptr)
        self.assertEqual(set(inputs),{'chi','B','w'})
        for modify in (lambda A,v:v.__setitem__((0,7),1.),
                       lambda A,v:v.__setitem__((0,0),np.nan),
                       lambda A,v:A.data.__setitem__(0,-1.)):
            A=H.copy();v=raw.copy();modify(A,v)
            with self.assertRaises(ValueError):ref.represented_inputs(A,v,3)

    def test_reference_failure_counts_preserved_no_retry(self):
        H,raw=tiny();h,inputs,_=ref.represented_inputs(H,raw,3)
        counts={};state={}
        with patch.object(ref,'splu',side_effect=RuntimeError('synthetic factor failure')) as lu:
            with self.assertRaises(RuntimeError):ref.compute_reference(h,inputs['chi'],state,counts)
            self.assertEqual(lu.call_count,1)
        self.assertEqual(counts['factorizations_started'],1)
        self.assertEqual(counts['factorizations_completed'],0)
        self.assertEqual(counts['scalar_rhs_solutions_completed'],0)

    def test_whole_source_identity_scope_and_resources(self):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            root=Path(td)/'evidence';result,outer=fake_window(root)
            rpin=g.sha(root/'result.json');opin=g.sha(root.parent/'launch-v1/result.json')
            self.assertEqual(g.authenticate_window(root,rpin,opin),result)
            with self.assertRaises(ValueError):g.authenticate_window(root,'0'*64,opin)
            for mutate in (lambda r:r.update(status='FAIL'),lambda r:r['frames'].pop(),
                           lambda r:r.update(reference_solves=1),lambda r:r['frames'][3].update(status='FAIL')):
                r=copy.deepcopy(result);mutate(r);(root/'result.json').write_text(json.dumps(r))
                with self.assertRaises(ValueError):g.authenticate_window(root,g.sha(root/'result.json'),opin)
            (root/'result.json').write_text(json.dumps(result))
            outer['known_terminated']=False;(root.parent/'launch-v1/result.json').write_text(json.dumps(outer))
            with self.assertRaises(ValueError):g.authenticate_window(root,g.sha(root/'result.json'),g.sha(root.parent/'launch-v1/result.json'))

    def test_frame_manifest_closure_and_failed_source(self):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            root=Path(td);folder=root/'frame-997';folder.mkdir()
            for name in g.SOURCE_FILES:(folder/name).write_bytes(b'synthetic only')
            report=dict(status='PASS_SOURCE_FRAME',failed_gates=[],timestep=997,
                source_metadata=dict(timestep='997'),gates={'x':True},
                outputs={name:g.identity(folder/name) for name in g.SOURCE_FILES})
            g.save(folder/'validation.json',report)
            summary=dict(timestep=997,validation_sha256=g.sha(folder/'validation.json'))
            g.authenticate_frame(root,summary)
            report['gates']['x']=1;(folder/'validation.json').write_text(json.dumps(report))
            summary['validation_sha256']=g.sha(folder/'validation.json')
            with self.assertRaises(ValueError):g.authenticate_frame(root,summary)
            sol=root/'solver';sol.mkdir()
            H,raw=tiny();h,inputs,_=ref.represented_inputs(H,raw,3)
            with (sol/'h32_csr.npz').open('xb') as stream:sparse.save_npz(stream,h)
            g.write_npz(sol/'solver-inputs.npz',inputs)
            manifest=g.solver_manifest(997,h,sol)
            self.assertEqual(set(manifest),{'schema','case_id','files','n','nnz','vector_names','vector_dtype'})
            self.assertEqual(manifest['case_id'],'R1_997')
            self.assertEqual(manifest['schema'],'temporal-fp32-solver-only-v1')
            with np.load(sol/'solver-inputs.npz',allow_pickle=False) as z:self.assertEqual(set(z.files),{'chi','B','w'})
            (sol/'qref.npz').write_bytes(b'forbidden extra')
            with self.assertRaises(ValueError):g.solver_manifest(997,h,sol)

    def test_failure_preserved_before_any_source_array_load(self):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            root=Path(td);out=root/'result'
            guard=g.Guard(out,540,wall=lambda:0.,cpu=lambda:0.,rss=lambda:0,size=lambda p:0,origin=0.)
            with (patch.object(g,'authenticate_frame',side_effect=ValueError('synthetic source failure')),
                  patch.object(sparse,'load_npz',side_effect=AssertionError('must not load'))):
                result,types=g.process_frame(root,dict(timestep=997,validation_sha256='0'*64),out,guard)
            self.assertEqual(result['status'],'FAIL_REPRESENTED_H32_REFERENCE')
            self.assertEqual(result['counts'],{})
            self.assertIsNone(types)
            self.assertTrue((out/'result.json').is_file())
            self.assertFalse((out/'solver-only/manifest.json').exists())

    def test_resource_and_no_clobber(self):
        for change in (dict(wall=lambda:540.),dict(cpu=lambda:540.),
                       dict(rss=lambda:g.RSS_CAP+1),dict(size=lambda p:g.OUTPUT_CAP+1)):
            kwargs=dict(wall=lambda:0.,cpu=lambda:0.,rss=lambda:0,size=lambda p:0,origin=0.);kwargs.update(change)
            with self.assertRaises(TimeoutError):g.Guard(HERE,540,**kwargs).check()
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            p=Path(td)/'result.json';g.save(p,{'x':1})
            with self.assertRaises(FileExistsError):g.save(p,{'x':2})
            self.assertNotIn(b'\r',p.read_bytes())


if __name__=='__main__':unittest.main()
