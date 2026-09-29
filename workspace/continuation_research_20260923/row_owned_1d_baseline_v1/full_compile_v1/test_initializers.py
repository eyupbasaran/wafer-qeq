"""Synthetic ELF32-word payload tests; these are not compiler outputs."""
import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import numpy as np
import elf_initializers as e

HERE=Path(__file__).resolve().parent
CANDIDATE=HERE.parent/'full_source_v1/candidate-v1'


def synthetic_elf(payloads,owner=0,alter=None):
    """Small ELF64 containing file-backed initialized writable CSR symbols."""
    payload=b''.join(payloads[n] for n in e.MATRIX)
    strings=b'\0'+b'\0'.join(n.encode() for n in e.MATRIX)+b'\0'
    names=b'\0.data\0.strtab\0.symtab\0.shstrtab\0'
    offsets={n:strings.index(n.encode()+b'\0') for n in e.MATRIX}
    file_data=120;file_strings=file_data+len(payload);file_symbols=file_strings+len(strings)
    symbols=bytearray(24)
    address=1024
    for name,raw in payloads.items():
        symbols.extend(struct.pack('<IBBHQQ',offsets[name],1,0,1,address,len(raw)));address+=len(raw)
    file_names=file_symbols+len(symbols);sections=file_names+len(names)
    header=b'\x7fELF\x02\x01'+b'\0'*10+struct.pack('<HHIQQQIHHHHHH',2,0,1,0,64,sections,0,64,56,1,64,5,4)
    token=((owner//40+1)*47+(owner%40+4))<<40
    program=struct.pack('<IIQQQQQQ',1,6,file_data,1024,token,len(payload),len(payload),4)
    rows=[(0,0,0,0,0,0,0,0,0,0),
          (names.index(b'.data'),1,3,1024,file_data,len(payload),0,0,4,0),
          (names.index(b'.strtab'),3,0,0,file_strings,len(strings),0,0,1,0),
          (names.index(b'.symtab'),2,0,0,file_symbols,len(symbols),2,0,8,24),
          (names.index(b'.shstrtab'),3,0,0,file_names,len(names),0,0,1,0)]
    if alter:alter(rows,symbols)
    return header+program+payload+strings+symbols+names+b''.join(struct.pack('<IIQQQQIIQQ',*r) for r in rows)


class Initializers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((CANDIDATE/'initializer-manifest.json').read_bytes())
        with np.load(CANDIDATE/'matrix-arrays.npz',allow_pickle=False) as z:cls.arrays={n:z[n].copy() for n in z.files}

    def payloads(self,owner):return {n:self.arrays[n][owner].tobytes() for n in e.MATRIX}

    def test_real_manifest_unique_csr_owners(self):
        by=e.verify_manifest(self.manifest)
        self.assertEqual(len(by),1000)
        self.assertEqual(e.MATRIX['csr_rowptr'],(4,'u4'))
        for field,value in [('logical_elements_checked',1),('matrix_bytes_checked',1),('tile_count',999),
            ('all_inactive_padding_bits_zero',False),('ELF_initializer_verification_complete',True)]:
            bad=copy.deepcopy(self.manifest);bad[field]=value
            with self.assertRaises(ValueError):e.verify_manifest(bad)
        bad=copy.deepcopy(self.manifest);bad['tiles'][1]['payload_sha256']=bad['tiles'][0]['payload_sha256']
        with self.assertRaises(ValueError):e.verify_manifest(bad)

    def test_all_1000_synthetic_initialized_payloads(self):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            root=Path(td);(root/'bin').mkdir()
            for owner in range(1000):
                with (root/'bin'/f'{owner}.elf').open('xb') as f:f.write(synthetic_elf(self.payloads(owner),owner))
            result=e.inspect_build(root,self.manifest)
            self.assertEqual(result['status'],'PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS')
            self.assertEqual(result['logical_elements_checked'],2624000)
            self.assertEqual(result['matrix_bytes_checked'],7876000)
            self.assertTrue(result['all_candidate_coordinates_equal_authored_targets'])
            self.assertFalse(result['runtime_placement_verified'])
            self.assertFalse(result['numerical_operator_qualified'])
            # An altered initialized coefficient must fail the complete gate.
            raw=bytearray((root/'bin/0.elf').read_bytes());raw[120]^=1;(root/'bin/0.elf').write_bytes(raw)
            with self.assertRaises(ValueError):e.inspect_build(root,self.manifest)

    def test_u32_offsets_are_full_sixteen_bytes(self):
        parsed=e.initialized_objects(synthetic_elf(self.payloads(0)))
        self.assertEqual(parsed['objects']['csr_rowptr']['bytes'],16)
        self.assertEqual(parsed['payload_sha256'],self.manifest['tiles'][0]['payload_sha256'])

    def test_header_size_and_progbits_fail_closed(self):
        raw=synthetic_elf(self.payloads(0))
        for bad in (raw[:60],b'bad'+raw[3:]):
            with self.assertRaises(ValueError):e.initialized_objects(bad)
        def nobits(rows,symbols):rows[1]=tuple(8 if i==1 else v for i,v in enumerate(rows[1]))
        with self.assertRaises(ValueError):e.initialized_objects(synthetic_elf(self.payloads(0),alter=nobits))
        def wrong_size(rows,symbols):struct.pack_into('<Q',symbols,24+16,4)
        with self.assertRaises(ValueError):e.initialized_objects(synthetic_elf(self.payloads(0),alter=wrong_size))


if __name__=='__main__':unittest.main(verbosity=2)
