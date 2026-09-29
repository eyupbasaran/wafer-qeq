"""Metadata, exact original-input and toy terminal tests; no native calls."""
import ast,hashlib,importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import numpy as np
import derive as d
import contract as c
import driver,prepare_fixture,finalize,prepare_outer as p

def helper():
    path=d.CHO/'paired_auxiliary_source_v1/runtime_v1/test_runtime.py';raw=path.read_bytes()
    c.need(hashlib.sha256(raw).hexdigest()=='f068238aa025b4936840ecb56819471b5758bbd18a6b7fb0abf24276e4701957','Pinned unchanged synthetic session source')
    m=types.ModuleType('centered_synthetic_fixture');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def fake_build(root):
    root=Path(root);build=root/'build';build.mkdir()
    for i in range(35):(build/f'image{i}.elf').write_bytes(str(i).encode())
    meta={'params':{'nrows':'105','ncols':'105','pcols':'7','prows':'5','max_row_group_nnz':'196'},'colors':{}}
    (build/'out.json').write_text(json.dumps(meta))
    candidate=(d.HERE.parent/'candidate-v1/manifest.json').read_bytes();(root/'candidate-manifest.json').write_bytes(candidate);cm=json.loads(candidate)
    records={'operation.json':dict(status=driver.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,scientific_entrypoints=0,candidate_manifest_sha256=c.CANDIDATE_SHA),
        'memory.json':dict(stored_compute_images=35,max_low_memory_end=44000),
        'initialized-memory.json':dict(status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS',compute_images=35)}
    for name,val in records.items():(root/name).write_text(json.dumps(val))
    files={n:driver.file_id(root/n) for n in ('candidate-manifest.json',*records)}
    files.update({'source/'+n:v for n,v in cm['sources'].items()});files.update({'build/'+q.name:driver.file_id(q) for q in build.iterdir()})
    path=root/'retrieval-manifest.json';path.write_text(json.dumps(dict(returncode=0,files=files)))
    return build,root/'candidate-manifest.json',path,driver.file_id(path)['sha256']

class Tests(unittest.TestCase):
    def test_derivation_and_session_byte_identity(self):
        pin=json.loads((d.HERE/'derivation.json').read_bytes())['compile_deriver_sha256']
        for n,b in d.outputs().items():self.assertEqual((d.HERE/n).read_bytes(),b)
        fn=lambda raw:{n.name:ast.dump(n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
        before=fn(d.original('driver.py'));after=fn((d.HERE/'driver.py').read_bytes())
        self.assertEqual({n for n in before if before[n]!=after[n]},{'preflight'})
        self.assertEqual((d.HERE/'check_session.py').read_bytes(),d.original('check_session.py'))
    def test_original_inputs_and_complete_matrix_unchanged(self):
        a,provenance=prepare_fixture.source_arrays()
        old=c.arrays((d.OLD/'fixture-v1/driver-inputs.npz').read_bytes(),c.FIXTURE)
        for n in c.FIXTURE:np.testing.assert_array_equal(a[n],old[n])
        self.assertEqual(len(c.PLAN),32);self.assertEqual(c.H2D_WIRE_BYTES,840);self.assertEqual(c.TERMINAL['csr_values'][0],196)
        self.assertEqual(provenance['original_inputs']['sha256'],c.INPUT_SHA)
    def test_actual_centered_source_synthetic_compile_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=fake_build(tmp);self.assertTrue(driver.preflight(*args)['exact_compiled_inventory'])
            original=c.closed_json
            def altered(raw):
                obj=original(raw)
                if set(obj)=={'params','colors'}:obj['params']['extra']='1'
                return obj
            with mock.patch.object(c,'closed_json',side_effect=altered):
                with self.assertRaisesRegex(ValueError,'compiled geometry'):driver.preflight(*args)
    def test_toy_session_endpoint_and_limits(self):
        m=helper();fixture,term,problem=m.toy();sdk=m.Fake(fixture,term)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);proof=m.provenance(fixture);r=driver.run_session('mock-build',fixture,out,proof,sdk.loader);driver.write_json(out/'result.json',r)
            audit=finalize.audit_saved_output(out,{k:r['capture'][k] for k in ('bytes','sha256')},fixture,proof,problem)
            self.assertTrue(audit['native_endpoint_candidate_pending_custody']);self.assertTrue(audit['original_problem_endpoint_gates_unchanged'])
            self.assertFalse(audit['native_center_cache_exported']);self.assertFalse(audit['native_centering_trajectory_replayed']);self.assertFalse(audit['native_execution_proven'])
            self.assertEqual(r['counters']['d2h_calls'],32)
    def test_future_receipt_required_and_no_prepare(self):
        self.assertFalse(p.OUT.exists())
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('Actual future centered compile required')):
            with self.assertRaisesRegex(ValueError,'future centered'):p.prepare('a'*64,1200,'b'*64)
        self.assertFalse(p.OUT.exists())
        self.assertIn("'nrows': '105', 'ncols': '105', 'pcols': '7', 'prows': '5', 'max_row_group_nnz': '196'",Path(p.__file__).read_text())
    def test_root_audit_reused_exactly(self):
        module=prepare_fixture.load_auditor();self.assertEqual(Path(module.__file__).resolve(),(d.CHO/'paired_auxiliary_source_v1/audit_terminal.py').resolve())
        self.assertEqual(c.AUDITOR_SHA,'8e722af88e99d3076e1cd9864fd68f495b5eb5536d2683e9dea2e3e1c65a2df9')
    def test_actual_B_compile_and_static_gate(self):
        proof=p.compile_gate(d.COMPILE_RECEIPT)
        self.assertTrue(proof['static_helper_outline_eligibility']['static_gate_passed'])
        self.assertTrue(proof['component_qualification']['compiler_succeeded'])
        self.assertEqual(driver.COMPILE_STATUS,'PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE')
        self.assertFalse(p.OUT.exists())
    def test_fixed_runtime_bound_rejects_other_values_before_preparation(self):
        for seconds in (0,1199,1201,5400):
            with self.assertRaisesRegex(ValueError,'Fixed1200'):p.prepare(d.COMPILE_RECEIPT,seconds,'0'*64)
        self.assertEqual(p.bounds(1200)['runtime_seconds'],1200)
        self.assertFalse(p.OUT.exists())
    def test_parent_accepted_uninstrumented_and_B_static_proof(self):
        records=d.admission()
        self.assertEqual(records['fixture_manifest_sha256'],
                         json.loads((d.OLD.parent/'runtime_control_v1/preparation.json').read_bytes())['fixture_manifest_sha256'])
        final=json.loads(d.FINAL.read_bytes());self.assertFalse(final['progress_instrumented'])
        static=json.loads(d.STATIC.read_bytes());self.assertTrue(static['preset_static_target_met'])
        self.assertEqual(static['saved_max_compute_text_bytes'],6300)
        self.assertFalse(static['native_solution_acceptance_proven'])
    def test_final_classification_still_requires_original_endpoint(self):
        import finalize_outer as outer
        m=helper();fixture,term,problem=m.toy();sdk=m.Fake(fixture,term)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);proof=m.provenance(fixture)
            r=driver.run_session('mock-build',fixture,out,proof,sdk.loader);driver.write_json(out/'result.json',r)
            local=finalize.audit_saved_output(out,{k:r['capture'][k] for k in ('bytes','sha256')},fixture,proof,problem)
            status,accepted=outer.classify(local)
            self.assertTrue(accepted);self.assertEqual(status,'PASS_NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_SOLVE')
            local['numerical']['endpoint']['endpoint_joint_pass']=False
            with self.assertRaises(ValueError):outer.classify(local)

if __name__=='__main__':unittest.main(verbosity=2)

