"""Capture integration tests use synthetic bit arrays and mocked full audits.

No frozen H product, PCG experiment, SDK, simulator or remote operation is run.
"""
import copy
import io
import zipfile
import warnings
import re
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock
import numpy as np
import audit_pilot_capture as audit


def capture_fixture():
    raw = {name: np.zeros((1500, width), dtype=kind) for name, (width, kind) in audit.SPEC.items()}
    labels = np.arange(3000, dtype='f4').reshape(1500, 2)
    for k in range(2):
        raw['pilot_h_trace'][:, 100*k+2:100*k+4] = (labels + np.float32(10000*k)).view('u4')
        raw['pilot_h_trace'][:, 100*k+6:100*k+8] = (labels + np.float32(20000+10000*k)).view('u4')
        raw['pilot_vectors'][:, 4*k:4*k+2] = (labels + np.float32(40000+10000*k)).view('u4')
        raw['pilot_vectors'][:, 4*k+2:4*k+4] = (labels + np.float32(60000+10000*k)).view('u4')
    raw['pilot_scalars'][:] = np.arange(46, dtype='f4').view('u4')
    raw['pilot_sums'][:] = np.arange(24, dtype='f4').view('u4')
    return raw


def archive_bytes(capture):
    stream = io.BytesIO()
    np.savez_compressed(stream, **capture)
    return stream.getvalue()


def fake_replay():
    return dict(status='PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY', local_contributions_checked=True,
                global_reduction_checked=True, checkpoint_requested_after_update2=False,
                scalar_accuracy_certified=False, hp_numerical_audit_included=False,
                expected_division_inputs=np.zeros((19, 2), dtype='f4'),
                expected_root_inputs=np.zeros(3, dtype='f4'),
                expected_local_sums=np.zeros((24, 1500), dtype='f4'))


class CaptureIntegrationTests(unittest.TestCase):
    def test_decode_fixed_offsets_and_local_transpose(self):
        raw = capture_fixture()
        trace = audit.decode_trace(raw)
        self.assertEqual(trace['p'][0, 2999], 2999)
        self.assertEqual(trace['p'][1, 2999], 12999)
        self.assertEqual(trace['hp'][0, 2999], 22999)
        self.assertEqual(trace['hp'][1, 2999], 32999)
        self.assertEqual(trace['q'][1, 2999], 52999)
        self.assertEqual(trace['r'][1, 2999], 72999)
        np.testing.assert_array_equal(trace['sums'], np.arange(24, dtype='f4'))
        np.testing.assert_array_equal(trace['divisions'], np.arange(24, 43, dtype='f4'))
        np.testing.assert_array_equal(trace['roots'], np.arange(43, 46, dtype='f4'))
        self.assertEqual(trace['local_sums'].shape, (24, 1500))
        self.assertEqual(trace['local_sums'][23, 519], 23)

    def test_complete_npz_decoder(self):
        content = archive_bytes(capture_fixture())
        decoded = audit.decode_capture_bytes(content, audit.identity(content)['sha256'])
        self.assertEqual(set(decoded), set(audit.SPEC))
        self.assertEqual(decoded['pilot_time'].dtype, np.dtype('u2'))

    def test_root_is_owner1499_not_old_owner999(self):
        raw = capture_fixture()
        raw['pilot_scalars'][999] = np.float32(-99).view('u4')
        trace = audit.decode_trace(raw)
        np.testing.assert_array_equal(trace['sums'], np.arange(24, dtype='f4'))
        self.assertEqual(trace['p'][0, 1999], 1999)
        self.assertEqual(trace['p'][0, 2000], 2000)

    def test_old_geometry_rejected(self):
        raw = capture_fixture()
        raw['pilot_input_bits'] = np.zeros((1000, 6), dtype='u4')
        content = archive_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'shape/type'):
            audit.decode_capture_bytes(content, audit.identity(content)['sha256'])

    def test_missing_array_rejected(self):
        raw = capture_fixture()
        del raw['pilot_h_trace']
        content = archive_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'seven-array'):
            audit.decode_capture_bytes(content, audit.identity(content)['sha256'])

    def test_duplicate_zip_member_rejected(self):
        content = archive_bytes(capture_fixture())
        stream = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(content)) as source, \
             zipfile.ZipFile(stream, 'w') as target, warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            for item in source.infolist():
                # Keep seven entries, but replace the last unique key by a duplicate.
                name = 'pilot_input_bits.npy' if item.filename == 'pilot_time.npy' else item.filename
                target.writestr(name, source.read(item.filename))
        raw = stream.getvalue()
        with self.assertRaisesRegex(ValueError, 'seven-array'):
            audit.decode_capture_bytes(raw, audit.identity(raw)['sha256'])

    def test_capture_hash_mismatch(self):
        content = archive_bytes(capture_fixture())
        with self.assertRaisesRegex(ValueError, 'Capture identity'):
            audit.decode_capture_bytes(content, '0'*64)

    def test_extra_array_rejected(self):
        raw = capture_fixture()
        raw['extra'] = np.zeros(1, dtype='u4')
        content = archive_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'seven-array'):
            audit.decode_capture_bytes(content, audit.identity(content)['sha256'])

    def test_wrong_capture_dtype_rejected(self):
        raw = capture_fixture()
        raw['pilot_time'] = raw['pilot_time'].astype('u4')
        content = archive_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'shape/type'):
            audit.decode_capture_bytes(content, audit.identity(content)['sha256'])

    def test_reviewed_source_bundle_authenticates(self):
        auditors, _ = audit.load_auditors()
        result = audit.check_sources(audit.SOURCE_TREE, audit.KERNEL_SHA, auditors)
        self.assertEqual(result['fragment']['sha256'], audit.FRAGMENT_SHA)
        self.assertEqual(result['kernel']['sha256'], audit.KERNEL_SHA)
        self.assertEqual(result['native']['sha256'], audit.NATIVE_SHA)
        self.assertEqual(result['source_abi']['h_capture_words_per_epoch'], 100)
        self.assertEqual(result['transpose_committed_values'], 2)

    def test_protocol_committed_count_is_derived_from_actual_source(self):
        from test_capture_audit import fixture
        auditors, _ = audit.load_auditors()
        protocol = auditors['protocol']
        source = (audit.SOURCE_TREE / 'kernel.csl').read_text(encoding='utf8')
        expected = int(re.search(r'transpose_status\[8\] != (\d+) or', source).group(1))
        self.assertEqual(expected, 2)
        self.assertIn('transpose_status[8] += 2;', source)
        self.assertIn('transpose_status[8] = 2;', source)
        raw = fixture()
        offset = protocol.H_OFFSETS['transpose_status'][0] + 8
        for epoch in range(2):
            for row in raw['pilot_h_trace']:
                row[100 * epoch + offset] = expected
        self.assertTrue(protocol.audit_h_protocol(raw['pilot_h_trace'], 1)['protocol_checked'])
        self.assertTrue(protocol.audit_h_protocol(raw['pilot_h_trace'], 2)['protocol_checked'])
        raw['pilot_h_trace'][1499][100 + offset] = expected + 1
        with self.assertRaisesRegex(ValueError, 'transpose counters'):
            protocol.audit_h_protocol(raw['pilot_h_trace'], 2)

    def test_helper_tamper_rejected_before_import(self):
        with mock.patch.object(audit, 'read_regular', return_value=b'tampered helper'), \
             mock.patch.object(audit.importlib.util, 'spec_from_file_location') as loader:
            with self.assertRaisesRegex(ValueError, 'Audit helper pin'):
                audit.load_auditors()
            loader.assert_not_called()

    def test_native_source_tamper_rejected(self):
        auditors, _ = audit.load_auditors()
        actual_read = audit.read_regular
        def read(path, limit):
            if Path(path).as_posix().endswith('/hypersparse_spmv/pe.csl'):
                return b'tampered native source'
            return actual_read(path, limit)
        with mock.patch.object(audit, 'read_regular', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'ordinary native source identity'):
                audit.check_sources(audit.SOURCE_TREE, audit.KERNEL_SHA, auditors)

    def test_kernel_source_tamper_rejected(self):
        with mock.patch.object(audit, 'read_regular', return_value=b'tampered kernel'):
            with self.assertRaisesRegex(ValueError, 'resident kernel identity'):
                audit.check_sources(audit.SOURCE_TREE, audit.KERNEL_SHA, {})

    def test_frozen_inputs_pack_two_lanes_per_owner(self):
        # Read and relabel inputs only. No matrix is loaded and no H product is run.
        inputs = audit.load_inputs()
        packed = inputs['expected_input_bits']
        self.assertEqual(packed.shape, (1500, 4))
        self.assertEqual(packed.dtype, np.dtype('u4'))
        np.testing.assert_array_equal(packed[:, :2].reshape(-1), inputs['values']['chi'].view('u4'))
        np.testing.assert_array_equal(packed[:, 2:].reshape(-1), inputs['values']['B'].view('u4'))
        for key in ('chi', 'B', 'w'):
            np.testing.assert_array_equal(inputs['values'][key][inputs['old_to_new']].view('u4'),
                                          inputs['original_values'][key].view('u4'))

    def test_closed_solver_input_inventory(self):
        values = {key: np.ones(3000, dtype='f4') for key in ('chi', 'B', 'w', 'extra')}
        permutation = {key: np.arange(3000, dtype='i8') for key in ('new_to_old', 'old_to_new')}
        with mock.patch.object(audit, 'pinned', side_effect=[archive_bytes(values), archive_bytes(permutation)]):
            with self.assertRaisesRegex(ValueError, 'Closed solver input inventory'):
                audit.load_inputs()

    def test_closed_permutation_inventory(self):
        values = {key: np.ones(3000, dtype='f4') for key in ('chi', 'B', 'w')}
        permutation = {key: np.arange(3000, dtype='i8') for key in ('new_to_old', 'old_to_new', 'extra')}
        with mock.patch.object(audit, 'pinned', side_effect=[archive_bytes(values), archive_bytes(permutation)]):
            with self.assertRaisesRegex(ValueError, 'Closed permutation inventory'):
                audit.load_inputs()

    def test_frozen_input_tamper_rejected(self):
        with mock.patch.object(audit, 'read_regular', return_value=b'tampered inputs'):
            with self.assertRaisesRegex(ValueError, 'Pinned file identity'):
                audit.load_inputs()

    def test_arbitrary_kernel_hash_not_authority(self):
        with self.assertRaisesRegex(ValueError, 'Reviewed frozen kernel'):
            audit.check_sources(Path('unused'), '0'*64, {})

    def test_original_coordinate_inverse_gather(self):
        raw = capture_fixture()
        inverse = np.roll(np.arange(3000, dtype='i8'), 1)
        inputs = dict(values={key: np.zeros(3000, dtype='f4') for key in ('chi', 'B', 'w')}, old_to_new=inverse)
        matrix = SimpleNamespace(indptr=np.array([0, 1]), indices=np.array([0]), data=np.array([1], dtype='f4'))
        hp = mock.Mock(return_value=dict(accepted=True, entries=3000, failed_entries=[]))
        auditors = {'replay': SimpleNamespace(audit_trace=mock.Mock(return_value=fake_replay())),
                    'reduce': SimpleNamespace(native_reduce=lambda x: np.float32(0)),
                    'hp': SimpleNamespace(audit_csr=hp)}
        result = audit.audit_complete_math(raw, inputs, matrix, auditors)
        self.assertTrue(result['hp_pass'])
        self.assertEqual(hp.call_count, 2)
        first_p = np.asarray(hp.call_args_list[0].args[3], dtype='u4').view('f4')
        first_hp = np.asarray(hp.call_args_list[0].args[4], dtype='u4').view('f4')
        self.assertEqual(first_p[0], 2999)
        self.assertEqual(first_p[1], 0)
        self.assertEqual(first_hp[0], 22999)
        self.assertNotIn('expected_division_inputs', result['replay'])

    def test_reason1_conflicting_eta_rejected(self):
        replay = fake_replay()
        replay['checkpoint_requested_after_update2'] = True
        auditors = {'replay': SimpleNamespace(audit_trace=lambda *a, **k: replay),
                    'reduce': SimpleNamespace(native_reduce=None)}
        inputs = dict(values={key: np.zeros(3000, dtype='f4') for key in ('chi', 'B', 'w')})
        with self.assertRaisesRegex(ValueError, 'Reason1 contradicts'):
            audit.audit_complete_math(capture_fixture(), inputs, None, auditors)

    def test_early_capture_never_loads_matrix_or_runs_math(self):
        self.check_orchestration(complete=False, hp_pass=False)

    def test_pass_stays_numerical_only_with_unverified_receipt(self):
        self.check_orchestration(complete=True, hp_pass=True)

    def test_hp_failure_is_not_promoted(self):
        self.check_orchestration(complete=True, hp_pass=False)

    def check_orchestration(self, complete, hp_pass):
        protocol = dict(status='PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY' if complete else 'UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE',
                        complete_capture=complete)
        auditors = {'protocol': SimpleNamespace(audit_capture=mock.Mock(return_value=protocol))}
        inputs = dict(expected_input_bits=np.zeros((1500, 4), dtype='u4'), pins={})
        with mock.patch.object(audit, 'read_regular', return_value=b'raw'), \
             mock.patch.object(audit, 'decode_capture_bytes', return_value={}), \
             mock.patch.object(audit, 'load_auditors', return_value=(auditors, {})), \
             mock.patch.object(audit, 'check_sources', return_value={}), \
             mock.patch.object(audit, 'load_inputs', return_value=inputs), \
             mock.patch.object(audit, 'load_matrix', return_value=(None, {})) as load_matrix, \
             mock.patch.object(audit, 'audit_complete_math', return_value=dict(hp_pass=hp_pass)) as math_audit:
            result = audit.run_audit(Path('unused'), '1'*64, '2'*64, Path('unused'), audit.KERNEL_SHA)
        self.assertFalse(result['runtime_custody_verified'])
        self.assertFalse(result['supplied_receipt_verified'])
        self.assertFalse(result['full_solver_qualified'])
        self.assertFalse(result['native_scalar_accuracy_certified'])
        if not complete:
            load_matrix.assert_not_called()
            math_audit.assert_not_called()
            self.assertEqual(result['status'], 'UNQUALIFIED_CAPTURE_NO_NUMERICAL_AUDIT')
        else:
            load_matrix.assert_called_once()
            math_audit.assert_called_once()
            self.assertEqual(result['status'], audit.PASS if hp_pass else 'FAIL_CAPTURED_HP_NUMERICS')

    def test_result_write_is_exclusive(self):
        fake_stream = io.StringIO()
        with mock.patch.object(Path, 'open') as opening:
            opening.return_value.__enter__.return_value = fake_stream
            audit.exclusive_json(Path('unused'), {'status': 'TEST_ONLY'})
            self.assertEqual(opening.call_args.args, ('x',))
        with mock.patch.object(Path, 'open', side_effect=FileExistsError):
            with self.assertRaises(FileExistsError):
                audit.exclusive_json(Path('unused'), {})

    def test_receipt_argument_has_no_boolean_override(self):
        for value in ('verified', 'TRUE', 'g'*64, 'A'*64):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit.sha_argument(value)


if __name__ == '__main__':
    unittest.main()
