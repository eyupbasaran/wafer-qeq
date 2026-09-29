"""Exercise the actual generated lifecycle.launch without any process execution."""
import ast,hashlib,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive as d
raw=(d.PARENT.parent/'test_derive.py').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ef632543d55022f4546dce8b3fd1283386710636920f97e3f867c8ceb5b8f7b0'
s=raw.decode().replace("'runtime_control_v3'","'runtime_control_v4'")
exec(compile(s[:s.index("if __name__=='__main__':")],'<preserved source/package tests>','exec'),globals())
RECEIPT='49ea27f986a4f4f3dc04311a98b3a85f4e655b8c8bc35261a552e444cf06ec77'

class LifecycleTests(unittest.TestCase):
    def test_actual_closed_predecessor_and_closure(self):
        proof=d.predecessor(RECEIPT)
        self.assertEqual(proof['receipt_sha256'],RECEIPT)
        self.assertEqual(d.failure_closure()['identity']['sha256'],d.DIAGNOSTIC_SHA)
        self.assertEqual(d.JOB,'qeq-vector-fill-profile-compile-v2-20260923')
        self.assertEqual(d.NAMESPACE,'/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v2')

    def run_launch(self,adapter,expect_good):
        made=d.outputs();captured=[]
        life=types.ModuleType('test_vector_lifecycle');life.__file__=str(d.HERE/'lifecycle.py')
        with mock.patch.dict(sys.modules,{'derive':adapter,'collector':types.ModuleType('collector')}):
            exec(compile(made['lifecycle.py'],life.__file__,'exec'),life.__dict__)
        bootstrap,transport=d.bootstrap_source()
        with tempfile.TemporaryDirectory(prefix='vector-lifecycle-test-') as temporary:
            root=Path(temporary)
            t=types.SimpleNamespace(item=d.ident,sha=lambda v:hashlib.sha256(v).hexdigest(),
                GUARD_SHA='a'*64,pack=lambda v:json.dumps({k:value.hex() for k,value in v.items()},sort_keys=True).encode(),
                save=lambda path,value:path.write_text(json.dumps(value,indent=2)),regular_bytes=lambda path:path.read_bytes())
            c=types.SimpleNamespace(HERE=root,need=d.need,t=t,SSH=['FORBIDDEN_SSH'],
                payload=lambda:({'source/kernel.csl':b'fixture'},dict(receipt_sha256=RECEIPT)),
                r=types.SimpleNamespace(JOB=d.JOB,NAMESPACE=d.NAMESPACE,BOUNDS={'outer_seconds':1440},PARAMS={'width':40,'height':25}),
                CANDIDATE_SHA=d.b.CANDIDATE_SHA,INITIALIZER_SHA=d.b.INITIALIZER_SHA)
            def fake_run(command,*,input,stdout,stderr,timeout):
                captured.append(input);self.assertEqual(command,['FORBIDDEN_SSH']);self.assertEqual(timeout,120)
                prefix=input.decode().splitlines()[:9]
                values={}
                for line in prefix:
                    name,value=line.split('=',1);values[name]=ast.literal_eval(value)
                self.assertEqual(values['prior_job'],d.PRIOR_JOB)
                self.assertEqual(values['prior_namespace'],d.PRIOR_NAMESPACE)
                self.assertEqual(values['prior_receipt'],RECEIPT)
                self.assertEqual(values['namespace'],d.NAMESPACE);self.assertEqual(values['job'],d.JOB)
                intent=json.loads((root/'attempt-v1/intent.json').read_text());manifest=intent['manifest']
                self.assertEqual(manifest['schema'],'vector-fill-profile-compile-v2')
                self.assertEqual(manifest['predecessor']['receipt_sha256'],RECEIPT)
                packed=(root/'attempt-v1/package.tar.gz').read_bytes()
                expected=life.expected_launch_intent(c,manifest,packed)
                ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=d.JOB,namespace=d.NAMESPACE,
                    deadline_epoch=transport['deadline_epoch'],operation_complete=False,evidence_retrieved=False,
                    automatic_retry=False,pid=123,launch_intent_sha256=t.sha(json.dumps(expected,indent=2,allow_nan=False).encode()))
                stdout.write(('DETACHED '+json.dumps(ack)+'\n').encode())
                return types.SimpleNamespace(returncode=0)
            with mock.patch.object(life.subprocess,'run',side_effect=fake_run),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')):
                rc=life.launch(c)
            self.assertEqual(len(captured),1)
            result=json.loads((root/'attempt-v1/launch-result.json').read_text())
            self.assertEqual(rc,0 if expect_good else 2)
            self.assertEqual(result['status'],'PASS_DETACHED_PROCESS_CREATED_ONLY' if expect_good else 'FAIL_DETACHED_DISPATCH')
            if not expect_good:self.assertIn('error',result)

    def test_actual_launch_stdin_has_all_v4_predecessor_and_v2_target_fields(self):
        self.run_launch(d,True)

    def test_old_derive_import_reproduces_and_detects_original_failure(self):
        wrong=types.SimpleNamespace(bootstrap_source=d.bootstrap_source,
            PRIOR_JOB='qeq-cho105-paired-operator-runtime-v3-20260923',
            PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v3')
        self.run_launch(wrong,False)

if __name__=='__main__':unittest.main(verbosity=2)
