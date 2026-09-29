"""Offline corruption regressions for initializer source qualification."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import audit_attempt as a


class SourceQualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = a.BASE/'preloaded_v1'
        cls.manifest = a.read(cls.project/'initializer-manifest.json')
        cls.fixture = a.output_audit.driver_module.load_fixture(a.BASE/'input-v1')

    def modified_manifest(self, change, message):
        value = copy.deepcopy(self.manifest); change(value)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'manifest.json'; path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, message):
                a.audit_source(self.project/'source', path)

    def test_each_tile_descriptor_reconstructed_from_archive(self):
        for owner in (0, 39, 40, 517, 999):
            raw, tile = a.expected_tile(self.fixture, owner)
            self.assertEqual(tile, self.manifest['tiles'][owner])
            self.assertEqual(raw, (self.project/'source'/tile['module']).read_bytes())

    def test_replaced_tile_digest_rejected(self):
        def change(m): m['tiles'][0]['arrays']['mat_vals_buf']['sha256'] = '0'*64
        self.modified_manifest(change, 'Independent archive-to-tile')

    def test_swapped_owner_descriptors_rejected(self):
        def change(m): m['tiles'][0], m['tiles'][1] = m['tiles'][1], m['tiles'][0]
        self.modified_manifest(change, 'Independent archive-to-tile')

    def test_untrusted_source_patch_assertion_rejected(self):
        def change(m): m['source_patch']['kernel_replacements'][0]['after'] += '\nfn altered()void{}'
        self.modified_manifest(change, 'Exactly reviewed initializer-only')

    def test_changed_ancestor_hash_rejected(self):
        def change(m): m['original_sources']['hypersparse_spmv/pe.csl']['sha256'] = '0'*64
        self.modified_manifest(change, 'Complete original source inventory')

    def test_changed_symbol_order_rejected(self):
        def change(m): m['matrix_symbol_order'].reverse()
        self.modified_manifest(change, 'Canonical nine-symbol order')

    def test_runtime_failure_not_accepted_as_complete_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'result.json').write_text(json.dumps(dict(status='FAIL', returncode=2)))
            (root/'intent.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Successful complete transport'):
                a.authenticate_attempt(root)


if __name__ == '__main__': unittest.main(verbosity=2)
