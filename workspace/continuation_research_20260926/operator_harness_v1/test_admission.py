import struct
import unittest
import compile_admission as a

def synthetic_elf(vaddr=0x100,file_bytes=16,memory_bytes=32):
    raw=bytearray(160);raw[:7]=b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHIQQQIHHHHHH',raw,16,2,0,1,0,64,0,0,64,56,1,0,0,0)
    struct.pack_into('<IIQQQQQQ',raw,64,1,6,128,vaddr,vaddr,file_bytes,memory_bytes,4)
    return bytes(raw)

class AdmissionTests(unittest.TestCase):
    def test_bounded_PT_LOAD(self):self.assertEqual(a.pt_load(synthetic_elf()),0x120)
    def test_reserve_exceeded(self):
        with self.assertRaises(ValueError):a.pt_load(synthetic_elf(vaddr=48120))
    def test_filesize_exceeds_memory(self):
        with self.assertRaises(ValueError):a.pt_load(synthetic_elf(file_bytes=32,memory_bytes=16))
    def test_truncated_header(self):
        with self.assertRaises(ValueError):a.pt_load(synthetic_elf()[:100])
    def test_unsafe_paths(self):
        for path in ('../build','/absolute','a\\b','C:/x','a/../b','.'):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):a.safe(path)
    def test_canonical_path(self):self.assertEqual(a.safe('bin/out_100.elf'),'bin/out_100.elf')

if __name__=='__main__':unittest.main()
