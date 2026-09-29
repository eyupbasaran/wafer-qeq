"""Bounded source/provenance checks; no compiler or native runtime."""
import json
import unittest
import derive as d


class TransformationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base,cls.sources=d.authenticated_sources()
        cls.original=cls.sources['hypersparse_spmv/pe.csl'].decode()
        cls.native,cls.records=d.transform_native(cls.original)
        cls.kernel,_=d.transform_kernel(cls.sources['kernel.csl'].decode())
    def test_exact_added_declared_arrays(self):
        for line in ('var y_corr_north_buf = @zeros([max_local_nnz_rows]f32);',
                     'var y_corr_south_buf = @zeros([max_local_nnz_rows]f32);',
                     'var y_owner_correction = @zeros([local_out_vec_sz]f32);'):
            self.assertEqual(self.native.count(line),1)
        self.assertEqual(4*(120+120+3),972)
    def test_scalar_helper_no_manual_dsr(self):
        body=self.native.split('// COMPENSATED-ORDINARY-BEGIN:',1)[1].split('// COMPENSATED-ORDINARY-END',1)[0]
        for forbidden in ('@load_to_dsr','@fadds','@fmuls','hq_add','hq_multiply'):self.assertNotIn(forbidden,body)
        self.assertIn('const updated: f32 = old_sum + value;',body)
        self.assertIn('correction.* = correction.* + increment;',body)
    def test_separate_products_and_directional_corrections(self):
        product='const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];'
        self.assertEqual(self.native.count(product),2)
        for direction in ('north','south'):
            start=self.native.index('fn compute_'+direction+'_fn(')
            end=self.native.index('\n} // compute_'+direction+'_fn()',start)
            body=self.native[start:end]
            self.assertIn('&y_corr_'+direction+'_buf[y_idx], product)',body)
    def test_merge_order_and_final_round(self):
        start=self.native.index('// Merge sN,cN,sS,cS')
        end=self.native.index('north_idx += 1;',start)
        body=self.native[start:end]
        terms=('y_vals_north_buf[north_idx]','y_corr_north_buf[north_idx]',
               'y_vals_south_buf[south_idx]','y_corr_south_buf[south_idx]')
        positions=[body.index(x) for x in terms]
        self.assertEqual(positions,sorted(positions));self.assertIn('curr_val = merged_sum + merged_correction;',body)
        self.assertEqual(body.count('compensated_add('),4)
    def test_three_owner_add_sites(self):
        self.assertEqual(self.native.count('compensated_add(&(y_local_buf.*)'),3)
        self.assertNotIn('(y_local_buf.*)[curr_row - y_local_low] += curr_val;',self.native)
        self.assertNotIn(' += (y_vals_buf.*)[i];',self.native)
    def test_finalization_once_before_timestamp_and_export(self):
        start=self.native.index('fn post_processing() void {');end=self.native.index('\nfn rx_north_done()',start)
        body=self.native[start:end]
        final='(y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];'
        self.assertEqual(self.native.count(final),1)
        self.assertLess(body.index('(native_status.*)[18] != 0'),body.index(final))
        self.assertLess(body.index(final),body.index('timestamp.get_timestamp(&tsc_reduce_end_buffer)'))
        self.assertLess(body.index(final),body.index('(output_bits.*)[i] = bits;'))
    def test_reset_in_ordinary_reset_before_activation(self):
        start=self.native.index('fn zero_out_flags_and_data() void {');end=self.native.index('\ntask init_task()',start)
        body=self.native[start:end]
        for name in ('y_owner_correction[i] = 0.0;','y_corr_north_buf[row] = 0.0;','y_corr_south_buf[row] = 0.0;'):
            self.assertEqual(body.count(name),1)
        init=self.native[self.native.index('task init_task()'):self.native.index('// compute y = A*x')]
        self.assertLess(init.index('zero_out_flags_and_data();'),init.index('@activate(rx_south)'))
    def test_mode_and_epoch_guards(self):
        self.assertIn('const h_mode: u32 = 0;',self.native)
        self.assertNotIn('h_mode = mode;',self.native)
        self.assertIn('if (mode != 0 or epoch != 1 or',self.native)
        self.assertIn('run_config[0] != 1 or last_completed_epoch != 0',self.kernel)
        self.assertIn('run_config[1] != 0',self.kernel)
    def test_public_carry_cannot_send(self):
        body=self.native.split('fn begin_carry() void {',1)[1].split('fn compute_block()',1)[0]
        self.assertIn('hq_error();',body)
        for token in ('@mov','@load_to_dsr','compute_block();','hq_rx_armed = true'):self.assertNotIn(token,body)
    def test_transport_tasks_unmodified(self):
        for name in ('rx_north_task','rx_south_task','rx_east_task','rx_west_task','tx_north_task','tx_south_task','tx_east_task','tx_west_task'):
            marker='task '+name+'() void {'
            def block(text):
                begin=text.index(marker);end=text.index('\n}\n',begin)+3
                return text[begin:end]
            self.assertEqual(block(self.original),block(self.native),name)
    def test_anchor_corruption_fails_closed(self):
        with self.assertRaises(ValueError):d.transform_native(self.original.replace('var h_mode: u32 = 0;','var h_mode: u32 = 7;',1))
    def test_kernel_only_guard_replaced(self):
        marker='    // This candidate admits one ordinary product in a fresh runtime only.'
        self.assertIn(marker,self.kernel)
        self.assertEqual(self.kernel.count(marker),1)


class GeneratedTreeTests(unittest.TestCase):
    def test_generated_inventory_and_preservation(self):
        root=d.HERE/'candidate-v1';manifest=json.loads((root/'manifest.json').read_text())
        self.assertEqual(manifest['modified_files'],['hypersparse_spmv/pe.csl','kernel.csl'])
        self.assertEqual(manifest['unchanged_file_count'],1007)
        actual={p.relative_to(root/'source').as_posix() for p in (root/'source').rglob('*') if p.is_file()}
        self.assertEqual(actual,set(manifest['sources']))
        for name,pin in manifest['sources'].items():
            raw=(root/'source'/name).read_bytes();self.assertEqual(d.identity(raw),pin)
            if name not in d.MODIFIED:self.assertEqual(pin,manifest['original_sources'][name])
        self.assertEqual(d.identity((root/'changes.diff').read_bytes()),manifest['diff'])
    def test_generated_equals_deterministic_transforms(self):
        _,sources=d.authenticated_sources()
        for name,fn in (('hypersparse_spmv/pe.csl',d.transform_native),('kernel.csl',d.transform_kernel)):
            actual=(d.HERE/'candidate-v1/source'/name).read_bytes()
            self.assertEqual(actual,fn(sources[name].decode())[0].encode())
    def test_no_compile_or_runtime_claim(self):
        m=json.loads((d.HERE/'candidate-v1/manifest.json').read_text())
        for flag in ('compiler_invoked','native_execution','numerical_accuracy_proven','performance_claimed','linked_fit_proven'):
            self.assertIs(m[flag],False)


if __name__=='__main__':unittest.main(verbosity=2)
