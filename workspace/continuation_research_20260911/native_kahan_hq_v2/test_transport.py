"""Pure stdlib mocked process/archive/ELF tests; no SSH, SDK, runtime or arrays."""
import ast
import copy
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
from unittest.mock import Mock, patch

import elf_gate
import launch_tiny
import remote_runner


def gate():
    return dict(remote_namespace=remote_runner.REMOTE, deadline_epoch=2000000000,
                bounds=remote_runner.BOUNDS.copy(), params=remote_runner.PARAMS.copy(),
                result_contract=remote_runner.RESULT_CONTRACT.copy(),
                trace_limit_bytes=16*1024*1024, minimum_disk_free_bytes=1024**3,
                minimum_available_memory_bytes=2*1024**3, primitive_only=True, retry=False)


def synthetic_elf(vaddr=0, allocated=True, text=True):
    data = bytearray(512)
    data[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', data, 16, 2, 0, 1, 0, 64, 256, 0, 64, 56, 1, 64, 3, 1)
    struct.pack_into('<IIQQQQQQ', data, 64, 1, 7, 128, vaddr, 99, 4, 4, 4)
    data[128:132] = bytes((1, 2, 3, 4))
    strings = b'\0.shstrtab\0.text\0' if text else b'\0.shstrtab\0.note\0'
    data[144:144+len(strings)] = strings
    struct.pack_into('<IIQQQQIIQQ', data, 320, 1, 3, 0, 0, 144, len(strings), 0, 0, 1, 0)
    struct.pack_into('<IIQQQQIIQQ', data, 384, 11, 1, 2 if allocated else 0, vaddr, 128, 4, 0, 0, 4, 0)
    return bytes(data)


def archive_bytes(payload, bad_receipt=False, duplicate=False, link=False):
    receipt = {k: dict(bytes=len(v), sha256=hashlib.sha256(v).hexdigest()) for k, v in payload.items()}
    if bad_receipt:
        next(iter(receipt.values()))['sha256'] = '0'*64
    content = dict(payload)
    content['retrieval_manifest.json'] = json.dumps(receipt).encode()
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w:gz') as archive:
        for name, raw in content.items():
            member = tarfile.TarInfo(name)
            member.size = len(raw)
            if link and name != 'retrieval_manifest.json':
                member.type = tarfile.SYMTYPE
                member.linkname = '../outside'
            archive.addfile(member, io.BytesIO(raw))
            if duplicate and name != 'retrieval_manifest.json':
                archive.addfile(member, io.BytesIO(raw))
    return stream.getvalue()


class BoundedWaitTests(unittest.TestCase):
    def test_success_has_only_bounded_wait(self):
        p = Mock()
        p.wait.return_value = 0
        p.poll.return_value = 0
        result = launch_tiny.bounded_wait(p, 1020)
        self.assertTrue(result['known_terminated'])
        self.assertFalse(result['timeout'])
        p.wait.assert_called_once_with(timeout=1020)
        p.kill.assert_not_called()

    def test_timeout_reap_stall_is_bounded_and_not_known_ended(self):
        p = Mock()
        p.wait.side_effect = subprocess.TimeoutExpired('mock-only', 1)
        p.poll.return_value = None
        result = launch_tiny.bounded_wait(p, 1020)
        self.assertTrue(result['timeout'])
        self.assertFalse(result['known_terminated'])
        self.assertEqual([c.kwargs for c in p.wait.call_args_list], [{'timeout':1020}, {'timeout':5}])
        self.assertEqual(p.kill.call_count, 1)
        self.assertTrue(result['errors'])

    def test_timeout_kill_error_still_attempts_bounded_reap(self):
        p = Mock()
        p.wait.side_effect = [subprocess.TimeoutExpired('mock-only', 1), 0]
        p.kill.side_effect = OSError('mock kill failure')
        p.poll.side_effect = [None, 0]
        result = launch_tiny.bounded_wait(p, 1020)
        self.assertTrue(result['known_terminated'])
        self.assertTrue(result['timeout'])
        self.assertEqual(p.wait.call_args.kwargs, {'timeout':5})
        self.assertIn('kill:', result['errors'][0])

    def test_general_wait_exception_still_ends_process_bounded(self):
        p = Mock()
        p.wait.side_effect = [KeyboardInterrupt('synthetic interruption'), 0]
        p.poll.side_effect = [None, 0]
        result = launch_tiny.bounded_wait(p, 1020)
        self.assertTrue(result['known_terminated'])
        self.assertTrue(result['errors'])
        p.kill.assert_called_once()

    def test_every_wait_call_has_timeout_in_source_and_bootstrap(self):
        sources = [(Path(launch_tiny.__file__).read_text(), 'launcher'),
                   (Path(remote_runner.__file__).read_text(), 'runner'),
                   (launch_tiny.bootstrap_code(dict(bytes=1,sha256='a'*64),2000000000), 'bootstrap')]
        count = 0
        for source, label in sources:
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ('wait', 'communicate'):
                    self.assertTrue(any(k.arg == 'timeout' for k in node.keywords), label)
                    count += 1
        self.assertGreaterEqual(count, 5)

    def test_group_census_failure_uses_bounded_term_kill_reap(self):
        p = Mock()
        p.poll.return_value = None
        p.wait.side_effect = subprocess.TimeoutExpired('mock-only', 1)
        with patch.object(remote_runner.os, 'killpg', create=True) as kill, \
             patch.object(remote_runner.signal, 'SIGKILL', 9, create=True), \
             patch.object(remote_runner, 'group_state', side_effect=OSError('mock census')):
            result = remote_runner.terminate_group(12345, p)
        self.assertFalse(result['known_terminated'])
        self.assertEqual(kill.call_count, 2)
        p.wait.assert_called_once_with(timeout=1)

    def test_v2_timeout_constants_and_nested_cleanup_budget(self):
        bounds = remote_runner.BOUNDS
        self.assertEqual(bounds, dict(compile_seconds=180, runtime_seconds=480,
            runner_seconds=780, transport_seconds=1020, evidence_seconds=90,
            reap_seconds=5, term_seconds=10, kill_seconds=10))
        # Successful compile plus capped runtime and one group cleanup fit below
        # the runner alarm; slow setup still fails closed at the outer watchdog.
        one_group_with_reap = bounds['term_seconds'] + bounds['kill_seconds'] + 1
        runner_alarm = bounds['runner_seconds'] - 25
        self.assertLess(bounds['compile_seconds'] + bounds['runtime_seconds']
                        + one_group_with_reap, runner_alarm)
        self.assertLess(runner_alarm + one_group_with_reap, bounds['runner_seconds'])
        # Bootstrap may clean its runner and two independently owned groups,
        # then spend the entire evidence alarm budget; no process retry occurs.
        cleanup = one_group_with_reap + 2 * (bounds['term_seconds'] + bounds['kill_seconds'])
        self.assertEqual(cleanup, 61)
        self.assertLess(bounds['runner_seconds'] + cleanup + bounds['evidence_seconds'], 1010)
        self.assertEqual(1010 + 5, 1015)
        self.assertLess(1015, bounds['transport_seconds'])

    def test_v2_generated_bootstrap_and_deadline_literals_match_review(self):
        source = launch_tiny.bootstrap_code(dict(bytes=1, sha256='a'*64), 2000000000)
        launcher = Path(launch_tiny.__file__).read_text()
        runner = Path(remote_runner.__file__).read_text()
        self.assertIn("/home/ubuntu/qeq-kahan-hq-20260911-v2", source)
        self.assertIn("time.time()+1015<2000000000", source)
        self.assertIn("runner.wait(timeout=780)", source)
        self.assertIn("signal.alarm(90)", source)
        self.assertIn("timeout -k 5s 1010s python3", launcher)
        self.assertIn("time.time() + BOUNDS['transport_seconds'] + 30 >= deadline", launcher)
        self.assertIn("time.time() + BOUNDS['transport_seconds'] + 15 >= gate['deadline_epoch']", launcher)
        self.assertIn("signal.alarm(BOUNDS['runner_seconds'] - 25)", runner)
        self.assertIn("time.time() + limit + 45 < gate['deadline_epoch']", runner)
        for stale in ('qeq-kahan-hq-20260911-v1', 'runner.wait(timeout=540)', 'time.time()+660<'):
            self.assertNotIn(stale, source)
        self.assertNotIn('timeout -k 5s 710s', launcher)


class PackageTests(unittest.TestCase):
    def test_new_namespace_exact_context_and_six_call_contract(self):
        self.assertEqual(remote_runner.REMOTE, '/home/ubuntu/qeq-kahan-hq-20260911-v2')
        self.assertEqual(remote_runner.PARAMS['nrows'], 192)
        self.assertEqual(remote_runner.PARAMS['pcols'], 8)
        self.assertEqual(remote_runner.RESULT_CONTRACT, dict(status='PASS_NATIVE_KAHAN_HQ_PROTOCOL_SIX_CALLS',
            entrypoint_calls=6,call_sequence=['s','t','q','s','t','q'],runtime_sessions=1))
        self.assertEqual(remote_runner.SOURCE_ARRAYS_SHA256,
            '9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18')
        self.assertNotEqual(remote_runner.FIXTURE_ARRAYS_SHA256,remote_runner.SOURCE_ARRAYS_SHA256)

    def test_no_new_oracle_host_script_or_audit_in_package_allowlist(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            layout=root/remote_runner.LAYOUT_DIR/'layout.csl'
            layout.parent.mkdir(parents=True)
            layout.write_text('synthetic, never compiled')
            for name in ('source/test_kernel.py','source/expected.npy','host/fixture_builder.py','host/evidence-v1/expected.npz','review/audit.py',
                         'host/evidence-v1/new-reference.json'):
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('must not package')
            paths=launch_tiny.source_paths(root)
            self.assertEqual({n for n in paths if n.startswith('host/')},set(remote_runner.FIXTURE_FILES))
            self.assertFalse(any(n.startswith('review/') for n in paths))
            self.assertEqual(set(paths)-{layout.relative_to(root).as_posix()},
                {'simulator_driver.py','remote_runner.py','elf_gate.py',*remote_runner.FIXTURE_FILES})

    def test_driver_result_requires_exact_types_and_order(self):
        remote_runner.verify_driver_result(remote_runner.RESULT_CONTRACT.copy())
        for key,value in [('entrypoint_calls',6.0),('runtime_sessions',True),
                          ('call_sequence',['s','q','t','s','t','q']),('status','PASS_TRANSPORT')]:
            output=remote_runner.RESULT_CONTRACT.copy();output[key]=value
            with self.assertRaises(ValueError,msg=key):remote_runner.verify_driver_result(output)

    def test_derivative_fixture_requires_source_pin_schema_and_exact_names(self):
        fixture=dict(schema='native192-canonical-kahan-input-v1',status='PASS_PINNED_INPUT_REPACK',
                     geometry=remote_runner.GEOMETRY,capacities=remote_runner.CAPACITIES,
                     source_arrays_sha256=remote_runner.SOURCE_ARRAYS_SHA256,
                     arrays_sha256='a'*64,included_array_names=list(remote_runner.INPUT_ARRAY_NAMES))
        with patch.object(remote_runner,'FIXTURE_ARRAYS_SHA256','a'*64):
            remote_runner.verify_fixture_manifest(fixture)
            for key,value in [('source_arrays_sha256','b'*64),('arrays_sha256','b'*64),
                              ('schema','original'),('included_array_names',['reference64'])]:
                changed=copy.deepcopy(fixture);changed[key]=value
                with self.assertRaises(ValueError,msg=key):remote_runner.verify_fixture_manifest(changed)

    def test_input_archive_omits_reference_oracle_missing_or_duplicate_members(self):
        for mutation in ('none','reference','missing','duplicate'):
            names=list(remote_runner.INPUT_ARRAY_NAMES)
            if mutation=='reference':names.append('reference64')
            if mutation=='missing':names.pop()
            if mutation=='duplicate':names.append(names[0])
            stream=io.BytesIO()
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                with zipfile.ZipFile(stream,'w') as archive:
                    for name in names:archive.writestr(name+'.npy',b'synthetic, not loaded as an array')
            raw=stream.getvalue()
            with patch.object(remote_runner,'FIXTURE_ARRAYS_SHA256',hashlib.sha256(raw).hexdigest()):
                if mutation=='none':remote_runner.verify_input_archive(raw)
                else:
                    with self.assertRaisesRegex(ValueError,'ten authorized'):remote_runner.verify_input_archive(raw)

    def test_frozen_input_only_fixture_bytes_and_manifest_no_array_arithmetic(self):
        root=Path(remote_runner.__file__).resolve().parent
        path=root/'host/evidence-v1/manifest.json'
        raw=path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),remote_runner.FIXTURE_MANIFEST_SHA256)
        fixture=json.loads(raw)
        remote_runner.verify_fixture_manifest(fixture)
        remote_runner.verify_input_archive((root/'host/evidence-v1/arrays.npz').read_bytes())
        self.assertFalse(fixture['expected_arithmetic_arrays_packaged'])

    def test_current_deadline_requires_explicit_utc(self):
        self.assertGreater(launch_tiny.parse_deadline('2026-09-11T18:00:00Z'), 0)
        for value in ('2026-09-11T18:00:00', '2026-09-11T18:00:00+03:00'):
            with self.assertRaises(ValueError):
                launch_tiny.parse_deadline(value)

    def test_gate_rejects_relaxed_bounds_and_status(self):
        remote_runner.validate_gate(gate())
        mutations = [('bounds', {'compile_seconds':999}), ('remote_namespace','/tmp/reused'),
                     ('primitive_only',False), ('retry',True), ('trace_limit_bytes',32*1024*1024),
                     ('minimum_disk_free_bytes',1024), ('deadline_epoch',float('nan')),
                     ('result_contract', {'status':'PASS_TRANSPORT'})]
        for key, value in mutations:
            changed = gate()
            changed[key] = value
            with self.assertRaises(ValueError, msg=key):
                remote_runner.validate_gate(changed)

    def test_canonical_names_reject_platform_traversal(self):
        for name in ('../escape','/abs','a/../b','a\\b','C:escape','./a','a//b','.', ''):
            with self.assertRaises(ValueError, msg=name):
                remote_runner.canonical_name(name)
        self.assertEqual(remote_runner.canonical_name('source/a.csl').as_posix(), 'source/a.csl')

    def test_bootstrap_path_filter_rejects_one_backslash(self):
        source = launch_tiny.bootstrap_code(dict(bytes=1,sha256='a'*64),2000000000)
        tree = ast.parse(source)
        nodes = [n for n in tree.body if isinstance(n, (ast.Import,ast.ImportFrom))]
        nodes += [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('require','canonical')]
        scope = {}
        exec(compile(ast.Module(body=nodes,type_ignores=[]), '<bootstrap-filter-only>', 'exec'), scope)
        for name in ('x\\y','../x','.', 'C:escape'):
            with self.assertRaises(ValueError):
                scope['canonical'](name)

    def test_extract_success_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root/'returned.tar.gz'
            archive.write_bytes(archive_bytes({'operation.json':b'{"status":"FAIL_COMPILE"}'}))
            destination = root/'evidence'
            launch_tiny.extract_returned(archive, destination)
            self.assertEqual(json.loads((destination/'operation.json').read_bytes())['status'], 'FAIL_COMPILE')
            with self.assertRaises(FileExistsError):
                launch_tiny.extract_returned(archive, destination)

    def test_extract_rejects_tamper_links_duplicates_before_any_write(self):
        for args in ({'bad_receipt':True}, {'duplicate':True}, {'link':True}):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                archive = root/'returned.tar.gz'
                archive.write_bytes(archive_bytes({'operation.json':b'{}'}, **args))
                with self.assertRaises(ValueError):
                    launch_tiny.extract_returned(archive, root/'evidence')
                self.assertFalse((root/'evidence').exists())

    def test_transport_success_does_not_mask_failed_operation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'operation.json').write_text(json.dumps({'status':'FAIL_COMPILE'}))
            bootstrap = dict(returncode=0,known_terminated=True,outer_timeout=False,errors=[],owned_group_cleanup=[])
            (root/'bootstrap-runner-status.json').write_text(json.dumps(bootstrap))
            (root/'package_manifest.json').write_text('{}')
            transport = dict(returncode=0,known_terminated=True,timeout=False,errors=[])
            with patch.object(launch_tiny,'verify_package'):
                result = launch_tiny.qualify_returned(root, {}, transport)
            self.assertTrue(result['transport_pass'])
            self.assertEqual(result['actual_operation_status'],'FAIL_COMPILE')
            self.assertEqual(result['status'],'FAIL_NATIVE_OPERATION_OR_TRANSPORT')

    def test_native_pass_still_requires_clean_transport_and_bootstrap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'operation.json').write_text(json.dumps({'status':remote_runner.RESULT_CONTRACT['status']}))
            (root/'package_manifest.json').write_text('{}')
            for bad in ('transport', 'bootstrap', 'none'):
                bootstrap = dict(returncode=0,known_terminated=True,outer_timeout=False,errors=[],owned_group_cleanup=[])
                transport = dict(returncode=0,known_terminated=True,timeout=False,errors=[])
                if bad=='transport': transport['returncode']=255
                if bad=='bootstrap': bootstrap['outer_timeout']=True
                (root/'bootstrap-runner-status.json').write_text(json.dumps(bootstrap))
                with patch.object(launch_tiny,'verify_package'):
                    result = launch_tiny.qualify_returned(root, {}, transport)
                self.assertEqual(result['status'].startswith('PASS'), bad=='none')
                self.assertTrue(result['independent_saved_replay_required'])

    def test_command_spawn_failure_saved_without_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'logs').mkdir()
            with patch.object(remote_runner,'ROOT',root), \
                 patch.object(remote_runner.time,'time',return_value=0), \
                 patch.object(remote_runner.subprocess,'Popen',side_effect=OSError('mock spawn')) as spawn:
                result = remote_runner.command('compile',['never-executed'],180,root,gate())
            self.assertFalse(result)
            self.assertEqual(spawn.call_count,1)
            record=json.loads((root/'logs/compile.status.json').read_text())
            self.assertEqual(record['status'],'FAIL_COMMAND')
            self.assertIn('mock spawn',record['spawn_error'])


class ElfTests(unittest.TestCase):
    def test_original_compute_static_limit_preserved(self):
        row=elf_gate.inspect_elf(synthetic_elf(),'bin/a.elf')
        self.assertEqual(row['low_memory_end'],4)
        bad=bytearray(synthetic_elf())
        struct.pack_into('<Q',bad,64+16,49150)
        with self.assertRaisesRegex(ValueError,'crosses 48KiB'):
            elf_gate.inspect_elf(bytes(bad),'bin/a.elf')

    def test_auxiliary_nonstandard_loader_fields_remain_inventory_only(self):
        data=bytearray(synthetic_elf(vaddr=63000,allocated=False,text=False))
        struct.pack_into('<Q',data,64+32,6)
        struct.pack_into('<Q',data,64+40,0)
        row=elf_gate.inventory_auxiliary(bytes(data),'generated/MEMCPY_XY_ROUTES.elf')
        self.assertFalse(row['loader_semantics_validated'])
        self.assertFalse(row['sram_fit_claim'])
        self.assertEqual(row['load_file_bytes'],6)
        self.assertEqual(row['load_memory_bytes'],0)
        self.assertEqual(len(row['filesz_gt_memsz_program_headers']),1)

    def test_postruntime_recheck_exact_closure_no_invented_image_count(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'bin').mkdir()
            (root/'generated').mkdir()
            (root/'out.json').write_text(json.dumps({'params':{'p':1}}))
            (root/'bin/a.elf').write_bytes(synthetic_elf())
            recorded=elf_gate.inspect_build(root,{'p':1})
            self.assertEqual(recorded['stored_all_images'],1)
            for name in elf_gate.EXTRAS:
                (root/name).write_bytes(synthetic_elf(vaddr=63000,allocated=False,text=False))
            result=elf_gate.recheck(root,recorded,{'p':1})
            self.assertEqual(result['total_postruntime_elf_files'],4)
            (root/'generated/unreviewed.elf').write_bytes(synthetic_elf())
            with self.assertRaisesRegex(ValueError,'closure'):
                elf_gate.recheck(root,recorded,{'p':1})

    def test_postruntime_original_byte_change_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'bin').mkdir()
            (root/'generated').mkdir()
            (root/'out.json').write_text(json.dumps({'params':{'p':1}}))
            (root/'bin/a.elf').write_bytes(synthetic_elf())
            recorded=elf_gate.inspect_build(root,{'p':1})
            for name in elf_gate.EXTRAS:
                (root/name).write_bytes(synthetic_elf(vaddr=63000,allocated=False,text=False))
            data=bytearray((root/'bin/a.elf').read_bytes())
            data[129]=17
            (root/'bin/a.elf').write_bytes(data)
            with self.assertRaisesRegex(ValueError,'differs'):
                elf_gate.recheck(root,recorded,{'p':1})


if __name__=='__main__':
    unittest.main()
