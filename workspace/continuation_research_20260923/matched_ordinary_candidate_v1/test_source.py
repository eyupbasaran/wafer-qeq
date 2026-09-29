"""Source-only matched control tests. No compiler or runtime import."""
import json
import sys
import unittest
import derive as d


def function(text,marker,end_marker=None):
    begin=text.index(marker)
    end=text.index(end_marker,begin) if end_marker else text.index('\n}\n',begin)+3
    return text[begin:end]


class TransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comp,cls.parent,cls.original_manifest,cls.original=d.authenticated_sources()
        cls.before=cls.parent[d.PE].decode();cls.after,cls.records=d.transform_native(cls.before)
    def test_only_arithmetic_transform_no_orphan_state(self):
        for token in ('compensated_add(', 'compensated_abs(', 'y_corr_north_buf', 'y_corr_south_buf', 'y_owner_correction'):
            self.assertNotIn(token,self.after)
        self.assertEqual(len(self.records),10)
    def test_two_explicit_products_and_plain_adds(self):
        product='const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];'
        self.assertEqual(self.after.count(product),2)
        for direction in ('north','south'):
            body=function(self.after,'fn compute_'+direction+'_fn(', '\n} // compute_'+direction+'_fn()')
            self.assertIn(product,body);self.assertIn('(y_vals_buf.*)[y_idx] += product;',body)
            self.assertLess(body.index(product),body.index('(y_vals_buf.*)[y_idx] += product;'))
    def test_north_south_merge_original(self):
        statement='curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];'
        self.assertEqual(self.after.count(statement),1);self.assertNotIn('merged_correction',self.after)
    def test_three_owner_sites_ordinary(self):
        self.assertEqual(self.after.count('(y_local_buf.*)[curr_row - y_local_low] += curr_val;'),1)
        statement='(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];'
        self.assertEqual(self.after.count(statement),2)
        for direction in ('west','east'):self.assertIn(statement,function(self.after,'fn reduce_local_'+direction+'()'))
    def test_completion_guard_status_and_timestamp_common(self):
        before=function(self.before,'fn post_processing() void {','\nfn rx_north_done()')
        after=function(self.after,'fn post_processing() void {','\nfn rx_north_done()')
        removed='''    for (@range(u16, local_out_vec_sz)) |i| {
        (y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];
    }
'''
        self.assertEqual(before.replace(removed,''),after)
        self.assertLess(after.index('(native_status.*)[18] != 0'),after.index('timestamp.get_timestamp(&tsc_reduce_end_buffer)'))
        self.assertIn('(output_bits.*)[i] = bits;',after)
    def test_reset_only_compensation_removed(self):
        before=function(self.before,'fn zero_out_flags_and_data() void {','\ntask init_task()')
        after=function(self.after,'fn zero_out_flags_and_data() void {','\ntask init_task()')
        before=before.replace('        y_owner_correction[i] = 0.0;\n','').replace('''    for (@range(u16, max_local_nnz_rows)) |row| {
        y_corr_north_buf[row] = 0.0;
        y_corr_south_buf[row] = 0.0;
    }
''','')
        self.assertEqual(before,after);self.assertIn('(y_local_buf.*)[i] = 0.0;',after)
    def test_transport_tasks_byte_identical(self):
        for direction in ('north','south','east','west'):
            for role in ('rx','tx'):
                marker='task '+role+'_'+direction+'_task() void {'
                self.assertEqual(function(self.before,marker),function(self.after,marker))
    def test_start_and_carry_guards_identical(self):
        for marker in ('fn begin_carry() void {','fn start_h('):
            self.assertEqual(function(self.before,marker),function(self.after,marker))
        self.assertIn('if (mode != 0 or epoch != 1 or',self.after)
        self.assertIn('const h_mode: u32 = 0;',self.after);self.assertNotIn('h_mode = mode;',self.after)
    def test_kernel_strict_and_unchanged_input(self):
        kernel=self.parent['kernel.csl'].decode()
        self.assertIn('run_config[0] != 1 or last_completed_epoch != 0',kernel)
        self.assertIn('run_config[1] != 0',kernel)
    def test_corrupted_or_duplicate_anchor_rejected(self):
        original='            compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_north_buf[y_idx], product);'
        for text in (self.before.replace(original,'missing',1),self.before+original):
            with self.assertRaises(ValueError):d.transform_native(text)
    def test_full_inventory_pinned_and_declared_removal(self):
        self.assertEqual(len(self.parent),1009)
        self.assertEqual(self.comp['original_sources'],self.original_manifest['sources'])
        self.assertEqual(4*(120+120+3),972)


class GeneratedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=d.HERE/'candidate-v1';cls.manifest=json.loads((cls.root/'manifest.json').read_text())
        cls.comp,cls.parent,cls.orig,cls.original=d.authenticated_sources()
    def test_actual_source_inventory_and_two_baselines(self):
        m=self.manifest
        actual={p.relative_to(self.root/'source').as_posix() for p in (self.root/'source').rglob('*') if p.is_file()}
        self.assertEqual(actual,set(m['sources']));self.assertEqual(len(actual),1009)
        paired=set();original=set()
        for name,pin in m['sources'].items():
            raw=(self.root/'source'/name).read_bytes();self.assertEqual(d.identity(raw),pin)
            if raw!=self.parent[name]:paired.add(name)
            if raw!=self.original[name]:original.add(name)
        self.assertEqual(paired,{d.PE});self.assertEqual(original,{d.PE,'kernel.csl'})
        self.assertEqual(m['original_sources'],self.comp['original_sources'])
        self.assertEqual(m['matched_compensated_sources'],self.comp['sources'])
    def test_deterministic_transform_and_kernel(self):
        self.assertEqual((self.root/'source'/d.PE).read_bytes(),d.transform_native(self.parent[d.PE].decode())[0].encode())
        self.assertEqual((self.root/'source/kernel.csl').read_bytes(),self.parent['kernel.csl'])
    def test_matrix_initializers_identical(self):
        names=[n for n in self.parent if n.startswith('matrix/')];self.assertEqual(len(names),1000)
        for name in names:self.assertEqual((self.root/'source'/name).read_bytes(),self.original[name])
    def test_diff_and_manifest_accounting(self):
        m=self.manifest
        self.assertEqual(d.identity((self.root/'changes.diff').read_bytes()),m['diff'])
        self.assertEqual(d.identity((self.root/'matched-changes.diff').read_bytes()),m['matched_compensated_diff'])
        self.assertEqual(m['modified_files'],[d.PE,'kernel.csl']);self.assertEqual(m['unchanged_file_count'],1007)
        self.assertEqual(m['matched_compensated_modified_files'],[d.PE]);self.assertEqual(m['matched_compensated_unchanged_file_count'],1008)
        self.assertEqual(m['extra_declared_data']['total_bytes'],0);self.assertEqual(m['removed_declared_compensation_bytes_per_PE'],972)
    def test_no_unearned_claims(self):
        for flag in ('linked_fit_proven','compiler_invoked','native_execution','numerical_accuracy_proven','performance_claimed'):
            self.assertIs(self.manifest[flag],False)
        self.assertEqual(self.manifest['matched_compensated_manifest_sha256'],d.COMP_SHA)


if __name__=='__main__':
    generated='--generated-only' in sys.argv
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(GeneratedTests if generated else TransformTests)
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
