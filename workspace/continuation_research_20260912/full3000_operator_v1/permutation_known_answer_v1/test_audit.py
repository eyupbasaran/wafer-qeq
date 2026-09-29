"""Fake candidate SDK checks; permuted local reference replay, no actual H evaluation."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import protocol_validation as p
from numerical_oracle import load_oracle
import driver as d
import audit as a
import audit_attempt as full_audit


class Kind:
    MEMCPY_16BIT = '16'
    MEMCPY_32BIT = '32'


class Order:
    COL_MAJOR = 'column-major'


class FakeRuntime:
    fixture = None; oracle = None; fault = None; last = None

    def __init__(self, build, suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.mem = {name: self.fixture['input_'+name].astype('u4' if kind == 'u2' else kind)
                    for name, (_, kind) in p.MATRIX.items()}
        if self.fault == 'initial_prefix':
            self.mem['mat_vals_buf'][0, 0, 0] = np.float32(999)
        self.launches = []; self.stopped = False; self.transfers = []
        FakeRuntime.last = self

    def load(self): pass
    def run(self): pass
    def stop(self): self.stopped = True
    def get_id(self, name): return name

    def memcpy_h2d(self, name, wire, x, y, w, h, n, **kw):
        assert name not in p.MATRIX, 'No fake matrix H2D accepted'
        assert (x, y, w, h) == (0, 0, 40, 25)
        assert kw['order'] == Order.COL_MAJOR and not kw['nonblock'] and not kw['streaming']
        self.mem[name] = d.from_wire(wire, n)
        self.transfers.append(('h2d', name, n))

    def memcpy_d2h(self, wire, name, x, y, w, h, n, **kw):
        assert (x, y, w, h) == (0, 0, 40, 25)
        self.transfers.append(('d2h', name, n))
        wire[:] = self.mem[name][..., :n].ravel(order='F')

    def launch(self, name, nonblock):
        assert name == 'start' and not nonblock
        epoch = int(self.mem['run_config'][0, 0, 0]); self.launches.append(epoch)
        snapshot = {name: np.zeros((25, 40, extent), dtype=kind) for name, (extent, kind) in p.SPEC.items()}
        snapshot.update(p.expected_fields(self.fixture['global_rhs_bits'], self.fixture['input_local_nnz'], epoch))
        mode, label = p.SEQUENCE[epoch-1]; rhs = ('chi', 'probe').index(label)
        # Replay local reference words solely to exercise the audit. No matrix product occurs.
        bits = (self.oracle['kahan_bits'][:, rhs].copy() if mode else
                self.oracle['reference64'][:, rhs].astype('f4').view('u4'))[a.load_permutation()['new_to_old']].reshape(25, 40, 3)
        if self.fault == 'numeric' and epoch == 1:
            bits[0, 0, 0] = np.uint32(0)
        snapshot['output_bits'] = bits.copy(); snapshot['y_local_buf'] = bits.copy().view('f4')
        snapshot['time_words'][24, 39] = [10*epoch, 0, 0, 10*epoch+4, 0, 0]
        if mode: snapshot['q_ready_time_words'][24, 39] = [10*epoch+2, 0, 0]
        if self.fault == 'protocol' and epoch == 1: snapshot['native_status'][0, 0, 0] = 999
        if self.fault == 'prefix' and epoch == 1: self.mem['mat_vals_buf'][0, 0, 0] = np.float32(999)
        self.mem.update(snapshot)


class KnownAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = d.load_fixture(HERE.parent/'partition_candidate_v1/input-v1')
        cls.oracle, _ = load_oracle(HERE.parent/'numerical-oracle-v1')
        FakeRuntime.fixture = cls.fixture; FakeRuntime.oracle = cls.oracle

    def setUp(self): FakeRuntime.fault = None

    def session(self, path):
        with contextlib.redirect_stderr(io.StringIO()):
            result = d.run_session(Path('fake-build'), self.fixture, path, lambda: (FakeRuntime, Kind, Order))
        d.write(path/'result.json', result)
        return result

    def test_complete_reference_replay_exercises_single_call_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); result = self.session(root)
            calls = a.audit_capture(root, self.fixture, self.oracle)
            self.assertEqual(len(calls), 1)
            self.assertFalse(result['complete_device_matrix_persistence_verified'])
            self.assertEqual(result['entrypoint_calls'], 1)
            self.assertEqual(result['kahan_entrypoint_calls'], 0)
            self.assertEqual(result['matrix_h2d_operations'], 0)
            self.assertTrue(FakeRuntime.last.stopped)
            self.assertEqual(FakeRuntime.last.launches, [1])
            cap = json.loads((root/'capture.json').read_text())
            self.assertEqual(cap['operations'], a.expected_operations())

    def test_actual_transfer_volume_and_no_native_vector_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.session(Path(tmp))
            transfers = FakeRuntime.last.transfers
            matrix_up = [n for kind, name, n in transfers if kind == 'h2d' and name in p.MATRIX]
            matrix_down = [n for kind, name, n in transfers if kind == 'd2h' and name in p.MATRIX]
            self.assertEqual(len(matrix_up), 0); self.assertEqual(sum(matrix_up), 0)
            self.assertEqual(len(matrix_down), 18); self.assertEqual(sum(matrix_down), 198)
            self.assertFalse(any(kind == 'h2d' and name == 'x_tx_buf' for kind, name, _ in transfers))

    def test_numerical_error_passes_protocol_but_fails_independent_audit(self):
        FakeRuntime.fault = 'numeric'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); result = self.session(root)
            self.assertEqual(result['status'], d.STATUS)
            with self.assertRaisesRegex(ValueError, 'Numerical failure on call 1'):
                a.audit_capture(root, self.fixture, self.oracle)

    def test_protocol_error_stops_after_first_call(self):
        FakeRuntime.fault = 'protocol'
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'native_status'):
                self.session(Path(tmp))
            self.assertEqual(FakeRuntime.last.launches, [1])
            self.assertTrue(FakeRuntime.last.stopped)

    def test_final_prefix_corruption_preserved_and_rejected(self):
        FakeRuntime.fault = 'prefix'
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'Matrix prefix echo'):
                self.session(Path(tmp))
            self.assertTrue((Path(tmp)/'raw/final-matrix-prefix-partial.npz').is_file())
            self.assertTrue(FakeRuntime.last.stopped)

    def test_bad_initial_prefix_prevents_all_entrypoints(self):
        FakeRuntime.fault = 'initial_prefix'
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'Matrix prefix echo'):
                self.session(Path(tmp))
            self.assertEqual(FakeRuntime.last.launches, [])
            self.assertTrue(FakeRuntime.last.stopped)
            self.assertTrue((Path(tmp)/'raw/initial-matrix-prefix-partial.npz').is_file())

    def test_prefix_gate_intentionally_does_not_check_unsampled_suffix(self):
        actual = {name: self.fixture['input_'+name][..., :min(16, extent)].astype('u4' if kind == 'u2' else kind)
                  for name, (extent, kind) in p.MATRIX.items()}
        changed_fixture = dict(self.fixture)
        changed_fixture['input_mat_vals_buf'] = self.fixture['input_mat_vals_buf'].copy()
        changed_fixture['input_mat_vals_buf'][0, 0, 16] += np.float32(1)
        a.check_matrix_prefix(actual, changed_fixture)
        actual['mat_vals_buf'][0, 0, 0] += np.float32(1)
        with self.assertRaisesRegex(ValueError, 'prefix bits mismatch'):
            a.check_matrix_prefix(actual, self.fixture)

    def test_wrong_row_order_rejected(self):
        from numerical_oracle import audit_output_bits
        bits = self.oracle['reference64'][:, 0].astype('f4').view('u4')
        values = bits.view('f4'); low, high = int(values.argmin()), int(values.argmax())
        bits[low], bits[high] = bits[high], bits[low]
        self.assertFalse(audit_output_bits(bits, 0, 'chi', self.oracle)['accepted'])

    def test_prospective_oracle_manifest_binding(self):
        directory = HERE.parent/'numerical-oracle-v1'
        digest = a.sha(directory/'manifest.json')
        package = dict(local_preflight_sha256=digest)
        intent = dict(local_numerical_preflight=dict(sha256=digest))
        loaded, meta = a.bind_oracle(directory, package, intent)
        self.assertEqual(meta['status'], 'PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY')
        self.assertTrue(np.array_equal(loaded['kahan_bits'], self.oracle['kahan_bits']))
        intent['local_numerical_preflight']['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'frozen before launch'):
            a.bind_oracle(directory, package, intent)

    def test_changed_input_manifest_rejected_before_loading_arrays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'manifest.json').write_text('{"status":"PASS_INPUT_ONLY_COORDINATE_AND_WIRE_ROUNDTRIP"}')
            with self.assertRaisesRegex(ValueError, 'Frozen input manifest'):
                d.load_fixture(root)

    def test_changed_transfer_extent_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.session(root)
            capture = json.loads((root/'capture.json').read_text())
            capture['operations'][0]['extent'] = 15
            (root/'capture.json').write_text(json.dumps(capture))
            with self.assertRaisesRegex(ValueError, 'Fixed transfer extents'):
                a.audit_capture(root, self.fixture, self.oracle)


    def test_inverse_mapping_rejects_corrupt_index(self):
        permutation = a.load_permutation()
        permutation['old_to_new'][0] = permutation['old_to_new'][1]
        bits = self.oracle['reference64'][:,0].astype('f4').view('u4')[permutation['new_to_old']]
        with self.assertRaisesRegex(ValueError, 'bijection'):
            a.audit_mapped_output(bits, self.fixture, self.oracle, permutation)

    def test_other_bijection_is_not_qualified_seed(self):
        permutation = a.load_permutation()
        pnew = np.arange(3000,dtype='i8')
        with self.assertRaisesRegex(ValueError, 'selected seed0'):
            a.check_permutation(dict(new_to_old=pnew,old_to_new=pnew.copy()))

    def test_candidate_vector_corruption_fails_original_oracle_binding(self):
        fixture = dict(self.fixture)
        fixture['global_rhs_bits'] = fixture['global_rhs_bits'].copy()
        fixture['global_rhs_bits'][7,0] ^= np.uint32(1)
        permutation = a.load_permutation()
        with self.assertRaisesRegex(ValueError, 'vector permutation bits'):
            a.verify_vector_binding(fixture,self.oracle,permutation)

    def test_ordinary_only_epoch_guard(self):
        with self.assertRaisesRegex(ValueError, 'epoch1 only'):
            p.expected_fields(self.fixture['global_rhs_bits'],self.fixture['input_local_nnz'],2)

    def test_full_auditor_candidate_pins(self):
        self.assertEqual(full_audit.INPUT_SHA,d.INPUT_SHA)
        self.assertEqual(full_audit.PERMUTATION_SHA,a.PERMUTATION_SHA)
        self.assertEqual(full_audit.PARAMS['max_local_nnz'],1380)
        self.assertEqual(full_audit.PARAMS['pcols'],40)

    def test_full_prelaunch_oracle_binding(self):
        loaded=full_audit.bind_original_oracle(HERE.parent/'numerical-oracle-v1',self.fixture)
        self.assertTrue(np.array_equal(loaded['source_vector_bits'],self.oracle['source_vector_bits']))
        changed=dict(self.fixture)
        changed['global_rhs_bits']=self.fixture['global_rhs_bits'].copy()
        changed['global_rhs_bits'][0,0]^=np.uint32(1)
        with self.assertRaisesRegex(ValueError,'vector permutation bits'):
            full_audit.bind_original_oracle(HERE.parent/'numerical-oracle-v1',changed)


if __name__ == '__main__': unittest.main(verbosity=2)
