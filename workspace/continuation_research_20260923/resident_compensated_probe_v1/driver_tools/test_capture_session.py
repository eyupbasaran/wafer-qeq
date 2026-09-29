"""Bounded synthetic raw-wire/session tests only."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import test_driver
import capture_session as c

class Tests(unittest.TestCase):
    def setUp(self):
        test_driver.DriverTests.setUpClass()
        self.fake=test_driver.DriverTests()
    def setup_capture(self,root):
        out=Path(root)/'run';r,_,_=self.fake.session(out)
        (out/'result.json').write_text(json.dumps(r))
        return out,c.identity((out/'capture.npz').read_bytes())
    def test_exact_session_and_widened_words(self):
        with tempfile.TemporaryDirectory() as root:
            out,pin=self.setup_capture(root);proof,arrays=c.check_session(out,pin)
            self.assertEqual(proof['wire_records'],28);self.assertFalse(proof['native_execution_proven'])
            self.assertEqual(arrays['pilot_snapshots'].shape,(1000,9))
    def test_wrong_capture_hash_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            out,pin=self.setup_capture(root);pin['sha256']='0'*64
            with self.assertRaises(ValueError):c.check_session(out,pin)
    def test_wrong_raw_wire_rejected_even_if_local_record_rehashed(self):
        with tempfile.TemporaryDirectory() as root:
            out,pin=self.setup_capture(root);p=out/'raw/pilot_status.npz'
            with np.load(p,allow_pickle=False) as z:a={n:z[n].copy() for n in z.files}
            a['wire_u32'][0]^=np.uint32(1)
            with p.open('wb') as f:np.savez_compressed(f,**a)
            receipt=json.loads((out/'capture.json').read_bytes());receipt['records'][1].update(c.identity(p.read_bytes()))
            (out/'capture.json').write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):c.check_session(out,pin)
    def test_extra_or_duplicate_start_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            out,pin=self.setup_capture(root);receipt=json.loads((out/'capture.json').read_bytes())
            receipt['operations'].insert(5,dict(receipt['operations'][4]))
            (out/'capture.json').write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):c.check_session(out,pin)

if __name__=='__main__':unittest.main(verbosity=2)
