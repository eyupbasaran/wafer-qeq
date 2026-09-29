"""Bounded local synthetic checks only; never connect or invoke a guard/SDK."""
import ast
import base64
import copy
import io
import json
from pathlib import Path
import tarfile
import tempfile
import types
import unittest
from unittest import mock
import retrieve as d

r = d.remote()


def sample():
    observation = r.loads(d.read(d.OBSERVATION/'stdout.txt'))
    files = {name: observation['records'][name]['text'].encode() for name in
        ('operation.json', 'logs/runtime.owner.json', 'logs/runtime.status.json')}
    authored = {'source/frozen.csl': b'// tiny frozen source only\n'}
    package_files = {name: r.item(raw) for name, raw in authored.items()}
    files.update(authored)
    files['package-manifest.json'] = json.dumps(dict(remote_namespace=r.NAMESPACE, files=package_files)).encode()
    expected = dict(package_manifest=r.item(files['package-manifest.json']), package_files=package_files,
        failure_records={name: r.item(files[name]) for name in
            ('operation.json', 'logs/runtime.owner.json', 'logs/runtime.status.json')},
        original={'synthetic': True}, observation_epoch=d.OBSERVATION_EPOCH,
        instance=r.INSTANCE, boot_id=r.BOOT, job=r.JOB, namespace=r.NAMESPACE)
    guard = dict(boot_id=r.BOOT, requested=False, deadline_uptime=None, phase='idle', jobs={
        r.JOB: dict(phase='awaiting_results', boot_id=r.BOOT, exit_code=120, receipt_sha256=None)})
    return files, expected, guard


def bundle(target, mutation=None):
    files, expected, guard = sample()
    meta = {name: dict(bytes=len(raw), uid=1000, mode=0o400, dev=1, ino=i, mtime_ns=1)
        for i, (name, raw) in enumerate(files.items())}
    report = dict(schema=r.SCHEMA, status='FAILURE_EVIDENCE_DELIVERY_ONLY', job=r.JOB,
        namespace=r.NAMESPACE, instance=r.INSTANCE, boot_id=r.BOOT, expected=expected,
        original_operation_status='FAIL_RUNTIME', original_runtime_returncode=-9, original_guard_exit_code=120,
        canonical_receipt_present=False, terminal_result_present=False, original_transport_status='FAIL_TRANSPORT',
        numerical_acceptance_claimed=False, native_execution_qualified=False, remote_writes=0,
        compiler_invocations=0, runtime_sessions=0, automatic_retry=False, guard_transition_performed=False,
        files={name:r.item(raw) for name,raw in files.items()}, excluded_temporary_metadata={}, file_metadata=meta,
        root_identity=dict(dev=1,ino=2,uid=1000,mode=0o700), guard_before=guard, guard_after=copy.deepcopy(guard),
        live_compute_before=[], live_compute_after=[], observation_epoch=d.OBSERVATION_EPOCH+1,
        exclusion_policy='tmp/ and any simfab_traces path component; metadata only, no excluded payload')
    if mutation:
        mutation(report, files)
    target.mkdir()
    for name,raw in files.items():
        p=target/'preserved'/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(raw)
    raw=json.dumps(report).encode();(target/'diagnostic-manifest.json').write_bytes(raw)
    complete=dict(schema=r.SCHEMA,job=r.JOB,diagnostic_manifest=r.item(raw),original_guard_exit_code=120,
        remote_writes=0,runtime_sessions=0,acknowledged=False,numerical_acceptance_claimed=False)
    return expected,complete


class Tests(unittest.TestCase):
    def test_actual_preserved_bindings_and_query_syntax_no_connection(self):
        command,expected=d.bindings()
        self.assertEqual(expected['original']['observation']['sha256'],d.OBSERVATION_SHA)
        self.assertEqual(expected['observation_epoch'],1790141561.1274304)
        self.assertEqual(expected['boot_id'],r.BOOT)
        self.assertIn('ConnectionAttempts=1',command)
        compile(d.query(expected),'readonly-query','exec')
        self.assertEqual(d.SECONDS,180)

    def test_wrong_latest_observation_or_original_failure_pin_rejected(self):
        for name in ('OBSERVATION_SHA','FAILURE_SHA','INTENT_SHA','PREPARATION_SHA'):
            with mock.patch.object(d,name,'0'*64),self.assertRaises(ValueError):
                d.bindings()

    def test_exact_failure_records_and_no_exit_remap(self):
        files,_,_=sample()
        args=[r.loads(files[name]) for name in ('operation.json','logs/runtime.status.json','logs/runtime.owner.json')]
        r.validate_failure(*args)
        for index,key,value in ((0,'status','PASS'),(0,'runtime_returncode',2),(1,'timeout',True),
            (1,'known_terminated',False),(1,'monitor_error',None),(1,'returncode',0),(2,'pid',18252)):
            bad=copy.deepcopy(args);bad[index][key]=value
            with self.assertRaises(ValueError):r.validate_failure(*bad)

    def test_guard_requires_sameboot_exact120_pending_and_unarmed(self):
        _,_,g=sample();r.validate_guard(dict(state=g,dry_run=True,would_request_poweroff=False))
        for fn in (lambda x:x.update(boot_id='other'),lambda x:x.update(requested=True),
            lambda x:x.update(deadline_uptime=1),lambda x:x['jobs'][r.JOB].update(exit_code=2),
            lambda x:x['jobs'][r.JOB].update(phase='received'),
            lambda x:x['jobs'].update(other=dict(phase='active'))):
            bad=copy.deepcopy(g);fn(bad)
            with self.assertRaises(ValueError):r.validate_guard(dict(state=bad,dry_run=True,would_request_poweroff=False))

    def test_closed_synthetic_bundle_passes_without_scientific_acceptance(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'bundle';expected,complete=bundle(root)
            result=d.verify(root,expected,complete)
            self.assertEqual(result['original_guard_exit_code'],120)
            self.assertEqual(result['original_runtime_returncode'],-9)
            self.assertFalse(result['numerical_acceptance_claimed'])
            self.assertFalse((root/'retrieval-manifest.json').exists())

    def test_corrupt_omitted_extra_and_invented_receipt_fail(self):
        faults=[lambda rep,fs:fs.update({'extra':b'not inventoried'}),
            lambda rep,fs:fs.update({'source/frozen.csl':b'corrupted'}),
            lambda rep,fs:rep.update(numerical_acceptance_claimed=True),
            lambda rep,fs:rep.update(original_guard_exit_code=2),
            lambda rep,fs:rep.update(expected={'wrong':True}),
            lambda rep,fs:rep['excluded_temporary_metadata'].update({'operation.json':{}}),
            lambda rep,fs:rep['files'].update({'retrieval-manifest.json':r.item(b'fake')}),
            lambda rep,fs:rep['guard_after'].update(requested=True)]
        for fault in faults:
            with tempfile.TemporaryDirectory() as td:
                root=Path(td)/'bundle';expected,complete=bundle(root,fault)
                with self.assertRaises((ValueError,KeyError)):d.verify(root,expected,complete)

    def test_wrong_completion_or_missing_preserved_record_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'bundle';expected,complete=bundle(root)
            complete['acknowledged']=True
            with self.assertRaises(ValueError):d.verify(root,expected,complete)
            complete['acknowledged']=False
            (root/'preserved/operation.json').unlink()
            with self.assertRaises(ValueError):d.verify(root,expected,complete)

    def test_path_and_json_adversaries(self):
        for name in ('../x','/absolute','x\\y','x:y','x//y','.'):
            with self.assertRaises(ValueError):r.safe_name(name)
        for raw in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):r.loads(raw)
        self.assertTrue(r.excluded('tmp/scratch'))
        self.assertTrue(r.excluded('a/simfab_traces/c'))
        self.assertFalse(r.excluded('logs/runtime.status.json'))

    def test_remote_only_guard_dryrun_subprocess_no_filesystem_write(self):
        text=d.read(d.HERE/'remote.py').decode();tree=ast.parse(text)
        subprocess_calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(subprocess_calls),1)
        call=ast.get_source_segment(text,subprocess_calls[0])
        self.assertIn("'--dry-run', 'status'",call)
        self.assertNotIn("'received'",call)
        self.assertNotIn("'finish'",call)
        self.assertIn('signal.alarm(165)',text)
        for banned in ('write_bytes','write_text','mkdir','unlink','rename','replace','chmod','killpg','Popen'):
            self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr==banned for n in ast.walk(tree)),banned)
        opens=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='open']
        for call in opens:
            source=ast.get_source_segment(text,call)
            self.assertTrue("'rb'" in source or 'mode=\'w:gz\'' in source,source)

    def test_remote_archive_prepost_inventory_and_guard_rechecks(self):
        files,expected,guard=sample()
        pins={name:r.item(raw) for name,raw in files.items()}
        facts={name:dict(mode=0o400) for name in files}
        identity=dict(dev=1,ino=2,uid=1000,mode=0o700)
        original_path=Path
        def path(value):
            if str(value)=='/sys/devices/virtual/dmi/id/board_asset_tag':
                return types.SimpleNamespace(read_text=lambda:r.INSTANCE)
            return original_path(value)
        with mock.patch.object(r,'Path',side_effect=path),mock.patch.object(r.os,'getuid',return_value=1000,create=True),\
             mock.patch.object(r.signal,'alarm',create=True) as alarm,mock.patch.object(r,'check_root',return_value=identity),\
             mock.patch.object(r,'census',return_value=[]) as census,mock.patch.object(r,'guard_status',return_value=guard) as status,\
             mock.patch.object(r,'regular',side_effect=lambda root,name,limit:files[name]),\
             mock.patch.object(r,'inventory',return_value=(pins,{},facts)) as inventory,\
             mock.patch('builtins.print') as output:
            r.main(expected)
        self.assertEqual(alarm.call_args.args,(165,));self.assertEqual(census.call_count,2)
        self.assertEqual(status.call_count,2);self.assertEqual(inventory.call_count,2)
        lines=[x.args[0] for x in output.call_args_list];self.assertEqual(len(lines),2)
        frame=r.loads(lines[0].split(' ',1)[1]);raw=base64.b64decode(frame['base64'])
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
            self.assertEqual(set(tar.getnames()),{'diagnostic-manifest.json'}|{'preserved/'+name for name in files})
            report=r.loads(tar.extractfile('diagnostic-manifest.json').read())
            self.assertEqual(report['original_guard_exit_code'],120)
            self.assertFalse(report['guard_transition_performed'])

    def test_safe_unpacker_rejects_traversal_and_links(self):
        self.assertEqual(d.item(d.read(d.TRANSPORT))['sha256'],d.TRANSPORT_SHA)
        t=d.load(d.TRANSPORT,'test_failure_bundle_unpacker')
        for name,kind in (('../escape',tarfile.REGTYPE),('link',tarfile.SYMTYPE)):
            buf=io.BytesIO()
            with tarfile.open(fileobj=buf,mode='w:gz') as tar:
                entry=tarfile.TarInfo(name);entry.type=kind;entry.linkname='target';tar.addfile(entry)
            with tempfile.TemporaryDirectory() as td,self.assertRaises(ValueError):
                t.unpack_evidence(buf.getvalue(),Path(td)/'never-created')

    def test_retrieval_is_deferred_once_and_no_retry(self):
        text=d.read(d.HERE/'retrieve.py').decode();tree=ast.parse(text)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(calls),1)
        self.assertIn('timeout=SECONDS',ast.get_source_segment(text,calls[0]))
        with mock.patch.object(d,'bindings',side_effect=ValueError('No exact observation')),mock.patch.object(d.subprocess,'run') as run:
            with self.assertRaisesRegex(ValueError,'No exact observation'):d.retrieve()
            run.assert_not_called()
        self.assertFalse((d.HERE/'capture-v1').exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
