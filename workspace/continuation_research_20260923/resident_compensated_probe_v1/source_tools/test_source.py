"""Bounded local source tests only; no compiler, simulator or scientific solve."""
import json
from pathlib import Path
import re
import unittest
import derive as d

class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.sources,cls.old,cls.hook=d.authenticated()
        cls.new,cls.fragment,cls.abi,cls.edits,cls.hooks=d.transform(cls.sources,cls.old,cls.hook)
        cls.f=d.text(cls.fragment);cls.oldf=d.text(cls.old);cls.k=d.text(cls.new['kernel.csl'])
        cls.out=d.HERE/'candidate-v1'
    def test_exact_parent_and_only_two_changed_files(self):
        self.assertEqual({n for n in self.sources if self.sources[n]!=self.new[n]},{'kernel.csl','layout.csl'})
        self.assertEqual(len(self.sources),1009)
        for n in self.sources:
            if n not in ('kernel.csl','layout.csl'):self.assertEqual(self.sources[n],self.new[n])
        self.assertEqual(sum(n.startswith('matrix/') for n in self.sources),1000)
    def test_fragment_reproducible_and_mutations_rejected(self):
        self.assertEqual(d.adapt_fragment(self.old)[0],self.fragment)
        with self.assertRaises(ValueError):d.adapt_fragment(self.old+b' ')
        with self.assertRaises(ValueError):d.replace('bad','missing','next')
    def test_scalar_math_and_collective_launch_unchanged(self):
        for name in ('pilot_error','pilot_regular','pilot_inspect','pilot_neg','pilot_abs','pilot_add',
                     'pilot_sub','pilot_mul','pilot_div','pilot_sqrt','pilot_reduce','pilot_before_root_broadcast'):
            self.assertEqual(d.function(self.oldf,name),d.function(self.f,name),name)
        self.assertIn('if (pilot_armed or active or pilot_status[8] >= 8192)',self.f)
    def test_lane_arrays_offsets_and_all16_loops(self):
        self.assertEqual(self.f.count('@zeros([3]f32)'),5)
        self.assertNotIn('@zeros([2]f32)',self.f);self.assertNotIn('@range(u16, 2)',self.f)
        self.assertEqual(self.f.count('pilot_input_bits[3 + j]'),4)
        for off,name in ((0,'q'),(3,'r'),(6,'p'),(9,'v')):
            index='j' if off==0 else f'{off} + j'
            self.assertIn(f'pilot_vectors[{index}] = @bitcast(u32, pilot_{name}[j]);',self.f)
        self.assertNotIn('pilot_input_bits[2 + j]',self.f)
    def test_three_lane_local_sum_dot_l1_are_explicit_left_folds(self):
        self.assertIn('const first: f32 = pilot_add(a[0], a[1]);\n    return pilot_add(first, a[2]);',self.f)
        dot=d.function(self.f,'pilot_dot')
        self.assertEqual(dot.count('pilot_mul('),3);self.assertEqual(dot.count('pilot_add('),2)
        self.assertIn('const z: f32 = pilot_mul(a[2], b[2]);',dot)
        self.assertIn('pilot_reduce(26, pilot_add(first, pilot_abs(pilot_q[2])))',self.f)
        offsets=[3*owner+lane for owner in range(1000) for lane in range(3)]
        self.assertEqual(offsets,list(range(3000)))
    def test_original_projection_pass_phases_retained(self):
        for branch in ('s == 0 or s == 1','s == 6 or s == 7','s == 11 or s == 12','s == 20 or s == 21','s == 22 or s == 23'):
            self.assertIn(branch,self.f)
        for call in ('pilot_reduce(1,','pilot_reduce(7,','pilot_reduce(12,','pilot_reduce(21,','pilot_reduce(23,'):
            self.assertEqual(self.oldf.count(call),self.f.count(call))
        self.assertIn('const mean: f32 = pilot_div(total, 3000.0);',self.f)
        self.assertIn('const PILOT_ONLINE_TOL: f32 = 5.0e-7;',self.f)
        self.assertIn('const PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625;',self.f)
        self.assertIn('collective[1] != 1000.0',self.f);self.assertNotIn('1500.0',self.f)
    def test_logical_purpose_is_separate_from_physical_mode(self):
        launch=d.function(self.f,'pilot_launch_h');done=d.function(self.f,'pilot_h_done')
        self.assertIn('pilot_status[22] = mode;',launch)
        self.assertIn('run_config[1] = 0;',launch);self.assertNotIn('run_config[1] = mode;',launch)
        self.assertIn('if (mode == 0) pilot_p[j] else pilot_q[j]',launch)
        self.assertIn('run_config[1] != 0 or mode > 1',done)
        self.assertIn('pilot_status[11] += 1',done);self.assertIn('pilot_status[12] += 1',done)
        self.assertLess(done.index('@range(u16, 75)'),done.index('if (mode == 0)'))
        self.assertLess(done.index('output_bits[j] != @bitcast'),done.index('if (mode == 0)'))
        self.assertEqual(done.count('output_bits[j] != @bitcast'),1)
        native=d.text(self.new['hypersparse_spmv/pe.csl'])
        self.assertIn('const h_mode: u32 = 0;',native)
        self.assertIn('if (mode != 0 or epoch == 0 or epoch > 3 or',native)
    def test_release_hooks_preserve_original_callback_order(self):
        before=d.function(self.k,'before_root_broadcast');barrier=d.function(self.k,'barrier_done')
        self.assertLess(before.index('pilot_before_root_broadcast()'),before.index('!active'))
        self.assertLess(barrier.index('pilot_barrier_done()'),barrier.index('!active'))
        self.assertLess(barrier.index('last_completed_epoch = run_config[0]'),barrier.index('active = false;'))
        self.assertLess(barrier.index('active = false;'),barrier.index('pilot_h_done();'))
        self.assertIn('if (active or pilot_armed or epoch == 0',d.function(self.f,'pilot_h_done'))
        self.assertEqual(self.k.count('sys_mod.unblock_cmd_stream();'),1)
        self.assertEqual(self.k.count('timestamp.enable_tsc();'),1)
        self.assertNotIn('timestamp.enable_tsc();',d.function(self.k,'start_operator'))
        self.assertEqual(d.function(self.k,'native_complete'),d.function(d.text(self.sources['kernel.csl']),'native_complete'))
    def test_forced_checkpoint_and_bounded_three_H_path_retained(self):
        self.assertIn('const PILOT_MAX_H: u32 = 3;',self.f)
        self.assertIn('if (pilot_status[5] == 1) { trigger |= 16; }',self.f)
        self.assertIn('if (epoch == 3) { pilot_finish(5); return; }',self.f)
        self.assertIn('if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { pilot_finish(1); return true; }',self.f)
        self.assertIn('const stale: bool = pilot_status[0] != 0;',self.f)
        self.assertEqual(self.f.count('start_operator();'),1)
        self.assertEqual(d.function(self.k,'start'),'fn start() void {\n    pilot_start();\n}')
    def test_new_ABI_and_declared_storage(self):
        expected={'pilot_input_bits':(6,'u32'),'pilot_status':(24,'u32'),'pilot_vectors':(12,'u32'),
                  'pilot_scalars':(12,'u32'),'pilot_time':(6,'u16')}
        self.assertEqual({n:(v['elements'],v['element_type']) for n,v in self.abi['exports'].items()},expected)
        self.assertIn('pilot_status[23] = 3;',self.f)
        total=sum(v['bytes'] for v in self.abi['arrays'].values())+sum(v['bytes'] for v in self.abi['scalar_state'].values())
        self.assertEqual(total,328)
    def test_layout_only_adds_ABI_exports(self):
        old=d.text(self.sources['layout.csl']);new=d.text(self.new['layout.csl'])
        for name in self.abi['exports']:self.assertEqual(new.count(f'@export_name("{name}"'),1)
        self.assertEqual(re.findall(r'@set_tile_code\([^\n]+',old),re.findall(r'@set_tile_code\([^\n]+',new))
        self.assertEqual(new.count('@set_tile_code('),1000)
        first=new.index('    // L3 resident diagnostic ABI;');last=new.index('    @export_name("q_column_bits"',first)
        self.assertEqual(new[:first]+new[last:],old)
    def test_generated_inventory_and_manifest_claim_limits(self):
        m=json.loads((self.out/'manifest.json').read_bytes())
        self.assertEqual(m['sources'],{n:d.ident(raw) for n,raw in self.new.items()})
        for name,pin in m['sources'].items():self.assertEqual(d.ident(d.read(self.out/'source'/name)),pin)
        self.assertEqual((self.out/'solver_math.csl').read_bytes(),self.fragment)
        self.assertTrue(m['linked_footprint_unknown']);self.assertFalse(m['compiler_invoked'])
        self.assertFalse(m['native_execution']);self.assertFalse(m['full_solver_qualified'])
        self.assertEqual(m['physical_H_sequence'],[0,0,0]);self.assertEqual(m['logical_H_sequence'],[0,1,0])
    def test_no_clobber_and_no_escape(self):
        with self.assertRaises(ValueError):d.generate(self.out)
        with self.assertRaises(ValueError):d.generate(d.HERE.parent/'forbidden-output')

if __name__=='__main__':unittest.main(verbosity=2)
