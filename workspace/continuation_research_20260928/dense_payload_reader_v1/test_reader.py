"""Synthetic filesystem fixtures only; no scientific evidence/package access."""
import ast
import hashlib
import os
from pathlib import Path
import socket
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import reader as r


def changed(value, **updates):
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns',
              'st_ctime_ns', 'st_nlink', 'st_file_attributes')
    values = {key: getattr(value, key, 0) for key in fields}
    values.update(updates)
    return SimpleNamespace(**values)


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dense-reader-synthetic-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'nested').mkdir()
        (self.root / 'alpha.txt').write_bytes(b'alpha')
        (self.root / 'nested' / 'beta.bin').write_bytes(b'\x00\x01beta')

    def test_tree_callbacks_and_consumer_digest(self):
        with r.TreeReader(self.root) as tree:
            self.assertEqual(tree.names, ('alpha.txt', 'nested/beta.bin'))
            self.assertIsInstance(tree.names, tuple)
            self.assertEqual(tree.read_blob('alpha.txt'), b'alpha')
            self.assertEqual(tree.read_blob('alpha.txt'), b'alpha')
            self.assertEqual(hashlib.sha256(tree.read_blob('nested/beta.bin')).digest(),
                             hashlib.sha256(b'\x00\x01beta').digest())
            tree.assert_unchanged()
        with self.assertRaises(r.ReadError): tree.read_blob('alpha.txt')
        with self.assertRaises(r.ReadError): tree.assert_unchanged()

    def test_mapped_callbacks_no_unrelated_scan(self):
        with patch.object(r.os, 'scandir', side_effect=AssertionError('Unexpected census')):
            with r.MappedReader(self.root, [('producer', 'nested/beta.bin')]) as mapped:
                self.assertEqual(mapped.names, ('producer',))
                (self.root / 'unrelated-file').write_bytes(b'ignored')
                (self.root / 'other-dir').mkdir()
                self.assertEqual(mapped.read_blob('producer'), b'\x00\x01beta')
                with self.assertRaises(r.ReadError): mapped.read_blob('nested/beta.bin')

    def test_invalid_relative_names(self):
        invalid = ('', '.', '..', '/alpha.txt', '../alpha.txt', 'nested/../alpha.txt',
                   'nested//beta.bin', 'nested\\beta.bin', 'C:/alpha.txt',
                   'alpha.txt:stream', 'alpha.txt/', 'a b', 'x.', 'CON',
                   'LPT1.txt', 'nul.json', '\x00', '/'.join(['a'] * 65), 'a' * 1025)
        tree = r.TreeReader(self.root)
        for name in invalid:
            with self.subTest(name=repr(name)):
                with self.assertRaises(r.ReadError): tree.read_blob(name)
        for name in (True, 1, b'alpha.txt', None):
            with self.assertRaises(r.ReadError): tree.read_blob(name)

    def test_invalid_root_rejected_before_stat(self):
        with patch.object(r, '_lstat', side_effect=AssertionError('Must reject before filesystem')):
            for root in ('relative', '../elsewhere', '//server/share', '\\\\server\\share',
                         '\\\\?\\C:\\anything', str(self.root) + '/./nested',
                         str(self.root) + '/../elsewhere', str(self.root) + '/'):
                with self.subTest(root=root):
                    with self.assertRaises(r.ReadError): r.TreeReader(root)

    @unittest.skipUnless(os.name == 'nt', 'Windows drive API')
    def test_mapped_network_drive_rejected_before_stat(self):
        import ctypes
        with patch.object(ctypes.windll.kernel32, 'GetDriveTypeW', return_value=4):
            with patch.object(r, '_lstat', side_effect=AssertionError('Network stat')):
                with self.assertRaises(r.ReadError): r.TreeReader('Z:/synthetic')

    def test_typed_bounded_limits(self):
        for key, too_big in (('max_file_bytes', 256*1024**2 + 1), ('max_files', 4097),
                             ('max_total_bytes', 512*1024**2 + 1), ('max_dirs', 4097)):
            for value in (True, 0, -1, 1.0, too_big):
                with self.subTest(key=key, value=value):
                    with self.assertRaises(r.ReadError): r.TreeReader(self.root, **{key: value})

    def test_tree_inventory_limits(self):
        for kw in ({'max_file_bytes': 5}, {'max_files': 1},
                   {'max_total_bytes': 10}, {'max_dirs': 1}):
            with self.assertRaises(r.ReadError): r.TreeReader(self.root, **kw)

    def test_mapped_inventory_limits(self):
        pairs = [('a', 'alpha.txt'), ('b', 'nested/beta.bin')]
        for kw in ({'max_file_bytes': 5}, {'max_files': 1},
                   {'max_total_bytes': 10}, {'max_dirs': 1}):
            with self.assertRaises(r.ReadError): r.MappedReader(self.root, pairs, **kw)

    def test_mapped_duplicate_alias_path_or_escape(self):
        for pairs in ([('x', 'alpha.txt'), ('x', 'nested/beta.bin')],
                      [('x', 'alpha.txt'), ('X', 'nested/beta.bin')],
                      [('x', 'alpha.txt'), ('y', 'alpha.txt')],
                      [('x', 'alpha.txt'), ('y', 'ALPHA.TXT')],
                      [('x', '../alpha.txt')], [('x', '/alpha.txt')],
                      [('x', 'alpha.txt', 'extra')], ['alpha.txt']):
            with self.subTest(pairs=pairs):
                with self.assertRaises(r.ReadError): r.MappedReader(self.root, pairs)

    def test_case_collision_census(self):
        original = r.os.scandir
        class Fake:
            def __enter__(self):
                return iter([SimpleNamespace(name='alpha.txt'), SimpleNamespace(name='ALPHA.TXT')])
            def __exit__(self, *args): return False
        def scan(path): return Fake() if Path(path) == self.root else original(path)
        with patch.object(r.os, 'scandir', side_effect=scan):
            with self.assertRaisesRegex(r.ReadError, 'Case-folded'): r.TreeReader(self.root)

    def test_hardlink_rejected(self):
        os.link(self.root / 'alpha.txt', self.root / 'linked.txt')
        with self.assertRaisesRegex(r.ReadError, 'Hard-linked'): r.TreeReader(self.root)
        with self.assertRaisesRegex(r.ReadError, 'Hard-linked'):
            r.MappedReader(self.root, [('x', 'alpha.txt')])

    def test_reparse_leaf_directory_and_ancestor(self):
        original = r._lstat
        for bad in (self.root / 'alpha.txt', self.root / 'nested', self.root.parent):
            def fake(path):
                value = original(path)
                return changed(value, st_file_attributes=getattr(value, 'st_file_attributes', 0) | 1024) if Path(path) == bad else value
            with self.subTest(path=bad), patch.object(r, '_lstat', side_effect=fake):
                with self.assertRaisesRegex(r.ReadError, 'reparse'): r.TreeReader(self.root)

    def test_symlink_and_special_type_rejected(self):
        value = os.lstat(self.root / 'alpha.txt')
        for mode in (stat.S_IFLNK | 0o777, stat.S_IFIFO | 0o600, stat.S_IFSOCK | 0o600):
            with self.assertRaises(r.ReadError): r._checked(changed(value, st_mode=mode), False)

    def test_zero_identity_rejected(self):
        with self.assertRaises(r.ReadError):
            r._checked(changed(os.lstat(self.root / 'alpha.txt'), st_ino=0), False)

    def test_same_size_modified_before_read(self):
        tree = r.TreeReader(self.root)
        path = self.root / 'alpha.txt'
        old = path.stat()
        path.write_bytes(b'ALPHA')
        os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns + 2_000_000_000))
        with self.assertRaises(r.ReadError): tree.read_blob('alpha.txt')
        with self.assertRaises(r.ReadError): tree.assert_unchanged()

    def test_file_replaced_before_read(self):
        tree = r.TreeReader(self.root)
        path = self.root / 'alpha.txt'
        replacement = self.root / 'replacement.txt'
        replacement.write_bytes(b'alpha')
        os.replace(replacement, path)
        with self.assertRaises(r.ReadError): tree.read_blob('alpha.txt')

    def test_open_handle_identity_mismatch(self):
        tree = r.TreeReader(self.root)
        original = r.os.fstat
        with patch.object(r.os, 'fstat', side_effect=lambda fd: changed(original(fd), st_ino=1)):
            with self.assertRaisesRegex(r.ReadError, 'Opened handle'): tree.read_blob('alpha.txt')

    def test_handle_metadata_changed_after_read(self):
        tree = r.TreeReader(self.root)
        original, count = r.os.fstat, [0]
        def fake(fd):
            value = original(fd); count[0] += 1
            return changed(value, st_mtime_ns=value.st_mtime_ns + 1) if count[0] == 2 else value
        with patch.object(r.os, 'fstat', side_effect=fake):
            with self.assertRaisesRegex(r.ReadError, 'Handle changed'): tree.read_blob('alpha.txt')

    def test_replaced_path_after_handle_close(self):
        tree = r.TreeReader(self.root)
        original = r.os.close
        def close(fd):
            original(fd)
            replacement = self.root / 'replacement.txt'
            replacement.write_bytes(b'alpha')
            os.replace(replacement, self.root / 'alpha.txt')
        with patch.object(r.os, 'close', side_effect=close):
            with self.assertRaisesRegex(r.ReadError, 'File identity'): tree.read_blob('alpha.txt')

    def test_parent_swap_detected_before_open(self):
        tree = r.TreeReader(self.root)
        (self.root / 'nested').rename(self.root / 'old-nested')
        (self.root / 'nested').mkdir()
        (self.root / 'nested' / 'beta.bin').write_bytes(b'\x00\x01beta')
        with patch.object(r.os, 'open', side_effect=AssertionError('Must reject before open')):
            with self.assertRaisesRegex(r.ReadError, 'Directory identity'):
                tree.read_blob('nested/beta.bin')

    def test_short_and_growth_reads_rejected(self):
        for returned in (b'', b'alphaX'):
            tree = r.TreeReader(self.root)
            with patch.object(r.os, 'read', return_value=returned):
                with self.assertRaisesRegex(r.ReadError, 'Read size'): tree.read_blob('alpha.txt')

    def test_added_deleted_empty_directory_census(self):
        for mutation in ('add', 'delete', 'empty-dir'):
            with self.subTest(mutation=mutation):
                tree = r.TreeReader(self.root)
                if mutation == 'add': (self.root / 'extra').write_bytes(b'')
                elif mutation == 'delete': (self.root / 'extra').unlink()
                else: (self.root / 'extra-dir').mkdir()
                with self.assertRaises(r.ReadError): tree.assert_unchanged()

    def test_exit_checks_even_during_exception(self):
        tree = r.TreeReader(self.root)
        with self.assertRaises(r.ReadError) as caught:
            with tree:
                (self.root / 'extra').write_bytes(b'x')
                raise RuntimeError('body failure')
        self.assertIsInstance(caught.exception.__context__, RuntimeError)
        with self.assertRaises(r.ReadError): tree.read_blob('alpha.txt')

    def test_original_body_exception_survives_clean_exit(self):
        with self.assertRaisesRegex(RuntimeError, 'body failure'):
            with r.TreeReader(self.root): raise RuntimeError('body failure')

    def test_empty_file_and_exact_limits(self):
        empty = self.root / 'empty'; empty.mkdir()
        (empty / 'zero').write_bytes(b'')
        with r.TreeReader(empty, max_files=1, max_dirs=1, max_total_bytes=1, max_file_bytes=1) as tree:
            self.assertEqual(tree.read_blob('zero'), b'')

    def test_read_only_open_flags(self):
        tree = r.TreeReader(self.root)
        original = r.os.open
        seen = []
        def open_file(path, flags):
            seen.append(flags)
            return original(path, flags)
        with patch.object(r.os, 'open', side_effect=open_file): tree.read_blob('alpha.txt')
        self.assertEqual(len(seen), 1)
        self.assertFalse(seen[0] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        for optional in ('O_NOFOLLOW', 'O_NONBLOCK', 'O_NOINHERIT'):
            flag = getattr(os, optional, 0)
            self.assertEqual(seen[0] & flag, flag)

    def test_source_no_write_launch_or_network_interfaces(self):
        syntax = ast.parse(Path(r.__file__).read_text(encoding='utf-8'))
        imports = {n.module for n in ast.walk(syntax) if isinstance(n, ast.ImportFrom)}
        imports |= {a.name for n in ast.walk(syntax) if isinstance(n, ast.Import) for a in n.names}
        self.assertEqual(imports, {'os', 'pathlib', 're', 'stat', 'ctypes'})
        forbidden = {'write', 'write_bytes', 'write_text', 'mkdir', 'unlink', 'remove',
                     'replace', 'rename', 'Popen', 'system', 'socket', 'exec', 'eval'}
        calls = {n.func.attr for n in ast.walk(syntax) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        # String.replace canonicalizes root spelling; no filesystem replace exists.
        calls.discard('replace')
        self.assertFalse(calls & forbidden)
        self.assertFalse(any(isinstance(n, ast.If) and '__name__' in ast.unparse(n.test)
                             for n in syntax.body))


if __name__ == '__main__':
    with patch.object(socket, 'socket', side_effect=AssertionError('Network prohibited')), \
         patch.object(subprocess, 'Popen', side_effect=AssertionError('Child process prohibited')), \
         patch.object(os, 'system', side_effect=AssertionError('Shell prohibited')):
        unittest.main(verbosity=2)
