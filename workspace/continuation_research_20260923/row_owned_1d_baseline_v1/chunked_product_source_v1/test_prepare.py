"""Read-only and in-memory tests; never generates the complete candidate."""
import ast
import json
import unittest
from unittest.mock import patch
import prepare as p


class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent, cls.source, cls.review, cls.extras, cls.reference = p.reviewed()
        cls.tests = json.dumps(dict(passed=True, known_terminated=True, returncode=0, failure=None)).encode()
        cls.record = p.manifest(cls.parent, cls.source, cls.review, cls.extras, cls.reference, cls.tests)

    def test_exact_closed_inventory_only_kernel_changes(self):
        self.assertEqual(len(self.source), 1004)
        self.assertEqual({n for n in self.source if p.ident(self.source[n]) != self.parent['sources'][n]}, {'kernel.csl'})
        self.assertEqual(self.record['source_parent_sources'], self.parent['sources'])
        self.assertEqual(self.record['source_parent_manifest_sha256'], p.PARENT_SHA)
        self.assertFalse((p.HERE/'candidate-v1').exists())

    def test_matrix_artifacts_and_ABI_unchanged(self):
        for name in ('abi', 'geometry', 'parameters', 'initializer_manifest', 'matrix_array_archive',
                     'source_inputs', 'source_matrix_sha256', 'permutation_sha256', 'exported_array_bytes',
                     'epoch', 'ordinary_mode', 'external_starts_max', 'matrix_h2d_operations', 'timing_scope',
                     'gather', 'sdk_source_pins', 'full_solver_implemented'):
            self.assertEqual(self.record[name], self.parent[name], name)
        for name, key in [('initializer-manifest.json', 'initializer_manifest'), ('matrix-arrays.npz', 'matrix_array_archive')]:
            self.assertEqual(p.ident(self.extras[name]), self.parent[key])
        self.assertEqual(len(self.record['abi']), 12)

    def test_record_has_no_inherited_native_qualification(self):
        for name in p.CLAIMS:
            self.assertIs(self.record[name], False, name)
        self.assertEqual(self.record['product_chunk_words'], 64)
        self.assertEqual(self.record['declared_added_product_payload_bytes'], 256)
        self.assertEqual(self.record['source_payload_floor_bytes'], self.parent['source_payload_floor_bytes'] + 256)
        self.assertTrue(self.record['future_compile_receipt_required'])
        self.assertTrue(self.record['future_runtime_receipt_and_ack_required'])
        self.assertTrue(self.record['future_native_output_and_numerical_audit_required'])

    def test_exact_review_and_toy_source_bindings(self):
        self.assertEqual(self.record['source_review_manifest_sha256'], p.REVIEW_SHA)
        self.assertEqual(p.ident(self.source['kernel.csl'])['sha256'], p.KERNEL_SHA)
        self.assertEqual(p.derive.reverse(self.source['kernel.csl']), p.read(p.PARENT/'source/kernel.csl'))
        self.assertEqual(self.record['source_tests']['sha256'], p.SOURCE_CAPTURE_SHA)

    def test_historical_baseline_is_only_metadata_and_no_output_packet(self):
        self.assertEqual(self.reference['runtime_receipt_sha256'], p.BASELINE_RECEIPT)
        self.assertEqual(self.reference['final_audit_sha256'], p.BASELINE_FINAL)
        self.assertFalse(self.reference['raw_evidence_copied_to_candidate'])
        self.assertFalse(self.reference['expected_output_copied_to_source'])
        self.assertEqual(set(self.extras), {'initializer-manifest.json', 'matrix-arrays.npz', 'changes.diff',
                                           'parent-manifest.json', 'source-review-manifest.json'})
        self.assertNotIn(b'8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60', self.source['kernel.csl'])

    def test_wrong_review_and_output_fail_before_packet(self):
        with patch.object(p, 'packet', side_effect=AssertionError('Must reject before packet')):
            with self.assertRaises(ValueError): p.generate(p.HERE/'candidate-v1', '0'*64)
            with self.assertRaises(ValueError): p.generate(p.HERE/'candidate-v2', p.REVIEW_SHA)
            with self.assertRaises(ValueError): p.generate(p.PARENT, p.REVIEW_SHA)

    def test_failed_or_mistyped_capture_rejected_before_source_reads(self):
        for change in (dict(passed=False), dict(known_terminated=False), dict(returncode=1),
                       dict(returncode=False), dict(failure='timeout')):
            value=json.loads(self.tests); value.update(change)
            with patch.object(p, 'reviewed', side_effect=AssertionError('Must reject early')):
                with self.assertRaises(ValueError): p.packet(json.dumps(value).encode())

    def test_source_inventory_mismatch_fail_closed(self):
        with patch.object(p.Path, 'rglob', return_value=iter(())):
            with self.assertRaisesRegex(ValueError, 'Closed source inventory'):
                p.source_tree(p.PARENT/'source', self.parent['sources'])

    def test_exclusive_writes_no_remote_scientific_imports(self):
        text=p.read(p.HERE/'prepare.py').decode(); tree=ast.parse(text)
        imports={alias.name for n in ast.walk(tree) if isinstance(n,ast.Import) for alias in n.names}
        self.assertFalse(imports & {'subprocess','socket','paramiko','numpy','scipy','cerebras'})
        for token in ('SdkRuntime','cslc','ssh.exe','rmtree','unlink('):
            self.assertNotIn(token,text)
        self.assertIn("path.open('xb')",text)
        self.assertIn('and not output.exists()',text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
