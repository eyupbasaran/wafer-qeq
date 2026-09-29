"""Same-depth actual package/preparation/import/dispatch-input test; no subprocess."""
import ast,contextlib,io,json,tempfile,types,unittest
from pathlib import Path
import derive as d
SHA='883656d3a91b9a0f2b40d37cb25135deb69e918a0a18b47fe9d1852ea509183b'

class Integration(unittest.TestCase):
    def test_actual_sources_same_depth_prepare_and_launch_stub(self):
        stage=Path(tempfile.mkdtemp(prefix='packing-compile-integration-',dir=d.BASE))
        for name in ('derive.py','test_control.py','test_integration.py','READINESS.md'):
            (stage/name).write_bytes((d.HERE/name).read_bytes())
        for name in ('tests-v1/result.json','integration-tests-v1/result.json'):
            p=stage/name;p.parent.mkdir();v=d.read(d.HERE/'tests-v1/result.json')
            v['synthetic_staging_admission_only']=True;p.write_text(json.dumps(v))
        sd=d.load(stage/'derive.py','packing_staging_derive');sd.generate(SHA)
        collector=sd.load(stage/'collector.py','packing_staging_collector')
        with sd.bind('derive',sd),sd.bind('collector',collector):
            c=sd.load(stage/'control.py','packing_staging_control');life=sd.load(stage/'lifecycle.py','packing_staging_lifecycle')
            with contextlib.redirect_stdout(io.StringIO()):c.prepare(sd.PRIOR_RECEIPT)
            files,prior=c.payload()
            self.assertEqual(c.ROOT,d.ROOT);self.assertEqual(c.CANDIDATE,d.CANDIDATE)
            self.assertTrue(c.TRANSPORT.is_file());self.assertTrue(c.ACK_TEMPLATE.is_file())
            self.assertEqual(set(files),{'source/kernel.csl','source/layout.csl','candidate-manifest.json','remote.py','process_support.py','elf_gate.py'})
            self.assertFalse(any(n.endswith('.npz') or 'oracle' in n or 'driver' in n for n in files))
            # The real generated remote verifier reads exact packaged bytes.
            package=stage/'package-check';package.mkdir()
            for name,raw in files.items():p=package/name;p.parent.mkdir(exist_ok=True);p.write_bytes(raw)
            manifest=dict(candidate_manifest_sha256=SHA,files={n:d.ident(v) for n,v in files.items()})
            self.assertIsNone(c.r.verify_sources(package,manifest))
            calls=[]
            def stub(command,**kw):
                calls.append(command);self.assertEqual(command,c.SSH);self.assertEqual(kw['timeout'],120)
                text=kw['input'].decode();bindings={}
                for node in ast.parse(text).body:
                    if not isinstance(node,ast.Assign):break
                    if len(node.targets)==1 and isinstance(node.targets[0],ast.Name):bindings[node.targets[0].id]=ast.literal_eval(node.value)
                for name,value in dict(namespace=sd.NAMESPACE,job=sd.JOB,prior_job=sd.PRIOR_JOB,
                    prior_namespace=sd.PRIOR_NAMESPACE,prior_receipt=sd.PRIOR_RECEIPT).items():self.assertEqual(bindings[name],value)
                intent=d.read(stage/'attempt-v1/intent.json');m=intent['manifest']
                self.assertEqual(m['schema'],sd.SCHEMA);self.assertEqual(m['params'],{'cases':14,'capacity':1276})
                self.assertEqual((m['compile_invocations'],m['runtime_sessions']),(1,0))
                self.assertEqual(m['bounds']['compile_seconds'],600)
                expected=life.expected_launch_intent(c,m,(stage/'attempt-v1/package.tar.gz').read_bytes())
                ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=sd.JOB,namespace=sd.NAMESPACE,
                    deadline_epoch=m['deadline_epoch'],operation_complete=False,evidence_retrieved=False,automatic_retry=False,pid=12345,
                    launch_intent_sha256=c.t.sha(json.dumps(expected,indent=2,allow_nan=False).encode()))
                kw['stdout'].write(('DETACHED '+json.dumps(ack)+'\n').encode());return types.SimpleNamespace(returncode=0)
            real=life.subprocess.run;life.subprocess.run=stub
            try:
                with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(life.launch(c),0)
                with self.assertRaisesRegex(ValueError,'fresh compile'):life.launch(c)
            finally:life.subprocess.run=real
            self.assertEqual(len(calls),1)
            query=c.ack_query('a'*64);compile(query,'packing-ack-stub-only','exec')
            for text in (sd.JOB,sd.NAMESPACE,sd.STATUS,'shutdown_timer_cancelled'):self.assertIn(text,query)
            (stage/'SYNTHETIC_ONLY.json').write_text(json.dumps(dict(status='PASS_NO_PROCESS_PREPARE_PACKAGE_AND_LAUNCH_STUB',
                real_subprocesses=0,remote_compilers=0,source_candidate=SHA)))

if __name__=='__main__':unittest.main()
