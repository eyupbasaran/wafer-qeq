"""One-qualifier source and global-buffer lifetime regressions; no compiler."""
import re
import unittest
import derive as d


class Source(unittest.TestCase):
    def test_parent_inventory_and_exact_one_token_change(self):
        meta,sources,kernel,plan=d.collect()
        self.assertEqual(kernel.replace(d.AFTER,d.BEFORE),sources['kernel.csl'])
        self.assertEqual(len(kernel)-len(sources['kernel.csl']),len(b'noinline '))
        self.assertEqual(len(meta['sources']),39)
        self.assertEqual(plan['sha256'],d.PLAN_SHA)
        self.assertNotIn(b'aux_centered_chi',kernel)

    def test_same_three_launch_sites_and_scalar_arguments(self):
        _,sources,kernel,_=d.collect()
        expected=[b'aux_launch_h(0, aux_work_mask);',b'aux_launch_h(2, 1);',b'aux_launch_h(1, mask);']
        self.assertEqual(re.findall(rb'aux_launch_h\([^;]+;',kernel)[1:],expected)
        for call in expected:self.assertEqual(kernel.count(call),1)
        begin=kernel.index(d.AFTER);end=kernel.index(b'\n}',begin)+2
        body=kernel[begin:end]
        self.assertNotIn(b'&role',body);self.assertNotIn(b'&mask',body)
        self.assertEqual(body.count(b'start_operator();'),1)
        self.assertIn(b'input_bits[3 * lane + j] = @bitcast(u32, value);',body)
        self.assertIn(b'run_config[0] = aux_status[3];',body)

    def test_asynchronous_storage_and_existing_noinline_precedent(self):
        _,_,kernel,_=d.collect()
        start=kernel.index(b'fn start_operator() void {');end=kernel.index(b'\n}',start)
        body=kernel[start:end]
        self.assertIn(b'reduce_mod.allreduce(4, &collective, reduce_mod.TYPE_BINARY_OP.MAX);',body)
        self.assertIn(b'active = true; phase = PRECHECK;',body)
        self.assertIn(b'noinline fn aux_reduce(next: u16, a: f32, b: f32)',kernel)
        self.assertIn(b'noinline fn aux_finish(reason: u32)',kernel)
        # All asynchronous buffer targets remain declarations outside function scope.
        self.assertRegex(kernel,rb'var collective = @zeros\(\[4\]f32\);')
        self.assertRegex(kernel,rb'var input_bits = @zeros\(\[6\]u32\);')

    def test_reject_wrong_or_already_transformed_source(self):
        old=(d.PARENT/'source/kernel.csl').read_bytes()
        for raw in (old.replace(d.BEFORE,b'wrong'),old+d.BEFORE,d.transform(old)):
            with self.assertRaises(ValueError):d.transform(raw)


if __name__=='__main__':unittest.main()
