"""Synthetic evidence-audit tests; no scientific or SDK execution."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import shutil
import unittest
import numpy as np
import audit_runtime as a
import test_driver as fake


class AuditTests(unittest.TestCase):
    def test_oracle_manifest_archive_producer_and_row_order(self):
        from numerical_oracle import audit_output_bits, load_oracle
        source = a.HERE / 'numerical-oracle-v1'
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('manifest.json', 'arrays.npz'): shutil.copyfile(source / name, root / name)
            digest = a.sha(root / 'manifest.json')
            package = dict(local_preflight_sha256=digest)
            intent = dict(local_numerical_preflight=dict(sha256=digest))
            oracle, _ = a.bind_oracle(root, package, intent)
            bits = oracle['kahan_bits'][:, 0].copy()
            snapshot = bits.reshape(25, 40, 3).copy()
            self.assertTrue(audit_output_bits(snapshot.reshape(3000), 1, 'chi', oracle)['accepted'])
            other = int(np.flatnonzero(bits != bits[0])[0])
            bits[0], bits[other] = bits[other], bits[0]
            self.assertFalse(audit_output_bits(bits, 1, 'chi', oracle)['accepted'])
            with (root / 'arrays.npz').open('ab') as f: f.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'Oracle archive identity'): a.bind_oracle(root, package, intent)
            shutil.copyfile(source / 'arrays.npz', root / 'arrays.npz')
            meta = a.read(root / 'manifest.json'); meta['producer']['sha256'] = '0' * 64
            (root / 'manifest.json').write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError, 'Exact oracle frozen'): a.bind_oracle(root, package, intent)
            with self.assertRaisesRegex(ValueError, 'Oracle producer source'): load_oracle(root)

    def test_exact_operation_inventory_matches_exercised_fake_driver(self):
        fake.DriverTests.setUpClass()
        fake.FakeRuntime.fault = None
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stderr(io.StringIO()):
            root = Path(temp)
            fake.d.run_session(Path('fake-build'), fake.DriverTests.arrays, root,
                               lambda: (fake.FakeRuntime, fake.Kind, fake.Order))
            capture = a.read(root / 'capture.json')
            self.assertEqual(capture['operations'], a.expected_operations())
            self.assertEqual(sum(x['operation'] == 'launch' for x in capture['operations']), 4)
            for item in capture['records']:
                arrays = a.load_record(root, item)
                if item['label'].endswith('matrix'): a.check_matrix(arrays, fake.DriverTests.arrays)
            raw = root / capture['records'][1]['path']
            with raw.open('ab') as f: f.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'Raw record hash'):
                a.load_record(root, capture['records'][1])

    def test_safe_relative_paths(self):
        for name in ('../a', '/a', 'a/../../b', 'C:/a', 'a\\b'):
            with self.assertRaises(ValueError): a.safe_name(name)
        self.assertEqual(a.safe_name('output/raw/call-1.npz'), 'output/raw/call-1.npz')

    def test_matrix_corruption_rejected_and_u16_upper_word_ignored(self):
        fixture = {'input_' + n: np.ones((a.H, a.W, extent), dtype=kind)
                   for n, (extent, kind) in a.MATRIX.items()}
        actual = {n: fixture['input_' + n].astype('u4' if kind == 'u2' else kind)
                  for n, (_, kind) in a.MATRIX.items()}
        actual['mat_rows_buf'] |= np.uint32(0xabcd0000)
        a.check_matrix(actual, fixture)
        actual['mat_vals_buf'][3, 4, 2] = 2
        with self.assertRaisesRegex(ValueError, '32-bit matrix persistence'): a.check_matrix(actual, fixture)

    def synthetic_receipt(self, root):
        returned = root / 'retrieved'; returned.mkdir()
        data = b'preserved'
        (returned / 'input.bin').write_bytes(data)
        item = dict(bytes=len(data), sha256=a.sha(returned / 'input.bin'))
        manifest = dict(files={'input.bin': item})
        (returned / 'package-manifest.json').write_text(json.dumps(manifest))
        files = dict(manifest['files'])
        p = returned / 'package-manifest.json'
        files[p.name] = dict(bytes=p.stat().st_size, sha256=a.sha(p))
        (returned / 'retrieval-manifest.json').write_text(json.dumps(dict(files=files, returncode=0)))
        (root / 'intent.json').write_text(json.dumps(dict(manifest=manifest)))
        (root / 'result.json').write_text(json.dumps(dict(status='PASS_COMPLETE_RETRIEVAL', returncode=0,
            receipt_sha256=a.sha(returned / 'retrieval-manifest.json'))))
        return returned

    def test_closed_receipt_and_extra_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); returned = self.synthetic_receipt(root)
            a.authenticate(root)
            (returned / 'extra').write_bytes(b'x')
            with self.assertRaisesRegex(ValueError, 'Closed returned'): a.authenticate(root)

    def test_changed_input_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); returned = self.synthetic_receipt(root)
            (returned / 'input.bin').write_bytes(b'corrupted')
            with self.assertRaisesRegex(ValueError, 'Receipt file'): a.authenticate(root)

    def test_failed_transport_never_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.synthetic_receipt(root)
            (root / 'result.json').write_text(json.dumps(dict(status='FAIL')))
            with self.assertRaisesRegex(ValueError, 'Complete transport'): a.authenticate(root)


if __name__ == '__main__': unittest.main(verbosity=2)
