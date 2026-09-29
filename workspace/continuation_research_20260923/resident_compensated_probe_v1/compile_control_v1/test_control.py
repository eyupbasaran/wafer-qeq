"""Inherited custody regressions plus resident ABI4 source binding tests; offline."""
import copy
import hashlib
import importlib.util
import json
import unittest
import control as c
import derive

parent_path=derive.BASE/'test_control.py'
assert hashlib.sha256(parent_path.read_bytes()).hexdigest()=='37dc9d8f160f392044f9f2ec2a3df71c5ac93fd058794370a9510f97ac3ed17b'
spec=importlib.util.spec_from_file_location('repeat_compile_test_parent',parent_path)
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
p.PASS='PASS_COMPILED_RESIDENT_COMPENSATED_PROBE'
p.STAGES=('FAIL_PREFLIGHT','FAIL_COMPILE','FAIL_MEMORY','FAIL_INITIALIZERS','FAIL_POSTCOMPILE',p.PASS)
# The inherited example's default is bound at definition time.
original_example=p.example
p.example=lambda stage=p.PASS: original_example(stage)

class Controls(p.Controls):
    def records(self):
        return (json.loads((c.CANDIDATE/'candidate-v2/manifest.json').read_bytes()),
                json.loads((c.COMPENSATED/'candidate-v1/manifest.json').read_bytes()),
                json.loads((c.ORIGINAL/'initializer-manifest.json').read_bytes()))

    def test_actual_package_pair_and_original_inventories(self):
        paths=c.package_paths();cm,ref,im=self.records()
        for verifier in (c.verify_pair,c.r.verify_pair):verifier(cm,ref,im)
        self.assertEqual(sum(n.startswith('source/') for n in paths),1009)
        self.assertEqual(sum(n.startswith('source/matrix/') for n in paths),1000)
        self.assertEqual({n for n in cm['sources'] if cm['sources'][n]!=ref['sources'][n]},
                         {'layout.csl','kernel.csl'})
        self.assertEqual(cm['original_sources'],im['sources'])
        self.assertFalse(any('expected' in n or 'outputs.npz' in n or 'driver.py' in n for n in paths))
        self.assertLess(sum(x.stat().st_size for x in paths.values()),64*1024**2)

    def test_pair_rejects_extra_changes_or_misbound_reference(self):
        cm,ref,im=self.records()
        for name in ('matrix/pe_0000.csl','hypersparse_spmv/pe.csl','hypersparse_spmv/layout.csl'):
            altered=copy.deepcopy(cm);altered['sources'][name]['sha256']='a'*64
            for verifier in (c.verify_pair,c.r.verify_pair):
                with self.assertRaises(ValueError):verifier(altered,ref,im)
        altered=copy.deepcopy(cm);altered['parent_manifest_sha256']='a'*64
        with self.assertRaises(ValueError):c.verify_pair(altered,ref,im)

    def test_sequence_and_arithmetic_lineage_are_fixed(self):
        cm,ref,im=self.records()
        for change in ({'logical_H_sequence':[]},{'physical_H_sequence':[0,1,0]},
            {'max_h_epochs':4},{'external_starts_max':True},{'abi_version':3},
            {'forced_checkpoint_update':2},{'captured_snapshot_words':12},
            {'declared_pilot_total_excluding_pointers_DSD_code_alignment_stack':400},
            {'capture_arithmetic_added':True},{'full_solver_qualified':True},
            {'native_compensated_operator_byte_identical':False},
            {'routes_ownership_and_allreduce_byte_identical':False},
            {'checkpoint_residual_must_use_actual_Hq':False},
            {'all1000_matrix_initializers_byte_identical':False}):
            altered=copy.deepcopy(cm);altered.update(change)
            for verifier in (c.verify_pair,c.r.verify_pair):
                with self.assertRaises(ValueError):verifier(altered,ref,im)
        self.assertEqual(c.PRIOR_JOB,'qeq-matched-ordinary-checkpoint55-runtime-v1-20260923')
        self.assertEqual(c.CANDIDATE_SHA,derive.NEW)

    def test_source_qualification_covers_both_frozen_versions(self):
        paths=c.qualification_paths()
        self.assertEqual(paths['candidate-snapshot-tests'],c.CANDIDATE/'snapshot-tests-v1/result.json')
        self.assertEqual(paths['candidate-snapshot-capture'],c.CANDIDATE/'snapshot-generation-v1/result.json')
        self.assertEqual(paths['candidate-derivation-capture'],c.CANDIDATE/'generation-v1/result.json')
        text=(c.HERE/'control.py').read_text()
        self.assertIn("'candidate-snapshot-tests','candidate-snapshot-capture')",text)

if __name__=='__main__':unittest.main(verbosity=2)
