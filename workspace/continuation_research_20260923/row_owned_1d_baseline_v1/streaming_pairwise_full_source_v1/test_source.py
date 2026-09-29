"""Local source invariants; no compiler, SDK, or full-frame arithmetic run."""
import re
import unittest
import derive as d


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.raw,cls.kernel,cls.layout,cls.diff=d.derive()
        cls.old=cls.raw.decode();cls.new=cls.kernel.decode()

    def test_exact_source_reversal_and_unknown_parent_rejected(self):
        restored=d.replace(d.replace(self.new,d.NEW_STORAGE,d.OLD_STORAGE),d.STREAMING,d.function(self.old,'complete_rows_pairwise'))
        self.assertEqual(restored.encode(),self.raw)
        with self.assertRaises(ValueError):d.transform(self.raw+b'\n')

    def test_all_other_functions_byte_identical(self):
        names=re.findall(r'\bfn\s+(\w+)\(',self.old)
        self.assertEqual(names,re.findall(r'\bfn\s+(\w+)\(',self.new))
        for name in names:
            if name!='complete_rows_pairwise':self.assertEqual(d.function(self.old,name),d.function(self.new,name),name)
        marker='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN'
        self.assertEqual(self.old.split(marker)[1],self.new.split(marker)[1])

    def test_policy_layout_and_memory_delta(self):
        self.assertIn('const PILOT_ONLINE_TOL: f32 = 1.0e-6;',self.new)
        self.assertEqual(d.identity(self.layout),self.parent['files']['layout.csl'])
        self.assertIn('var pairwise_stack = @zeros([10]f32);',self.new)
        self.assertNotIn('pairwise_scratch',self.new)
        self.assertEqual((512-10)*4,2008)
        old=[x for x in self.old.splitlines() if x.startswith(('var ','const ','param ')) and 'pairwise_scratch' not in x]
        new=[x for x in self.new.splitlines() if x.startswith(('var ','const ','param ')) and 'pairwise_stack' not in x]
        self.assertEqual(old,new)

    def test_bounds_padding_and_oriented_tree(self):
        body=d.function(self.new,'complete_rows_pairwise')
        self.assertLess(body.index('if (terms > 512)'),body.index('while (leaves < terms)'))
        self.assertIn('while (j < leaves)',body)
        self.assertIn('var carry: f32 = 0.0;',body)
        self.assertIn('carry = fp_mul(csr_values[k], global_q[csr_columns[k]]);',body)
        self.assertIn('carry = fp_add(pairwise_stack[level], carry);',body)
        self.assertIn('while ((occupied & 1) != 0)',body)
        self.assertIn('occupied = occupied / 2;',body)
        self.assertLess(body.index('if (level >= 9)'),body.index('carry = fp_add'))
        self.assertLess(body.index('if (level >= 10)'),body.index('pairwise_stack[level] = carry;'))

    def test_three_rows_reset_and_success_counts(self):
        body=d.function(self.new,'complete_rows_pairwise')
        self.assertIn('for (@range(u16, 3)) |r|',body)
        self.assertIn('for (@range(u16, 10)) |j| { pairwise_stack[j] = 0.0; }',body)
        self.assertEqual(body.count('status[10] += 1;'),1)
        self.assertEqual(body.count('status[9] += 1;'),1)
        self.assertIn('output_bits[r] = @bitcast(u32, pairwise_stack[root_level]);',body)
        self.assertLess(body.index('if (j < terms)'),body.index('status[10] += 1;'))

    def test_no_candidate_freeze_or_overwrite(self):
        for path in (d.HERE/'candidate-v1',d.PARENT,d.HERE/'test_source.py'):
            with self.assertRaises(ValueError):d.preview(path)


if __name__=='__main__':unittest.main(verbosity=2)
