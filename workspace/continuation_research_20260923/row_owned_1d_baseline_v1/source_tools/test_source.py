"""Tiny synthetic CSR/source tests. No frozen scientific case is evaluated."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('row_owned_prepare',HERE/'prepare.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


def tiny():
    # Signed zero and the smallest normal value retain their represented bits.
    values=np.asarray([0x3f800000,0x80000000,0x00800000,0xbf800000,0x40000000,0xc0000000],dtype='<u4').view('<f4')
    columns=np.asarray([0,4,2,1,3,5],dtype='i4')
    rowptr=np.asarray([0,2,2,3,4,5,6],dtype='i4')
    return sparse.csr_matrix((values,columns,rowptr),shape=(6,6))


class SourceTests(unittest.TestCase):
    def test_exact_complete_row_roundtrip(self):
        h=tiny();a=p.pack(h,4);p.same_matrix(p.decode(a,6),h)
        self.assertEqual(a['csr_values'].shape,(2,4))
        self.assertEqual(a['csr_values'][0,1].view('u4'),0x80000000)
        self.assertTrue(np.array_equal(a['csr_rowptr'],[[0,2,2,3],[0,1,2,3]]))
        for owner in range(2):
            rendered=p.parse_tile(p.render_tile(owner,a))
            for name in a:self.assertEqual(rendered[name].tobytes(),a[name][owner].tobytes())

    def test_capacity_and_canonical_fail_closed(self):
        with self.assertRaises(ValueError):p.pack(tiny(),2)
        h=tiny();h.indices[:2]=[4,0];h.has_sorted_indices=False
        with self.assertRaises(ValueError):p.pack(h,4)

    def test_bad_coefficients(self):
        for bits in [1,0x007fffff,0x7f800000,0xff800000,0x7fc00000]:
            h=tiny();h.data[0]=np.asarray([bits],dtype='u4').view('f4')[0]
            with self.assertRaises(ValueError):p.pack(h,4)

    def test_padding_and_row_boundaries(self):
        for mutate in [lambda a:a['csr_values'].__setitem__((0,3),1.0),
                       lambda a:a['csr_columns'].__setitem__((0,3),1),
                       lambda a:a['csr_rowptr'].__setitem__((0,0),1),
                       lambda a:a['csr_rowptr'].__setitem__((0,3),5),
                       lambda a:a['csr_columns'].__setitem__((0,1),0),
                       lambda a:a['csr_columns'].__setitem__((0,1),6)]:
            a=p.pack(tiny(),4);mutate(a)
            with self.assertRaises(ValueError):p.decode(a,6)

    def test_render_count_and_duplicate(self):
        raw=p.render_tile(0,p.pack(tiny(),4))
        with self.assertRaises(ValueError):p.parse_tile(raw.replace(b'[4]f32',b'[5]f32'))
        with self.assertRaises(ValueError):p.parse_tile(raw+raw)

    def test_all_owner_coordinates_and_closed_exports(self):
        import re
        source=p.layout().decode()
        matches=re.findall(r'@set_tile_code\((\d+), (\d+), "kernel.csl".*?matrix/pe_(\d{4})\.csl',source)
        self.assertEqual(len(matches),1000)
        self.assertEqual([(int(x),int(y),int(o)) for x,y,o in matches],[(i%40,i//40,i) for i in range(1000)])
        exports=set(re.findall(r'@export_name\("([^"]+)"',source))
        self.assertEqual(exports,set(p.ABI)|{'start'})
        self.assertEqual(p.CAP*6+3000*4+4*4,19876)
        self.assertEqual(sum(e*np.dtype(k).itemsize for e,k in p.ABI.values()),20020)

    def test_single_call_and_collective_source_contract(self):
        s=(HERE/'kernel.csl').read_text()
        self.assertEqual(s.count('sys_mod.unblock_cmd_stream()'),1)
        self.assertIn('run_config[0] != 1 or run_config[1] != 0',s)
        self.assertIn('const repeated: bool = status[0] != 0;',s)
        self.assertIn('if (repeated) { error(); }',s)
        self.assertEqual(s.count('reduce_mod.allreduce(3000, &global_q'),1)
        self.assertIn('for (@range(u16, N)) |j| { global_q[j] = 0.0; }',s)
        self.assertIn('global_q[3 * OWNER + j]',s)
        self.assertIn('else value;',s) # Explicit signed-zero canonicalization.
        self.assertIn('if (status[2] != 0) { begin_done(); return; }',s)
        self.assertEqual(s.count('reduce_mod.TYPE_BINARY_OP.MAX'),1)
        self.assertEqual(s.count('reduce_mod.TYPE_BINARY_OP.ADD'),3)
        self.assertEqual(s.count('@export_symbol('),len(p.ABI)+1)

    def test_separate_product_and_compensation_source(self):
        s=(HERE/'kernel.csl').read_text()
        self.assertNotIn('@fmac',s)
        self.assertIn('@fmuls(dst, left, src1);',s)
        self.assertIn('@fadds(dst, src0, src1);',s)
        for kind in ('dest','src0','src1'):self.assertIn(f'@get_dsr(dsr_{kind}, 2)',s)
        self.assertIn('.dest_dsr_ids = [1]u16{1}',s)
        self.assertIn('var sum: f32 = 0.0;',s)
        self.assertIn('var correction: f32 = 0.0;',s)
        self.assertIn('delta = fp_add(fp_sub(sum, updated), product);',s)
        self.assertIn('delta = fp_add(fp_sub(product, updated), sum);',s)
        self.assertIn('correction = fp_add(correction, delta);',s)
        self.assertIn('fp_add(sum, correction)',s)

    def test_fresh_source_namespace_before_any_input_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(p,'frozen_inputs',side_effect=AssertionError('Must not read input')):
                with self.assertRaises(ValueError):p.generate(Path(tmp)/'outside')
                with self.assertRaises(ValueError):p.generate(HERE)
            target=Path(tmp)/'preserved'
            p.write(target,b'original')
            with self.assertRaises(FileExistsError):p.write(target,b'overwrite')
            self.assertEqual(target.read_bytes(),b'original')

    def test_pinned_sdk_hashes_and_api(self):
        for name,pin in p.SDK_PINS.items():self.assertEqual(p.ident(p.read(p.SDK/name))['sha256'],pin)
        s=(p.SDK/'third_party/cerebras_allreduce/pe.csl').read_text()
        self.assertIn('fn allreduce( n: i16, in_tensor: [*]f32, op: TYPE_BINARY_OP ) void',s)
        self.assertLess(3000,32767)


if __name__=='__main__':unittest.main(verbosity=2)
