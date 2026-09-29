"""Local source-package validation; no production numerical computation."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import prepare as p


class FreezeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources, cls.carried, cls.meta, cls.diff = p.collect()

    def test_actual_review_and_qualifications(self):
        self.assertEqual(self.meta['preview_manifest_sha256'], p.REVIEW_SHA)
        self.assertEqual(len(self.sources), 39)
        self.assertEqual(len(self.meta['abi']), 22)
        self.assertEqual(self.meta['entrypoints'], ['start'])
        self.assertFalse(self.meta['compiled_memory_fit_proven'])
        self.assertFalse(self.meta['full_solver_qualified'])
        self.assertTrue(self.meta['original_initializer_source_hashes_not_reinterpreted'])
        for directory in p.CAPTURES:
            self.assertIn(directory+'/result.json', self.meta['local_qualification_files'])

    def test_carried_complete_matrix_and_no_numerical_oracle(self):
        self.assertEqual(set(self.carried), set(p.CARRIED))
        self.assertEqual(self.carried['initializer-manifest.json'], (p.d.parent.PARENT/'initializer-manifest.json').read_bytes())
        self.assertEqual(sum(name.startswith('matrix/') for name in self.sources), 35)
        self.assertNotIn('reference', ''.join(self.sources))

    def test_export_extra_function_and_extent_fail_closed(self):
        for filename, old, new in (
            ('layout.csl', b'    @export_name("start", fn()void);', b'    @export_name("start_sum", fn()void);'),
            ('kernel.csl', b'var aux_vectors = @zeros([54]u32);', b'var aux_vectors = @zeros([55]u32);'),
            ('kernel.csl', b'@export_symbol(start);', b'@export_symbol(start);\n@export_symbol(start_sum);')):
            altered = dict(self.sources)
            self.assertEqual(altered[filename].count(old), 1)
            altered[filename] = altered[filename].replace(old, new)
            with self.assertRaises(ValueError): p.check_exports(altered, self.meta['abi'])

    def test_failed_capture_not_admitted(self):
        bad = json.dumps({'passed': False}).encode()
        with patch.object(p, 'pinned', return_value=bad):
            with self.assertRaises(ValueError): p.require_capture('fake', '0'*64, 7)

    def test_exclusive_writer_closes_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/'candidate'
            with patch.object(p, 'collect', return_value=(self.sources, self.carried, self.meta, self.diff)):
                p.prepare(output)
                with self.assertRaises(FileExistsError): p.prepare(output)
            actual = {f.relative_to(output).as_posix() for f in output.rglob('*') if f.is_file()}
            expected = {'source/'+n for n in self.sources} | set(self.carried) | {'manifest.json', 'changes.diff'}
            self.assertEqual(actual, expected)
            for name, raw in self.sources.items(): self.assertEqual((output/'source'/name).read_bytes(), raw)


if __name__ == '__main__': unittest.main()
