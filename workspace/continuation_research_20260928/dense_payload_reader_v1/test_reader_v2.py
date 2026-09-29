"""Preserve original passing suite; add reviewer-requested race/readonly cases."""
import os
from pathlib import Path
import socket
import stat
import subprocess
import unittest
from unittest.mock import patch

import reader as r
import test_reader as prior


class ReaderExtraTests(prior.ReaderTests):
    def test_windows_readonly_file_handle_join(self):
        path = self.root / 'alpha.txt'
        path.chmod(stat.S_IREAD)
        self.addCleanup(path.chmod, stat.S_IREAD | stat.S_IWRITE)
        with r.TreeReader(self.root) as tree:
            self.assertEqual(tree.read_blob('alpha.txt'), b'alpha')

    def test_full_read_then_replacement_caught_at_exit(self):
        with self.assertRaises(r.ReadError):
            with r.TreeReader(self.root) as tree:
                self.assertEqual(tree.read_blob('alpha.txt'), b'alpha')
                replacement = self.root / 'replacement.txt'
                replacement.write_bytes(b'alpha')
                os.replace(replacement, self.root / 'alpha.txt')

    def test_reparse_parent_before_open(self):
        tree = r.TreeReader(self.root)
        original = r._lstat
        def fake(path):
            value = original(path)
            return prior.changed(value, st_file_attributes=1024) if Path(path) == self.root / 'nested' else value
        with patch.object(r, '_lstat', side_effect=fake), \
             patch.object(r.os, 'open', side_effect=AssertionError('Must refuse before open')):
            with self.assertRaisesRegex(r.ReadError, 'reparse'): tree.read_blob('nested/beta.bin')

    def test_special_leaf_before_open(self):
        tree = r.TreeReader(self.root)
        original = r._lstat
        def fake(path):
            value = original(path)
            return prior.changed(value, st_mode=stat.S_IFIFO | 0o600) if Path(path) == self.root / 'alpha.txt' else value
        with patch.object(r, '_lstat', side_effect=fake), \
             patch.object(r.os, 'open', side_effect=AssertionError('Must refuse before open')):
            with self.assertRaisesRegex(r.ReadError, 'Wrong file type'): tree.read_blob('alpha.txt')

    def test_mapped_duplicate_observed_object_identity(self):
        # Actual hardlinks are separately tested; this models a filesystem alias
        # whose reported link count misleadingly remains one.
        first = os.lstat(self.root / 'alpha.txt')
        original = r._lstat
        def fake(path):
            value = original(path)
            return prior.changed(value, st_ino=first.st_ino, st_dev=first.st_dev) if Path(path) == self.root / 'nested' / 'beta.bin' else value
        with patch.object(r, '_lstat', side_effect=fake):
            with self.assertRaisesRegex(r.ReadError, 'Repeated mapped file identity'):
                r.MappedReader(self.root, [('first', 'alpha.txt'), ('second', 'nested/beta.bin')])

    def test_mapped_selected_mutation_at_exit(self):
        with self.assertRaises(r.ReadError):
            with r.MappedReader(self.root, [('first', 'alpha.txt')]) as mapped:
                self.assertEqual(mapped.read_blob('first'), b'alpha')
                (self.root / 'alpha.txt').write_bytes(b'longer replacement')


if __name__ == '__main__':
    with patch.object(socket, 'socket', side_effect=AssertionError('Network prohibited')), \
         patch.object(subprocess, 'Popen', side_effect=AssertionError('Child process prohibited')), \
         patch.object(os, 'system', side_effect=AssertionError('Shell prohibited')):
        unittest.main(verbosity=2)
