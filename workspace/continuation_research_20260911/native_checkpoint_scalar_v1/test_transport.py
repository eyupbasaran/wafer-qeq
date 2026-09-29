"""Mocked process/archive/ELF and synthetic driver tests; no real SDK or inputs."""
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
import contextlib
import numpy as np
from unittest.mock import Mock, patch

import elf_gate
import launch_tiny
import remote_runner
import simulator_driver as driver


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
        self.assertIn("/home/ubuntu/qeq-checkpoint-scalar-20260911-v1", source)
        self.assertIn("time.time()+1015<2000000000", source)
        self.assertIn("runner.wait(timeout=780)", source)
        self.assertIn("signal.alarm(90)", source)
        self.assertIn("timeout -k 5s 1010s python3", launcher)
        self.assertIn("time.time() + BOUNDS['transport_seconds'] + 30 >= deadline", launcher)
        self.assertIn("time.time() + BOUNDS['transport_seconds'] + 15 >= gate['deadline_epoch']", launcher)
        self.assertIn("signal.alarm(BOUNDS['runner_seconds'] - 25)", runner)
        self.assertIn("time.time() + limit + 45 < gate['deadline_epoch']", runner)
        for stale in ('qeq-kahan-hq-20260911-v1', 'qeq-kahan-hq-20260911-v2', 'runner.wait(timeout=540)', 'time.time()+660<'):
            self.assertNotIn(stale, source)
        self.assertNotIn('timeout -k 5s 710s', launcher)


class PackageTests(unittest.TestCase):
    def test_new_namespace_exact_context_and_three_call_contract(self):
        self.assertEqual(remote_runner.REMOTE, '/home/ubuntu/qeq-checkpoint-scalar-20260911-v1')
        self.assertEqual(remote_runner.PARAMS['nrows'], 3000)
        self.assertEqual(remote_runner.PARAMS['pcols'], 8)
        self.assertEqual(remote_runner.PARAMS, driver.PARAMS)
        self.assertEqual(remote_runner.RESULT_CONTRACT, dict(status=driver.STATUS,
            entrypoint_calls=3,call_sequence=['A','B','A'],runtime_sessions=1,
            body_SUM_calls=9,total_allreduce_calls=18,native_H_calls=0))
        self.assertEqual(remote_runner.LAYOUT_DIR,'source')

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
            self.assertEqual(paths['host/evidence-v1/manifest.json'],root/'host/evidence-v1/scalar-inputs-manifest.json')
            self.assertEqual(paths['host/evidence-v1/arrays.npz'],root/'host/evidence-v1/scalar-inputs.npz')

    def test_driver_result_requires_exact_types_and_order(self):
        remote_runner.verify_driver_result(remote_runner.RESULT_CONTRACT.copy())
        for key,value in [('entrypoint_calls',3.0),('runtime_sessions',True),
                          ('call_sequence',['A','A','B']),('status','PASS_TRANSPORT'),('native_H_calls',1)]:
            output=remote_runner.RESULT_CONTRACT.copy();output[key]=value
            with self.assertRaises(ValueError,msg=key):remote_runner.verify_driver_result(output)

    def test_derivative_fixture_requires_source_pin_schema_and_exact_names(self):
        fixture=dict(schema='native3000-checkpoint-scalar-input-v1',status='PASS_PINNED_CHECKPOINT_SCALAR_INPUT_REPACK',
                     geometry=remote_runner.GEOMETRY,call_sequence=['A','B','A'],
                     source_pins={'selected_saved_record':'b'*64},native_expected_outputs_included=False,reference_charges_included=False,
                     arrays_sha256='a'*64,included_array_names=list(remote_runner.INPUT_ARRAY_NAMES))
        with patch.object(remote_runner,'FIXTURE_ARRAYS_SHA256','a'*64):
            remote_runner.verify_fixture_manifest(fixture)
            for key,value in [('source_pins',{}),('arrays_sha256','b'*64),('call_sequence',['B','A','B']),
                              ('schema','original'),('included_array_names',['reference64']),('native_expected_outputs_included',True),('reference_charges_included',True)]:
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
                    with self.assertRaisesRegex(ValueError,'two authorized'):remote_runner.verify_input_archive(raw)

    def test_frozen_input_only_fixture_bytes_and_manifest_no_array_arithmetic(self):
        root=Path(remote_runner.__file__).resolve().parent
        paths=launch_tiny.source_paths(root)
        path=paths['host/evidence-v1/manifest.json']
        raw=path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),remote_runner.FIXTURE_MANIFEST_SHA256)
        fixture=json.loads(raw)
        remote_runner.verify_fixture_manifest(fixture)
        remote_runner.verify_input_archive(paths['host/evidence-v1/arrays.npz'].read_bytes())
        self.assertFalse(fixture['native_expected_outputs_included'])
        self.assertFalse(fixture['reference_charges_included'])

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


class FakeRuntime:
    """Protocol-only synthetic words, never a scientific arithmetic implementation."""
    instances = []
    failure = None

    def __init__(self, build, **options):
        assert options == {'suppress_simfab_trace': True}
        self.memory = {}
        self.launches = 0
        self.stops = 0
        self.stage = 'created'
        type(self).instances.append(self)

    def get_id(self, name):
        assert name in driver.SPEC
        return name

    def load(self):
        assert self.stage == 'created'
        self.stage = 'loaded'

    def run(self):
        assert self.stage == 'loaded'
        self.stage = 'running'

    def memcpy_h2d(self, symbol, wire, x, y, width, height, extent, **options):
        assert self.stage == 'running' and symbol in driver.BEFORE
        assert (x, y, width, height, extent) == (0, 0, 8, 8, driver.SPEC[symbol][0])
        assert options == dict(streaming=False, data_type=32, order='column', nonblock=False)
        self.memory[symbol] = driver.from_wire(wire, extent)
        if symbol == 'run_config':
            self.after_launch = False

    def memcpy_d2h(self, wire, symbol, x, y, width, height, extent, **options):
        assert (x, y, width, height, extent) == (0, 0, 8, 8, driver.SPEC[symbol][0])
        if self.failure == 'partial_read' and self.after_launch and symbol == 'scalar_bits':
            wire[:4] = 0
            raise RuntimeError('Synthetic partial D2H')
        wire[:] = driver.to_wire(self.memory[symbol])

    def launch(self, name, nonblock):
        assert name == 'start' and nonblock is False
        self.launches += 1
        self.after_launch = True
        epoch = self.launches
        assert np.all(self.memory['run_config'] == epoch)
        self.memory['input_echo_bits'] = self.memory['input_bits'].copy()
        for name, (extent, kind) in driver.SPEC.items():
            if name not in ('run_config', 'input_bits', 'input_echo_bits'):
                self.memory[name] = np.zeros((8, 8, extent), dtype=kind)
        for y in range(8):
            for x in range(8):
                count = driver.valid_count(y, x)
                self.memory['body_status'][y, x] = [1, epoch, 4, 3, 3, count, 1, 9*count, 8, 0, 1, 1]
                self.memory['wrapper_status'][y, x] = [1, epoch, 2, 0, int(y == x == 7), int(y == x == 7), 1, 1, 1, 1, epoch, epoch]
                for block in range(9):
                    self.memory['vector_bits'][y, x, 47*block+count:47*(block+1)] = driver.DEVICE_POISON
        self.memory['gate_status'][:] = [1, int(epoch != 2), 1, int(epoch != 2)]
        self.memory['time_words'][7, 7] = [100*epoch+1, 0, 0, 100*epoch+50, 0, 0]
        for name, values in [('precheck_result', [epoch, 1, 0]), ('ready_result', [64, 64*epoch, 0]), ('done_result', [64, 64*epoch, 0])]:
            self.memory[name][:] = values
        if self.failure == 'poison_output':
            self.memory['vector_bits'][0, 0, 0] = driver.HOST_POISON
        if self.failure == 'numeric_mismatch':
            # Deliberately arbitrary, finite native arithmetic bits. The driver
            # must preserve them, not compare with a hidden host arithmetic oracle.
            self.memory['scalar_bits'][:, :, 4] = np.uint32(0x3f800000)
        if self.failure == 'repeat_mismatch' and epoch == 3:
            self.memory['scalar_bits'][:, :, 4] = np.uint32(0x3f800000)

    def stop(self):
        self.stops += 1
        if self.failure == 'stop':
            raise RuntimeError('Synthetic stop failure')


class DriverTests(unittest.TestCase):
    def setUp(self):
        FakeRuntime.instances = []
        FakeRuntime.failure = None
        self.fixture = {name: np.zeros((8, 8, 141), dtype='u4') for name in ('input_A', 'input_B')}
        self.fixture['input_B'][0, 0, 0] = np.uint32(0x3f800000)

    @staticmethod
    def loader():
        return FakeRuntime, type('Data', (), {'MEMCPY_32BIT': 32}), type('Order', (), {'COL_MAJOR': 'column'})

    def execute(self, output):
        with contextlib.redirect_stderr(io.StringIO()):
            return driver.run_session('synthetic-never-loaded-build', self.fixture, output, self.loader)

    def test_three_calls_all_observations_masked_counts_hashes_and_one_session(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = self.execute(root)
            remote_runner.verify_driver_result(result)
            self.assertEqual(len(FakeRuntime.instances), 1)
            runtime = FakeRuntime.instances[0]
            self.assertEqual((runtime.launches, runtime.stops), (3, 1))
            self.assertEqual(result['raw_record_count'], 6)
            self.assertEqual(result['operation_count'], 96)
            capture = json.loads((root/'capture.json').read_bytes())
            self.assertIsNone(capture['error']); self.assertIsNone(capture['stop_error'])
            self.assertEqual([c['input'] for c in capture['calls']], ['A', 'B', 'A'])
            self.assertEqual(capture['calls'][1]['gate_flags'], [1, 0, 1, 0])
            for record in capture['records']:
                path = root/record['file']
                self.assertTrue(record['complete'])
                self.assertEqual(driver.sha(path), record['sha256'])
                self.assertEqual(path.stat().st_size, record['bytes'])
                with np.load(path, allow_pickle=False) as handle:
                    expected = driver.BEFORE if record['label'].endswith('before') else driver.SPEC
                    self.assertEqual(set(handle.files), set(expected))
                    for name in handle.files:
                        a = handle[name]
                        self.assertEqual(record['arrays'][name], dict(shape=list(a.shape), dtype=a.dtype.str, words=a.size))
            self.assertEqual(sum(driver.valid_count(y, x) for y in range(8) for x in range(8)), 3000)
            self.assertEqual(driver.valid_count(7, 7), 39)

    def test_finite_arithmetic_mismatch_is_saved_not_hidden_by_host_oracle(self):
        FakeRuntime.failure = 'numeric_mismatch'
        with tempfile.TemporaryDirectory() as directory:
            result = self.execute(Path(directory))
            self.assertEqual(result['status'], driver.STATUS)
            with np.load(Path(directory)/'raw/epoch-01.npz', allow_pickle=False) as handle:
                self.assertTrue(np.all(handle['scalar_bits'][:, :, 4] == np.uint32(0x3f800000)))
            self.assertTrue(result['independent_saved_audit_required'])

    def test_failed_protocol_preserves_complete_native_words_and_stops_once(self):
        for failure, expected_launches in [('poison_output', 1), ('repeat_mismatch', 3)]:
            FakeRuntime.failure = failure
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaises(ValueError):
                    self.execute(root)
                capture = json.loads((root/'capture.json').read_bytes())
                self.assertTrue(capture['error'])
                self.assertEqual(FakeRuntime.instances[-1].launches, expected_launches)
                self.assertEqual(FakeRuntime.instances[-1].stops, 1)
                self.assertTrue((root/f'raw/epoch-{expected_launches:02d}.npz').is_file())

    def test_partial_read_and_stop_errors_preserve_failure_records(self):
        for failure in ('partial_read', 'stop'):
            FakeRuntime.failure = failure
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaises(RuntimeError):
                    self.execute(root)
                capture = json.loads((root/'capture.json').read_bytes())
                self.assertEqual(FakeRuntime.instances[-1].stops, 1)
                if failure == 'partial_read':
                    self.assertTrue(any(not record['complete'] for record in capture['records']))
                    self.assertTrue(any('failed-read' in record['label'] for record in capture['records']))
                    self.assertTrue((root/'raw/epoch-01-partial.npz').is_file())
                else:
                    self.assertIn('Synthetic stop', capture['stop_error'])

    def test_input_geometry_normal_words_padding_and_no_clobber(self):
        driver.validate_inputs(self.fixture['input_A'])
        for bad in (np.uint32(1), np.uint32(0x7f800000), np.uint32(0x7fc00000)):
            value = self.fixture['input_A'].copy(); value[0, 0, 0] = bad
            with self.assertRaises(ValueError): driver.validate_inputs(value)
        value = self.fixture['input_A'].copy(); value[7, 7, 46] = np.uint32(0x80000000)
        with self.assertRaises(ValueError): driver.validate_inputs(value)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root/'raw').mkdir()
            with self.assertRaises(FileExistsError): self.execute(root)
        self.assertEqual(FakeRuntime.instances, [])

    def test_compiled_parameter_types_and_closed_key_set(self):
        driver.check_params({k: str(v) for k, v in driver.PARAMS.items()})
        for extra in ({'nrows': True}, {'nrows': 192}, {'unexpected': 1}):
            params = dict(driver.PARAMS); params.update(extra)
            with self.assertRaises(ValueError): driver.check_params(params)

    def test_loader_fixed_path_archive_and_explicit_nonoracle_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (root/'arrays.npz').open('xb') as handle:
                np.savez_compressed(handle, **self.fixture)
            meta = dict(schema='native3000-checkpoint-scalar-input-v1',
                status='PASS_PINNED_CHECKPOINT_SCALAR_INPUT_REPACK', geometry=driver.GEOMETRY,
                call_sequence=['A', 'B', 'A'], included_array_names=['input_A', 'input_B'],
                native_expected_outputs_included=False, reference_charges_included=False,
                source_pins={'saved-fixture': 'a'*64}, arrays_sha256=driver.sha(root/'arrays.npz'),
                arrays_bytes=(root/'arrays.npz').stat().st_size, arrays_file='../never-followed.npz')
            (root/'manifest.json').write_text(json.dumps(meta))
            _, loaded = driver.load_fixture(root)
            for name in self.fixture:
                self.assertTrue(driver.equal(loaded[name], self.fixture[name]))
            for key, bad in [('native_expected_outputs_included', True), ('reference_charges_included', True),
                             ('source_pins', {}), ('call_sequence', ['B', 'A', 'B']),
                             ('included_array_names', ['input_A', 'expected_B']), ('arrays_sha256', '0'*64)]:
                changed = dict(meta); changed[key] = bad
                (root/'manifest.json').write_text(json.dumps(changed))
                with self.assertRaises(ValueError, msg=key): driver.load_fixture(root)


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
