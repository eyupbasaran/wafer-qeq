import hashlib,json,tempfile,unittest
from pathlib import Path
import numpy as np
import audit_saved as a

class Tests(unittest.TestCase):
    def test_dense_18_atom_exact_link_totals_and_bottleneck(self):
        rx=np.full((6,1),9,dtype='u2')
        for rhs in (1,2):
            q=a.link_loads(rx,3,2,3,rhs)
            self.assertEqual(q['sum_directed_link_words'],90*rhs+6)
            self.assertEqual(q['maximum_directed_link_words'],9*rhs+1)
            self.assertEqual(q['baseline_maximum_directed_link_words'],9*rhs)
            self.assertFalse(q['critical_path_cycles_known'])
    def test_empty_vertical_links_keep_paid_horizontal_gather(self):
        q=a.link_loads(np.zeros((6,1),dtype='u2'),3,2,3,1)
        self.assertEqual(q['sum_directed_link_words'],36)
        self.assertEqual(q['maximum_two_incoming_vertical_stage_words'],0)
        self.assertEqual(q['maximum_same_link_ratio'],1)
    def test_bitcasts_tail_and_wrong_dtype(self):
        mask=np.array([[[5]]],dtype='<u4')
        np.testing.assert_array_equal(a.decoded_masks(mask,3),[[[True,False,True]]])
        with self.assertRaisesRegex(ValueError,'tail'):a.decoded_masks(np.array([[[1<<31]]],dtype='<u4'),3)
        with self.assertRaises(ValueError):a.decoded_masks(mask.astype('u2'),3)
    def test_independent_dense_18_atom_memory(self):
        d=np.ones((6,2,9),dtype=bool);far=np.zeros((6,3,9),dtype=bool);rx=np.full((6,1),9,dtype='u2');tx=np.zeros((6,3),dtype='u2')
        tx[:3,0]=9;tx[3:,2]=9
        q=a.scalar_counts(d,far,rx,tx,17,1,25000)
        self.assertEqual(q['tablebytes'],34);np.testing.assert_array_equal(q['exchange'],[434]*6)
        np.testing.assert_array_equal(q['action'],[495]*6)
        self.assertEqual(q['total'],96);np.testing.assert_array_equal(q['proxy'],[25552]*6)
    def test_reader_rejects_wrong_pin_and_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'evidence';p.write_bytes(b'original');rd=a.Reader();rd.read(p,a.identity(b'original'))
            with self.assertRaises(ValueError):rd.read(p,'0'*64)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):rd.finish()

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    print(json.dumps({'tested_source_sha256':{n:hashlib.sha256((here/n).read_bytes()).hexdigest() for n in ('audit_saved.py','test_audit_saved.py')}}),flush=True)
    unittest.main()
