"""Local structural/source-copy tests only; no compiler or remote operation."""
import json
from pathlib import Path
import tempfile
import unittest
from selection import OWNERS, KERNEL_PARAM_TYPES, code_mask, generate, ident, make_stub, parse_layout, select_layout, source_inventory

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
BASELINE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/source'
CANDIDATE=HERE.parent/'candidate-v1/source'


def owner_block(owner):
    x,y=owner%40,owner//40
    return '''    {
        const pcol_id: u16 = %d;
        const prow_id: u16 = %d;
        const memcpyParams = memcpy.get_params(pcol_id);
        const spmvParams = spmv.get_params(pcol_id, prow_id);
        var params = .{
            .memcpyParams = memcpyParams,
            .spmvParams = spmvParams,
            .reduceParams = reduce.get_params(@as(i16, pcol_id), @as(i16, prow_id)),
            .px = pcol_id,
            .py = prow_id,
            .initialization_module = "matrix/pe_%04d.csl",
            .ownership = owners.get_params(pcol_id, prow_id),
            .nrows = nrows,
            .ncols = ncols,
            .local_vec_sz = local_vec_sz,
            .max_local_nnz = max_local_nnz,
            .max_local_nnz_cols = max_local_nnz_cols,
            .max_local_nnz_rows = max_local_nnz_rows,
            .local_out_vec_sz = local_out_vec_sz,
            .y_pad_start_row_idx = y_pad_start_row_idx,
        };
        @set_tile_code(pcol_id, prow_id, "kernel.csl", params);
    }
'''%(x,y,owner)


def mock_layout():
    header='''// braces in comments are ignored: { } @set_tile_code("fake");
const literal = "layout { @set_tile_code }";
/* nested comments { /* } */ } */
layout {
    @comptime_assert(prows == 25 and pcols == 40);
    @set_rectangle(pcols, prows);
'''
    return (header+''.join(owner_block(i) for i in range(1000))+
            '    @export_name("start", fn()void);\n'
            '    @export_name("fvec", [*]f32, true);\n'
            '    @export_name("uvec", [*]u32, true);\n'
            '    @export_name("shortvec", [*]u16, true);\n}\n').encode('utf8')


def mock_kernel():
    return ('\n'.join('param '+name+(':'+kind if kind else '')+';'
                      for name,kind in KERNEL_PARAM_TYPES.items())+'\n').encode('utf8')


def mock_tree(root):
    root.mkdir()
    files={'layout.csl':mock_layout(),'kernel.csl':mock_kernel(),
           'ownership_layout.csl':b'// all 1000 ownership branches\n','protocol.csl':b'// protocol\n',
           'hypersparse_spmv/pe.csl':b'// all native code\n',
           'hypersparse_spmv/layout.csl':b'// width=pcols,height=prows\n',
           'third_party/cerebras_allreduce/pe.csl':b'// collective code\n',
           'third_party/cerebras_allreduce/layout.csl':b'// full grid reduction\n'}
    files.update({'matrix/pe_%04d.csl'%i:('owner=%d\n'%i).encode() for i in range(1000)})
    for name,data in files.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.raw=mock_layout()

    def test_exact_selection_and_global_context(self):
        new,proof=select_layout(self.raw)
        self.assertEqual(proof['selected_owners'],list(OWNERS))
        self.assertEqual(proof['removed_assignments'],0)
        self.assertEqual(proof['retained_assignments'],1000)
        self.assertEqual(proof['stub_assignments'],996)
        self.assertTrue(proof['selected_owner_blocks_identical'])
        self.assertTrue(proof['global_context_identical'])
        parsed=parse_layout(new,1000,('kernel.csl','stub.csl'))
        self.assertEqual(parsed['owners'],set(range(1000)))
        self.assertEqual({b['owner'] for b in parsed['blocks'] if b['kernel']=='kernel.csl'},set(OWNERS))

    def test_crlf_bytes_preserved(self):
        raw=self.raw.replace(b'\n',b'\r\n')
        new,proof=select_layout(raw)
        self.assertEqual(new.count(b'\n'),new.count(b'\r\n'))
        self.assertTrue(proof['global_context_identical'])

    def test_unterminated_literal_rejected(self):
        with self.assertRaisesRegex(ValueError,'quoted literal'):code_mask('"abc')

    def test_unterminated_comment_rejected(self):
        with self.assertRaisesRegex(ValueError,'block comment'):code_mask('/* abc')

    def test_wrong_matrix_owner_rejected(self):
        with self.assertRaisesRegex(ValueError,'matrix-owner'):
            select_layout(self.raw.replace(b'matrix/pe_0519.csl',b'matrix/pe_0520.csl'))

    def test_reduced_grid_context_rejected(self):
        with self.assertRaisesRegex(ValueError,'40x25 assertion'):
            select_layout(self.raw.replace(b'prows == 25 and pcols == 40',b'prows == 1 and pcols == 1'))

    def test_duplicate_owner_rejected(self):
        raw=self.raw.replace(owner_block(999).encode(),owner_block(998).encode())
        with self.assertRaisesRegex(ValueError,'unique in-range owner'):select_layout(raw)

    def test_missing_assignment_rejected(self):
        with self.assertRaisesRegex(ValueError,'assignment call count'):
            select_layout(self.raw.replace(owner_block(999).encode(),b''))

    def test_unexpected_parameter_field_rejected(self):
        with self.assertRaisesRegex(ValueError,'parameter field order'):
            select_layout(self.raw.replace(b'.nrows = nrows,',b'.other_rows = nrows,',1))

    def test_different_kernel_rejected(self):
        with self.assertRaisesRegex(ValueError,'same kernel'):
            select_layout(self.raw.replace(b'"kernel.csl"',b'"dummy.csl"',1))

    def test_compiler_or_runtime_is_not_claimed(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            source=Path(temp)/'original';output=Path(temp)/'selected';mock_tree(source)
            original=source_inventory(source)
            result=generate(source,output)
            self.assertEqual(result['status'],'PASS_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION')
            self.assertEqual(result['changed_files'],['layout.csl'])
            self.assertFalse(result['compiler_invoked'])
            self.assertFalse(result['compiler_acceptance_verified'])
            self.assertTrue(result['compile_only_stubs_added'])
            self.assertTrue(result['scientific_execution_forbidden'])
            self.assertEqual(result['added_files'],['stub.csl'])
            self.assertEqual(source_inventory(source),original)
            self.assertEqual(json.loads((output/'selection.json').read_text())['selection']['selected_owners'],list(OWNERS))
            with self.assertRaisesRegex(ValueError,'no-clobber'):generate(source,output)

    def test_wrong_source_identity_no_write(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            source=Path(temp)/'original';output=Path(temp)/'selected';mock_tree(source)
            with self.assertRaisesRegex(ValueError,'source-tree identity'):
                generate(source,output,'0'*64)
            self.assertFalse(output.exists())

    def test_no_output_under_original_source(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            source=Path(temp)/'original';mock_tree(source)
            with self.assertRaisesRegex(ValueError,'nonnested'):
                generate(source,source/'selected')

    def test_stub_exact_parameter_types_and_pointer_exports(self):
        stub,report=make_stub(self.raw,mock_kernel())
        self.assertEqual(report['kernel_parameter_types'],KERNEL_PARAM_TYPES)
        self.assertEqual(report['pointer_backing_extent_words'],1)
        self.assertEqual([(e['name'],e['element_type']) for e in report['exports'] if not e['function']],
                         [('fvec','f32'),('uvec','u32'),('shortvec','u16')])
        self.assertIn(b'@import_module("<memcpy/memcpy>", memcpyParams)',stub)
        self.assertNotIn(b'@import_module("hypersparse',stub)
        self.assertNotIn(b'@import_module(initialization_module)',stub)
        self.assertTrue(report['scientific_execution_forbidden'])

    def test_wrong_stub_parameter_type_rejected(self):
        with self.assertRaisesRegex(ValueError,'parameter names and types'):
            make_stub(self.raw,mock_kernel().replace(b'param px:u16;',b'param px:u32;'))

    def test_unsupported_stub_export_is_not_guessed(self):
        with self.assertRaisesRegex(ValueError,'supported exact typed'):
            make_stub(self.raw.replace(b'[*]f32',b'[*]f16'),mock_kernel())


class FrozenSourceTests(unittest.TestCase):
    def test_actual_baseline_and_candidate_layouts_read_only(self):
        for source in (BASELINE,CANDIDATE):
            with self.subTest(source=str(source)):
                path=source/'layout.csl';original=path.read_bytes()
                transformed,proof=select_layout(original)
                self.assertEqual(proof['original_assignments'],1000)
                self.assertEqual(proof['retained_assignments'],1000)
                self.assertEqual(proof['full_kernel_assignments'],4)
                self.assertEqual(proof['stub_assignments'],996)
                self.assertEqual([b['owner'] for b in proof['selected_blocks']],list(OWNERS))
                self.assertEqual(path.read_bytes(),original)
                self.assertNotEqual(ident(transformed),ident(original))
                stub,stub_proof=make_stub(original,(source/'kernel.csl').read_bytes())
                self.assertTrue(stub_proof['scientific_execution_forbidden'])
                self.assertEqual(stub_proof['kernel_parameter_types'],KERNEL_PARAM_TYPES)


if __name__=='__main__':unittest.main()
