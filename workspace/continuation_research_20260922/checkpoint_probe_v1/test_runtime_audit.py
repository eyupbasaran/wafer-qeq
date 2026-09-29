"""Check SDK-wire binding using synthetic offline readbacks only."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import audit_runtime as a
import test_probe_driver as d


class Tests(unittest.TestCase):
    def fixture(self, folder):
        d.DriverTests.setUpClass()
        output=Path(folder)/'output'
        d.DriverTests().fake_session(output)
        records=json.loads((output/'capture.json').read_text())['records']
        with np.load(output/'capture.npz',allow_pickle=False) as z:
            capture={n:z[n].copy() for n in z.files}
        return output,records,capture

    def test_roundtrip_all_arrays(self):
        with tempfile.TemporaryDirectory() as folder:
            a.check_raw(*self.fixture(folder))

    def test_changed_merged_capture_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            output,records,capture=self.fixture(folder)
            capture['pilot_vectors'][0,0]^=1
            with self.assertRaisesRegex(ValueError,'merged capture'): a.check_raw(output,records,capture)

    def test_false_completion_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            output,records,capture=self.fixture(folder)
            records[0]['complete']=False
            with self.assertRaises(ValueError): a.check_raw(output,records,capture)

    def test_unexpected_raw_path_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            output,records,capture=self.fixture(folder)
            records[0]['path']='../capture.npz'
            with self.assertRaisesRegex(ValueError,'raw path'): a.check_raw(output,records,capture)

    def test_pipeline_syntax_and_scope(self):
        root=Path(__file__).resolve().parent
        for name in ('audit_runtime.py','runtime_pipeline.py','prepare_runtime.py'):
            ast.parse((root/name).read_bytes())
        source=(root/'runtime_pipeline.py').read_text()
        self.assertIn('H_applications_max=3',source)
        self.assertIn('runtime_seconds=7200',source)
        self.assertIn('runtime_sessions_at_most=1',source)


if __name__=='__main__':unittest.main(verbosity=2)
