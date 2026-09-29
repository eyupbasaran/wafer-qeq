"""Read-limit and function-identity tests only; no full native/science audit."""
import ast
import inspect
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import audit_native_v2 as fix


class Tests(unittest.TestCase):
    def test_preserved_source_and_function_bodies_unchanged(self):
        old=fix.OLD.read_bytes()
        self.assertEqual(fix.identity(old)['sha256'],fix.OLD_SHA)
        reference=types.ModuleType('reference_native_v1');reference.__file__=str(fix.OLD)
        exec(compile(old,str(fix.OLD),'exec'),reference.__dict__)
        actual=fix.load_base()
        for name,value in reference.__dict__.items():
            if inspect.isfunction(value) and name!='read':
                with self.subTest(function=name):
                    self.assertEqual(actual.__dict__[name].__code__,value.__code__)
                    self.assertEqual(inspect.signature(actual.__dict__[name]),inspect.signature(value))
        self.assertEqual(actual.__file__,str(Path(fix.__file__).resolve()))

    def test_actual_exact_bootstrap_and_launch_identity(self):
        base=fix.load_base()
        for path in fix.LAUNCH_PATHS:
            with self.subTest(path=path.name):
                self.assertEqual(fix.identity(base.read(path)),fix.LAUNCH_IDENTITY)

    def test_default_limit_stays_64_mib_for_unrelated_path(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'remote-source.py'
            with path.open('wb') as f:f.truncate(fix.DEFAULT_LIMIT+1)
            with self.assertRaisesRegex(ValueError,'Bounded evidence file'):
                fix.load_base().read(path)

    def test_wrong_large_source_bytes_rejected(self):
        calls=[]
        def old(path,limit):calls.append((path,limit));return b'changed'
        with self.assertRaisesRegex(ValueError,'Exact reviewed'):
            fix.reviewed_reader(old)(next(iter(fix.LAUNCH_PATHS)))
        self.assertEqual(calls[0][1],fix.LAUNCH_LIMIT)

    def test_only_two_paths_get_larger_limit(self):
        calls=[]
        def old(path,limit):calls.append((path,limit));return b'synthetic'
        fixture=fix.identity(b'synthetic')
        with patch.object(fix,'LAUNCH_IDENTITY',fixture):
            reader=fix.reviewed_reader(old)
            for path in fix.LAUNCH_PATHS:reader(path)
            reader(fix.RUNTIME/'retrieval-v1/remote-source.py')
            reader(fix.RUNTIME/'acknowledgement-v1/remote-source.py')
        self.assertEqual([v[1] for v in calls],[fix.LAUNCH_LIMIT,fix.LAUNCH_LIMIT,fix.DEFAULT_LIMIT,fix.DEFAULT_LIMIT])

    def test_explicit_limits_unchanged_even_for_allowlisted_path(self):
        calls=[]
        def old(path,limit):calls.append(limit);return b'synthetic'
        reader=fix.reviewed_reader(old);path=next(iter(fix.LAUNCH_PATHS))
        for limit in (17,768*1024**2,516*1024**2):reader(path,limit)
        self.assertEqual(calls,[17,768*1024**2,516*1024**2])

    def test_archive_explicit_ceiling_calls_preserved(self):
        tree=ast.parse(fix.OLD.read_text())
        archive=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='archive_join')
        source=ast.unparse(archive)
        self.assertIn("read(capture / 'stdout.txt', 768 * 1024 ** 2)",source)
        self.assertIn("read(capture / 'evidence.tar.gz', 516 * 1024 ** 2)",source)

    def test_adapter_actual_entrypoint_signature_forwarded(self):
        calls=[]
        def native(folder,admission_path,admission_sha,require_ack=False):
            calls.append((folder,admission_path,admission_sha,require_ack))
            return {'status':'SYNTHETIC_TEST_ONLY'}
        fake=types.SimpleNamespace(audit=native)
        with patch.object(fix,'load_base',return_value=fake):
            result=fix.audit(Path('runtime'),Path('admission'),'a'*64,True)
        self.assertEqual(calls,[(Path('runtime'),Path('admission'),'a'*64,True)])
        self.assertEqual(result['status'],'SYNTHETIC_TEST_ONLY')
        self.assertTrue(result['local_transport_read_correction']['scientific_receipt_clock_ACK_gates_unchanged'])


if __name__=='__main__':unittest.main(verbosity=2)
