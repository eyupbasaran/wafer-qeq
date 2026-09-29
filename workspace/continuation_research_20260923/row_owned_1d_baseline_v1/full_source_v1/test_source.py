"""Full-solver source policy tests; no native execution or scientific trajectory."""
import ast
import re
import unittest
import derive as d

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.op,cls.original,cls.pilot,cls.old,cls.new,cls.oldf,cls.newf,cls.edits,cls.diff=d.derivation()
        cls.kernel=cls.p.text(cls.new['kernel.csl']);cls.fragment=cls.p.text(cls.newf);cls.previous=cls.p.text(cls.oldf)

    def test_only_kernel_changed_from_preserved_diagnostic(self):
        self.assertEqual(len(self.new),1004)
        self.assertEqual({n for n in self.new if self.new[n]!=self.old[n]},{'kernel.csl'})
        self.assertEqual({n for n in self.new if self.new[n]!=self.original[n]},{'kernel.csl','layout.csl'})
        for n in self.new:
            if n not in ('kernel.csl','layout.csl'):self.assertEqual(d.ident(self.new[n]),self.op['sources'][n])

    def test_exact_full_source_patch_reconstructs_old_fragment(self):
        reconstructed=self.fragment
        for edit in reversed(self.edits):
            if edit['new']:
                reconstructed=self.p.replace(reconstructed,edit['new'],edit['old'],edit['count'])
            else:
                anchor='        pilot_reduce(8, pilot_dot(&pilot_p, &pilot_v));'
                reconstructed=self.p.replace(reconstructed,anchor,edit['old']+anchor)
        self.assertEqual(reconstructed,self.previous)

    def test_every_math_function_unchanged(self):
        names=set(re.findall(r'(?m)^(?:noinline )?fn (pilot_\w+)\(',self.previous))
        changed={n for n in names if self.p.function(self.fragment,n)!=self.p.function(self.previous,n)}
        self.assertEqual(changed,{'pilot_start','pilot_h_done','pilot_barrier_done'})
        for name in names-changed:self.assertEqual(self.p.function(self.fragment,name),self.p.function(self.previous,name))
        for name in ('fp_add','fp_sub','fp_mul','complete_rows','begin_done','before_root_broadcast','barrier_done'):
            self.assertEqual(self.p.function(self.kernel,name),self.p.function(self.p.text(self.old['kernel.csl']),name))

    def test_periodic_recursive_cap_checkpoints_without_forced_update1(self):
        state=self.p.function(self.fragment,'pilot_barrier_done')
        part=state[state.index('    if (s == 13) {'):state.index('    if (s == 20 or s == 21) {')]
        self.assertIn('if (pilot_status[5] % 16 == 0) { trigger |= 1; }',part)
        self.assertIn('if (eta <= PILOT_ONLINE_TOL) { trigger |= 2; }',part)
        self.assertIn('if (pilot_status[5] == PILOT_MAX_UPDATES) { trigger |= 4; }',part)
        self.assertIn('if (trigger != 0) { pilot_begin_checkpoint(trigger); }',part)
        self.assertIn('else { pilot_begin_precondition(false); }',part)
        self.assertNotIn('trigger |= 16',self.kernel);self.assertNotIn('pilot_status[5] == 1)',part)

    def test_beta_path_is_retained_and_reachable_without_checkpoint(self):
        state=self.p.function(self.fragment,'pilot_barrier_done')
        phase5=state[state.index('    if (s == 5) {'):state.index('    if (s == 6 or s == 7) {')]
        expected='pilot_p[j] = pilot_add(pilot_z[j], pilot_mul(beta, pilot_p[j]));'
        self.assertIn('if (pilot_restart)',phase5);self.assertIn('const beta: f32 = pilot_div(total, pilot_live[2]);',phase5)
        self.assertIn(expected,phase5);self.assertIn('pilot_reduce(6, pilot_sum(&pilot_p));',phase5)
        precondition=self.p.function(self.fragment,'pilot_begin_precondition')
        self.assertIn('pilot_restart = restart;',precondition);self.assertIn('pilot_reduce(4, pilot_sum(&pilot_z));',precondition)
        # Fixed policy witnesses: update1 with no recursive candidate takes beta; update16 checkpoints.
        trigger=lambda k,candidate:(1 if k%16==0 else 0)|(2 if candidate else 0)|(4 if k==200 else 0)
        self.assertEqual(trigger(1,False),0);self.assertEqual(trigger(16,False),1)
        self.assertEqual(trigger(7,True),2);self.assertEqual(trigger(200,False),4)
        self.assertIn('pilot_begin_precondition(true); return true;',state[state.index('    if (s == 28) {'):])

    def test_P2_policy_and_all_gates_unchanged(self):
        state=self.p.function(self.fragment,'pilot_barrier_done')
        for token in ('pilot_reduce(1, pilot_sum(&pilot_r))','pilot_reduce(7, pilot_sum(&pilot_p))',
            'pilot_reduce(12, pilot_sum(&pilot_r))','pilot_reduce(21, pilot_sum(&pilot_q))','pilot_reduce(23, pilot_sum(&pilot_v))'):
            self.assertIn(token,state)
        self.assertIn('const PILOT_ONLINE_TOL: f32 = 5.0e-7;',self.fragment)
        self.assertIn('const PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625;',self.fragment)
        self.assertIn('if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { pilot_finish(1);',state)

    def test_consecutive_epoch_bounds_cover_all_clean_paths(self):
        self.assertIn('const PILOT_MAX_UPDATES: u32 = 200;',self.fragment)
        self.assertIn('const PILOT_MAX_H: u32 = 400;',self.fragment)
        start=self.p.function(self.kernel,'start_operator');validate=self.p.function(self.kernel,'validate_input_matrix')
        self.assertIn('operator_lifecycle[0] >= 400',start);self.assertIn('run_config[0] > 400',start)
        self.assertIn('run_config[0] > 400',validate);self.assertIn('run_config[0] != operator_lifecycle[0] + 1',start)
        self.assertNotIn('operator_lifecycle[0] >= 3',start);self.assertNotIn('run_config[0] > 3',validate)
        for k in range(1,201):
            for checkpoints in range(1,k+1):
                self.assertLessEqual(k+checkpoints,400)
                self.assertLess(11*k+9*checkpoints+5,8192)
        self.assertLessEqual(0+1,400)

    def test_zero_rhs_branch_is_not_forced_into_nonzero_formulas(self):
        state=self.p.function(self.fragment,'pilot_barrier_done')
        self.assertIn('if (pilot_live[0] == 0.0) { pilot_status[15] = 1; }',state)
        self.assertIn('pilot_reduce(27, nonzero);',state)
        self.assertIn('pilot_begin_checkpoint(8); return true;',state)
        self.assertIn('if (pilot_status[15] != 0) { pilot_finish(4); return true; }',state)
        self.assertIn('if (pilot_status[5] == PILOT_MAX_UPDATES) { pilot_finish(2); return true; }',state)
        self.assertNotIn('pilot_status[5] == 0',self.p.function(self.fragment,'pilot_launch_h'))

    def test_terminal_reason_range_and_no_thirdH_early_success(self):
        self.assertNotIn('pilot_finish(5)',self.kernel);self.assertNotIn('if (epoch == 3)',self.fragment)
        self.assertIn('total < 1.0 or total > 4.0',self.p.function(self.fragment,'pilot_barrier_done'))
        self.assertEqual(set(re.findall(r'pilot_finish\((\d+)\)',self.fragment)),{'1','2','3','4'})
        self.assertIn('pilot_status[23] = 5;',self.p.function(self.fragment,'pilot_start'))
        self.assertEqual(self.kernel.count('sys_mod.unblock_cmd_stream();'),1)

    def test_snapshot_exports_and_terminal_q_fresh_residual_stay_available(self):
        for token in ('pilot_snapshots[j] = output_bits[j];','pilot_snapshots[6 + j] = output_bits[j];',
            'pilot_snapshots[3 + j] = @bitcast(u32, pilot_q[j]);','pilot_r[j] = pilot_neg(pilot_v[j]);'):
            self.assertIn(token,self.fragment)
        finish=self.p.function(self.fragment,'pilot_finish')
        self.assertIn('pilot_vectors[j] = @bitcast(u32, pilot_q[j]);',finish)
        self.assertIn('pilot_vectors[3 + j] = @bitcast(u32, pilot_r[j]);',finish)
        self.assertEqual(self.new['layout.csl'],self.old['layout.csl'])

    def test_no_remote_actions_or_candidate_freeze(self):
        raw=d.read(d.HERE/'derive.py').decode();tree=ast.parse(raw)
        modules={n.names[0].name for n in tree.body if isinstance(n,ast.Import)}
        self.assertFalse(modules&{'subprocess','paramiko','cerebras'})
        for token in ('SdkRuntime','subprocess.run','cslc','ssh.exe'):self.assertNotIn(token,raw)
        self.assertFalse((d.HERE/'candidate-v1').exists(),'Full candidate cannot precede parent review')

if __name__=='__main__':unittest.main(verbosity=2)
