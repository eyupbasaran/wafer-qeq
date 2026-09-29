"""Source-only tests; none execute compiled code or prove DSR ABI safety."""
import importlib.util
import json
from pathlib import Path
import unittest
import generation as g

TARGET=g.HERE/'candidate-v1'
spec=importlib.util.spec_from_file_location('original_shape_tests',g.RESIDENT/'math_review/test_pilot_math_source.py')
shape=importlib.util.module_from_spec(spec);spec.loader.exec_module(shape)

class ActualSourceShapeTests(shape.SourceShapeTests):
    @classmethod
    def setUpClass(cls):
        cls.source=(TARGET/'source/kernel.csl').read_text()
        if cls.source.count('noinline fn ')!=3:raise AssertionError('Actual three-leaf candidate required')

class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=g.parent_module();cls.data=cls.parent.lineage()[0]
        cls.kernel=(TARGET/'source/kernel.csl').read_bytes()
        cls.fragment=(TARGET/'pilot_math.csl').read_bytes()
        cls.manifest=json.loads((TARGET/'manifest.json').read_text())

    def test_exact_kernel_reversal(self):
        self.assertEqual(g.reverse(self.kernel),self.data['kernel.csl'])
        self.assertEqual(len(self.kernel)-len(self.data['kernel.csl']),27)

    def test_exact_fragment_reversal(self):
        self.assertEqual(g.reverse(self.fragment,g.FRAGMENT_SHA),self.parent.FRAGMENT.read_bytes())

    def test_closed_inventory_and_only_kernel_change(self):
        actual={p.relative_to(TARGET/'source').as_posix():p.read_bytes() for p in (TARGET/'source').rglob('*') if p.is_file()}
        self.assertEqual(len(actual),1010);self.assertEqual(set(actual),set(self.data))
        self.assertEqual([n for n in actual if actual[n]!=self.data[n]],['kernel.csl'])
        self.assertEqual({n:g.identity(v) for n,v in actual.items()},self.manifest['source_files'])

    def test_all_matrix_modules_unchanged(self):
        for owner in range(1000):
            n=f'matrix/pe_{owner:04d}.csl'
            self.assertEqual((TARGET/'source'/n).read_bytes(),self.data[n])

    def test_all_function_bodies_unchanged(self):
        import re
        old=self.data['kernel.csl'].decode();new=self.kernel.decode()
        names=re.findall(r'\bfn ([A-Za-z0-9_]+)\(',old)
        for name in names:self.assertEqual(shape.block(old,'fn '+name+'('),shape.block(new,'fn '+name+'('),name)

    def test_synchronous_leaf_dsr_order_preserved(self):
        source=self.kernel.decode()
        add=shape.block(source,'fn pilot_add(');mul=shape.block(source,'fn pilot_mul(')
        for body,op in [(add,'@fadds('),(mul,'@fmuls(')]:
            self.assertNotIn('.async',body)
            self.assertLess(body.index('@load_to_dsr('),body.index(op))
            self.assertLess(body.index(op),body.index('pilot_inspect(pilot_ac[0])'))
            self.assertNotIn('allreduce(',body)
        self.assertEqual(source.count('@get_dsr('),self.data['kernel.csl'].decode().count('@get_dsr('))

    def test_no_extra_flag_and_no_weakened_claim(self):
        self.assertEqual(self.kernel.count(b'noinline fn '),3)
        self.assertNotIn(b'noinline fn pilot_reduce(',self.kernel)
        for name in ('compiled_fit_proven','full_grid_fit_proven','numerical_correctness_proven','compiled_abi_and_dynamic_stack_proven'):
            self.assertFalse(self.manifest[name])
        self.assertTrue(self.manifest['stub_grid_must_never_run'])
        self.assertEqual(self.manifest['selected_owners'],[0,41,519,999])

    def test_actual_variant_abi(self):
        audit=self.parent.helpers()['capture_audit'].audit_source_abi(self.kernel.decode(),self.data['hypersparse_spmv/pe.csl'].decode())
        self.assertEqual(audit,self.manifest['source_audits']['abi'])
        self.assertEqual(audit['raw_named_backing_bytes_per_pe'],1740)

    def test_reject_body_mutation(self):
        with self.assertRaises(ValueError):g.reverse(self.kernel.replace(b'@fadds(',b'@fmuls(',1))

    def test_reject_missing_or_extra_keyword(self):
        with self.assertRaises(ValueError):g.reverse(self.kernel.replace(b'noinline fn pilot_mul(',b'fn pilot_mul(',1))
        with self.assertRaises(ValueError):g.reverse(self.kernel.replace(b'fn pilot_reduce(',b'noinline fn pilot_reduce(',1))

    def test_refuse_overwrite(self):
        with self.assertRaisesRegex(ValueError,'Fresh output'):g.generate(TARGET)

if __name__=='__main__':unittest.main(verbosity=2)
