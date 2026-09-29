import copy,json,struct,unittest
from pathlib import Path
import audit
HERE=Path(__file__).resolve().parent
BASE=audit.ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1'
BUILD=BASE/'concurrent_halo_compile_v2/attempt-v1/retrieved/build'
SMALL={'local_masks':(3,'<u4'),'farther_masks':(4,'<u4'),'rank_prefix':(4,'<u2'),
       'incoming_counts':(2,'<u2'),'outgoing_counts':(4,'<u2'),'owner_tag':(1,'<u4')}

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader=audit.parser(SMALL)
        cls.small=json.loads((BASE/'concurrent_halo_native_v2/review-v1/initializer-manifest.json').read_bytes())
        cls.owners={i:{} for i in range(12)}
        for e in cls.small['entries']:cls.owners[e['owner']][e['symbol']]=e
    def raw(self):return bytearray((BUILD/'bin/out_0_0.elf').read_bytes())
    def test_all_twelve_actual_native_images_including_bss(self):
        seen=set();objects=0;zeros=0
        for path in (BUILD/'bin').glob('*.elf'):
            p=audit.replay_one(path.read_bytes(),self.reader,self.owners)
            self.assertNotIn(p['owner'],seen);seen.add(p['owner']);objects+=len(p['objects'])
            zeros+=sum(v['initialization_origin']=='NOBITS_explicit_PT_LOAD_file_bytes' for v in p['objects'].values())
        self.assertEqual(seen,set(range(12)));self.assertEqual(objects,72);self.assertEqual(zeros,16)
    def test_all1000_dense_and_sparse_initializer_abi(self):
        for arm,count in (('dense',4000),('sparse',11000)):
            m=json.loads((HERE.parent/'candidate-v1'/arm/'manifest.json').read_bytes())
            obj,owners=audit.expected(m);self.assertEqual(sum(map(len,owners.values())),count)
            self.assertEqual(owners[999]['owner_tag']['sha256'],audit.ident(struct.pack('<I',999))['sha256'])
            self.assertEqual(obj['csr_values'],(1327,'<f4'))
    def test_missing_duplicate_or_wrong_extent_manifest_rejected(self):
        original=json.loads((HERE.parent/'candidate-v1/dense/manifest.json').read_bytes())
        for kind in ('missing','duplicate','wrongextent','wrongowner'):
            m=copy.deepcopy(original)
            if kind=='missing':m['initializers'].pop()
            elif kind=='duplicate':m['initializers'][-1]=m['initializers'][0]
            elif kind=='wrongextent':m['initializers'][0]['shape']=[1326]
            else:m['initializers'][0]['owner']=1000
            with self.assertRaises(ValueError):audit.expected(m)
    def test_changed_progbits_rejected_by_exact_bytes(self):
        raw=self.raw();p=self.reader.initialized_objects(bytes(raw));raw[p['objects']['local_masks']['file_offset']]^=1
        with self.assertRaisesRegex(ValueError,'Exact linked initializer'):audit.replay_one(bytes(raw),self.reader,self.owners)
    def test_actual_nonzero_bss_bytes_never_synthesized(self):
        raw=self.raw();p=self.reader.initialized_objects(bytes(raw));raw[p['objects']['owner_tag']['file_offset']]=1
        with self.assertRaisesRegex(ValueError,'Actual NOBITS load bytes'):audit.replay_one(bytes(raw),self.reader,self.owners)
    def test_truncated_or_lost_load_coverage_rejected(self):
        raw=self.raw()
        with self.assertRaises(ValueError):audit.replay_one(bytes(raw[:500]),self.reader,self.owners)
        h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
        for i in range(h[9]):
            at=h[4]+56*i;p=struct.unpack_from('<IIQQQQQQ',raw,at)
            if p[0]==1 and p[3]==0:struct.pack_into('<QQ',raw,at+32,16328,16328)
        with self.assertRaisesRegex(ValueError,'zero-fill tail'):audit.replay_one(bytes(raw),self.reader,self.owners)
    def test_conflicting_progbits_load_rejected(self):
        raw=self.raw();p=self.reader.initialized_objects(bytes(raw));obj=p['objects']['local_masks']
        h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
        # Replace a retained NOTE with a 1-byte PT_LOAD at this object's address.
        struct.pack_into('<IIQQQQQQ',raw,h[4],1,6,0,obj['address'],0,1,1,1)
        parsed=self.reader.initialized_objects(bytes(raw))
        with self.assertRaisesRegex(ValueError,'overlapping PT_LOAD'):audit.load_consistency(bytes(raw),parsed)
    def test_small_build_cannot_satisfy_1000_owner_scope(self):
        m=json.loads((HERE.parent/'candidate-v1/dense/manifest.json').read_bytes())
        with self.assertRaisesRegex(ValueError,'Exactly1000'):audit.inspect_build(BUILD,m)

if __name__=='__main__':unittest.main(verbosity=2)
