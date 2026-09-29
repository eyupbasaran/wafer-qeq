"""Local structural and quality-gate tests; no synthetic release output."""
import ast
import copy
import json
from pathlib import Path
import unittest
import compare


class Tests(unittest.TestCase):
    def test_only_release_variant_and_result_scope_change(self):
        def functions(source):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}
        old = functions(compare.OLD.read_bytes())
        new = functions(compare.adapted_source('a' * 64))
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if old[name] != new[name]}, {'validate_release', 'run'})

    def test_source_and_quality_requirements_preserved(self):
        module = compare.load('a' * 64)
        self.assertEqual(module.SOURCE_SHA, 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86')
        quality = json.loads((compare.WINDOW / 'qeq_operator_quality_v1/dense-v1.json').read_bytes())
        args = ('dense', quality['receipt'], quality['capture'], quality['producer'], quality['coordinate_oracle'])
        module.validate_quality(quality, *args)
        wrong = copy.deepcopy(quality)
        wrong['all_cases_pass_screen'] = False
        with self.assertRaises(ValueError): module.validate_quality(wrong, *args)
        wrong = copy.deepcopy(quality)
        wrong['cases'][0]['projected_product_error_relative'] = 5.1e-7
        with self.assertRaises(ValueError): module.validate_quality(wrong, *args)
        wrong = copy.deepcopy(quality)
        wrong['thresholds']['projected_product_screen_budget'] = 1e-6
        with self.assertRaises(ValueError): module.validate_quality(wrong, *args)

    def test_producer_pin_mandatory(self):
        for value in ('', 'auto', 'a' * 63):
            with self.assertRaises(ValueError): compare.load(value)


if __name__ == '__main__': unittest.main(verbosity=2)
