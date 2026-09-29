"""Local compact regression checks using the preserved real baseline."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('compact_audit_test',HERE/'compact_audit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
BASE=HERE.parent/'clock_fix_v1/runtime_launch_v1/runtime-v1/retrieved/output/capture.npz'

class Tests(unittest.TestCase):
    def setUp(self):
        with np.load(BASE,allow_pickle=False) as z:self.full={k:z[k].copy() for k in z.files}
        self.compact={k:(self.full[k][-1:].copy() if n==1 else self.full[k].copy()) for k,(n,e,t) in a.SPEC.items()}

    def test_real_projection_passes_only_reduced_scope(self):
        r=a.compare(self.compact,self.full)
        self.assertEqual(r['status'],'PASS_COMPACT_EXACT_REGRESSION_ONLY')
        self.assertEqual(r['root_instrumented_cycles'],765425)
        self.assertFalse(r['h_products_independently_checked'])
        self.assertFalse(r['full_capture_qualified'])

    def test_single_changed_vector_bit_rejected(self):
        self.compact['pilot_vectors'][0,0]^=np.uint32(1)
        with self.assertRaisesRegex(ValueError,'differs'):a.compare(self.compact,self.full)

    def test_changed_owner_state_rejected(self):
        self.compact['pilot_status'][800,7]=1
        with self.assertRaisesRegex(ValueError,'differs'):a.compare(self.compact,self.full)

    def test_root_is_last_owner_not_first(self):
        self.compact['pilot_time']=self.full['pilot_time'][:1].copy()
        with self.assertRaisesRegex(ValueError,'markers'):a.compare(self.compact,self.full)

    def test_missing_or_wrong_shape_rejected(self):
        del self.compact['pilot_sums']
        with self.assertRaisesRegex(ValueError,'schema'):a.compare(self.compact,self.full)

    def test_old_full_archive_is_not_compact(self):
        with self.assertRaisesRegex(ValueError,'inventory'):a.decode(BASE.read_bytes())

if __name__=='__main__':unittest.main()
