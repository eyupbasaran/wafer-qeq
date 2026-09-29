"""Offline derivation tests; no driver imports or SDK execution."""
import ast
import copy
import unittest

import build_driver as b


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = b.SOURCE.read_bytes()
        cls.driver, cls.diff, cls.ledger = b.derive(cls.original)
        cls.tree = ast.parse(cls.driver)
        cls.run_node = next(n for n in cls.tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')

    def test_hash_pin_and_reversal(self):
        text = self.driver.decode()
        for entry in reversed(self.ledger['operations']):
            self.assertEqual(text.count(entry['new']), 1)
            text = text.replace(entry['new'], entry['old'], 1)
        self.assertEqual(text.encode(), self.original)
        self.assertEqual(b.digest(self.original), b.SOURCE_SHA256)

    def test_changed_source_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            b.derive(self.original + b'\n')

    def test_launch_and_validator_share_path(self):
        calls = [n for n in ast.walk(self.run_node) if isinstance(n, ast.Call)]
        launch = next(n for n in calls if isinstance(n.func, ast.Attribute)
                      and n.func.attr == 'launch' and isinstance(n.args[0], ast.JoinedStr))
        expression = compile(ast.Expression(launch.args[0]), '<launch-selection>', 'eval')
        for path in ('control', 'exact'):
            self.assertEqual(eval(expression, {'__builtins__': {}}, {'solve_path': path}), 'solve_' + path)
        validator = next(n for n in calls if isinstance(n.func, ast.Attribute) and n.func.attr == 'validate_single_capture')
        self.assertEqual(ast.dump(validator.args[0]), ast.dump(ast.Name(id='solve_path', ctx=ast.Load())))

    def test_guards_precede_runtime_import_or_writes(self):
        self.assertIsInstance(self.run_node.body[0], ast.If)
        self.assertIsInstance(self.run_node.body[1], ast.If)
        self.assertIsInstance(self.run_node.body[2], ast.ImportFrom)
        guard = copy.deepcopy(self.run_node)
        guard.body = guard.body[:2] + [ast.Return(value=ast.Constant(True))]
        module = ast.fix_missing_locations(ast.Module(body=[guard], type_ignores=[]))
        scope = {'ValueError': ValueError}
        exec(compile(module, '<guard-only>', 'exec'), scope)
        for path in ('control', 'exact'):
            self.assertTrue(scope['run'](None, None, 'original', path))
        for profile, path in (('on', 'control'), ('off', 'exact'), ('original', 'other')):
            with self.assertRaises(ValueError):
                scope['run'](None, None, profile, path)

    def test_solver_capture_and_timing_ast_unchanged(self):
        original_tree = ast.parse(self.original)
        original_run = next(n for n in original_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        # Undo only the declared edits and compare the entire AST, including
        # copies, timer setup, solver arguments and scientific retrieval.
        reversed_text = self.driver.decode()
        for _, old, new in reversed(b.OPERATIONS):
            reversed_text = reversed_text.replace(new, old, 1)
        self.assertEqual(ast.dump(ast.parse(reversed_text)), ast.dump(original_tree))
        source_launch = next(n for n in ast.walk(original_run) if isinstance(n, ast.Call)
                             and isinstance(n.func, ast.Attribute) and n.func.attr == 'launch'
                             and isinstance(n.args[0], ast.Constant) and n.args[0].value == 'solve_control')
        new_launch = next(n for n in ast.walk(self.run_node) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Attribute) and n.func.attr == 'launch'
                          and isinstance(n.args[0], ast.JoinedStr))
        self.assertEqual([ast.dump(n) for n in source_launch.args[1:]], [ast.dump(n) for n in new_launch.args[1:]])
        self.assertEqual([ast.dump(n) for n in source_launch.keywords], [ast.dump(n) for n in new_launch.keywords])
        self.assertIn(b'cmaddr=None', self.driver)

    def test_metadata_and_cli(self):
        text = self.driver.decode()
        self.assertIn("'schema': 'qeq-matched-path-capture-v1'", text)
        self.assertIn("'solve_path': solve_path", text)
        self.assertIn("'--profile', choices=['original']", text)
        self.assertIn("'--solve-path', choices=['control','exact']", text)
        self.assertIn(b'--- pinned/run_profile.py', self.diff)


if __name__ == '__main__':
    unittest.main()
