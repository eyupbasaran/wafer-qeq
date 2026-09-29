"""Source-structural tests only; no native execution or numerical qualification."""
import json
import unittest
import derive as d


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.old = d.authenticated(d.ORDINARY, d.ORDINARY_SHA)
        _, cls.prior = d.authenticated(d.COMPENSATED, d.COMPENSATED_SHA)
        cls.new = d.transplant(cls.old[d.NATIVE], cls.prior[d.NATIVE]).decode()
        cls.base = cls.old[d.NATIVE].decode()
        cls.comp = cls.prior[d.NATIVE].decode()

    def test_original_mode_and_entry_preserved(self):
        self.assertIn('var h_mode: u32 = 0;', self.new)
        self.assertEqual(self.new[self.new.index('fn start_h('):], self.base[self.base.index('fn start_h('):])
        self.assertEqual(d.bounded_function(self.new, 'begin_carry', 'compute_block'),
                         d.bounded_function(self.base, 'begin_carry', 'compute_block'))

    def test_compensation_tree_exact_prior(self):
        # Every changed arithmetic/initialization region is exactly prior-tested source.
        for name, following in [('compensated_abs', 'compensated_add'),
             ('compute_north_fn', 'compute_south_fn'), ('compute_south_fn', 'post_processing'),
             ('post_processing', 'compute_done'), ('zero_out_flags_and_data', 'init_task')]:
            if name == 'zero_out_flags_and_data':
                end = '\ntask init_task()'
                region = lambda t: t[t.index('fn ' + name + '('):t.index(end)]
            else:
                region = lambda t: d.bounded_function(t, name, following)
            self.assertEqual(region(self.new), region(self.comp))

    def test_each_call_reset_precedes_train_activation(self):
        start = self.new.index('fn zero_out_flags_and_data()')
        end = self.new.index('\ntask init_task()', start)
        reset = self.new[start:end]
        for line in ['y_owner_correction[i] = 0.0;', 'y_corr_north_buf[row] = 0.0;',
                     'y_corr_south_buf[row] = 0.0;', 'for (@range(u16, max_local_nnz_rows))']:
            self.assertEqual(reset.count(line), 1)
        init = self.new[end:self.new.index('fn spmv(', end)]
        self.assertLess(init.index('zero_out_flags_and_data();'), init.index('@activate('))
        self.assertIn('@activate(init)', self.new[self.new.index('fn spmv('):])

    def test_candidate_closed_and_only_one_changed_file(self):
        folder = d.HERE / 'candidate-v1'
        manifest = json.loads((folder / 'manifest.json').read_bytes())
        files = {p.relative_to(folder / 'source').as_posix() for p in (folder / 'source').rglob('*') if p.is_file()}
        self.assertEqual(files, set(self.old))
        changed = []
        for name in files:
            raw = (folder / 'source' / name).read_bytes()
            self.assertEqual(d.identity(raw), manifest['sources'][name])
            if raw != self.old[name]: changed.append(name)
        self.assertEqual(changed, [d.NATIVE])
        self.assertEqual(manifest['fixture'], self.manifest['fixture'])
        self.assertEqual(manifest['initializers'], self.manifest['initializers'])
        self.assertEqual(manifest['extra_exports'], self.manifest['extra_exports'])
        self.assertEqual(manifest['fault_model'], self.manifest['fault_model'])
        self.assertEqual(manifest['sequence'], [{'epoch': 1, 'input': 'q55', 'mode': 0}, {'epoch': 2, 'input': 'q48', 'mode': 0}])
        self.assertFalse(manifest['native_qualified'])

    def test_pin_and_anchor_mutations_rejected(self):
        with self.assertRaises(ValueError): d.transplant(self.old[d.NATIVE] + b' ', self.prior[d.NATIVE])
        with self.assertRaises(ValueError): d.transplant(self.old[d.NATIVE], self.prior[d.NATIVE] + b' ')
        with self.assertRaises(ValueError): d.unique_replace('aa', 'a', 'b')


if __name__ == '__main__':
    unittest.main(verbosity=2)
