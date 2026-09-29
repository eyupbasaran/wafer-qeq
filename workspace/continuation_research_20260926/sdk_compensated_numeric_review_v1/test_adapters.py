"""Bounded adaptation tests only. Never compile or synthesize actual evidence."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def function_ast(path, name):
    tree = ast.parse(path.read_text(encoding='utf8'))
    return ast.dump(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), include_attributes=False)


class AdaptationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = load('compensated_elf_audit_test', HERE/'elf/audit.py')
        cls.m = load('compensated_admission_test', HERE/'elf/admission.py')

    def test_pins_paths_and_signature(self):
        a = self.a
        self.assertEqual(a.ROOT, WINDOW.parent)
        self.assertEqual(a.WINDOW, WINDOW)
        self.assertEqual(a.CANDIDATE, WINDOW/'sdk_compensated_bridge_v1/candidate-v1')
        self.assertEqual(a.ident(a.raw(a.ADAPTER))['sha256'], a.ADAPTER_SHA)
        adapter = a.module('compensated_compile_adapter_signature_test', a.ADAPTER, a.ADAPTER_SHA)
        import inspect
        self.assertEqual(tuple(inspect.signature(adapter.prepared).parameters), ('c', 'output'))
        self.assertEqual(tuple(inspect.signature(adapter.dependencies).parameters), ())
        self.assertEqual(self.m.AUDIT_SHA, identity((HERE/'elf/audit.py').read_bytes())['sha256'])
        self.assertEqual(self.m.NEW_TEST_SOURCE_SHA, identity(Path(__file__).read_bytes())['sha256'])

    def test_unchanged_complete_matrix_plan_and_memory_gates(self):
        old = WINDOW/'sdk_bridge_elf_audit_v1/audit.py'
        for name in ('parent_and_matrix', 'phase_tree', 'source_plan', 'inspect', 'run'):
            self.assertEqual(function_ast(old, name), function_ast(HERE/'elf/audit.py', name), name)
        self.assertEqual(function_ast(WINDOW/'sdk_bridge_elf_audit_v1/admission.py','verify_ack'),
                         function_ast(HERE/'elf/admission.py','verify_ack'))

    def test_actual_candidate_join_and_scope_mutations(self):
        a = self.a
        parent = a.read(a.PARENT/'initializer-manifest.json')
        cm = a.candidate_join(a.CANDIDATE/'source', parent)
        self.assertEqual(cm['source_changes'], ['kernel.csl','layout.csl','hypersparse_spmv/pe.csl'])
        self.assertEqual(cm['execution_policy'], 'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1')
        for changes in (['kernel.csl','layout.csl'], ['kernel.csl','layout.csl','hypersparse_spmv/pe.csl','protocol.csl']):
            changed = dict(cm,source_changes=changes)
            def fake_pin(path, sha):
                if Path(path) == a.CANDIDATE/'manifest.json': return json.dumps(changed).encode()
                raise AssertionError('Unexpected pin')
            with patch.object(a,'pinned',side_effect=fake_pin), self.assertRaises(ValueError):
                a.candidate_join(a.CANDIDATE/'source',parent)
        with patch.object(a,'CANDIDATE_SHA','0'*64), self.assertRaises(ValueError):
            a.candidate_join(a.CANDIDATE/'source',parent)

    def test_portable_harness_exact_numerics_and_abi(self):
        old = WINDOW/'sdk_bridge_harness_v1'
        new = HERE/'harness'
        self.assertEqual((old/'driver.py').read_bytes(), (new/'driver.py').read_bytes())
        self.assertEqual((old/'audit.py').read_bytes(), (new/'audit.py').read_bytes())
        base = (old/'contract.py').read_text(encoding='utf8')
        expected = base.replace('4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8',self.a.CANDIDATE_SHA)
        expected = expected.replace('prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',
                                    'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1')
        expected = expected.replace('sdk-ordinary-two-h-compile-admission-v1','sdk-parallel-neumaier-two-h-compile-admission-v1')
        self.assertEqual(expected, (new/'contract.py').read_text(encoding='utf8'))
        c = load('compensated_portable_contract_test',new/'contract.py')
        self.assertEqual(len(c.plan()),63)
        self.assertEqual(c.PROTOCOL,'sdk_two_h_full_dynamic_nine_fixed_matrix_prefixes_v1')
        self.assertEqual(c.STATUS,'PASS_SDK_TWO_H_READBACK_ONLY')


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2,stream=sys.stderr).run(unittest.defaultTestLoader.loadTestsFromTestCase(AdaptationTests))
    if not result.wasSuccessful():
        raise SystemExit(2)
    print(json.dumps(dict(status='PASS_LOCAL_COMPENSATED_ADAPTER_TESTS',
        audit=identity((HERE/'elf/audit.py').read_bytes()),admission=identity((HERE/'elf/admission.py').read_bytes()),
        tests=identity(Path(__file__).read_bytes())),sort_keys=True))
