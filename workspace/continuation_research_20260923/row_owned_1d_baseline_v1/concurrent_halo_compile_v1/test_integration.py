"""Actual generated prepare/lifecycle/ACK path exercise with subprocess denied.

The retained same-depth staging directory is synthetic-only. Its test admission
record cannot be used for an operational launch. No SSH process is created.
"""
import ast, contextlib, io, json, shutil, sys, tempfile, types, unittest
from pathlib import Path
import derive as d

class Integration(unittest.TestCase):
    def test_actual_same_depth_prepare_launch_input_and_ack(self):
        stage = Path(tempfile.mkdtemp(prefix='halo-compile-integration-', dir=d.BASE))
        for name in ('derive.py','elf_metadata.py','test_control.py','test_integration.py','READINESS.md'):
            (stage/name).write_bytes((d.HERE/name).read_bytes())
        for name in ('tests-v1/result.json','integration-tests-v1/result.json'):
            path = stage/name; path.parent.mkdir()
            value = d.read(d.HERE/'tests-v1/result.json')
            value['synthetic_staging_admission_only'] = True
            path.write_text(json.dumps(value))
        sd = d.load(stage/'derive.py', 'synthetic_halo_compile_deriver')
        made = sd.outputs()
        for name, raw in made.items(): (stage/name).write_bytes(raw)
        collector = sd.load(stage/'collector.py', 'synthetic_halo_collector')
        with sd.bind('derive', sd), sd.bind('collector', collector):
            c = sd.load(stage/'control.py', 'synthetic_halo_control')
            life = sd.load(stage/'lifecycle.py', 'synthetic_halo_lifecycle')
            with contextlib.redirect_stdout(io.StringIO()): c.prepare(sd.PRIOR_RECEIPT)
            files, prior = c.payload()
            self.assertEqual(c.ROOT, d.ROOT)
            self.assertEqual(c.TRANSPORT.resolve(), (d.ROOT/'continuation_research_20260912/full3000_operator_v1/runtime_once.py').resolve())
            self.assertEqual(c.CANDIDATE, d.CANDIDATE)
            self.assertEqual(len([n for n in files if n.startswith('source/')]), 16)
            self.assertEqual(set(files), set(c.package_paths()))
            self.assertIn('metadata.npz', files); self.assertIn('elf_metadata.py', files)
            self.assertFalse(any('oracle' in n or 'fixture' in n or 'csr' in n or 'permutation' in n for n in files))
            calls = []
            def denied_real_subprocess(command, **kwargs):
                # This is the only process boundary exercised: no subprocess is called.
                calls.append(command)
                self.assertEqual(command, c.SSH); self.assertEqual(kwargs['timeout'], 120)
                text = kwargs['input'].decode(); tree = ast.parse(text)
                bindings = {}
                for node in tree.body:
                    if not isinstance(node, ast.Assign): break
                    if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                        bindings[node.targets[0].id] = ast.literal_eval(node.value)
                self.assertEqual(bindings['namespace'], sd.NAMESPACE)
                self.assertEqual(bindings['job'], sd.JOB)
                self.assertEqual(bindings['prior_job'], sd.PRIOR_JOB)
                self.assertEqual(bindings['prior_namespace'], sd.PRIOR_NAMESPACE)
                self.assertEqual(bindings['prior_receipt'], sd.PRIOR_RECEIPT)
                intent = d.read(stage/'attempt-v1/intent.json'); manifest = intent['manifest']
                self.assertEqual(manifest['schema'], sd.SCHEMA)
                self.assertEqual(manifest['bounds']['compile_seconds'], 600)
                self.assertEqual(manifest['runtime_sessions'], 0)
                self.assertEqual(manifest['compile_invocations'], 1)
                packed = (stage/'attempt-v1/package.tar.gz').read_bytes()
                expected = life.expected_launch_intent(c, manifest, packed)
                ack = dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY', job=sd.JOB, namespace=sd.NAMESPACE,
                    deadline_epoch=manifest['deadline_epoch'], operation_complete=False, evidence_retrieved=False,
                    automatic_retry=False, pid=12345,
                    launch_intent_sha256=c.t.sha(json.dumps(expected, indent=2, allow_nan=False).encode()))
                kwargs['stdout'].write(('DETACHED '+json.dumps(ack)+'\n').encode())
                return types.SimpleNamespace(returncode=0)
            real_run = life.subprocess.run; life.subprocess.run = denied_real_subprocess
            try:
                with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(life.launch(c), 0)
                with self.assertRaisesRegex(ValueError, 'fresh compile'): life.launch(c)
            finally: life.subprocess.run = real_run
            self.assertEqual(len(calls), 1)
            query = c.ack_query('a'*64); compile(query, 'no-execution-ack', 'exec')
            self.assertIn(sd.STATUS, query); self.assertIn(sd.JOB, query); self.assertIn(sd.NAMESPACE, query)
            self.assertIn('shutdown_timer_cancelled', query)
            with (stage/'SYNTHETIC_ONLY.json').open('x') as out:
                json.dump(dict(status='PASS_PREPARE_LAUNCH_STUB_NO_PROCESS', subprocess_calls_executed=0,
                    process_boundary_stubs=1, candidate_manifest_sha256=sd.CANDIDATE_SHA), out, indent=2)

if __name__ == '__main__': unittest.main()
