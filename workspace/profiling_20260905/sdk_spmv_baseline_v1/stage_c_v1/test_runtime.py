"""Stage-C custody/runtime orchestration tests using temporary files and mocks.

No SDK import, compiler, simulator, SSH connection, or scientific device result.
The immutable eight-call harness itself is tested by test_sdk_adapter.py.
"""
from contextlib import ExitStack
import builtins
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np

import common
import runtime_cli as runtime
import sdk_adapter


class StorageTests(unittest.TestCase):
    def test_common_custody_import_and_helpers_need_only_stdlib(self):
        original_import = builtins.__import__
        def guarded_import(name, *args, **kwargs):
            if name == 'numpy' or name.startswith(('numpy.', 'cerebras')):
                raise AssertionError('Controller custody imported a non-stdlib dependency: ' + name)
            return original_import(name, *args, **kwargs)
        spec = importlib.util.spec_from_file_location('stage_c_common_stdlib_test', common.__file__)
        module = importlib.util.module_from_spec(spec)
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(builtins, '__import__', side_effect=guarded_import):
                spec.loader.exec_module(module)
                path = Path(tmp)/'custody.json'
                module.write_json(path, {'scope':'test-only stdlib custody'})
                records = module.inventory(tmp)
                module.verify_records(tmp, records)
                self.assertEqual(module.relative('custody.json').as_posix(), 'custody.json')
                self.assertEqual(records['custody.json']['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_raw_fsync_roundtrip_digest_and_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            arrays = {'float_words': np.array([0, 0x80000000, 0x7FC01234], np.uint32).view(np.float32),
                      'uint_words': np.array([0xBEEF1234, 0xFFFFFFFF], np.uint32)}
            with mock.patch.object(common.os, 'fsync', wraps=common.os.fsync) as fsync:
                store.save('transfer-000', arrays)
            self.assertEqual(fsync.call_count, 2)  # Raw archive and metadata each flushed.
            record = store.records[0]
            data = (store.root/record['file']).read_bytes()
            self.assertEqual(record['bytes'], len(data))
            self.assertEqual(record['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(json.loads((store.root/'transfer-000.json').read_text()), record)
            with np.load(store.root/record['file'], allow_pickle=False) as archive:
                for name, value in arrays.items():
                    self.assertEqual(archive[name].tobytes(), value.tobytes())
                    self.assertEqual(record['arrays'][name], {'shape':list(value.shape), 'dtype':str(value.dtype)})
            arrays['uint_words'][:] = 0
            self.assertEqual((store.root/record['file']).read_bytes(), data)

    def test_existing_directory_and_duplicate_label_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'raw'
            store = common.CaptureStore(path)
            store.save('sample', {'x':np.arange(3, dtype=np.float32)})
            before = {p.name:p.read_bytes() for p in path.iterdir()}
            with self.assertRaises(FileExistsError): common.CaptureStore(path)
            with self.assertRaises(FileExistsError): store.save('sample', {'x':np.ones(3, np.float32)})
            self.assertEqual(before, {p.name:p.read_bytes() for p in path.iterdir()})
            self.assertEqual(len(store.records), 1)

    def test_bad_label_dtype_and_empty_arrays_never_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            for label in ('../escape', 'a/b', 'a\\b', '', 'x'*81, 'UPPER'):
                with self.assertRaises(ValueError): store.save(label, {'x':np.zeros(1, np.float32)})
            for arrays in ({}, {'x':[1.]}, {'x':np.array([{}], dtype=object)}):
                with self.assertRaises(ValueError): store.save('valid', arrays)
            self.assertEqual(list(store.root.iterdir()), [])

    def test_metadata_collision_preserves_both_existing_metadata_and_new_raw(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            marker = store.root/'transfer-000.json'
            marker.write_bytes(b'preserved existing metadata')
            with self.assertRaises(FileExistsError):
                store.save('transfer-000', {'x':np.array([17], np.uint32)})
            self.assertEqual(marker.read_bytes(), b'preserved existing metadata')
            self.assertTrue((store.root/'transfer-000.npz').is_file())
            self.assertEqual(store.records, [])

    def test_flush_failure_does_not_claim_completed_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            with mock.patch.object(common.os, 'fsync', side_effect=OSError('test-only flush failure')):
                with self.assertRaisesRegex(OSError, 'flush failure'):
                    store.save('transfer-000', {'x':np.ones(3, np.float32)})
            self.assertTrue((store.root/'transfer-000.npz').is_file())
            self.assertFalse((store.root/'transfer-000.json').exists())
            self.assertEqual(store.records, [])


class RecordingTests(unittest.TestCase):
    def test_mid_group_download_failure_preserves_completed_raw(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            words = np.array([0xBEEF0001, 0x12345678], np.uint32)
            inner = mock.Mock()
            inner.download.side_effect = [words, RuntimeError('test-only second transfer')]
            backend = common.RecordingBackend(inner, store)
            first = backend.download('matrix-a', np.zeros(2, np.uint32))
            with self.assertRaisesRegex(RuntimeError, 'second transfer'):
                backend.download('matrix-b', np.zeros(2, np.uint32))
            first[:] = 0
            with np.load(store.root/'transfer-000.npz', allow_pickle=False) as archive:
                self.assertEqual(archive['raw_words'].tolist(), [0xBEEF0001, 0x12345678])
            self.assertEqual(backend.counter, 1)
            self.assertEqual(inner.download.call_count, 2)
            self.assertEqual([e['status'] for e in backend.operations], ['completed','failed'])
            self.assertEqual(backend.operations[0]['capture'], 'transfer-000')
            self.assertNotIn('capture', backend.operations[1])

    def test_upload_and_template_are_isolated_and_launch_failure_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = common.CaptureStore(Path(tmp)/'raw')
            inner = mock.Mock()
            def mutate(name, wire): wire[:] = 99
            inner.upload.side_effect = mutate
            def download(name, template):
                template[:] = 17
                return template
            inner.download.side_effect = download
            inner.launch.side_effect = KeyboardInterrupt('test-only interruption')
            backend = common.RecordingBackend(inner, store)
            array = np.zeros(2, np.float32)
            backend.upload('x', array)
            backend.download('x', array)
            with self.assertRaises(KeyboardInterrupt): backend.launch('f_spmv')
            self.assertEqual(array.tolist(), [0.,0.])
            self.assertEqual([e['status'] for e in backend.operations], ['completed','completed','failed'])
            self.assertEqual(inner.launch.call_count, 1)

    def test_storage_failure_stops_completed_download_from_being_claimed(self):
        inner, store = mock.Mock(), mock.Mock()
        inner.download.return_value = np.ones(2, np.float32)
        store.save.side_effect = OSError('test-only raw storage')
        backend = common.RecordingBackend(inner, store)
        with self.assertRaisesRegex(OSError, 'raw storage'):
            backend.download('x', np.ones(2, np.float32))
        self.assertEqual(backend.counter, 0)
        self.assertEqual(backend.operations[0]['status'], 'failed')
        self.assertNotIn('capture', backend.operations[0])
        self.assertEqual(inner.download.call_count, 1)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root/'build').mkdir()
        (self.root/'build/image.bin').write_bytes(b'test-only frozen image')
        self.preload = common.inventory(self.root/'build')
        self.manifest_sha = 'test-only-manifest-digest'
        self.manifest = {'scope':{'candidate_is_unmodified_sdk':False}, 'source_variant':'test-only-source'}
        self.qualification = {'package_manifest_sha256':self.manifest_sha,
            'status':'compiled-allocated-sections-qualified', 'params':copy.deepcopy(common.PARAMS),
            'preload_inventory':self.preload}
        self.write_qualification()
        self.calls = []
        self.memory = {}
        self.fail_operation = None
        self.numerical_pass = True
        self.protocol_error = None
        self.after_protocol = lambda: None
        self.loader_calls = 0
        self.session_entries = 0
        self.runner = mock.Mock()
        self.runner.load.side_effect = lambda: self.record('load')
        self.runner.run.side_effect = lambda: self.record('run')
        self.runner.stop.side_effect = lambda: self.record('stop')
        self.runner.get_id.side_effect = lambda name: name
        self.runner.memcpy_h2d.side_effect = self.upload
        self.runner.memcpy_d2h.side_effect = self.download
        self.runner.launch.side_effect = lambda name, **kwargs: self.record('launch', name)
        self.factory = mock.Mock(return_value=self.runner)
        self.oracle = mock.Mock()
        self.oracle.validate_output.side_effect = lambda y: {'passed':self.numerical_pass, 'scope':'test-only'}
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.verify = self.stack.enter_context(mock.patch.object(runtime, 'verify_package', return_value=self.manifest))
        self.load_inputs = self.stack.enter_context(mock.patch.object(runtime, 'load_numerical_inputs',
            return_value=({'test_only':True}, {'event_001':self.oracle})))
        self.stack.enter_context(mock.patch.dict(sys.modules, {'native_harness':SimpleNamespace(run_protocol=self.protocol)}))
        self.stack.enter_context(mock.patch.object(runtime, 'simulator_session', side_effect=self.session))

    def write_qualification(self):
        (self.root/'build-qualification.json').write_text(json.dumps(self.qualification))

    def record(self, kind, name=None):
        self.calls.append((kind, name))
        if self.fail_operation == (kind,name): raise RuntimeError('test-only injected '+kind+' failure')

    def upload(self, symbol, words, *args, **kwargs):
        self.record('upload', symbol)
        self.memory[symbol] = words.copy()

    def download(self, words, symbol, *args, **kwargs):
        self.record('download', symbol)
        words[:] = self.memory[symbol]

    def sdk_loader(self):
        self.loader_calls += 1
        return (self.factory,
                SimpleNamespace(MEMCPY_32BIT='test-32',MEMCPY_16BIT='test-16'),
                SimpleNamespace(COL_MAJOR='test-column-major'))

    def session(self, build, *, preflight):
        self.session_entries += 1
        return sdk_adapter.simulator_session(build, preflight=preflight, sdk_loader=self.sdk_loader)

    def protocol(self, backend, bundle, numerical, capture):
        # A short protocol test double exercises the runtime wrapper only.
        # The exact frozen eight-call sequence has separate integration tests.
        self.assertEqual(bundle, {'test_only':True})
        vector = np.arange(105, dtype=np.float32)
        backend.upload('x_tx_buf', vector)
        backend.upload('y_local_buf', vector)
        before = backend.download('x_tx_buf', vector)
        capture('call-00-input', {'x_wire':before})
        backend.launch('f_spmv')
        group = {'y_wire':backend.download('y_local_buf', vector),
                 'x_wire':backend.download('x_tx_buf', vector)}
        capture('call-00-output', group)
        check = numerical('event_001', np.column_stack((group['y_wire'],group['y_wire'])))
        common.require(check.get('accepted') is True, 'test-only numerical rejection')
        if self.protocol_error: raise self.protocol_error
        self.after_protocol()
        return {'schema':'explicit-test-double-protocol', 'performance_result':None,
                'note':'This response is mock control-flow output, not device evidence.'}

    def run_main(self): runtime.main(self.root, self.manifest_sha)
    def read_capture(self, name): return json.loads((self.root/'capture'/name).read_text())

    def assert_one_session_stopped(self):
        self.assertEqual(self.session_entries, 1)
        self.assertEqual(self.loader_calls, 1)
        self.assertEqual(self.factory.call_count, 1)
        self.assertEqual(self.runner.stop.call_count, 1)

    def test_initial_package_rejection_has_no_session_or_sdk(self):
        self.verify.side_effect = ValueError('test-only package mismatch')
        with self.assertRaisesRegex(ValueError, 'package mismatch'): self.run_main()
        self.assertEqual(self.loader_calls, 0)
        self.assertEqual(self.session_entries, 0)
        self.assertFalse((self.root/'capture').exists())

    def test_build_scope_and_inventory_gates_before_sdk(self):
        original = copy.deepcopy(self.qualification)
        for key, value in (('status','unqualified'), ('params',{}), ('package_manifest_sha256','wrong'),
                           ('preload_inventory',{})):
            self.qualification = copy.deepcopy(original)
            self.qualification[key] = value
            self.write_qualification()
            with self.assertRaises(ValueError): self.run_main()
            self.assertEqual(self.loader_calls, 0)
            self.assertEqual(self.session_entries, 0)
        self.qualification = original
        self.write_qualification()
        self.manifest['scope']['candidate_is_unmodified_sdk'] = True
        with self.assertRaisesRegex(ValueError, 'mislabelled'): self.run_main()
        self.assertEqual(self.loader_calls, 0)

    def test_second_preflight_rejection_preserves_intent_without_sdk(self):
        self.verify.side_effect = [self.manifest, ValueError('test-only recheck failure')]
        with self.assertRaisesRegex(RuntimeError, 'recheck failure'): self.run_main()
        self.assertEqual(self.session_entries, 1)
        self.assertEqual(self.loader_calls, 0)
        self.assertEqual(self.factory.call_count, 0)
        self.assertTrue((self.root/'capture/intent.json').is_file())
        self.assertEqual(self.read_capture('operations.json')['operations'], [])
        self.assertIn('recheck failure', self.read_capture('failure.json')['error'])
        self.assertFalse((self.root/'capture/result.json').exists())

    def test_image_recheck_rejection_before_sdk(self):
        with mock.patch.object(runtime, 'inventory', side_effect=[self.preload, {}, self.preload]):
            with self.assertRaisesRegex(RuntimeError, 'Image changed'): self.run_main()
        self.assertEqual(self.loader_calls, 0)
        self.assertTrue((self.root/'capture/failure.json').is_file())

    def test_runtime_load_failure_stops_once_and_records_failure(self):
        self.fail_operation = ('load',None)
        with self.assertRaisesRegex(RuntimeError, 'load failure'): self.run_main()
        self.assert_one_session_stopped()
        self.assertEqual(self.runner.run.call_count, 0)
        self.assertEqual(self.read_capture('operations.json')['operations'], [])
        self.assertEqual(self.read_capture('failure.json')['completed_raw_records'], 0)

    def test_completed_downloads_preserved_when_later_group_member_fails(self):
        original = self.download
        def later_failure(words, symbol, *args, **kwargs):
            if symbol == 'x_tx_buf' and self.runner.launch.called:
                self.record('download', symbol)
                raise RuntimeError('test-only late group transfer')
            original(words, symbol, *args, **kwargs)
        self.runner.memcpy_d2h.side_effect = later_failure
        with self.assertRaisesRegex(RuntimeError, 'late group transfer'): self.run_main()
        self.assert_one_session_stopped()
        operations = self.read_capture('operations.json')
        self.assertEqual(operations['operations'][-1]['status'], 'failed')
        self.assertTrue((self.root/'capture/raw/transfer-001.npz').is_file())
        self.assertFalse((self.root/'capture/raw/call-00-output.npz').exists())
        self.assertEqual([r['label'] for r in operations['completed_raw_records']],
                         ['transfer-000','call-00-input','transfer-001'])
        self.assertFalse((self.root/'capture/result.json').exists())

    def test_numerical_failure_keeps_full_raw_before_rejection(self):
        self.numerical_pass = False
        with self.assertRaisesRegex(RuntimeError, 'numerical rejection'): self.run_main()
        self.assert_one_session_stopped()
        self.assertEqual(self.oracle.validate_output.call_count, 1)
        self.assertTrue((self.root/'capture/raw/call-00-output.npz').is_file())
        self.assertFalse(self.read_capture('validation-pair-00.json')['validation']['passed'])
        self.assertTrue((self.root/'capture/failure.json').is_file())
        self.assertFalse((self.root/'capture/result.json').exists())

    def test_success_links_raw_records_and_has_no_performance(self):
        self.run_main()
        self.assert_one_session_stopped()
        result = self.read_capture('result.json')
        self.assertIsNone(result['performance_result'])
        self.assertIsNone(result['physical_endpoint'])
        self.assertFalse(result['candidate_is_unmodified_sdk'])
        self.assertEqual(result['protocol']['schema'], 'explicit-test-double-protocol')
        self.assertEqual(result['package_manifest_sha256'], self.manifest_sha)
        for record in result['raw_records']:
            data = (self.root/'capture/raw'/record['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), record['sha256'])
            self.assertEqual(len(data), record['bytes'])
        self.assertFalse((self.root/'capture/failure.json').exists())
        before = common.inventory(self.root/'capture')
        with self.assertRaises(FileExistsError): self.run_main()
        self.assertEqual(common.inventory(self.root/'capture'), before)
        self.assertEqual(self.factory.call_count, 1)

    def test_mutated_or_unrecognized_postload_image_rejected(self):
        def mutate(): (self.root/'build/image.bin').write_bytes(b'test-only changed image')
        self.after_protocol = mutate
        with self.assertRaisesRegex(RuntimeError, 'Preloaded image changed'): self.run_main()
        self.assert_one_session_stopped()
        self.assertTrue((self.root/'capture/postload.json').is_file())
        self.assertTrue((self.root/'capture/failure.json').is_file())
        self.assertFalse((self.root/'capture/result.json').exists())

    def test_allowed_materialization_additions_do_not_change_preloaded_files(self):
        def add_files():
            for name in common.RUNTIME_ADDITIONS:
                path = self.root/'build'/name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b'explicit-test-only-runtime-addition')
        self.after_protocol = add_files
        self.run_main()
        self.assert_one_session_stopped()
        post = self.read_capture('postload.json')['postload_inventory']
        self.assertEqual(set(post)-set(self.preload), common.RUNTIME_ADDITIONS)
        self.assertTrue((self.root/'capture/result.json').is_file())

    def test_unknown_materialization_addition_rejected(self):
        self.after_protocol = lambda: (self.root/'build/unrecognized.bin').write_bytes(b'test-only')
        with self.assertRaisesRegex(RuntimeError, 'Unrecognized runtime-added file'): self.run_main()
        self.assert_one_session_stopped()
        self.assertTrue((self.root/'capture/failure.json').is_file())

    def test_post_inventory_failure_still_has_explicit_failure_record(self):
        with mock.patch.object(runtime, 'inventory', side_effect=[self.preload, self.preload,
                              OSError('test-only post-inventory unavailable')]):
            with self.assertRaises(Exception): self.run_main()
        self.assert_one_session_stopped()
        self.assertTrue((self.root/'capture/operations.json').is_file())
        self.assertTrue((self.root/'capture/failure.json').is_file(),
                        'Post-inventory failure must preserve an explicit failure record')
        self.assertFalse((self.root/'capture/result.json').exists())

    def run_repeated_pair_mock(self, fail_last=False):
        labels = ('event_001','event_023','event_046','event_001')
        self.load_inputs.return_value = ({'test_only':True}, {label:self.oracle for label in labels})
        self.oracle.validate_output.side_effect = lambda y: {
            'passed':not (fail_last and y[0,0] == 3),
            'test_only_input_marker':float(y[0,0]),
            'scope':'mock pair persistence; not numerical or device evidence'}
        def repeated_protocol(backend, bundle, numerical, capture):
            for index, label in enumerate(labels):
                result = numerical(label, np.full((105,2), index, np.float32))
                common.require(result['accepted'], 'test-only last pair rejected')
            return {'schema':'explicit-test-double-repeated-pairs'}
        with mock.patch.dict(sys.modules, {'native_harness':SimpleNamespace(run_protocol=repeated_protocol)}):
            if fail_last:
                with self.assertRaisesRegex(RuntimeError, 'last pair rejected'): self.run_main()
            else:
                self.run_main()
        self.assert_one_session_stopped()
        names = [f'validation-pair-{index:02d}.json' for index in range(4)]
        self.assertEqual(sorted(p.name for p in (self.root/'capture').glob('validation-pair-*.json')), names)
        for index, (name,label) in enumerate(zip(names, labels)):
            saved = self.read_capture(name)
            self.assertEqual(saved['event'], label)
            self.assertEqual(saved['validation']['test_only_input_marker'], float(index))
            self.assertEqual(saved['validation']['passed'], not (fail_last and index == 3))
        return names

    def test_repeated_event_001_gets_distinct_indexed_reports(self):
        names = self.run_repeated_pair_mock()
        self.assertEqual(self.read_capture('result.json')['numerical_records'], names)
        self.assertFalse((self.root/'capture/failure.json').exists())

    def test_rejected_repeated_pair_is_saved_without_overwriting_prior_reports(self):
        self.run_repeated_pair_mock(fail_last=True)
        self.assertTrue((self.root/'capture/failure.json').is_file())
        self.assertFalse((self.root/'capture/result.json').exists())


if __name__ == '__main__': unittest.main()
