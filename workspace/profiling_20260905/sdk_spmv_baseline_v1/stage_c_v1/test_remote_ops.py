"""Local-only transport tests. All subprocess calls are mocked; no SSH or SDK."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote_ops as ops


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive_bytes(entries):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as tar:
        for name, data, kind in entries:
            item = tarfile.TarInfo(name)
            item.type = kind
            item.size = len(data) if kind == tarfile.REGTYPE else 0
            if kind == tarfile.SYMTYPE:
                item.linkname = "outside"
            tar.addfile(item, io.BytesIO(data) if item.isfile() else None)
    return stream.getvalue()


def package(extra=None):
    files = {"run_campaign.py": b"# synthetic: must never execute\n"}
    files.update(extra or {})
    manifest = {"scope": {"builds": 1, "scalar_calls": 8, "physical_endpoint": None},
                "files": {n: {"bytes": len(d), "sha256": digest(d)} for n, d in files.items()}}
    raw_manifest = json.dumps(manifest).encode()
    entries = [(n, d, tarfile.REGTYPE) for n, d in files.items()]
    entries.append(("package_manifest.json", raw_manifest, tarfile.REGTYPE))
    return archive_bytes(entries), raw_manifest, entries


class RemoteOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.here = Path(self.tmp.name)
        self.here_patch = patch.object(ops, "HERE", self.here)
        self.here_patch.start()

    def tearDown(self):
        self.here_patch.stop()
        self.tmp.cleanup()

    def execute_deploy(self, data=None, archive_sha=None, manifest_sha=None, size=None, root=None):
        default, manifest, _ = package()
        data = default if data is None else data
        root = root or self.here / "remote"
        args = ["remote", str(root), archive_sha or digest(data),
                manifest_sha or digest(manifest), str(len(data) if size is None else size)]
        stdin = types.SimpleNamespace(buffer=io.BytesIO(data))
        with patch.object(sys, "argv", args), patch.object(sys, "stdin", stdin), \
             patch("shutil.disk_usage", return_value=types.SimpleNamespace(free=8 * 1024**3)), \
             patch("subprocess.Popen", return_value=types.SimpleNamespace(pid=12345)) as popen, \
             contextlib.redirect_stdout(io.StringIO()):
            exec(compile(ops.DEPLOY, "<mock-remote-deploy>", "exec"), {})
            return root, popen.call_count

    def local_report(self):
        data, manifest, _ = package()
        (self.here / "package-v1.tar.gz").write_bytes(data)
        report = {"archive_sha256": digest(data), "archive_bytes": len(data),
                  "manifest_sha256": digest(manifest)}
        (self.here / "package-v1.json").write_text(json.dumps(report))
        return report

    def retrieval_archive(self, files=None, bad_hash=False, extra_entries=()):
        files = files or {"completed.json": b"{}"}
        records = {n: {"bytes": len(d), "sha256": "0" * 64 if bad_hash else digest(d)}
                   for n, d in files.items()}
        entries = [(n, d, tarfile.REGTYPE) for n, d in files.items()]
        entries.append(("retrieval-manifest.json", json.dumps({"files": records}).encode(), tarfile.REGTYPE))
        entries.extend(extra_entries)
        return archive_bytes(entries)

    def local_retrieve(self, data, returncode=0):
        self.local_report()
        def fake_run(*args, **kwargs):
            kwargs["stdout"].write(data)
            return types.SimpleNamespace(returncode=returncode, stderr=b"mock stderr")
        with patch.object(ops, "verify_package", return_value={}) as verify, \
             patch.object(ops.subprocess, "run", side_effect=fake_run) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            ops.retrieve()
            return run.call_count, verify.call_count

    def test_all_embedded_programs_compile(self):
        for name in ("PROBE", "DEPLOY", "STATUS", "RETRIEVE"):
            compile(getattr(ops, name), "<remote-" + name + ">", "exec")

    def test_ssh_argv_preserves_one_attempt_and_quoted_program(self):
        command = ops.ssh_command(ops.DEPLOY, "/tmp/a b", "h'ash")
        self.assertEqual(command[0], "ssh")
        self.assertIn("ConnectionAttempts=1", command)
        self.assertEqual(command.count(ops.HOST), 1)
        self.assertIn("'/tmp/a b'", command[-1])
        self.assertIn("python3 -c ", command[-1])

    def test_remote_valid_deploy_one_launch(self):
        root, launches = self.execute_deploy()
        self.assertEqual(launches, 1)
        self.assertEqual(json.loads((root / "launch.json").read_text())["pid"], 12345)
        self.assertTrue((root / "input-package.tar.gz").is_file())

    def test_remote_hash_and_size_fail_before_namespace(self):
        for kwargs in ({"archive_sha": "0" * 64}, {"size": 1}, {"manifest_sha": "0" * 64}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.execute_deploy(**kwargs)
            self.assertFalse((self.here / "remote").exists())

    def test_remote_existing_namespace_unchanged(self):
        root = self.here / "remote"
        root.mkdir()
        marker = root / "preserved"
        marker.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "Namespace exists"):
            self.execute_deploy()
        self.assertEqual(marker.read_bytes(), b"keep")
        self.assertEqual(list(root.iterdir()), [marker])

    def test_remote_unsafe_and_duplicate_members_before_namespace(self):
        _, manifest, entries = package()
        bad = [("../escape", b"x", tarfile.REGTYPE), ("/absolute", b"x", tarfile.REGTYPE),
               ("a:bad", b"x", tarfile.REGTYPE), ("a\\bad", b"x", tarfile.REGTYPE),
               ("link", b"", tarfile.SYMTYPE),
               entries[0]]
        for member in bad:
            with self.subTest(member=member), self.assertRaises(ValueError):
                self.execute_deploy(data=archive_bytes(entries + [member]), manifest_sha=digest(manifest))
            self.assertFalse((self.here / "remote").exists())

    def test_remote_manifest_member_hash_fail_before_namespace(self):
        _, manifest, entries = package()
        entries[0] = (entries[0][0], b"corrupt", tarfile.REGTYPE)
        with self.assertRaisesRegex(ValueError, "Member differs"):
            self.execute_deploy(data=archive_bytes(entries), manifest_sha=digest(manifest))
        self.assertFalse((self.here / "remote").exists())

    def test_local_deploy_success_and_reentry_no_ssh(self):
        self.local_report()
        reply = types.SimpleNamespace(returncode=0, stdout=b'{"pid":12345}', stderr=b"")
        with patch.object(ops, "verify_package", return_value={}), \
             patch.object(ops.subprocess, "run", return_value=reply) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            ops.deploy()
            self.assertEqual(run.call_count, 1)
            with self.assertRaisesRegex(ValueError, "no retry"):
                ops.deploy()
            self.assertEqual(run.call_count, 1)

    def test_local_deploy_archive_change_prevents_ssh(self):
        self.local_report()
        (self.here / "package-v1.tar.gz").write_bytes(b"changed")
        with patch.object(ops, "verify_package", return_value={}), \
             patch.object(ops.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "Archive changed"):
                ops.deploy()
            run.assert_not_called()
        self.assertFalse((self.here / "deploy-intent-v1.json").exists())

    def test_local_deploy_ssh_failure_consumes_intent_and_captures(self):
        self.local_report()
        with patch.object(ops, "verify_package", return_value={}), \
             patch.object(ops.subprocess, "run", side_effect=subprocess.TimeoutExpired("mock", 1)) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                ops.deploy()
            self.assertEqual(run.call_count, 1)
        self.assertTrue((self.here / "deploy-intent-v1.json").is_file())
        self.assertIsNone(json.loads((self.here / "deploy-capture-v1.json").read_text())["returncode"])

    def test_local_retrieval_valid_and_no_clobber(self):
        self.assertEqual(self.local_retrieve(self.retrieval_archive()), (1, 1))
        original = (self.here / "evidence-v1.tar.gz").read_bytes()
        with patch.object(ops.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "already entered"):
                ops.retrieve()
            run.assert_not_called()
        self.assertEqual((self.here / "evidence-v1.tar.gz").read_bytes(), original)

    def test_local_retrieval_hash_failure_preserves_archive_no_extraction(self):
        with self.assertRaisesRegex(ValueError, "Retrieved hash differs"):
            self.local_retrieve(self.retrieval_archive(bad_hash=True))
        self.assertTrue((self.here / "evidence-v1.tar.gz").is_file())
        self.assertFalse((self.here / "evidence-v1").exists())

    def test_local_retrieval_failure_return_preserves_partial(self):
        with self.assertRaisesRegex(ValueError, "Retrieval failed"):
            self.local_retrieve(b"partial", returncode=2)
        self.assertEqual((self.here / "evidence-v1.tar.gz").read_bytes(), b"partial")
        self.assertFalse((self.here / "evidence-v1").exists())

    def test_local_retrieval_bad_path_and_link_rejected(self):
        for index, item in enumerate((("../escape", b"x", tarfile.REGTYPE),
                                      ("a\\bad", b"x", tarfile.REGTYPE),
                                      ("link", b"", tarfile.SYMTYPE))):
            subdir = self.here / str(index)
            subdir.mkdir()
            with patch.object(ops, "HERE", subdir), self.assertRaises(ValueError):
                self.local_retrieve(self.retrieval_archive(extra_entries=(item,)))
            self.assertFalse((subdir / "evidence-v1").exists())

    def test_remote_retrieval_without_terminal_record_rejected(self):
        with patch.object(sys, "argv", ["remote", str(self.here)]):
            with self.assertRaisesRegex(ValueError, "no terminal record"):
                exec(compile(ops.RETRIEVE, "<mock-remote-retrieve>", "exec"), {})

    def test_remote_status_read_only(self):
        (self.here / "completed.json").write_text('{"status":"done"}')
        before = sorted(p.name for p in self.here.iterdir())
        stream = io.StringIO()
        with patch.object(sys, "argv", ["remote", str(self.here)]), contextlib.redirect_stdout(stream):
            exec(compile(ops.STATUS, "<mock-remote-status>", "exec"), {})
        self.assertEqual(json.loads(stream.getvalue())["completed.json"]["status"], "done")
        self.assertEqual(sorted(p.name for p in self.here.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
