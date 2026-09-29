import json,re,unittest
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    def test_exact_reversible_change_only(self):
        for arm in ('dense','sparse'):
            old=(derive.PARENT/arm/'source/kernel.csl').read_text()
            new=(HERE/'candidate-v1'/arm/'source/kernel.csl').read_text()
            changes=json.loads((HERE/'candidate-v1'/arm/'transformation.json').read_text())
            self.assertEqual(derive.restore(new,changes),old)
            self.assertEqual(derive.transform(old)[0],new)
            self.assertEqual(derive.function(new,'complete_rows'),derive.function(old,'complete_rows'))
            for fn in ('checked','regular','fp_sub','before_root_broadcast','barrier_done','start','finish_gather'):
                self.assertEqual(derive.function(new,fn),derive.function(old,fn))
    def test_only_kernel_source_differs(self):
        for arm in ('dense','sparse'):
            old=json.loads((derive.PARENT/arm/'manifest.json').read_text())
            target=HERE/'candidate-v1'/arm;new=json.loads((target/'manifest.json').read_text())
            self.assertEqual(set(old['sources']),set(new['sources']))
            self.assertEqual([n for n in old['sources'] if old['sources'][n]!=new['sources'][n]],['kernel.csl'])
            for n,pin in new['sources'].items():self.assertEqual(derive.ident((target/'source'/n).read_bytes()),pin)
            for key in ('fixture','initializers','exports','params','RHS','operator_entries'):
                self.assertEqual(new[key],old[key])
            self.assertFalse(new['native_qualified'])
    def test_checked_plain_operators_and_no_unproven_flags(self):
        for arm in ('dense','sparse'):
            source=(HERE/'candidate-v1'/arm/'source/kernel.csl').read_text()
            self.assertEqual(derive.function(source,'fp_add'),'fn fp_add(a: f32, b: f32) f32 {\n    const value: f32 = a + b;\n    return checked(value);\n}')
            self.assertEqual(derive.function(source,'fp_mul'),'fn fp_mul(a: f32, b: f32) f32 {\n    const value: f32 = a * b;\n    return checked(value);\n}')
            self.assertNotIn('noinline',source)
            self.assertNotRegex(source,r'\b(?:aa|ab|ac|ad|bd|cd|dst|src0|src1)\b')
            self.assertNotIn('@fmacs',source)

if __name__=='__main__':unittest.main(verbosity=2)
