"""Read-only/in-memory candidate preparation tests; never generates candidate-v1."""
import ast
import json
import unittest
from unittest.mock import patch
import prepare as p


class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.source,cls.fragment,cls.review,cls.extras=p.reviewed()
        cls.tests=json.dumps(dict(passed=True,known_terminated=True,returncode=0,failure=None)).encode()
        cls.record=p.manifest(cls.parent,cls.source,cls.fragment,cls.review,cls.extras,cls.tests)

    def test_complete_parent_closed_and_one_source_changed(self):
        self.assertEqual(len(self.source),1004)
        self.assertEqual({n for n in self.source if p.ident(self.source[n])!=self.parent['sources'][n]},{'kernel.csl'})
        self.assertEqual(self.record['unchanged_source_file_count'],1003)
        self.assertEqual(self.record['source_parent_sources'],self.parent['sources'])
        self.assertEqual(self.record['source_parent_manifest_sha256'],p.PARENT_SHA)
        self.assertFalse((p.HERE/'candidate-v1').exists())

    def test_original_ABI_geometry_matrix_and_acceptance_policies_preserved(self):
        fields=('abi','abi_version','pilot_abi','geometry','parameters','initializer_manifest','matrix_array_archive',
            'source_inputs','source_matrix_sha256','permutation_sha256','exported_array_bytes','ordinary_mode',
            'epoch_range','maximum_completed_updates','maximum_H_calls','period','external_starts_max','matrix_h2d_operations',
            'initial_projection_passes','search_projection_passes','residual_projection_passes','checkpoint_projection_passes',
            'online_relative_residual','offline_relative_residual','offline_charge_max','neutrality','zero_rhs_checkpoint_H_calls',
            'terminal_reasons','terminal_vector_semantics','snapshot_semantics','timing_scope','full_solver_timing_scope')
        for name in fields:self.assertEqual(self.record[name],self.parent[name],name)
        self.assertEqual(len(self.record['abi']),19)
        self.assertEqual(self.record['online_relative_residual'],5e-7)
        self.assertEqual(self.record['offline_relative_residual'],1e-6)
        self.assertEqual(self.record['neutrality'],2**-24)

    def test_manifest_truthful_new_arithmetic_and_no_earned_claims(self):
        self.assertEqual(self.record['schema'],p.SCHEMA)
        self.assertEqual(self.record['status'],'PASS_LOCAL_SOURCE_GENERATION_ONLY')
        self.assertIn('naive Hp',self.record['arithmetic']);self.assertIn('Neumaier Hq',self.record['arithmetic'])
        self.assertIn('Exact mov32',self.record['gather'])
        self.assertEqual((self.record['logical_Hp_mode'],self.record['logical_Hq_mode'],self.record['physical_transport_mode']),(0,1,0))
        for name in p.CLAIMS:self.assertIs(self.record[name],False,name)
        self.assertTrue(self.record['compiled_memory_requires_independent_measurement'])
        self.assertTrue(self.record['parent_payload_floor_excludes_added_exact_gather_and_selective_state'])

    def test_every_extra_preserved_or_derived_and_math_only_comment_change(self):
        self.assertEqual(set(self.extras),{'initializer-manifest.json','matrix-arrays.npz','solver_math.csl',
            'changes-from-full-SUM.diff','selective-arithmetic.diff','parent-manifest.json',
            'source-review-manifest.json','exact-engine-review-manifest.json'})
        for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
            self.assertEqual(p.ident(self.extras[name]),self.parent[key])
        original=p.read(p.PARENT/'solver_math.csl')
        self.assertEqual(self.fragment,original.replace(p.derive.OLD_COMMENT.encode(),p.derive.NEW_COMMENT.encode()))
        self.assertEqual(self.record['solver_math'],p.ident(self.fragment))
        self.assertEqual(self.record['source_review_manifest_sha256'],p.REVIEW_SHA)

    def test_wrong_review_or_output_rejected_before_parent_reads_or_writes(self):
        with patch.object(p,'packet',side_effect=AssertionError('Must reject before preparation')):
            with self.assertRaises(ValueError):p.generate(p.HERE/'candidate-v1','0'*64)
            with self.assertRaises(ValueError):p.generate(p.HERE/'candidate-v2',p.REVIEW_SHA)
            with self.assertRaises(ValueError):p.generate(p.PARENT,p.REVIEW_SHA)

    def test_capture_failure_gate_rejects_before_source_reads(self):
        for change in (dict(passed=False),dict(known_terminated=False),dict(returncode=1),dict(failure='timeout')):
            test=json.loads(self.tests);test.update(change)
            with patch.object(p,'reviewed',side_effect=AssertionError('Must reject before source reads')):
                with self.assertRaises(ValueError):p.packet(json.dumps(test).encode())

    def test_parent_inventory_mismatch_rejected(self):
        # No synthetic tree is written. An empty census must fail the frozen 1004-file inventory.
        with patch.object(p.Path,'rglob',return_value=iter(())):
            with self.assertRaisesRegex(ValueError,'Closed source inventory'):
                p.source_tree(p.PARENT/'source',self.parent['sources'])

    def test_no_remote_or_science_entrypoints_and_exclusive_writes(self):
        text=p.read(p.HERE/'prepare.py').decode();tree=ast.parse(text)
        imports={alias.name for n in ast.walk(tree) if isinstance(n,ast.Import) for alias in n.names}
        self.assertFalse(imports&{'subprocess','paramiko','socket','cerebras','numpy','scipy'})
        for token in ('SdkRuntime','cslc','ssh.exe','rmtree','unlink('):self.assertNotIn(token,text)
        self.assertIn("path.open('xb')",text)
        self.assertIn('and not output.exists()',text)


if __name__=='__main__':unittest.main(verbosity=2)
