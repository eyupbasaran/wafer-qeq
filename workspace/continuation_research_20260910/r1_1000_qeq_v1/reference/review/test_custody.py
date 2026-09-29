"""Complete three-atom fake reference custody; no source reads or solves."""
import time
START=time.perf_counter()
import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import audit_reference as a
import check_equations as c
from test_equations import fixture


def write_json(path,obj):
    with path.open('x') as f:json.dump(obj,f,indent=2);f.write('\n')


def prepare_fake(root,change=None):
    source=root/'source';source.mkdir();output=root/'output';output.mkdir()
    (output/'solver-only').mkdir();(output/'reference').mkdir()
    here=root/'code'/'review';here.mkdir(parents=True)
    (here.parent/'generate_reference.py').write_bytes(b'fake pinned generator')
    plan=root/'REFERENCE_PLAN.md';plan.write_bytes(b'fake prospective plan')
    h64,chi64,h32,solver,ref=fixture()
    raw=np.zeros((3,13),dtype=np.float64);raw[:,0]=chi64;raw[:,1]=h64.diagonal();raw[:,2]=1.
    raw[:,6]=-chi64;raw[:,7]=-1.
    source_arrays=dict(atom_ids=np.arange(1,4,dtype=np.int64),atom_types=np.array([1,2,2],dtype=np.int64),
        raw_atom_values=raw,cell=np.eye(3)*30.,box_origin=np.zeros(3),periodic=np.ones(3,dtype=np.int64),
        edge_rows=np.empty((0,2),dtype=np.int64),edge_displacements=np.empty((0,3)),edge_values=np.empty(0),
        t_wafer_start=np.zeros(3),t_wafer_final=np.zeros(3))
    sparse.save_npz(source/'source_hessian_csr.npz',h64)
    np.savez(source/'source_vectors.npz',**source_arrays)
    (source/'raw.txt').write_bytes(b'fake raw source for hash custody')
    validation=dict(schema='r1-1000-sparse-source-qualification-v1',case_id='R1_1000',status='PASS_SOURCE_FRAME',
        failed_gates=[],gates={'fixed_gate':True},geometry_provenance=a.SOURCE_PINS,
        raw_atom_value_columns='chi eta gamma x y z b_s b_t s0 t0 s t charge'.split(),
        outputs={name:a.identity(source/name) for name in a.SOURCE_OUTPUTS},
        inputs={'export':dict(path=str(source/'raw.txt'),**a.identity(source/'raw.txt'))},source_metadata={'synthetic':True})
    write_json(source/'validation.json',validation)
    sparse.save_npz(output/'solver-only/h32_csr.npz',h32)
    np.savez(output/'solver-only/solver-inputs.npz',**solver)
    manifest=dict(schema='r1-1000-fp32-solver-only-v1',case_id='R1_1000',
        files={name:a.identity(output/'solver-only'/name)['sha256'] for name in ('h32_csr.npz','solver-inputs.npz')},
        n=3,nnz=3,vector_names=['chi','B','w'],vector_dtype='float32')
    write_json(output/'solver-only/manifest.json',manifest)
    np.savez(output/'reference/reference-vectors.npz',**ref)
    eq=c.saved_equations(h32,solver['chi'],ref)
    metrics=dict(auxiliary_relative_residuals=[eq['auxiliary_s_relative'],eq['auxiliary_t_relative']],
        true_projected_eta_aux=eq['quality']['q_aux']['projected_eta'],true_projected_eta_kkt=eq['quality']['q_kkt']['projected_eta'],
        charge_sum_aux_abs=abs(eq['quality']['q_aux']['charge_sum']),charge_sum_kkt_abs=abs(eq['quality']['q_kkt']['charge_sum']),
        q_aux_kkt_max_abs=eq['cross_charge_max_abs'],q_aux_kkt_limit=1e-10*eq['cross_charge_scale'],
        kkt_equation_linf=eq['kkt_equation_linf'],kkt_full_relative_l2=eq['kkt_equation_relative'],
        lambda_plus_u_abs=abs(eq['lambda_difference']),canonical_projected_rhs_l2=eq['canonical_projected_rhs_l2'])
    record=dict(schema='r1-1000-represented-h32-reference-v1',case_id='R1_1000',status='PASS_REPRESENTED_H32_REFERENCE',
        failed_gates=[],gates={name:True for name in a.GATES},script_sha256=a.identity(here.parent/'generate_reference.py')['sha256'],
        plan_sha256=a.identity(plan)['sha256'],source_validation_sha256=a.identity(source/'validation.json')['sha256'],
        source_validation_path=str(source/'validation.json'),source_outputs=validation['outputs'],
        source_metadata=validation['source_metadata'],counts=a.COUNTS,thresholds=a.THRESHOLDS,
        scope='fake reference scope',numpy_version=np.__version__,scipy_version='fake',metrics=metrics,
        geometry=dict(n=3,nnz=3,maximum_row_nnz=1),quantization=dict(coordinate_pattern_exact=True,
            coefficient_max_abs=0.,coefficient_frobenius=0.,coefficient_operator_inf=0.,chi_max_abs=0.,
            stored_zero_coefficients_after_cast=0,H64_charge_reference_computed=False),
        resources=dict(active_wall_seconds=.1,process_cpu_seconds=.1,budget_seconds=120.,parent_hard_process_bound_required=True))
    intent={k:record[k] for k in ('schema','case_id','script_sha256','source_validation_sha256','plan_sha256',
                                'thresholds','scope','numpy_version','scipy_version')}
    intent['status']='FAIL_REPRESENTED_H32_REFERENCE';write_json(output/'intent.json',intent)
    if change:change(record,output)
    record['outputs']={name:a.identity(output/name) for name in a.OUTPUTS}
    write_json(output/'result.json',record)
    args=argparse.Namespace(result=output/'result.json',result_sha256=a.identity(output/'result.json')['sha256'],
        source_validation=source/'validation.json',validation_sha256=a.identity(source/'validation.json')['sha256'],
        plan=plan,plan_sha256=a.identity(plan)['sha256'],generator_sha256=a.identity(here.parent/'generate_reference.py')['sha256'])
    return args,here


class Tests(unittest.TestCase):
    def checked(self,change=None):
        with tempfile.TemporaryDirectory() as temporary:
            args,here=prepare_fake(Path(temporary),change)
            with patch.object(a,'HERE',here),patch.object(a,'N',3):return a.audit(args)

    def test_complete_saved_reference_pipeline(self):
        result=self.checked()
        self.assertEqual(result['status'],'PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE')
        self.assertEqual(result['audit_H32_products'],4)
        self.assertTrue(result['solver_only_isolation_passed'])

    def test_counts_failure_and_output_leaks(self):
        for change in [lambda r,o:r.update(counts=dict(a.COUNTS,factorizations_completed=1)),
                       lambda r,o:r.update(gates={'neutrality_aux':True}),
                       lambda r,o:r.update(status='FAIL_REPRESENTED_H32_REFERENCE'),
                       lambda r,o:(o/'solver-only/reference-leak.txt').write_bytes(b'forbidden'),
                       lambda r,o:(o/'reference/partial-reference-vectors.npz').write_bytes(b'partial'),
                       lambda r,o:r['metrics'].update(kkt_full_relative_l2=1.),
                       lambda r,o:r['resources'].update(active_wall_seconds=121.)]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.checked(change)

    def test_solver_archive_reference_array_leak(self):
        def leak(record,out):
            path=out/'solver-only/solver-inputs.npz'
            with np.load(path) as z:arrays={k:z[k] for k in z.files}
            arrays['q_reference']=np.zeros(3,dtype=np.float32)
            with path.open('wb') as f:np.savez(f,**arrays)
            mp=out/'solver-only/manifest.json';m=json.loads(mp.read_text());m['files']['solver-inputs.npz']=a.identity(path)['sha256']
            mp.write_text(json.dumps(m))
        with self.assertRaises(ValueError):self.checked(leak)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),actual_source_reads=0,actual_reference_checks=0,
        factorizations=0,rhs_solves=0,active_wall_seconds=time.perf_counter()-START,
        process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
