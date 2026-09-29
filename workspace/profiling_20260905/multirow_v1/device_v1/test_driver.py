"""Offline driver/transfer tests using an explicit fake SDK; no device execution."""
import ast
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import numpy as np

import run_probe as driver
from reference import load_frozen_inputs, gather_expected, ordered_spmv, dot

HERE = Path(__file__).resolve().parent


class FakeRunner:
    instances = []
    fail_launch = False
    corrupt_echo = False

    def __init__(self, compiled, **kwargs):
        assert kwargs['cmaddr'] is None
        params = json.loads((Path(compiled) / 'out.json').read_text())['params']
        self.layout = {1: driver.ONE_ROW, 3: driver.THREE_ROWS}[int(params['ROWS_PER_PE'])]
        self.memory, self.launches, self.stopped = {}, [], False
        self.instances.append(self)

    def get_id(self, name):
        return name

    def load(self):
        pass

    def run(self):
        pass

    def stop(self):
        self.stopped = True

    def memcpy_h2d(self, name, raw, x, y, w, h, length, **kwargs):
        assert (x, y, w, h) == (0, 0, self.layout.width, self.layout.height)
        assert kwargs == dict(streaming=False, data_type='32', order='column', nonblock=False)
        local = np.empty((h, w, length), raw.dtype)
        position = 0
        for lane in range(length):
            for px in range(w):
                for py in range(h):
                    local[py, px, lane] = raw[position]
                    position += 1
        self.memory[name] = local.copy()

    def memcpy_d2h(self, raw, name, x, y, w, h, length, **kwargs):
        assert (x, y, w, h) == (0, 0, self.layout.width, self.layout.height)
        local = self.memory[name]
        assert local.shape == (h, w, length)
        position = 0
        for lane in range(length):
            for px in range(w):
                for py in range(h):
                    raw[position] = local[py, px, lane]
                    position += 1
        if self.corrupt_echo and name == 'diag':
            raw[0] += np.float32(1)

    def launch(self, name, **kwargs):
        assert name == 'probe_spmv' and kwargs == {'nonblock': False}
        self.launches.append(name)
        if self.fail_launch:
            raise RuntimeError('deliberate fake launch failure')
        layout = self.layout
        inputs = {key: self.memory[symbol].reshape((105,) + shape).copy()
                  for key, symbol, shape in (
                      ('diag', 'diag', ()), ('row_length', 'row_length', ()),
                      ('columns', 'columns', (66,)), ('values', 'values', (66,)),
                      ('rhs', 'rhs_local', (2,)), ('initial_x', 'x_local', (2,)))}
        p = self.memory['p_local'].reshape(105, 2)
        gather = gather_expected(p, layout)
        ap = ordered_spmv(inputs, p)
        self.memory['global_vector'] = gather.reshape(layout.height, layout.width, 210)
        self.memory['ap_local'] = ap.reshape(layout.height, layout.width, 2*layout.rows_per_pe)
        self.memory['probe_dot'] = np.broadcast_to(dot(p, ap, layout), (layout.height, layout.width, 2)).copy()
        self.memory['row_ids'] = np.arange(105, dtype=np.uint32).reshape(layout.ownership_shape)
        status = np.zeros((layout.npe, 4), np.uint32)
        status[:, 0], status[:, 1], status[:, 3] = 2, np.arange(layout.npe), 100
        status[:, 2] = inputs['row_length'].reshape(layout.npe, layout.rows_per_pe).sum(axis=1)
        self.memory['status'] = status.reshape(layout.height, layout.width, 4)


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = load_frozen_inputs()

    def execute(self, r, *, fail=False, corrupt=False):
        fake = types.ModuleType('cerebras.sdk.runtime.sdkruntimepybind')
        fake.MemcpyDataType = types.SimpleNamespace(MEMCPY_32BIT='32')
        fake.MemcpyOrder = types.SimpleNamespace(COL_MAJOR='column')
        fake.SdkRuntime = FakeRunner
        previous_cwd = Path.cwd()
        FakeRunner.fail_launch, FakeRunner.corrupt_echo = fail, corrupt
        with tempfile.TemporaryDirectory(prefix='qeq-offline-driver-') as tmp:
            root = Path(tmp)
            compiled = root / 'build'
            compiled.mkdir()
            layout = {1: driver.ONE_ROW, 3: driver.THREE_ROWS}[r]
            (compiled / 'out.json').write_text(json.dumps({'params': {
                'width': layout.width, 'height': layout.height, 'N': 105,
                'ROWS_PER_PE': r, 'MAX_DEGREE': 66, 'REPLACE_INTERVAL': 8,
                'MAX_GATHER_RECORDS': 128}}))
            (root / 'package_manifest.json').write_text('{}')
            try:
                with patch.dict(sys.modules, {fake.__name__: fake}), patch.object(driver, 'ROOT', root), \
                     patch.object(driver, 'load_frozen_inputs', return_value=self.frozen):
                    if fail or corrupt:
                        with self.assertRaises((RuntimeError, AssertionError)):
                            driver.run(compiled, root / 'capture', r)
                    else:
                        driver.run(compiled, root / 'capture', r)
                        result = json.loads((root / 'capture/result.json').read_text())
                        self.assertEqual(result['status'], 'validated')
                        self.assertIsNone(result['performance_claim'])
                        self.assertFalse(result['scientific_solve_executed'])
                        with np.load(root / 'capture/raw.npz') as data:
                            self.assertEqual(data['status_words'].shape, (layout.npe, 4))
                            self.assertEqual(data['ap'].shape, (105, 2))
                self.assertTrue((root / 'capture/input_echo.npz').is_file())
                self.assertTrue(FakeRunner.instances[-1].stopped)
                if corrupt:
                    self.assertEqual(FakeRunner.instances[-1].launches, [])
            finally:
                os.chdir(previous_cwd)
                FakeRunner.fail_launch = FakeRunner.corrupt_echo = False

    def test_r1_driver_round_trip(self):
        self.execute(1)

    def test_r3_driver_round_trip(self):
        self.execute(3)

    def test_stop_and_preserve_echo_on_launch_failure(self):
        self.execute(3, fail=True)

    def test_bad_transfer_prevents_probe(self):
        self.execute(3, corrupt=True)

    def test_driver_has_only_probe_launch(self):
        tree = ast.parse((HERE / 'run_probe.py').read_text())
        launches = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr == 'launch']
        self.assertEqual(len(launches), 1)
        self.assertEqual(ast.literal_eval(launches[0].args[0]), 'probe_spmv')


if __name__ == '__main__':
    unittest.main(verbosity=2)
