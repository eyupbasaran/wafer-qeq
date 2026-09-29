"""Six bounded offline ordinary-only transport checks; no SSH or SDK calls."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import permutation_ordinary_runtime_once as launcher
import runtime_once as transport
sys.path.insert(0, str(BASE / 'preloaded_transport_tests'))
from test_transport import synthetic_compile, identity
from test_runtime_transport import return_fixture


def fixture(root):
    compiled, prior, numerical, audit, path = synthetic_compile(root)
    retrieved = compiled / 'retrieved'
    for name, raw in {
        'elf_initializers.py': (BASE / 'permutation_storage_v1/elf_initializers.py').read_bytes(),
        'initializer-manifest.json': (BASE / 'partition_candidate_v1/initializer-manifest.json').read_bytes(),
        'permutation.npz': (BASE / 'partition_candidate_v1/permutation.npz').read_bytes(),
        'operation.json': b'{"synthetic":true}',
        'logs/compile.status.json': b'{"known_terminated":true,"returncode":0}',
    }.items():
        destination = retrieved / name
        destination.parent.mkdir(exist_ok=True, parents=True)
        destination.write_bytes(raw)
    proof = dict(files={p.relative_to(retrieved).as_posix():identity(p)
                       for p in retrieved.rglob('*') if p.is_file() and p.name != 'retrieval-manifest.json'})
    (retrieved / 'retrieval-manifest.json').write_text(json.dumps(proof))
    prior['receipt'] = identity(retrieved / 'retrieval-manifest.json')['sha256']
    audit.update(status='PASS_PERMUTED_ORDINARY_PRELAUNCH_AUDIT',
                 compile_receipt_sha256=prior['receipt'],
                 input_arrays_sha256=launcher.INPUT_SHA, permutation_sha256=launcher.PERMUTATION_SHA)
    for key, name in (('driver', 'driver.py'), ('capture_audit', 'audit.py'),
                      ('source_inspector', 'audit_attempt.py'), ('qualification_gate', 'GATE.md'),
                      ('protocol_checker', 'protocol_validation.py')):
        audit[key] = identity(BASE / 'permutation_known_answer_v1' / name)
    audit['initializer_inspector'] = identity(retrieved / 'elf_initializers.py')
    audit['initialized_memory_sha256'] = identity(retrieved / 'initialized-memory.json')['sha256']
    audit['initializer_manifest_sha256'] = identity(retrieved / 'initializer-manifest.json')['sha256']
    path.write_text(json.dumps(audit))
    return compiled, prior, numerical, audit, path


class OrdinaryTransportTests(unittest.TestCase):
    def test_compile_boundary_requires_complete_success_and_resolved_custody(self):
        root = BASE / 'permutation-compile-v1'
        op = dict(status='PASS_COMPILED_PERMUTED_OPERATOR', compile_invocations=1,
                  runtime_sessions_requested=0, scientific_entrypoints=0, input_arrays_sha256=launcher.INPUT_SHA,
                  permutation_seed=0, representation='symmetric-seed0-permutation',
                  stored_compute_images=1000, max_low_memory_end=46000)
        result = dict(status='PASS_COMPLETE_RETRIEVAL',operation_returncode=0,returncode=0,
                      ssh_processes_requested=1,job='permutation-compile-v1-full3000-operator',receipt_sha256='c'*64)
        intent = dict(manifest=dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-permutation-compile-v1',
                      input_arrays_sha256=launcher.INPUT_SHA,initializer_manifest_sha256=launcher.INITIALIZER_SHA,
                      permutation_archive_sha256=launcher.PERMUTATION_SHA,params=dict(max_local_nnz=1380)))
        compiler = dict(known_terminated=True,returncode=0)
        memory = dict(stored_compute_images=1000,max_low_memory_end=46000)
        initialized = dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS',compute_images=1000,
                           logical_elements_checked=3108000,matrix_bytes_checked=8976000)
        data = {'result.json':result,'intent.json':intent,'retrieved/logs/compile.status.json':compiler,
                'retrieved/memory.json':memory,'retrieved/initialized-memory.json':initialized}
        verified = dict(receipt_sha256='c'*64,operation=op,operation_returncode=0)
        def read(path): return json.dumps(data[path.relative_to(root).as_posix()]).encode()
        with patch.object(transport,'regular_bytes',side_effect=read), patch.object(launcher.s,'verify_return',return_value=verified):
            self.assertEqual(launcher.verify_compile(root)['receipt'],'c'*64)
            for target, field, value in ((op,'status','FAIL_EXACT_INITIALIZERS'),(op,'runtime_sessions_requested',1),
                    (compiler,'known_terminated',False),(memory,'max_low_memory_end',50000),
                    (initialized,'compute_images',999),(intent['manifest'],'input_arrays_sha256',transport.INPUT_SHA),
                    (result,'operation_returncode',2)):
                previous = target[field]; target[field] = value
                with self.subTest(field=field), self.assertRaises(ValueError): launcher.verify_compile(root)
                target[field] = previous

    def test_frozen_payload_is_ordinary_only_and_binds_v2_storage(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            compiled, prior, numerical, audit, path = fixture(root)
            target = root / 'permutation-ordinary-runtime-v999'
            packed = {}

            def pack(files):
                packed.update(files)
                return b'synthetic no-execution package'

            with patch.object(launcher, 'verify_compile', return_value=prior), \
                 patch.object(transport, 'check_preflight', return_value=numerical), \
                 patch.object(transport, 'pack', side_effect=pack):
                _, manifest, _ = launcher.freeze(target, compiled, path)
            self.assertEqual(manifest['qualification_scope'], 'permuted-ordinary-chi-known-answer-v1')
            self.assertEqual(manifest['initializer_revision'], 'permutation-storage-v1')
            self.assertEqual(manifest['runtime_sessions'], 1)
            self.assertEqual(manifest['compile_invocations'], 0)
            self.assertEqual(manifest['files']['elf_initializers.py'], audit['initializer_inspector'])
            self.assertEqual(manifest['files']['provenance/initialized-memory.json']['sha256'], audit['initialized_memory_sha256'])
            self.assertNotIn('provenance/original-initializer-inspector.py', packed)
            self.assertEqual(manifest['input_arrays_sha256'], launcher.INPUT_SHA)
            self.assertNotEqual(manifest['input_arrays_sha256'], manifest['original_input_arrays_sha256'])
            self.assertEqual(manifest['files']['permutation.npz']['sha256'], launcher.PERMUTATION_SHA)
            with patch.object(launcher, 'verify_compile', return_value=prior), patch.object(transport, 'check_preflight', return_value=numerical), patch.object(transport, 'pack', side_effect=pack):
                with self.assertRaises(FileExistsError): launcher.freeze(target, compiled, path)
            self.assertFalse(any('oracle' in name or name.endswith('.csl') for name in packed))
            self.assertFalse(json.loads((target / 'intent.json').read_text())['arm_shutdown'])

    def test_changed_source_or_proof_fails_before_attempt_write(self):
        for field in ('driver', 'capture_audit', 'protocol_checker', 'qualification_gate', 'source_inspector',
                      'initializer_inspector', 'build_files', 'initialized_memory_sha256', 'initializer_manifest_sha256',
                      'input_arrays_sha256', 'permutation_sha256'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                compiled, prior, numerical, audit, path = fixture(root)
                audit[field] = {'bytes': 1, 'sha256': 'f' * 64} if isinstance(audit[field], dict) else 'f' * 64
                path.write_text(json.dumps(audit))
                target = root / 'permutation-ordinary-runtime-v999'
                with patch.object(launcher, 'verify_compile', return_value=prior), \
                     patch.object(transport, 'check_preflight', return_value=numerical), \
                     patch.object(launcher.subprocess, 'run') as processes:
                    with self.assertRaises(ValueError):
                        launcher.freeze(target, compiled, path)
                    self.assertFalse(target.exists())
                    processes.assert_not_called()

    def test_failed_or_timed_out_transport_requests_only_one_process(self):
        for outcome in ('failure', 'timeout'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as td:
                target = Path(td) / 'permutation-ordinary-runtime-v999'
                manifest = dict(remote_namespace='/unused/synthetic-runtime', deadline_epoch=1, files={})
                prior = dict(job='synthetic-prior', namespace='/unused/synthetic-prior', receipt='0' * 64)

                def freeze(*args):
                    target.mkdir()
                    return b'fake', manifest, prior

                fake = (subprocess.CompletedProcess(args=[], returncode=255) if outcome == 'failure'
                        else subprocess.TimeoutExpired(cmd='MOCK SSH', timeout=2280))
                kw = dict(return_value=fake) if outcome == 'failure' else dict(side_effect=fake)
                with patch.object(launcher, 'freeze', side_effect=freeze), \
                     patch.object(launcher.subprocess, 'run', **kw) as calls, patch('builtins.print'):
                    self.assertEqual(launcher.launch(target, Path(td), Path(td)), 2)
                    self.assertEqual(calls.call_count, 1)
                    self.assertEqual(calls.call_args.kwargs['timeout'], 2280)
                result = json.loads((target / 'result.json').read_text())
                self.assertEqual(result['status'], 'FAIL_TRANSPORT')
                self.assertFalse(result['automatic_retry'])
                self.assertFalse(result['arm_shutdown'])

    def test_runtime_contract_bounds_and_guard_handoff(self):
        source = (BASE / 'permutation_ordinary_runtime_remote.py').read_text()
        tree = ast.parse(source)
        compile(source, 'ordinary-runtime-remote', 'exec')
        contract = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'contract')
        expected = {k.arg: ast.literal_eval(k.value) for k in contract.keywords}
        self.assertEqual(expected['status'], 'PASS_PERMUTED_ORDINARY_CHI_PROTOCOL_ONLY')
        self.assertEqual(expected['entrypoint_calls'], 1)
        self.assertEqual(expected['runtime_sessions'], 1)
        self.assertEqual(expected['kahan_entrypoint_calls'], 0)
        self.assertEqual(expected['matrix_h2d_operations'], 0)
        self.assertEqual(source.count("support.command('runtime'"), 1)
        self.assertNotIn("support.command('compile'", source)
        self.assertIn('type(driver.get(k)) is type(v)', source)
        self.assertIn('from elf_initializers import inspect_build', source)
        code = launcher.bootstrap()
        compile(code, 'ordinary-bootstrap', 'exec')
        self.assertLess(code.index("guard+['begin',job]"), code.index("guard+['received',prior_job"))
        self.assertNotIn("guard+['received',job", code)
        self.assertIn('time.monotonic()+2040', code)
        self.assertIn('time.time()+2100<deadline_epoch', code)
        self.assertEqual(launcher.BOUNDS['runtime_seconds'], 1800)
        self.assertEqual(launcher.BOUNDS['runner_seconds'], 1980)
        self.assertEqual(launcher.BOUNDS['outer_seconds'], 2040)
        self.assertEqual(launcher.BOUNDS['transport_seconds'], 2280)

    def test_retrieval_rejects_unresolved_child_and_changed_build(self):
        for defect in ('custody', 'build'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'return'
                intended, completion, _ = return_fixture(root)
                path = root / ('logs/runtime.status.json' if defect == 'custody' else 'build/bin/out.elf')
                path.write_bytes(b'{"known_terminated":false}' if defect == 'custody' else b'changed ELF')
                receipt = json.loads((root / 'retrieval-manifest.json').read_text())
                receipt['files'][path.relative_to(root).as_posix()] = identity(path)
                (root / 'retrieval-manifest.json').write_text(json.dumps(receipt))
                with self.assertRaises(ValueError): transport.verify_return(root,intended,completion['job'],completion)


if __name__ == '__main__':
    print(json.dumps(dict(scope='Offline transport contracts only; no real SSH or scientific execution',
          sources={str(path.relative_to(BASE)): identity(path) for path in (
              Path(__file__), BASE / 'permutation_ordinary_runtime_once.py', BASE / 'permutation_ordinary_runtime_remote.py',
              BASE / 'permutation_known_answer_v1/audit_attempt.py')}), indent=2), flush=True)
    unittest.main(verbosity=2)
