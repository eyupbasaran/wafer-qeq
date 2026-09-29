"""Offline source/boundary/clock tests only; no real H products or SDK calls."""
import unittest
import numpy as np
import derive as d
import timestamps as t


class Tests(unittest.TestCase):
    def test_exact_naive_math_and_unchanged_gather_guards(self):
        parent,new,_=d.packet();out=new['kernel'].decode();resident=d.read(d.RESIDENT).decode()
        expected=d.function(resident,'complete_rows_naive').replace('fn complete_rows_naive(','fn complete_rows(',1)
        self.assertEqual(d.function(out,'complete_rows'),expected)
        for name in ('validate_input_matrix','fp_add','fp_sub','fp_mul','regular','checked','begin_done','before_root_broadcast'):
            self.assertEqual(d.function(out,name),d.function(parent['kernel.csl'].decode(),name))
        def engine(s):return s.split('// EXACT-COPY-GATHER-PROTOTYPE-BEGIN')[1].split('// EXACT-COPY-GATHER-PROTOTYPE-END')[0]
        self.assertEqual(engine(out),engine(parent['kernel.csl'].decode()))

    def test_all_eight_unique_positions_and_added_export(self):
        _,new,_=d.packet();out=new['kernel'].decode()
        for i in range(8):self.assertEqual(out.count('profile_at('+str(i)+');'),1)
        self.assertEqual(out.count('timestamp.enable_tsc();'),1)
        start=d.function(out,'start');self.assertLess(start.index('timestamp.enable_tsc'),start.index('profile_at(0)'))
        self.assertLess(start.index('profile_at(0)'),start.index('validate_input_matrix'))
        self.assertLess(start.index('validate_input_matrix'),start.index('profile_at(1)'))
        self.assertIn('@export_name("profile_words", [*]u16, true);',new['layout'].decode())

    def words(self):
        values=np.zeros((25,40,25),dtype='u2');values[:,:,24]=255
        for y in range(25):
            for x in range(40):
                # Unrelated PE clock origins deliberately preclude alignment.
                ticks=[(t.MOD-5+100000*x+991*y+v)%t.MOD for v in (0,3,8,15,24,35,48,63)]
                for i,v in enumerate(ticks):values[y,x,3*i:3*i+3]=[v&65535,(v>>16)&65535,(v>>32)&65535]
        return values

    def test_full_colmajor_decode_and_local_wrap_closure(self):
        words=self.words();wire=words.flatten(order='F').astype('u4')
        np.testing.assert_array_equal(t.decode(wire),words)
        padded=wire|np.uint32(0xa5a50000)
        np.testing.assert_array_equal(t.decode(padded),words)
        result=t.intervals(words)
        self.assertTrue(np.all(result['local_total']==63))
        np.testing.assert_array_equal(result['local_durations'][13,29],np.array([3,5,7,9,11,13,15],dtype='u8'))
        self.assertFalse(result['cross_PE_absolute_alignment_assumed']);self.assertFalse(result['qualification'])

    def test_missing_reversed_and_invalid_wire_rejected(self):
        w=self.words();w[0,0,24]=127
        with self.assertRaises(ValueError):t.intervals(w)
        w=self.words();w[0,0,3:6]=w[0,0,21:24]
        with self.assertRaises(ValueError):t.intervals(w)
        raw=np.zeros(24999,dtype='u4')
        with self.assertRaises(ValueError):t.decode(raw)


if __name__=='__main__':unittest.main(verbosity=2)
