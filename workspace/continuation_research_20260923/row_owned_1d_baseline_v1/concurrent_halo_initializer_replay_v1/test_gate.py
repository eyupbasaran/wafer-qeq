import hashlib,json,struct,unittest
import derive as d
import elf_metadata as e
BASE=d.HERE.parent
BUILD=BASE/'concurrent_halo_compile_v2/attempt-v1/retrieved/build'
class Tests(unittest.TestCase):
    def test_exact_reversible_single_block_derivation(self):
        old,new=d.source();self.assertEqual(new.decode().replace(d.NEW,d.OLD),old.decode());self.assertEqual((d.HERE/'elf_metadata.py').read_bytes(),new)
    def test_actual_all12_filebytes(self):
        m=json.loads((BASE/'concurrent_halo_native_v2/review-v1/initializer-manifest.json').read_bytes());p=e.inspect_build(BUILD,m)
        self.assertEqual(p['initialized_objects_checked'],72);self.assertEqual(p['initialized_bytes_checked'],624)
        o=[o for i in p['images'] for o in i['objects'].values() if o['initialization_origin']=='NOBITS_explicit_PT_LOAD_file_bytes']
        self.assertEqual(len(o),16);self.assertEqual(sum(x['bytes'] for x in o),144)
        self.assertFalse(p['runtime_placement_verified']);self.assertFalse(p['native_transport_qualified'])
    def bytes(self):return bytearray((BUILD/'bin/out_0_0.elf').read_bytes())
    def test_missing_coverage_rejected(self):
        b=self.bytes();h=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
        for i in range(h[9]):
            at=h[4]+56*i;p=struct.unpack_from('<IIQQQQQQ',b,at)
            if p[0]==1 and p[3]==0:struct.pack_into('<QQ',b,at+32,16328,16328)
        with self.assertRaisesRegex(ValueError,'zero-fill tail'):e.initialized_objects(bytes(b))
    def test_actual_nonzero_nobits_not_synthesized(self):
        b=self.bytes();p=e.initialized_objects(bytes(b));at=p['objects']['owner_tag']['file_offset'];b[at]=1
        with self.assertRaisesRegex(ValueError,'Actual NOBITS load bytes'):e.initialized_objects(bytes(b))
    def test_conflicting_file_load_rejected(self):
        b=self.bytes();h=struct.unpack_from('<HHIQQQIHHHHHH',b,16);at=h[4]
        # Replace a NOTE, not authored bytes: explicit second covering load points at the ELF magic.
        struct.pack_into('<IIQQQQQQ',b,at,1,6,0,16328,0,4,4,1)
        with self.assertRaisesRegex(ValueError,'Unambiguous'):e.initialized_objects(bytes(b))
    def test_partial_conflicting_load_rejected(self):
        b=self.bytes();h=struct.unpack_from('<HHIQQQIHHHHHH',b,16)
        struct.pack_into('<IIQQQQQQ',b,h[4],1,6,0,16329,0,2,2,1)
        with self.assertRaisesRegex(ValueError,'overlapping'):e.initialized_objects(bytes(b))
    def test_original_gate_still_rejects_actual_format(self):
        import types
        old,_=d.source();m=types.ModuleType('preserved_old_checker');exec(compile(old,str(d.PARENT),'exec'),m.__dict__)
        with self.assertRaisesRegex(ValueError,'zero-fill tail'):m.initialized_objects(bytes(self.bytes()))
if __name__=='__main__':unittest.main()
