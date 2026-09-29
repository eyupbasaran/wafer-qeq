"""Actual variant source checks plus unchanged existing mathematical guards.

SourceShapeTests are explicitly retargeted through setUpClass to candidate-v2.
No substantive assertion or source pin is monkeypatched. These are host-only
checks, not compilation, numerical execution, or selected-grid liveness.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

import generation as g

HERE=Path(__file__).resolve().parent
TARGET=HERE/'candidate-v2'
math_spec=importlib.util.spec_from_file_location('existing_math_shape',g.RESIDENT/'math_review/test_pilot_math_source.py')
math_shape=importlib.util.module_from_spec(math_spec);math_spec.loader.exec_module(math_shape)


class VariantSourceShapeTests(math_shape.SourceShapeTests):
    @classmethod
    def setUpClass(cls):
        # Only source selection changes. All eight inherited assertion methods
        # execute unmodified on the actual generated kernel file.
        cls.source=(TARGET/'source/kernel.csl').read_text(encoding='utf8')
        if cls.source.count(g.NEW.decode().strip())!=1:
            raise AssertionError('Actual outlined variant required for inherited source checks')


class VariantGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original,cls.selection,_,_=g.lineage()
        cls.kernel=(TARGET/'source/kernel.csl').read_bytes()
        cls.fragment=(TARGET/'pilot_math.csl').read_bytes()
        cls.manifest=json.loads((TARGET/'manifest.json').read_text())
        cls.checks=g.helpers()

    def test_exact_one_keyword_and_reverse(self):
        self.assertEqual(g.reverse(self.kernel),self.original['kernel.csl'])
        self.assertEqual(len(self.kernel)-len(self.original['kernel.csl']),9)
        self.assertEqual(self.kernel,self.original['kernel.csl'].replace(g.OLD,g.NEW,1))

    def test_full_source_inventory_only_kernel_differs(self):
        actual={p.relative_to(TARGET/'source').as_posix():p.read_bytes() for p in (TARGET/'source').rglob('*') if p.is_file()}
        self.assertEqual(set(actual),set(self.original))
        self.assertEqual(len(actual),1010)
        self.assertEqual([n for n in actual if actual[n]!=self.original[n]],['kernel.csl'])
        self.assertEqual({n:g.identity(v) for n,v in actual.items()},self.manifest['source_files'])

    def test_all_matrix_initializers_exact(self):
        for owner in range(1000):
            name=f'matrix/pe_{owner:04d}.csl'
            self.assertEqual((TARGET/'source'/name).read_bytes(),self.original[name])

    def test_layout_stubs_and_manifest_preserved_as_lineage(self):
        for name in ('layout.csl','stub.csl','source-manifest.json'):
            self.assertEqual((TARGET/'source'/name).read_bytes(),self.original[name])
        self.assertIn('preserved parent lineage',self.manifest['source_manifest_scope'])

    def test_fragment_has_same_single_keyword_change(self):
        old=g.pinned(g.FRAGMENT,g.FRAGMENT_SHA)
        self.assertEqual(self.fragment,old.replace(g.OLD,g.NEW,1))
        self.assertEqual(g.identity(self.fragment),self.manifest['output_fragment'])

    def test_existing_transformer_and_variant_abi(self):
        audit=g.validate_variant(self.original,self.kernel,g.pinned(g.FRAGMENT,g.FRAGMENT_SHA),self.fragment,self.checks)
        self.assertEqual(audit,self.manifest['source_audits'])
        self.assertEqual(audit['abi']['raw_named_backing_bytes_per_pe'],1740)
        self.assertTrue(audit['full_layout_to_selected_layout_exact'])

    def test_protocol_and_math_bodies_byte_identical(self):
        old=self.original['kernel.csl'].decode('utf8');new=self.kernel.decode('utf8')
        for name in ('pilot_reduce','pilot_finish','pilot_barrier_done','pilot_start','pilot_h_done',
                     'pilot_before_root_broadcast','before_root_broadcast','barrier_done','start_operator',
                     'pilot_add','pilot_mul','pilot_div','pilot_sqrt','native_complete','external_completion'):
            self.assertEqual(math_shape.block(old,'fn '+name+'('),math_shape.block(new,'fn '+name+'('),name)
        for call in ('reduce_mod.allreduce(','spmv_mod.start_h(','mp.send_message(','mp.recv_message(',
                     'sys_mod.unblock_cmd_stream();'):
            self.assertEqual(old.count(call),new.count(call),call)

    def test_noinline_does_not_retarget_native_or_callbacks(self):
        self.assertEqual(self.kernel.count(b'noinline fn '),1)
        self.assertIn(g.NEW,self.kernel)

    def test_lineage_pins_and_zero_execution_claims(self):
        m=self.manifest
        self.assertEqual(m['lineage']['paired_receipt']['sha256'],g.RECEIPT_SHA)
        self.assertEqual(m['lineage']['selection_manifest']['sha256'],g.SELECTION_SHA)
        self.assertEqual(m['parent_kernel']['sha256'],g.KERNEL_SHA)
        self.assertEqual(m['status'],'PASS_SOURCE_ONLY_ONE_KEYWORD_ABLATION_NOT_COMPILED')
        for key in ('compiler_invocations','runtime_sessions','network_connections'):self.assertEqual(m[key],0)
        for key in ('compiled_fit_proven','full_grid_fit_proven','numerical_correctness_proven'):self.assertFalse(m[key])
        self.assertTrue(m['stub_grid_must_never_run'])

    def test_bad_pin_missing_anchor_duplicate_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError,'SHA'):g.outline(self.original['kernel.csl'], '0'*64)
        for raw in (b'fn other() void {}',self.original['kernel.csl']+g.OLD+b'}'):
            with self.assertRaisesRegex(ValueError,'Exactly one'):g.outline(raw,g.identity(raw)['sha256'])

    def test_mutated_variant_reverse_rejected(self):
        with self.assertRaisesRegex(ValueError,'Reversed kernel SHA'):g.reverse(self.kernel+b'\n')

    def test_no_overwrite_existing_candidate(self):
        before=(TARGET/'manifest.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'Fresh output'):g.generate(TARGET)
        self.assertEqual((TARGET/'manifest.json').read_bytes(),before)

    def test_fresh_generation_reproduces_candidate(self):
        with tempfile.TemporaryDirectory(prefix='outline-source-test-') as td:
            out=Path(td)/'fresh'
            result=g.generate(out)
            self.assertEqual(result,self.manifest)
            self.assertEqual((out/'source/kernel.csl').read_bytes(),self.kernel)


def load_tests(loader,tests,pattern):
    # Existing consensus/guard arithmetic tests are unchanged. They are models
    # tied to the source guards above, not a simulator run of the stub grid.
    tests.addTests(loader.loadTestsFromTestCase(math_shape.ConsensusModelTests))
    return tests


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',type=Path)
    args=parser.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if args.record:
        record=dict(status='PASS_HOST_SOURCE_TESTS_ONLY' if result.wasSuccessful() else 'FAIL_HOST_SOURCE_TESTS',
            tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
            target_source=str(TARGET/'source/kernel.csl'),target_kernel=g.identity((TARGET/'source/kernel.csl').read_bytes()),
            inherited_source_checks='Eight unmodified SourceShapeTests assertion methods; only setUpClass points at actual candidate-v2 kernel',
            compiler_invocations=0,runtime_sessions=0,network_connections=0)
        with args.record.open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
    raise SystemExit(0 if result.wasSuccessful() else 1)
