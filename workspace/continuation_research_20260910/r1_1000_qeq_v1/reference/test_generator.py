"""Tiny analytical/mocked reference qualification, no real source frame."""
from pathlib import Path
import contextlib
import io
import json
import tempfile
import unittest
from unittest import mock
import numpy as np
from scipy import sparse
import generate_reference as g


def toy():
    h = sparse.diags([1., 2., 4.], format='csr')
    raw = np.zeros((3, 13), dtype=np.float64)
    raw[:, 0] = [1., 2., 0.]
    raw[:, 1] = [1., 2., 4.]
    raw[:, 6] = -raw[:, 0]
    raw[:, 7] = -1.
    return h, raw


class GeneratorTests(unittest.TestCase):
    def test_analytical_diagonal_references_and_counts(self):
        h,raw=toy();H,inputs,_=g.represented_inputs(h,raw,expected_n=3)
        counts={};state,metrics,gates=g.compute_reference(H,inputs['chi'],counts=counts)
        np.testing.assert_allclose(state['aux_s'],[-1.,-1.,0.],rtol=0,atol=1e-15)
        np.testing.assert_allclose(state['aux_t'],[-1.,-.5,-.25],rtol=0,atol=1e-15)
        np.testing.assert_allclose(state['q_aux'],np.array([1.,-3.,2.])/7,rtol=0,atol=1e-15)
        np.testing.assert_allclose(state['q_kkt'],np.array([1.,-3.,2.])/7,rtol=0,atol=1e-15)
        self.assertAlmostEqual(float(state['u_aux']),8/7)
        self.assertAlmostEqual(float(state['lambda_kkt']),-8/7)
        self.assertTrue(all(gates.values()))
        self.assertEqual(counts,dict(factorizations_started=2,factorizations_completed=2,
                                    solve_calls_started=2,solve_calls_completed=2,
                                    scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4))

    def test_cast_and_jacobi_have_exact_frozen_semantics(self):
        h,raw=toy();h.data[:]=[1.1,2.3,4.7];raw[:,0]=[.1,.2,.7];raw[:,6]=-raw[:,0]
        H,a,quant=g.represented_inputs(h,raw,expected_n=3)
        np.testing.assert_array_equal(H.data.view(np.uint32),h.data.astype(np.float32).view(np.uint32))
        np.testing.assert_array_equal(a['chi'].view(np.uint32),raw[:,0].astype(np.float32).view(np.uint32))
        expected=(1./H.diagonal().astype(np.float64)).astype(np.float32)
        np.testing.assert_array_equal(a['B'].view(np.uint32),expected.view(np.uint32))
        np.testing.assert_array_equal(a['B'],a['w'])
        self.assertEqual(set(a),{'chi','B','w'})
        self.assertFalse(quant['H64_charge_reference_computed'])

    def test_source_sign_dtype_and_symmetry_guards(self):
        h,raw=toy()
        with self.assertRaises(ValueError):g.represented_inputs(h,raw.astype(np.float32),expected_n=3)
        wrong=raw.copy();wrong[:,7]=1.
        with self.assertRaises(ValueError):g.represented_inputs(h,wrong,expected_n=3)
        h=h+sparse.csr_matrix(([.1],([0],[1])),shape=(3,3))
        with self.assertRaises(ValueError):g.represented_inputs(h,raw,expected_n=3)

    def test_perturbed_saved_charge_fails_frozen_gates(self):
        h,raw=toy();H,a,_=g.represented_inputs(h,raw,expected_n=3)
        state,_,_=g.compute_reference(H,a['chi'])
        wrong={k:v.copy() for k,v in state.items()};wrong['q_aux']+=np.array([1e-5,-1e-5,0.])
        metrics,gates=g.reference_metrics(H,a['chi'],wrong)
        self.assertFalse(gates['auxiliary_kkt_charge_agreement'])
        self.assertFalse(gates['true_projected_stationarity_aux'])
        self.assertGreater(metrics['q_aux_kkt_max_abs'],1e-10)

    def test_second_factorization_failure_retains_auxiliary_state(self):
        h,raw=toy();H,a,_=g.represented_inputs(h,raw,expected_n=3)
        original=g.splu;calls=[]
        def wrapped(matrix):
            calls.append(matrix.shape)
            if len(calls)==2:raise RuntimeError('synthetic second factorization failure')
            return original(matrix)
        state={};counts={}
        with mock.patch.object(g,'splu',side_effect=wrapped):
            with self.assertRaises(RuntimeError):g.compute_reference(H,a['chi'],state=state,counts=counts)
        self.assertEqual(calls,[(3,3),(4,4)])
        self.assertEqual(set(state),{'aux_s','aux_t','u_aux','q_aux'})
        self.assertEqual(counts['factorizations_started'],2)
        self.assertEqual(counts['factorizations_completed'],1)
        self.assertEqual(counts['scalar_rhs_solutions_completed'],2)
        self.assertEqual(counts['validation_scalar_H_applications'],0)

    def test_wrong_saved_lambda_fails_full_kkt_consistency(self):
        h,raw=toy();H,a,_=g.represented_inputs(h,raw,expected_n=3)
        state,_,_=g.compute_reference(H,a['chi'])
        wrong={k:v.copy() for k,v in state.items()}
        wrong['lambda_kkt']=wrong['lambda_kkt']+np.float64(1e-5)
        metrics,gates=g.reference_metrics(H,a['chi'],wrong)
        self.assertTrue(gates['true_projected_stationarity_kkt'])
        self.assertTrue(gates['auxiliary_kkt_charge_agreement'])
        self.assertFalse(gates['saved_kkt_full_relative_residual'])
        self.assertGreater(metrics['kkt_full_relative_l2'],1e-11)

    def test_validation_pin_output_mutation_and_failed_gate_rejection(self):
        d=Path(tempfile.mkdtemp(prefix='source-contract-',dir=Path(__file__).parent))
        for i,name in enumerate(g.SOURCE_FILES):(d/name).write_bytes(bytes([i+1]))
        record={'schema':'r1-1000-sparse-source-qualification-v1','case_id':'R1_1000',
                'status':'PASS_SOURCE_FRAME','gates':{'tiny':True},'failed_gates':[],
                'outputs':{name:g.identity(d/name) for name in g.SOURCE_FILES}}
        path=d/'validation.json';g.write_json(path,record)
        g.authenticate_validation(path,g.sha(path))
        with self.assertRaises(ValueError):g.authenticate_validation(path,'a'*64)
        (d/g.SOURCE_FILES[0]).write_bytes(b'changed')
        with self.assertRaises(ValueError):g.authenticate_validation(path,g.sha(path))
        record['gates']['tiny']=False
        path2=d/'bad-validation.json';g.write_json(path2,record)
        with self.assertRaises(ValueError):g.authenticate_validation(path2,g.sha(path2))

    def test_main_no_clobber_and_preflight_failure_never_solves(self):
        d=Path(tempfile.mkdtemp(prefix='main-contract-',dir=Path(__file__).parent))
        args=['--source-validation','absent','--validation-sha256','a'*64,
              '--plan','absent','--plan-sha256','b'*64,'--output',str(d)]
        with self.assertRaises(FileExistsError):g.main(args)
        args[-1]=str(d/'fresh-failure')
        with contextlib.redirect_stdout(io.StringIO()),mock.patch.object(g,'splu') as solve:
            self.assertEqual(g.main(args),2)
            solve.assert_not_called()
        result=json.loads((d/'fresh-failure/result.json').read_text())
        self.assertEqual(result['status'],'FAIL_REPRESENTED_H32_REFERENCE')
        self.assertEqual(result['counts'],{})
        self.assertEqual(result['outputs'],{})

    def test_successful_tiny_main_isolated_inventory(self):
        d=Path(tempfile.mkdtemp(prefix='tiny-reference-',dir=Path(__file__).parent))
        h,raw=toy();sparse.save_npz(d/'source_hessian_csr.npz',h)
        g.write_npz(d/'source_vectors.npz',{'raw_atom_values':raw})
        source={'schema':'r1-1000-sparse-source-qualification-v1','case_id':'R1_1000',
                'status':'PASS_SOURCE_FRAME','gates':{'tiny':True},'failed_gates':[],
                'source_metadata':{'scope':'synthetic3only'},
                'outputs':{name:g.identity(d/name) for name in g.SOURCE_FILES}}
        g.write_json(d/'validation.json',source)
        (d/'plan.md').write_text('synthetic test only',encoding='utf-8')
        original=g.represented_inputs
        with mock.patch.object(g,'represented_inputs',side_effect=lambda H,v:original(H,v,expected_n=3)),contextlib.redirect_stdout(io.StringIO()):
            code=g.main(['--source-validation',str(d/'validation.json'),'--validation-sha256',g.sha(d/'validation.json'),
                         '--plan',str(d/'plan.md'),'--plan-sha256',g.sha(d/'plan.md'),'--output',str(d/'output')])
        self.assertEqual(code,0)
        out=d/'output';result=json.loads((out/'result.json').read_text())
        self.assertEqual(result['status'],'PASS_REPRESENTED_H32_REFERENCE')
        self.assertEqual(set(result['outputs']),{'solver-only/h32_csr.npz','solver-only/solver-inputs.npz',
                                                'solver-only/manifest.json','reference/reference-vectors.npz'})
        with np.load(out/'solver-only/solver-inputs.npz',allow_pickle=False) as z:
            self.assertEqual(set(z.files),{'chi','B','w'})
            self.assertTrue(all(z[k].dtype==np.float32 for k in z.files))
        manifest=json.loads((out/'solver-only/manifest.json').read_text())
        self.assertEqual(set(manifest['files']),set(g.SOLVER_FILES))
        self.assertNotIn('reference',json.dumps(manifest).lower())


if __name__=='__main__':unittest.main(verbosity=2)
