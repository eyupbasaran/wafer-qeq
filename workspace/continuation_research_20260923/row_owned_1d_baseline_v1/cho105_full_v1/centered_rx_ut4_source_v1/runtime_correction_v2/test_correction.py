"""Read actual test/ACK schemas; synthetic preparation completes without any process."""
import ast,contextlib,importlib.util,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive as d
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
 def test_only_three_local_sources_change(self):
  made,b=d.generated()
  self.assertEqual(b['correction']['changed'],['prepare_outer.py','finalize_outer.py','validate_actual.py'])
  for n in ('contract.py','driver.py','check_session.py','finalize.py','rebind_support.py','compare_parent.py'):
   self.assertEqual(made[n],(d.OLD/n).read_bytes())
  self.assertNotIn("n.endswith('/result.json')",made['prepare_outer.py'].decode())
 def test_actual_qualification_schemas_and_negative_test(self):
  rb=load(d.OLD/'rebind_support.py','centered_v2_actual_qualifiers');q=rb.qualification_paths(d.OLD)
  for key in d.TEST_KEYS[:-1]:
   t=json.loads(q[key].read_bytes());self.assertTrue(t['passed'] and t['known_terminated'] and t['returncode']==0 and t['failure'] is None)
  self.assertNotIn('actual-compile-acknowledgement-v1/result.json',d.TEST_KEYS)
  self.assertNotIn('actual-compile-attempt-v1/result.json',d.TEST_KEYS)
 def test_real_prepare_body_mocked_external_gate_and_artifacts(self):
  made,_=d.generated();text=made['prepare_outer.py'].decode();tree=ast.parse(text)
  body=ast.get_source_segment(text,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='prepare'))
  rb=load(d.OLD/'rebind_support.py','centered_mock_qualification_paths');actual=rb.qualification_paths(d.OLD)
  with tempfile.TemporaryDirectory(prefix='centered-v2-prepare-mock-',dir=d.ARM) as temp:
   root=Path(temp);out=root/'runtime_control_v2';compile_dir=root/'compiled';compile_dir.mkdir();here=root/'runtime_v2';here.mkdir()
   fixture=here/'fixture-v1';fixture.mkdir()
   for n in ('driver.py','contract.py'):(here/n).write_bytes(made[n])
   for n in ('manifest.json','driver-inputs.npz'):(fixture/n).write_bytes(b'SYNTHETIC_INPUT_ONLY')
   elf=b'SYNTHETIC_BUILD_ONLY';(compile_dir/'build').mkdir();(compile_dir/'build/image.elf').write_bytes(elf)
   memory=dict(max_low_memory_end=44320);initialized=dict(status='synthetic')
   for n,value in [('memory.json',memory),('initialized-memory.json',initialized),('initializer-manifest.json',{})]:
    (compile_dir/n).write_text(json.dumps(value))
   records={'build/image.elf':d.ident(elf)}
   (compile_dir/'retrieval-manifest.json').write_text(json.dumps(dict(files=records)))
   # Real successful ACK/delivery shapes, without pretend bounded-test fields.
   ack=root/'ack.json';ack.write_text(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED')))
   delivery=root/'delivery.json';delivery.write_text(json.dumps(dict(status='PASS_COMPLETE_RETRIEVAL')))
   q={k:actual[k] for k in d.TEST_KEYS[:-1]};q['qualification-schema-tests']=actual['runtime-tests']
   q['actual-compile-acknowledgement-v1/result.json']=ack;q['actual-compile-attempt-v1/result.json']=delivery
   support=b'pass\n';remote=b"BOUNDS={'runtime_seconds':1200}\ndef validate_provenance(files):return {'synthetic':True}\n"
   generated={'process_support.py':support,'remote_once.py':remote};calls=[]
   scope=dict(HERE=here,OUT=out,COMPILED=compile_dir,BOUNDED_TEST_KEYS=d.TEST_KEYS,identity=d.ident,need=d.need,
    read=lambda p:json.loads(Path(p).read_bytes()),write=lambda p,v:Path(p).write_text(json.dumps(v)),bounds=lambda s:dict(runtime_seconds=s),
    compile_gate=lambda r:calls.append(('compilegate',r)) or dict(actual_gate_is_mocked=True),
    parent=lambda:types.SimpleNamespace(RECORDS={},driver_cli=lambda *a:[]),
    driver=types.SimpleNamespace(preflight=lambda *a:calls.append(('driver_preflight',)),file_id=lambda p:d.ident(Path(p).read_bytes())),
    c=types.SimpleNamespace(load_fixture=lambda *a:calls.append(('fixture',)),closed_json=lambda b:json.loads(b)),
    sources=lambda *a:generated,driver_contract=lambda:{},qualification_paths=lambda:q,
    load=lambda path,name:types.SimpleNamespace(inspect_build=lambda *a,**kw:memory if 'elf_gate' in str(path) else initialized))
   exec(compile(body,'actual-centered-v2-prepare-body','exec'),scope)
   with mock.patch('subprocess.run',side_effect=AssertionError('No process')),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')):
    result=scope['prepare']('MOCK_NO_ACTUAL_RECEIPT',1200,'MOCK_NO_ACTUAL_FIXTURE')
   self.assertEqual(calls,[('compilegate','MOCK_NO_ACTUAL_RECEIPT'),('driver_preflight',),('fixture',)])
   self.assertEqual(result['status'],'PASS_LOCAL_CHO105_ABI8_RUNTIME_PREPARATION_ONLY')
   self.assertIn('actual-compile-acknowledgement-v1/result.json',result['local_qualification'])
   bad=root/'bad-test.json';bad.write_text(json.dumps(dict(passed=False,known_terminated=True,returncode=0,failure=None)))
   q['qualification-schema-tests']=bad;scope['OUT']=root/'negative-control'
   with self.assertRaisesRegex(ValueError,'Bounded source tests'):scope['prepare']('MOCK',1200,'MOCK')
if __name__=='__main__':unittest.main()
