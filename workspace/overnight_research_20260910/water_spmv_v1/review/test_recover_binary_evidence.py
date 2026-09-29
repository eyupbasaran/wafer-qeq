"""Offline-only recovery tests. No SSH, simulator, or Linux process is invoked."""
import ast
import importlib.util
import io
import json
from pathlib import Path
import stat
import sys
import tarfile
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('recovery_under_test', HERE / 'recover_binary_evidence.py')
r = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = r
spec.loader.exec_module(r)
OUT = HERE / 'recovery-tests-v2'


def fake_stat(mode=stat.S_IFREG | 0o600, size=3):
    return types.SimpleNamespace(st_dev=1, st_ino=2, st_mode=mode, st_uid=1000,
                                 st_gid=1000, st_size=size, st_mtime_ns=123000000000,
                                 st_ctime_ns=123000000000)


class FakePosix:
    O_RDONLY, O_DIRECTORY, O_NOFOLLOW, O_NONBLOCK = 0, 1, 2, 4

    def __init__(self, mode=stat.S_IFREG | 0o600):
        self.calls = []
        self.mode = mode

    def dup(self, fd):
        self.calls.append(('dup', fd))
        return 100

    def open(self, name, flags, dir_fd=None):
        self.calls.append(('open', name, flags, dir_fd))
        return 101 if flags & self.O_DIRECTORY else 102

    def close(self, fd):
        self.calls.append(('close', fd))

    def fstat(self, fd):
        self.calls.append(('fstat', fd))
        return fake_stat(self.mode)

    def fdopen(self, fd, mode, buffering):
        self.calls.append(('fdopen', fd, mode, buffering))
        return io.BytesIO(b'abc')


class RecoveryTests(unittest.TestCase):
    def test_original_selection(self):
        raw = (r.BASE / 'record-recovery-v1/records/retrieval_manifest.json').read_bytes()
        self.assertEqual(r.digest(raw), r.MANIFEST_SHA)
        selected, omitted, size = r.select_manifest(json.loads(raw))
        self.assertEqual(set(omitted), {'wio_flows_tmpdir.BStGdj/wio_flows.json'})
        self.assertEqual(selected['retrieval_manifest.json']['bytes'], len(raw))
        self.assertLess(size, r.TOTAL_LIMIT)
        self.assertEqual(sum(x['bytes'] for x in selected.values()), size)
        self.assertEqual(sum(x.endswith('.elf') for x in selected), 1017)

    def test_path_rejections(self):
        for name in ['', '../x', '/x', 'a//x', 'a/./x', 'a/../x', 'C:/x', 'a\\x', 'a/x.', 'a/NUL', 'a/COM1.txt']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                r.safe_parts(name)
        self.assertEqual(r.safe_parts('build/bin/out_12_0.elf'), ('build', 'bin', 'out_12_0.elf'))

    def test_budget_and_unknown_scope_rejected(self):
        pinned = {'preserved_inventory.json': {'bytes': 0, 'sha256': r.PRESERVED_SHA}}
        for name, meta in [('unexpected.txt', {'bytes': 0, 'sha256': '0' * 64}),
                           ('arrays.npz', {'bytes': r.FILE_LIMIT + 1, 'sha256': '0' * 64}),
                           ('arrays.npz', {'bytes': True, 'sha256': '0' * 64}),
                           ('arrays.npz', {'bytes': 0, 'sha256': 'x'})]:
            with self.subTest(name=name, meta=meta), self.assertRaises(ValueError):
                r.select_manifest(dict(pinned, **{name: meta}))

    def test_no_follow_and_nonblock_flags(self):
        posix = FakePosix()
        with mock.patch.object(r, 'os', posix):
            handle, _ = r.open_regular(7, 'build/bin/out_0_0.elf', 3)
            handle.close()
        opens = [x for x in posix.calls if x[0] == 'open']
        self.assertEqual(opens, [('open', 'build', 3, 100), ('open', 'bin', 3, 101), ('open', 'out_0_0.elf', 6, 101)])

    def test_fifo_socket_and_symlink_never_read(self):
        for mode in [stat.S_IFIFO, stat.S_IFSOCK, stat.S_IFLNK, stat.S_IFDIR]:
            posix = FakePosix(mode)
            with self.subTest(mode=mode), mock.patch.object(r, 'os', posix), self.assertRaises(ValueError):
                r.open_regular(7, 'arrays.npz', 3)
            self.assertFalse(any(x[0] == 'fdopen' for x in posix.calls))
            self.assertIn(('close', 102), posix.calls)

    def test_manual_tar_verified_hash_and_stability(self):
        before = fake_stat()
        class Buffer(io.BytesIO):
            def fileno(self):
                return 88
        good = {'bytes': 3, 'sha256': r.digest(b'abc')}
        for changed, badhash in [(False, False), (True, False), (False, True)]:
            after = fake_stat()
            if changed:
                after.st_mtime_ns += 1
            expected = dict(good, sha256='0' * 64) if badhash else good
            buf = io.BytesIO()
            with mock.patch.object(r, 'open_regular', return_value=(Buffer(b'abc'), before)), mock.patch.object(r.os, 'fstat', return_value=after):
                with tarfile.open(fileobj=buf, mode='w|', format=tarfile.USTAR_FORMAT) as archive:
                    if changed or badhash:
                        with self.assertRaises(ValueError):
                            r.add_verified(archive, 7, 'arrays.npz', expected)
                    else:
                        result = r.add_verified(archive, 7, 'arrays.npz', expected)
                        self.assertEqual(result['sha256'], good['sha256'])
            if not changed and not badhash:
                with tarfile.open(fileobj=io.BytesIO(buf.getvalue()), mode='r:') as archive:
                    m = archive.getmember('arrays.npz')
                    self.assertEqual((m.uid, m.gid, m.mode, m.uname, m.gname), (1000, 1000, 0o600, '', ''))
                    self.assertEqual(archive.extractfile(m).read(), b'abc')

    def make_archive(self, case, corrupt=False, duplicate=False, symlink=False):
        data = b'abc'
        selected = {'arrays.npz': {'bytes': 3, 'sha256': r.digest(data)}}
        identity = r.stable_identity(fake_stat())
        report = {'status': 'PASS_READ_ONLY_RECOVERY', 'remote_root': r.REMOTE,
                  'remote_writes': False, 'signals_sent': False, 'retries': 0,
                  'original_retrieval_manifest_sha256': r.MANIFEST_SHA,
                  'original_preserved_inventory_sha256': r.PRESERVED_SHA,
                  'files': {'arrays.npz': dict(selected['arrays.npz'], stat_before=identity, stat_after=identity)},
                  'omitted_manifest_members': {}}
        path = OUT / (case + '.tar')
        with path.open('xb') as f, tarfile.open(fileobj=f, mode='w:') as archive:
            m = tarfile.TarInfo('arrays.npz')
            m.size = len(data)
            if symlink:
                m.type, m.linkname, m.size = tarfile.SYMTYPE, '../outside', 0
            archive.addfile(m, None if symlink else io.BytesIO(b'xyz' if corrupt else data))
            if duplicate:
                archive.addfile(m, io.BytesIO(data))
            raw = json.dumps(report).encode()
            m = tarfile.TarInfo('recovery_manifest.json')
            m.size = len(raw)
            archive.addfile(m, io.BytesIO(raw))
        return path, selected

    def test_safe_extraction_and_no_clobber(self):
        archive, selected = self.make_archive('valid')
        destination = OUT / 'valid-records'
        result = r.extract_verified(archive, destination, selected, {})
        self.assertEqual(result['status'], 'PASS_LOCAL_RECOVERY_VERIFICATION')
        self.assertEqual((destination / 'arrays.npz').read_bytes(), b'abc')
        with self.assertRaises(FileExistsError):
            r.extract_verified(archive, destination, selected, {})

    def test_bad_archives_rejected_before_write(self):
        for case, option in [('corrupt', {'corrupt': True}), ('duplicate', {'duplicate': True}), ('symlink', {'symlink': True})]:
            archive, selected = self.make_archive(case, **option)
            destination = OUT / (case + '-records')
            with self.assertRaises(ValueError):
                r.extract_verified(archive, destination, selected, {})
            self.assertFalse(destination.exists())

    def test_remote_source_is_standalone_read_only(self):
        source = r.remote_source()
        tree = ast.parse(source)
        compile(tree, '<remote-read-only-recovery>', 'exec')
        self.assertLess(len('python3 -u -c ' + r.shlex.quote(source)), 28000)
        self.assertNotIn('subprocess', source)
        self.assertNotIn('archive.add(', source)
        self.assertNotIn('os.kill', source)
        self.assertNotIn('mkdir', source)
        self.assertNotIn('open(', source.replace('os.open(', '').replace('os.fdopen(', '').replace('tarfile.open(', ''))
        self.assertIn('signal.alarm(180)', source)

    def test_one_ssh_failure_preserves_capture(self):
        class Process:
            returncode = 255
            def wait(self, timeout):
                return self.returncode
        capture = OUT / 'mock-ssh-failure'
        with mock.patch.object(r.subprocess, 'Popen', return_value=Process()) as popen:
            with self.assertRaises(RuntimeError):
                r.launch(capture)
        self.assertEqual(popen.call_count, 1)
        command = popen.call_args.args[0]
        self.assertIn('ConnectionAttempts=1', command)
        self.assertIn('ServerAliveInterval=10', command)
        self.assertIn('ServerAliveCountMax=2', command)
        self.assertEqual(popen.call_args.kwargs['stdin'], r.subprocess.DEVNULL)
        status = json.loads((capture / 'status.json').read_text())
        self.assertEqual(status['returncode'], 255)
        self.assertEqual(status['status'], 'FAIL_READ_ONLY_BINARY_RECOVERY')
        self.assertFalse((capture / 'records').exists())

    def test_one_ssh_timeout_has_no_retry(self):
        class Process:
            returncode = None
            calls = 0
            kills = 0
            def wait(self, timeout):
                self.calls += 1
                if self.calls == 1:
                    raise r.subprocess.TimeoutExpired('mock-only', timeout)
                self.returncode = -9
                return -9
            def kill(self):
                self.kills += 1
        process = Process()
        capture = OUT / 'mock-ssh-timeout'
        with mock.patch.object(r.subprocess, 'Popen', return_value=process) as popen:
            with self.assertRaises(r.subprocess.TimeoutExpired):
                r.launch(capture)
        self.assertEqual((popen.call_count, process.calls, process.kills), (1, 2, 1))
        status = json.loads((capture / 'status.json').read_text())
        self.assertTrue(status['timeout'])
        self.assertFalse((capture / 'records').exists())


if __name__ == '__main__':
    OUT.mkdir()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RecoveryTests)
    with (OUT / 'test-output.txt').open('x') as output:
        result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    record = {'status': 'PASS' if result.wasSuccessful() else 'FAIL', 'tests_run': result.testsRun,
              'failures': len(result.failures), 'errors': len(result.errors),
              'script_sha256': r.digest((HERE / 'recover_binary_evidence.py').read_bytes()),
              'scope': 'Offline Python tests and POSIX-call mocks only; no SSH or remote filesystem action.'}
    with (OUT / 'result.json').open('x') as output:
        json.dump(record, output, indent=2)
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
