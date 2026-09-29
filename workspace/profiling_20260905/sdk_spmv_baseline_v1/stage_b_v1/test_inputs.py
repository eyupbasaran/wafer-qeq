"""Stage-A custody and exact native vector layout checks."""
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

import inputs as i


class InputTests(unittest.TestCase):
    def test_accepted_artifacts_and_vectors(self):
        b = i.load_inputs()
        self.assertEqual(set(b['matrix']), set(i.MATRIX_NAMES))
        self.assertEqual([b['cases'][name]['mask'] for name in i.CASES], [3,3,2])
        self.assertEqual(np.count_nonzero(b['h']), 4239)
        for name in i.CASES:
            for rhs in range(2):
                wire = b['cases'][name]['x_wire'][rhs]
                for py in range(7):
                    for px in range(15):
                        self.assertEqual(wire.view(np.uint32)[px*7+py],
                                         b['cases'][name]['p'].view(np.uint32)[px*7+py,rhs])

    def test_output_layout_round_trip_negative_zero(self):
        values = np.arange(105, dtype=np.float32)
        values[0] = np.float32(-0.0)
        self.assertEqual(i.decode_output(i.encode_output(values)).tobytes(), values.tobytes())

    def test_wire_shape_dtype_rejected(self):
        for x in (np.zeros(105,np.float64), np.zeros((7,15),np.float32),np.zeros(104,np.float32)):
            with self.assertRaises(ValueError): i.decode_output(x)
            with self.assertRaises(ValueError): i.encode_output(x)

    def test_report_payload_and_snapshot_tamper_rejected(self):
        for name in ('qualification.json','fixture.npz','sdk_input_payload.npz','sources/fixture.py'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / 'qualification'
                shutil.copytree(i.STAGE_A / 'qualification-v1', target)
                path = target / name
                with path.open('ab') as stream: stream.write(b'x')
                with self.assertRaises(ValueError): i.load_inputs(target)


if __name__ == '__main__': unittest.main()
