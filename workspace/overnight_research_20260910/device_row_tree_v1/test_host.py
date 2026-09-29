"""Synthetic/fake SDK tests only. Writes exclusive test evidence, never source fixture."""
import argparse, hashlib, io, json, os, time, types, unittest
from pathlib import Path
from unittest.mock import patch
START = time.perf_counter()
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    if os.environ.get(key) != '1':
        raise RuntimeError('Single-thread environment required before imports')
import numpy as np
from scipy import sparse
import model
import build_fixture as builder
import simulator_driver as driver

ROOT = None


def fixture():
    rows = [0, 1499, 2999, 42]
    ns = [1, 2, 3, 512]
    c = [np.asarray(np.arange(1, n+1)/512, dtype='f4') for n in ns]
    q = [np.asarray((-1.)**np.arange(n)*(np.arange(n)%7+1)/32, dtype='f4') for n in ns]
    a = model.make_arrays(rows, c, q)
    columns = np.full((4, 512), -1, dtype='i4')
    for owner, n in enumerate(ns):
        columns[owner, :n] = np.arange(n)
    a.update(selected_rows=np.asarray(rows, dtype='i4'), source_columns=columns)
    meta = dict(schema='device-row-tree-fixture-v1', status='PASS_OFFLINE_ROW_TREE_FIXTURE',
        geometry=model.GEOMETRY, sequence=[1, 2], h2d_extents=model.H2D,
        d2h_spec={k: list(v) for k, v in model.D2H.items()}, selected_rows=rows,
        arrays={k: dict(shape=list(v.shape), dtype=v.dtype.str) for k, v in a.items()})
    return meta, a


class Runtime:
    instances = []
    behavior = None

    def __init__(self, build, **kwargs):
        self.memory = {}
        self.calls = 0
        self.stops = 0
        self.uploads = []
        self.downloads = []
        Runtime.instances.append(self)

    def get_id(self, name):
        return name

    def load(self):
        if self.behavior == 'load_failure':
            raise RuntimeError('Synthetic load failure')

    def run(self):
        pass

    def stop(self):
        self.stops += 1
        if self.behavior == 'stop_failure':
            raise RuntimeError('Synthetic stop failure')

    def memcpy_h2d(self, name, value, x, y, w, h, count, **kwargs):
        assert (x, y, w, h, count) == (0, 0, 2, 2, len(value)//4)
        assert kwargs['data_type'] == 32 and kwargs['order'] == 'column'
        assert value.dtype == np.dtype('u4')
        self.uploads.append((name, value.copy()))
        self.memory[name] = value.copy()

    def memcpy_d2h(self, out, name, x, y, w, h, count, **kwargs):
        self.downloads.append(name)
        if self.calls and name == 'products' and self.behavior == 'partial':
            out[:3] = self.memory[name][:3]
            raise RuntimeError('Synthetic incomplete readback')
        if self.calls and name == 'products' and self.behavior == 'missing_read':
            return
        out[:] = self.memory[name]

    def launch(self, entry, **kwargs):
        assert entry == 'fmain' and kwargs == dict(nonblock=False)
        self.calls += 1
        if self.behavior == 'launch_failure':
            raise RuntimeError('Synthetic launch failure')
        if self.behavior == 'noop':
            return
        arrays = {name: driver.from_wire(self.memory[name], extent) for name, extent in model.H2D.items()}
        outputs = {name: np.zeros((2, 2, extent), dtype='u4') for name, (extent, _) in model.D2H.items()}
        for owner in range(4):
            y, x = divmod(owner, 2)
            epoch, row, active, width = map(int, arrays['row_config'][y, x])
            expected = model.row_model(arrays['coefficient_bits'][y, x], arrays['q_bits'][y, x], active, width)
            for name, value in expected.items():
                outputs[name][y, x] = value
            outputs['status'][y, x] = model.expected_status(owner, row, active, width, epoch)
            outputs['status'][y, x, -1] = self.calls
        if self.behavior == 'corrupt_tree':
            outputs['tree_nodes'][0, 0, 1000] = 1
        if self.behavior == 'corrupt_prefix':
            outputs['prefix'][1, 1, 512] ^= np.uint32(1)
        if self.behavior == 'corrupt_status':
            outputs['status'][0, 0, 9] += 1
        if self.behavior == 'stale_epoch' and self.calls == 2:
            outputs['status'][..., 1] = 1
        for name, value in outputs.items():
            self.memory[name] = driver.to_wire(value)
        if self.behavior == 'mutated_input':
            self.memory['coefficient_bits'][0] ^= np.uint32(1)


def sdk():
    return Runtime, types.SimpleNamespace(MEMCPY_32BIT=32), types.SimpleNamespace(COL_MAJOR='column')


class Tests(unittest.TestCase):
    def setUp(self):
        Runtime.instances = []
        Runtime.behavior = None

    def target(self, suffix=''):
        path = ROOT/(self._testMethodName+suffix)
        path.mkdir()
        return path

    def session(self, behavior=None, suffix=''):
        Runtime.behavior = behavior
        meta, a = fixture()
        out = self.target(suffix)
        with patch.object(driver, 'stage', lambda *args: None):
            result = driver.run_session('synthetic-build', meta, a, out, sdk_loader=sdk)
        return result, out

    def test_level_major_all_nodes_widths_and_sequential_padding(self):
        for n in (1, 2, 3, 4, 255, 256, 257, 512):
            c = np.zeros(512, dtype='f4')
            q = np.zeros(512, dtype='f4')
            c[:n] = np.arange(1, n+1, dtype='f4')/np.float32(512)
            q[:n] = np.asarray((-1.)**np.arange(n)/8, dtype='f4')
            width = 1 << (n-1).bit_length()
            actual = model.row_model(c.view('u4'), q.view('u4'), n, width)
            products = np.asarray([np.float32(c[i]*q[i]) for i in range(512)], dtype='f4')
            nodes = list(products[:width])
            level = list(products[:width])
            while len(level) > 1:
                level = [np.float32(level[i]+level[i+1]) for i in range(0, len(level), 2)]
                nodes.extend(level)
            nodes += [np.float32(0)]*(1023-len(nodes))
            prefix = [np.float32(0)]
            for product in products:
                prefix.append(np.float32(prefix[-1]+product))
            for name, expected in [('products', products), ('tree_nodes', np.asarray(nodes, dtype='f4')),
                                   ('prefix', np.asarray(prefix, dtype='f4'))]:
                np.testing.assert_array_equal(actual[name], expected.view('u4'))
            self.assertEqual(int(actual['tree_nodes'][2*width-2]), int(np.asarray(level[0]).view('u4')))

    def test_sequential_and_tree_are_separately_modeled(self):
        c, q = np.zeros(512, dtype='f4'), np.zeros(512, dtype='f4')
        c[:4] = 1
        q[:4] = [2**24, 1, 1, -2**24]
        actual = model.row_model(c.view('u4'), q.view('u4'), 4, 4)
        self.assertEqual(actual['tree_nodes'].view('f4')[6], 1)
        self.assertEqual(actual['prefix'].view('f4')[-1], 0)

    def test_model_rejects_padding_shape_width_nonfinite(self):
        c, q = np.zeros(512, dtype='u4'), np.zeros(512, dtype='u4')
        for n, w in [(0, 1), (3, 8), (513, 512), (True, 1)]:
            with self.assertRaises(ValueError):
                model.row_model(c, q, n, w)
        q[1] = 0x80000000
        with self.assertRaises(ValueError):
            model.row_model(c, q, 1, 1)
        q[:] = 0
        q[0] = 0x7f800000
        with self.assertRaises(ValueError):
            model.row_model(c, q, 1, 1)

    def test_prespecified_row_tie_rule_and_duplicate_rejection(self):
        H = sparse.eye(3000, format='lil', dtype='f4')
        H[42, 0] = H[42, 1] = H[43, 0] = H[43, 1] = 1
        self.assertEqual(builder.selected_rows(H.tocsr()), [0, 1499, 2999, 42])
        values = [np.ones(1, dtype='f4')]*4
        with self.assertRaises(ValueError):
            model.make_arrays([0, 0, 1, 2], values, values)

    def test_source_pins_fail_before_any_source_arrays_load(self):
        with patch.object(builder, 'sha', return_value='wrong'), patch.object(builder.np, 'load') as loader:
            with self.assertRaises(ValueError):
                builder.authenticate()
            loader.assert_not_called()
        self.assertEqual(builder.PINS['review/actual-audit-v1/result.json'], 'c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe')
        self.assertEqual(builder.PINS['batch-v1/batch.json'], 'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf')

    def test_wire_owner_mapping_and_unrestricted_bits(self):
        a = np.asarray(np.arange(24).reshape(2, 2, 6), dtype='u4') | np.uint32(0x80000000)
        np.testing.assert_array_equal(driver.from_wire(driver.to_wire(a), 6), a)
        self.assertEqual(driver.to_wire(a)[:4].tolist(), [int(a[0, 0, 0]), int(a[1, 0, 0]), int(a[0, 1, 0]), int(a[1, 1, 0])])
        with self.assertRaises(ValueError):
            driver.to_wire(a.view('f4'))

    def test_fixture_roundtrip_and_mutations(self):
        meta, a = fixture()
        driver.check_arrays(meta, a)
        for name, position in [('expected_tree_nodes', (0, 0, 1000)), ('epoch_2_row_config', (1, 1, 0)),
                               ('input_q_bits', (0, 0, 511)), ('expected_epoch_1_status', (0, 0, 2))]:
            altered = {k: v.copy() for k, v in a.items()}
            altered[name][position] ^= np.uint32(1)
            with self.subTest(name=name), self.assertRaises(ValueError):
                driver.check_arrays(meta, altered)
        out = self.target()
        with (out/'arrays.npz').open('xb') as f:
            np.savez_compressed(f, **a)
        meta.update(arrays_file='arrays.npz', arrays_sha256=driver.sha(out/'arrays.npz'), arrays_bytes=(out/'arrays.npz').stat().st_size)
        driver.write(out/'manifest.json', meta)
        with patch.object(driver, 'MANIFEST_SHA', driver.sha(out/'manifest.json')):
            driver.load_fixture(out/'manifest.json', out/'arrays.npz')
        with self.assertRaises(ValueError):
            driver.load_fixture(out/'manifest.json', out/'arrays.npz')

    def test_two_epochs_poison_every_output_and_complete_raw_ledger(self):
        result, out = self.session()
        self.assertEqual(result['status'], 'PASS_DEVICE_ROW_TREE_TWO_EPOCHS')
        self.assertEqual((result['entrypoint_calls'], result['output_words'], result['raw_record_count'], result['raw_words'], result['operation_count']),
                         (2, 16480, 24, 41120, 38))
        instance = Runtime.instances[0]
        self.assertEqual(instance.stops, 1)
        for name in model.D2H:
            uploads = [v for key, v in instance.uploads if key == name]
            self.assertEqual(len(uploads), 2)
            self.assertTrue(all(np.all(v == driver.POISON) for v in uploads))
        capture = json.loads((out/'capture.json').read_bytes())
        self.assertEqual(len(capture['epochs']), 2)
        for record in capture['records']:
            self.assertTrue(record['complete'])
            self.assertEqual(driver.sha(out/record['file']), record['sha256'])

    def test_noop_bad_outputs_stale_epoch_and_mutated_input_fail(self):
        for behavior in ('noop', 'corrupt_tree', 'corrupt_prefix', 'corrupt_status', 'stale_epoch', 'mutated_input', 'missing_read'):
            with self.subTest(behavior=behavior), self.assertRaises(ValueError):
                self.session(behavior, '-'+behavior)
            self.assertEqual(Runtime.instances[-1].stops, 1)
            self.assertEqual(Runtime.instances[-1].calls, 2 if behavior == 'stale_epoch' else 1)

    def test_partial_read_preserved_and_no_second_launch(self):
        out = self.target()
        meta, a = fixture()
        Runtime.behavior = 'partial'
        with patch.object(driver, 'stage', lambda *args: None), self.assertRaises(RuntimeError):
            driver.run_session('fake', meta, a, out, sdk_loader=sdk)
        instance = Runtime.instances[-1]
        self.assertEqual((instance.calls, instance.stops), (1, 1))
        capture = json.loads((out/'capture.json').read_bytes())
        partial = [r for r in capture['records'] if not r['complete']]
        self.assertEqual(len(partial), 1)
        with np.load(out/partial[0]['file']) as z:
            wire = driver.to_wire(z['products'])
            self.assertTrue(np.all(wire[3:] == 0xa5a5a5a5))

    def test_constructor_end_receipt_and_lifecycle_failures_stop_once(self):
        for behavior in ('constructor_end_receipt', 'load_failure', 'launch_failure', 'stop_failure'):
            out = self.target('-'+behavior)
            meta, a = fixture()
            Runtime.behavior = behavior
            def stage(label, field=None):
                if behavior == 'constructor_end_receipt' and label == 'constructor_end':
                    raise OSError('Synthetic receipt failure')
            with patch.object(driver, 'stage', stage), self.assertRaises((OSError, RuntimeError)):
                driver.run_session('fake', meta, a, out, sdk_loader=sdk)
            self.assertEqual(Runtime.instances[-1].stops, 1)
            capture = json.loads((out/'capture.json').read_bytes())
            self.assertTrue(capture['error'] or capture['stop_error'])


def main():
    global ROOT
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    ROOT = parser.parse_args().output
    ROOT.mkdir(exist_ok=False)
    names = ('model.py', 'build_fixture.py', 'simulator_driver.py', 'test_host.py')
    pins = {n: driver.sha(Path(__file__).parent/n) for n in names}
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (ROOT/'tests.txt').open('x', encoding='utf8') as f:
        f.write(log.getvalue())
    receipt = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests_run=result.testsRun,
        errors=[(t.id(), e) for t, e in result.errors], failures=[(t.id(), e) for t, e in result.failures],
        source_fixture_builds=0, source_solves=0, sdk_operations=0, process_cpu_seconds=time.process_time(),
        wall_seconds=time.perf_counter()-START, scripts_before=pins,
        scripts_after={n: driver.sha(Path(__file__).parent/n) for n in names})
    driver.write(ROOT/'result.json', receipt)
    print(log.getvalue())
    print(json.dumps({k: receipt[k] for k in ('status', 'tests_run', 'process_cpu_seconds', 'wall_seconds')}))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
