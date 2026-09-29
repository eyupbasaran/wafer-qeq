import unittest
import numpy as np
import screen as m

class Tiny(unittest.TestCase):
    def test_metadata_exact(self):
        self.assertEqual(m.metadata(834)['metadata_bytes'],6236)
        self.assertEqual(m.metadata(834)['delta_from_old968'],5268)
        self.assertEqual(m.metadata(834)['descriptor_bytes']+108,5112)
    def test_alignment(self):
        self.assertEqual(m.metadata(1)['metadata_aligned4'],1240)
        self.assertEqual(m.metadata(2)['metadata_aligned4'],1244)
    def test_bad_count(self):
        for d in (-1,6121,1.5):
            with self.assertRaises(ValueError):m.metadata(d)
    def test_distribution(self):
        s=m.summary([9,1,9,3]);self.assertEqual(s,dict(minimum=1,median=6.0,maximum=9,histogram={'1':1,'3':1,'9':2}))
    def test_encoder_boundary_complete_groups(self):
        e=m.load(m.ENCODER,m.ENCODER_SHA,'tiny_reviewed_encoder')
        for owner in (0,400,999):
            local=np.zeros((25,4),dtype='<u4');far=np.zeros((26,4),dtype='<u4');y,x=divmod(owner,40)
            for j in (0,32,64,96,119,3*x,3*x+1,3*x+2):local[y,j//32]|=np.uint32(1<<(j%32))
            sy=(y+1)%25
            for j in (0,1,3,32,64,96,119):
                local[sy,j//32]|=np.uint32(1<<(j%32));far[sy,j//32]|=np.uint32(1<<(j%32))
            prefix=np.r_[0,np.cumsum(e.decode_bits(local).sum(axis=1))].astype('<u2')
            p=e.encode(local,far,prefix,owner)
            self.assertEqual(p['offsets'].shape,(54,));self.assertEqual(int(p['offsets'][-1]),len(p['descriptors']))
            self.assertTrue(e.verify(p,local,far,prefix,owner))
            self.assertEqual(m.metadata(len(p['descriptors']))['metadata_bytes'],e.memory(p,int(prefix[-1]))['metadata_native_u32_with_masks'])
    def test_gap_stays_separate(self):
        e=m.load(m.ENCODER,m.ENCODER_SHA,'tiny_run_encoder');a=np.array([[0,0],[1,1],[3,2],[4,3]],dtype='i4')
        p=e.encode_run(a);np.testing.assert_array_equal(p,np.array([[0,0,2],[3,2,2]],dtype='<u2'));np.testing.assert_array_equal(e.expand(p),a)

if __name__=='__main__':unittest.main()
