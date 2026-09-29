"""Source-only vector-helper checks; no numerical/ABI execution claims."""
import importlib.util
import json
import re
import unittest
import generation as g

TARGET=g.HERE/'candidate-v1'
spec=importlib.util.spec_from_file_location('original_shapes',g.RESIDENT/'math_review/test_pilot_math_source.py')
shape=importlib.util.module_from_spec(spec);spec.loader.exec_module(shape)

class ActualSourceShapeTests(shape.SourceShapeTests):
    @classmethod
    def setUpClass(cls):
        cls.source=(TARGET/'source/kernel.csl').read_text()
        if 'noinline fn pilot_sum(' not in cls.source:raise AssertionError('Actual vector candidate')

class VectorCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=g.parent_module();cls.data=cls.parent.lineage()[0]
        cls.kernel=(TARGET/'source/kernel.csl').read_bytes()
        cls.manifest=json.loads((TARGET/'manifest.json').read_text())

    def test_reversal_kernel_and_fragment(self):
        self.assertEqual(g.reverse(self.kernel),self.data['kernel.csl'])
        self.assertEqual(g.reverse((TARGET/'pilot_math.csl').read_bytes(),g.FRAGMENT_SHA),self.parent.FRAGMENT.read_bytes())
        self.assertEqual(len(self.kernel)-len(self.data['kernel.csl']),27)

    def test_inventory_only_kernel_differs(self):
        actual={p.relative_to(TARGET/'source').as_posix():p.read_bytes() for p in (TARGET/'source').rglob('*') if p.is_file()}
        self.assertEqual(len(actual),1010);self.assertEqual(set(actual),set(self.data))
        self.assertEqual([n for n in actual if actual[n]!=self.data[n]],['kernel.csl'])
        self.assertEqual({n:g.identity(v) for n,v in actual.items()},self.manifest['source_files'])

    def test_every_body_unchanged(self):
        old=self.data['kernel.csl'].decode();new=self.kernel.decode()
        for name in re.findall(r'\bfn ([A-Za-z0-9_]+)\(',old):
            self.assertEqual(shape.block(old,'fn '+name+'('),shape.block(new,'fn '+name+'('),name)

    def test_all_1000_matrix_modules_unchanged(self):
        for owner in range(1000):
            name=f'matrix/pe_{owner:04d}.csl'
            self.assertEqual((TARGET/'source'/name).read_bytes(),self.data[name])

    def test_only_reviewed_boundaries(self):
        self.assertEqual(self.kernel.count(b'noinline fn '),3)
        for name in ('pilot_inspect','pilot_sum','pilot_dot'):self.assertIn(('noinline fn '+name+'(').encode(),self.kernel)
        for name in ('pilot_add','pilot_mul','pilot_reduce'):self.assertNotIn(('noinline fn '+name+'(').encode(),self.kernel)

    def test_exact_reduction_order(self):
        source=self.kernel.decode();dot=shape.block(source,'fn pilot_dot(')
        self.assertIn('return pilot_add(pilot_add(a[0], a[1]), a[2]);',shape.block(source,'fn pilot_sum('))
        anchors=['pilot_mul(a[0], b[0])','pilot_mul(a[1], b[1])','pilot_mul(a[2], b[2])','pilot_add(pilot_add(x, y), z)']
        positions=[dot.index(s) for s in anchors];self.assertEqual(positions,sorted(positions))
        self.assertNotIn('.async',dot);self.assertNotIn('allreduce',dot)

    def test_actual_abi_and_claims(self):
        abi=self.parent.helpers()['capture_audit'].audit_source_abi(self.kernel.decode(),self.data['hypersparse_spmv/pe.csl'].decode())
        self.assertEqual(abi,self.manifest['source_audits']['abi'])
        self.assertTrue(self.manifest['stub_grid_must_never_run'])
        self.assertFalse(self.manifest['compiled_fit_proven']);self.assertFalse(self.manifest['numerical_correctness_proven'])

    def test_fail_on_hidden_change_or_extra_flag(self):
        with self.assertRaises(ValueError):g.reverse(self.kernel+b'\n')
        with self.assertRaises(ValueError):g.reverse(self.kernel.replace(b'fn pilot_add(',b'noinline fn pilot_add(',1))
        with self.assertRaisesRegex(ValueError,'Fresh output'):g.generate(TARGET)

if __name__=='__main__':unittest.main(verbosity=2)
