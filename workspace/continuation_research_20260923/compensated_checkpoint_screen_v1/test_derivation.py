"""No SDK/compiler/network: check exact, minimal source-binding changes."""
import ast
import unittest
import derive as d


class DerivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.manifest = d.derive_sources('1' * 64)

    def test_original_helpers_unchanged(self):
        for name in ('driver/operator_driver.py', 'driver/protocol_validation.py', 'numerics/PROSPECTIVE_GATES.md'):
            self.assertEqual(self.files[name], (d.OLD / name).read_bytes())

    def test_numerics_only_receipt_change(self):
        new = self.files['numerics/screen_numerics.py']
        self.assertEqual(new.replace(('1' * 64).encode(), d.OLD_RECEIPT.encode()),
                         (d.OLD / 'numerics/screen_numerics.py').read_bytes())

    def test_driver_functions_unchanged(self):
        def funcs(raw):
            return [ast.dump(n, include_attributes=False) for n in ast.parse(raw).body
                    if isinstance(n, ast.FunctionDef)]
        self.assertEqual(funcs(self.files['driver/driver.py']), funcs((d.OLD / 'driver/driver.py').read_bytes()))

    def test_custody_functions_unchanged(self):
        old = ast.parse((d.OLD / 'driver/audit_capture.py').read_bytes())
        new = ast.parse(self.files['driver/audit_capture.py'])
        self.assertEqual([ast.dump(n) for n in old.body if isinstance(n, ast.FunctionDef)],
                         [ast.dump(n) for n in new.body if isinstance(n, ast.FunctionDef)])

    def test_old_receipt_rejected(self):
        with self.assertRaises(ValueError):
            d.derive_sources(d.OLD_RECEIPT)

    def test_malformed_receipt_rejected(self):
        for value in ('', 'z' * 64, '1' * 63, '../receipt'):
            with self.assertRaises(ValueError):
                d.derive_sources(value)

    def test_manifest_binds_all_sources(self):
        self.assertEqual(self.manifest['files'], {n: d.identity(v) for n, v in self.files.items()})
        self.assertTrue(self.manifest['all_numerical_functions_unchanged'])

    def test_replacement_is_exact(self):
        with self.assertRaises(ValueError):
            d.replace_once(b'aa', 'a', 'b')


if __name__ == '__main__':
    unittest.main()
