import hashlib,sys,unittest
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent));sys.path.insert(0,str(HERE.parent/'descriptor_preview_v1'))
import traces as t
import test_traces as tiny
import encoder as e
import derive as d
import model as m

class Tests(unittest.TestCase):
    def test_all_roles_all_words_two_widths(self):
        local,far,prefix=tiny.fixture();p=e.encode(local,far,prefix,480)
        self.assertTrue(m.validate_map(p,e.maps_scalar(local,far,prefix,480),len(p['descriptors'])))
        for rhs in (1,2):
            inp,oracle=t.construct(local,far,prefix,480,rhs,rhs)
            compact=np.full(int(prefix[-1])*2,t.POISON,dtype='<u4');valid=np.zeros(int(prefix[-1]),dtype=bool)
            forward=np.full((26,241),t.POISON,dtype='<u4');allcalls=[]
            for group in range(53):
                kind,sy=e.role(group);a,b=map(int,p['offsets'][group:group+2]);runs=p['descriptors'][a:b]
                sb,ss,db,ds=e.word_layout(group,rhs)
                if kind in ('own','initial'):source=inp['own_row_bits'].reshape(-1)
                else:source=inp['incoming_bits'][sy]
                is_store=kind in ('own','scatter')
                target=compact if is_store else forward[(12 if group==1 else 25) if kind=='initial' else sy]
                n=sum(int(x) for x in runs[:,2])
                if not is_store and n:
                    packet_sy=12 if kind=='initial' else sy;target[0]=np.uint32((2<<30)|(rhs<<14)|((rhs-1)<<13)|(packet_sy<<8)|n)
                _,calls=m.checked_copy(runs,rhs,source,target,sb,ss,db,ds,int(prefix[-1]) if is_store else None,valid if is_store else None)
                allcalls+=calls
            np.testing.assert_array_equal(compact.reshape(-1,2),oracle['compact_bits'])
            np.testing.assert_array_equal(forward,oracle['forward_bits'])
            self.assertTrue(valid.all());self.assertGreater(len(allcalls),0)
            if rhs==1:self.assertTrue(np.all(compact[1::2]==t.POISON))
    def test_dsd_contiguous_and_strided_address_sequences(self):
        for rhs in (1,2):
            for group in (0,1,3,28):
                sb,ss,db,ds=e.word_layout(group,rhs);src=np.arange(240,dtype='<u4')+0x3f800000;dst=np.full(260,t.POISON,dtype='<u4')
                n,calls=m.checked_copy([[2,4,17]],rhs,src,dst,sb,ss,db,ds)
                self.assertEqual(n,17);self.assertEqual(calls[0][2:],(34,1,1) if rhs==2 else (17,ss,ds))
                for j in range(17):
                    for lane in range(rhs):self.assertEqual(dst[db+(4+j)*ds+lane],src[sb+(2+j)*ss+lane])
    def test_invalid_value_duplicate_and_bounds_rejected(self):
        for bad in (0x7f800000,0x7fc00000,1,0xdeadbeef):
            src=np.array([bad,0x3f800000],dtype='<u4');dst=np.full(4,t.POISON,dtype='<u4')
            with self.assertRaisesRegex(ValueError,'Finite'):m.checked_copy([[0,0,1]],1,src,dst,0,2,0,2,2,np.zeros(2,dtype=bool))
            self.assertTrue(np.all(dst==t.POISON))
        src=np.full(4,0x3f800000,dtype='<u4');dst=np.full(4,t.POISON,dtype='<u4')
        with self.assertRaisesRegex(ValueError,'Duplicate'):m.checked_copy([[0,0,1]],1,src,dst,0,2,0,2,2,np.array([True,False]))
        for run in ([[65535,0,1]],[[0,65535,1]],[[0,0,0]],[[0,0,121]]):
            with self.assertRaises(ValueError):m.checked_copy(run,1,src,dst,0,2,0,2)
    def test_descriptor_rank_mapping_offsets_and_unused_tail(self):
        l,f,p=tiny.fixture();program=e.encode(l,f,p,480);expected=e.maps_scalar(l,f,p,480)
        padded=dict(offsets=program['offsets'],descriptors=np.vstack([program['descriptors'],np.zeros((1,3),dtype='<u2')]))
        self.assertTrue(m.validate_map(padded,expected,len(padded['descriptors'])))
        padded['descriptors'][-1,0]=1
        with self.assertRaisesRegex(ValueError,'unused'):m.validate_map(padded,expected,len(padded['descriptors']))
        bad=dict(offsets=program['offsets'].copy(),descriptors=program['descriptors'].copy());bad['descriptors'][0,1]+=1
        with self.assertRaisesRegex(ValueError,'mask pair'):m.validate_map(bad,expected,len(bad['descriptors']))
        bad=dict(offsets=program['offsets'].copy(),descriptors=program['descriptors'].copy());bad['offsets'][-1]-=1
        with self.assertRaises(ValueError):m.validate_map(bad,expected,len(bad['descriptors']))
    def test_source_preserves_all_unmodified_guards_and_entrypoints(self):
        a=d.derive();old=(d.PARENT/'kernel.csl').read_text();new=a['kernel']
        for name in ('error','regular','has','count','stamp','header','next_band','reset_clocks','reset_tx','validate_metadata','finish','step_band'):
            self.assertEqual(d.function(old,name),d.function(new,name),name)
        begin=d.function(new,'begin_case').replace('status[16] = 2;','status[16] = 1;').replace('validate_metadata();\n    if (!sticky_error) { validate_descriptors(); }\n    stamp(1);','validate_metadata(); stamp(1);')
        self.assertEqual(begin,d.function(old,'begin_case'))
        self.assertIn('descriptor_capacity > 0 and descriptor_capacity <= 6120',new)
        self.assertIn('@mov32(copy_dst_dsr, copy_src_dsr);',new)
        self.assertNotIn('.async',d.function(new,'copy_run'))
        self.assertIn('const words: u16',new);self.assertIn('const ss: i8',new)
        self.assertEqual(new.count('fn scatter_own('),1);self.assertNotIn('fn store(',new)
        self.assertIn('@export_name("descriptor_offsets", [*]u16',a['layout'])
    def test_header_corruption_and_scalar_regression_census(self):
        good=(2<<30)|(3<<14)|(1<<13)|(8<<8)|47;m.checked_packet_header(good,3,2,8,47)
        for altered in (good^1,good^(1<<13),good^(1<<8)):
            with self.assertRaisesRegex(ValueError,'header'):m.checked_packet_header(altered,3,2,8,47)
        a=d.derive()['kernel']
        for guard in ('slot >= capacity','(valid_bits[word] & flag) != 0','!regular(v) or v == POISON','rank_prefix[sy + 1] - rank_prefix[sy]','rx_bits[0] != header','descriptor_offsets[53] > descriptor_capacity'):
            self.assertIn(guard,a)
    def test_empty_groups_zero_and_maximum_single_run(self):
        for rhs in (1,2):
            src=np.zeros(240,dtype='<u4');dst=np.full(240,t.POISON,dtype='<u4');valid=np.zeros(120,dtype=bool)
            n,calls=m.checked_copy([[0,0,120]],rhs,src,dst,0,2,0,2,120,valid)
            self.assertEqual(n,120);self.assertEqual(len(calls),1);self.assertTrue(valid.all())
            self.assertTrue(np.all(dst.reshape(-1,2)[:,:rhs]==0))
            self.assertEqual(m.checked_copy([],rhs,src,dst,0,2,0,2),(0,[]))

if __name__=='__main__':unittest.main()
