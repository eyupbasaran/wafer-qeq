"""Real same-depth local preparation + lifecycle.launch; only child process is stubbed."""
import ast,base64,importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive as d

class Integration(unittest.TestCase):
 def test_actual_package_prepare_and_launch_stub(self):
  # Preserve this fresh test directory. It is the same filesystem depth as the
  # prospective operation directory, and never an actual remote operation.
  stage=Path(tempfile.mkdtemp(prefix='compile-test-stage-',dir=d.SOURCE))
  (stage/'STAGING_ONLY.json').write_text(json.dumps(dict(network_connections=0,compiler_calls=0,
    subprocess_is_stub=True,operational_authorization=False,source=str(d.HERE)),indent=2))
  made=d.outputs()
  for name,raw in made.items():(stage/name).write_bytes(raw)
  for name in ('derive.py','test_derive.py','test_integration.py','READINESS.md'):
   (stage/name).write_bytes((d.HERE/name).read_bytes())
  (stage/'tests-v1').mkdir()
  (stage/'tests-v1/result.json').write_bytes((d.HERE/'tests-v1/result.json').read_bytes())
  oldpath=list(sys.path);sys.path.insert(0,str(stage))
  try:
   sd=d.load(stage/'derive.py','staged_variant_deriver')
   with d.bind('derive',sd):
    c=d.load(stage/'control.py','staged_variant_control')
    collector=d.load(stage/'collector.py','staged_variant_collector')
    with d.bind('collector',collector):
     life=d.load(stage/'lifecycle.py','staged_variant_lifecycle')
    self.assertIs(life.derive,sd);self.assertIs(life.collector,collector)
    self.assertEqual(c.ROOT,d.HERE.parents[4])
    self.assertEqual(c.CANDIDATE,d.SOURCE)
    self.assertEqual(c.CANDIDATE_SHA,d.CANDIDATE_SHA)
    self.assertEqual(c.r.JOB,d.JOB);self.assertEqual(c.r.NAMESPACE,d.NAMESPACE)
    # Keep actual candidate, all four inputs, helper pins, parent receipt,
    # component qualification and complete ELF/CSR checks real.
    with mock.patch('subprocess.run',side_effect=AssertionError('No process allowed during preparation')):
     paths=c.package_paths();c.prepare(d.PRIOR_RECEIPT);files,prior=c.payload()
    cm=d.read(d.SOURCE/'candidate-v1/manifest.json')
    self.assertEqual(len(paths),46)
    self.assertEqual(paths['candidate-manifest.json'],d.SOURCE/'candidate-v1/manifest.json')
    self.assertEqual(paths['permutation.npz'],d.SOURCE/'candidate-v1/permutation.npz')
    self.assertEqual({n[7:] for n in paths if n.startswith('source/')},set(cm['sources']))
    for n,pin in cm['carried_parent_files'].items():self.assertEqual(d.ident((d.SOURCE/'candidate-v1'/n).read_bytes()),pin)
    # Actual generated remote provenance checker: no entrypoint invocation.
    code=c.r.verify_sources_contract
    code(cm,d.read(d.SOURCE/'candidate-v1/initializer-manifest.json'))
    packaged_root=stage/'package-proof';packaged_root.mkdir()
    for name,raw in files.items():
     path=packaged_root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    package_manifest=dict(candidate_manifest_sha256=d.CANDIDATE_SHA,
      initializer_manifest_sha256=c.INITIALIZER_SHA,files={n:d.ident(raw) for n,raw in files.items()})
    self.assertEqual(c.r.verify_sources(packaged_root,package_manifest),
                     d.read(d.SOURCE/'candidate-v1/initializer-manifest.json'))
    wrong=dict(package_manifest,candidate_manifest_sha256='0'*64)
    with self.assertRaises(ValueError):c.r.verify_sources(packaged_root,wrong)
    calls=[]
    def stub(command,*,input,stdout,stderr,timeout):
     calls.append(command);self.assertEqual(timeout,120);self.assertEqual(command,c.SSH)
     text=input.decode();header={}
     for node in ast.parse(text).body:
      if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
       try:header[node.targets[0].id]=ast.literal_eval(node.value)
       except (ValueError,TypeError):pass
     for n,v in dict(namespace=d.NAMESPACE,job=d.JOB,prior_job=d.PRIOR_JOB,
                     prior_namespace=d.PRIOR_NAMESPACE,prior_receipt=d.PRIOR_RECEIPT).items():self.assertEqual(header[n],v)
     self.assertIn(d.STATUS,text)
     packed=base64.b64decode(header['package64'],validate=True)
     self.assertEqual(c.t.sha(packed),header['package_sha'])
     intent=d.read(stage/'attempt-v1/intent.json');manifest=intent['manifest']
     self.assertEqual(manifest['schema'],d.SCHEMA)
     self.assertEqual(manifest['bounds']['compile_seconds'],600)
     self.assertEqual(manifest['transport_contract']['outer_seconds'],840)
     self.assertIn('child.wait(timeout=840)',text)
     self.assertEqual(manifest['candidate_manifest_sha256'],d.CANDIDATE_SHA)
     self.assertEqual(manifest['predecessor'],prior)
     li=life.expected_launch_intent(c,manifest,packed)
     ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=d.JOB,namespace=d.NAMESPACE,
       deadline_epoch=manifest['deadline_epoch'],operation_complete=False,evidence_retrieved=False,
       automatic_retry=False,launch_intent_sha256=c.t.sha(json.dumps(li,indent=2,allow_nan=False).encode()),pid=4242)
     stdout.write(('DETACHED '+json.dumps(ack)+'\n').encode())
     return types.SimpleNamespace(returncode=0)
    with mock.patch('subprocess.run',side_effect=stub):
     rc=life.launch(c)
    self.assertEqual(rc,0);self.assertEqual(len(calls),1)
    result=d.read(stage/'attempt-v1/launch-result.json')
    self.assertEqual(result['status'],'PASS_DETACHED_PROCESS_CREATED_ONLY')
    self.assertFalse(result['operation_complete']);self.assertFalse(result['evidence_retrieved'])
    with mock.patch('subprocess.run',side_effect=AssertionError('No retry')):
     with self.assertRaises(ValueError):life.launch(c)
    print(json.dumps(dict(status='PASS_LOCAL_STAGED_LIFECYCLE_STUB_ONLY',staging=str(stage),
     network_connections=0,compiler_calls=0,sdk_sessions=0,subprocess_stub_calls=1,
     candidate_manifest_sha256=d.CANDIDATE_SHA,parent_receipt=d.PRIOR_RECEIPT)))
  finally:sys.path[:]=oldpath
if __name__=='__main__':unittest.main()

