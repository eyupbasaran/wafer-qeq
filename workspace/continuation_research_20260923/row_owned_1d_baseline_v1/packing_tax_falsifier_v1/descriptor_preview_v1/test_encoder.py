import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import traces as t
import test_traces as tiny
import encoder as e

class Tests(unittest.TestCase):
    def test_all_roles_widths_and_four_mask_words(self):
        local,far,prefix=tiny.fixture();program=e.encode(local,far,prefix,480)
        self.assertEqual(len(program['offsets']),54)
        for rhs in (1,2):
            inp,oracle=t.construct(local,far,prefix,480,rhs,rhs)
            actual=e.interpret(program,inp)
            for name in actual:np.testing.assert_array_equal(actual[name],oracle[name])
            if rhs==1:self.assertTrue(np.all(actual['compact_bits'][:,1]==t.POISON))
    def test_runs_require_both_entry_streams_contiguous(self):
        m=np.asarray([[0,4],[1,5],[3,6],[4,7],[5,9]],dtype='i4')
        d=e.encode_run(m);np.testing.assert_array_equal(d,[[0,4,2],[3,6,2],[5,9,1]])
        np.testing.assert_array_equal(e.expand(d),m)
    def test_own_and_initial_groups_in_budget(self):
        l,f,p=tiny.fixture();a=e.encode(l,f,p,480);budget=e.memory(a,int(p[-1]))
        self.assertTrue(all(a['offsets'][i+1]>a['offsets'][i] for i in (0,1,2)))
        self.assertEqual(budget['metadata_serialized'],6*len(a['descriptors'])+262)
        self.assertEqual(budget['metadata_native_u32_with_masks'],6*len(a['descriptors'])+1232)
        self.assertFalse(budget['compiled_fit']);self.assertFalse(budget['masks_removed_in_executable'])
    def test_group_tampering_and_partial_offsets_fail(self):
        l,f,p=tiny.fixture();a=e.encode(l,f,p,480);a['descriptors'][0,1]+=1
        with self.assertRaisesRegex(ValueError,'group mapping'):e.verify(a,l,f,p,480)
        a=e.encode(l,f,p,480);a['offsets'][-1]-=1
        with self.assertRaisesRegex(ValueError,'offset table'):e.verify(a,l,f,p,480)
    def test_zero_count_overlap_and_u16_overflow_fail(self):
        with self.assertRaisesRegex(ValueError,'nonempty'):e.expand(np.asarray([[0,0,0]],dtype='<u2'))
        with self.assertRaisesRegex(ValueError,'nonempty'):e.expand(np.asarray([[65535,0,2]],dtype='<u2'))
        with self.assertRaisesRegex(ValueError,'monotone'):e.encode_run(np.asarray([[0,0],[0,1]],dtype='i4'))
    def test_empty_groups_and_boundaries(self):
        l=np.zeros((25,4),dtype='<u4');f=np.zeros((26,4),dtype='<u4');l[0,0]=7;p=np.r_[0,np.repeat(3,25)].astype('<u2')
        a=e.encode(l,f,p,0);self.assertEqual(len(a['descriptors']),1)
        inp,oracle=t.construct(l,f,p,0,1,1);actual=e.interpret(a,inp)
        for k in actual:np.testing.assert_array_equal(actual[k],oracle[k])
    def test_strides_are_role_and_rhs_only(self):
        self.assertEqual(e.word_layout(0,1),(0,2,0,2));self.assertEqual(e.word_layout(1,1),(0,2,1,1))
        self.assertEqual(e.word_layout(3,1),(1,1,0,2));self.assertEqual(e.word_layout(28,1),(1,1,1,1))
        self.assertEqual(e.word_layout(3,2),(1,2,0,2))

if __name__=='__main__':unittest.main()
