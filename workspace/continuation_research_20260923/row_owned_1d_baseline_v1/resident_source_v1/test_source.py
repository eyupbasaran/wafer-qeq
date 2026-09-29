"""Bounded structural tests for source integration; no compiler, SDK or source cases."""
import ast
import re
import unittest
import derive as d

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.op,cls.old,cls.pilot,cls.new,cls.fragment,cls.unchanged,cls.diff=d.derivation()
        cls.kernel=d.text(cls.new['kernel.csl']);cls.old_kernel=d.text(cls.old['kernel.csl'])
        cls.f=d.text(cls.fragment);cls.original=d.text(d.read(d.PILOT/'solver_math.csl'))

    def test_frozen_parents_and_only_two_source_changes(self):
        self.assertEqual(len(self.new),1004)
        self.assertEqual({name for name in self.new if self.new[name]!=self.old[name]},{'kernel.csl','layout.csl'})
        for name in self.new:
            if name not in ('kernel.csl','layout.csl'):self.assertEqual(d.ident(self.new[name]),self.op['sources'][name])
        self.assertEqual(self.op['matrix_array_archive']['sha256'],'5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a')

    def test_exact_pilot_arithmetic_and_state_machine_preserved(self):
        names=set(re.findall(r'(?m)^(?:noinline )?fn (pilot_\w+)\(',self.original))
        self.assertEqual(names,set(re.findall(r'(?m)^(?:noinline )?fn (pilot_\w+)\(',self.f)))
        self.assertEqual(set(self.unchanged),names-d.TRANSPORT_FUNCTIONS)
        for name in self.unchanged:
            self.assertEqual(d.function(self.f,name),d.function(self.original,name))
        for name in ('pilot_barrier_done','pilot_reduce','pilot_finish','pilot_project','pilot_dot','pilot_add','pilot_mul','pilot_div','pilot_sqrt','pilot_begin_checkpoint'):
            self.assertIn(name,self.unchanged)
        self.assertEqual({n for n in names if d.function(self.f,n)!=d.function(self.original,n)},d.TRANSPORT_FUNCTIONS)

    def test_fullrow_neumaier_and_scalar_primitives_unchanged(self):
        for name in ('regular','checked','fp_add','fp_sub','fp_mul','abs','complete_rows','begin_done','external_completion'):
            self.assertEqual(d.function(self.kernel,name),d.function(self.old_kernel,name))
        self.assertIn('fp_add(sum, correction)',d.function(self.kernel,'complete_rows'))

    def test_pilot_callback_precedes_operator_state_checks(self):
        for name,hook in [('barrier_done','pilot_barrier_done()'),('before_root_broadcast','pilot_before_root_broadcast()')]:
            body=d.function(self.kernel,name)
            self.assertLess(body.index(hook),body.index('if (!active'))
        self.assertEqual(self.kernel.count('sys_mod.unblock_cmd_stream();'),1)
        self.assertIn('sys_mod.unblock_cmd_stream();',d.function(self.kernel,'pilot_barrier_done'))
        self.assertNotIn('unblock_cmd_stream',d.function(self.kernel,'barrier_done'))
        done=d.function(self.kernel,'barrier_done')
        self.assertLess(done.index('active = false;'),done.index('operator_lifecycle[1] += 1;'))
        self.assertLess(done.index('operator_lifecycle[1] += 1;'),done.index('pilot_h_done();'))

    def test_only_one_external_entry_and_three_internal_H_max(self):
        self.assertEqual(d.function(self.kernel,'start'),'fn start() void { pilot_start(); }')
        self.assertIn('pilot_status[3] >= PILOT_MAX_H',d.function(self.f,'pilot_launch_h'))
        self.assertIn('const PILOT_MAX_H: u32 = 3;',self.f)
        self.assertIn('if (epoch == 3) { pilot_finish(5); return; }',d.function(self.f,'pilot_h_done'))
        layout=d.text(self.new['layout.csl'])
        self.assertEqual(re.findall(r'@export_name\("([^"]+)", fn\(\)void\)',layout),['start'])
        self.assertNotIn('@export_symbol(start_operator)',self.kernel)

    def test_monotone_epoch_admission_and_percall_reset(self):
        start=d.function(self.kernel,'start_operator')
        for token in ('active or pilot_armed','operator_lifecycle[0] >= 3',
            'operator_lifecycle[0] != operator_lifecycle[1]','operator_lifecycle[2] != operator_lifecycle[1]',
            'run_config[0] != operator_lifecycle[0] + 1','operator_lifecycle[0] += 1;',
            'status[j] = 0','time_words[j] = 0','output_bits[j] = POISON','precheck_result[j] = 0.0'):
            self.assertIn(token,start)
        self.assertNotIn('operator_lifecycle[j] = 0',start)
        self.assertNotIn('pilot_status[j] = 0',start)
        self.assertIn('run_config[0] != operator_lifecycle[0]',d.function(self.kernel,'validate_input_matrix'))
        error=d.function(self.kernel,'error');self.assertIn('status[2] += 1',error);self.assertIn('operator_lifecycle[3] += 1',error)

    def test_epoch_consensus_and_fresh_gather_each_call(self):
        body=d.function(self.kernel,'barrier_done')
        self.assertIn('collective[0] != @as(f32, run_config[0])',body)
        self.assertEqual(body.count('collective[1] != @as(f32, OWNERS * run_config[0])'),2)
        self.assertIn('for (@range(u16, N)) |j| { global_q[j] = 0.0; }',body)
        self.assertIn('reduce_mod.allreduce(3000, &global_q, reduce_mod.TYPE_BINARY_OP.ADD)',body)
        self.assertLess(body.index('global_q[j] = 0.0;'),body.index('reduce_mod.allreduce(3000'))

    def test_result_mapping_and_transport_status_validation(self):
        launch=d.function(self.f,'pilot_launch_h');done=d.function(self.f,'pilot_h_done')
        self.assertIn('input_bits[j] = @bitcast(u32, if (mode == 0) pilot_p[j] else pilot_q[j]);',launch)
        self.assertIn('run_config[0] = pilot_status[3]; run_config[1] = 0;',launch)
        for token in ('operator_lifecycle[0] != epoch','operator_lifecycle[1] != epoch','operator_lifecycle[2] != epoch',
            'operator_lifecycle[3] != 0','status[8] != 1','status[10] != csr_rowptr[3]','status[15] != 1',
            'if (input_bits[j] != expected)','pilot_snapshots[j] = output_bits[j];',
            'pilot_snapshots[6 + j] = output_bits[j];','pilot_v[j] = pilot_inspect(@bitcast(f32, output_bits[j]));'):
            self.assertIn(token,done)
        self.assertNotIn('y_local_buf',self.f);self.assertNotIn('q_column_bits',self.f)

    def test_cold_state_and_snapshots_are_retained(self):
        start=d.function(self.f,'pilot_start')
        self.assertIn('const stale: bool = pilot_status[0] != 0;',start)
        self.assertIn('operator_lifecycle[j] != 0',start);self.assertIn('status[j] != 0',start)
        self.assertIn('pilot_status[23] = 4',start);self.assertIn('pilot_snapshots[j] = PILOT_POISON',start)
        self.assertIn('pilot_snapshots[3 + j] = @bitcast(u32, pilot_q[j]);',d.function(self.f,'pilot_begin_checkpoint'))
        self.assertEqual(self.kernel.count('timestamp.enable_tsc();'),1)

    def test_export_abi_and_no_routing_or_matrix_change(self):
        exported=set(re.findall(r'@export_symbol\([^,]+, "([^"]+)"\)',self.kernel))
        expected=set(self.op['abi'])|set(self.pilot['abi']['exports'])|{'operator_lifecycle'}
        self.assertEqual(exported,expected)
        layout=d.text(self.new['layout.csl'])
        self.assertEqual(set(re.findall(r'@export_name\("([^"]+)", \[\*\]\w+, true\)',layout)),expected)
        self.assertEqual(layout.count('@set_tile_code('),1000)
        self.assertEqual([line for line in layout.splitlines() if '@set_tile_code(' in line],
            [line for line in d.text(self.old['layout.csl']).splitlines() if '@set_tile_code(' in line])

    def test_boundaries_remain_probe_not_fullsolve(self):
        body=d.function(self.f,'pilot_barrier_done')
        self.assertIn('if (pilot_status[5] == 1) { trigger |= 16; }',body)
        self.assertNotIn('% 16',body)
        self.assertIn('if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL) { pilot_finish(1);',body)
        self.assertIn('pilot_reduce(7, pilot_sum(&pilot_p))',body)
        self.assertIn('pilot_reduce(12, pilot_sum(&pilot_r))',body)
        self.assertIn('pilot_reduce(21, pilot_sum(&pilot_q))',body)
        self.assertIn('pilot_reduce(23, pilot_sum(&pilot_v))',body)

    def test_no_compiler_runtime_or_candidate_generation(self):
        raw=d.read(d.HERE/'derive.py').decode();tree=ast.parse(raw)
        modules={n.names[0].name for n in tree.body if isinstance(n,ast.Import)}
        self.assertFalse(modules&{'subprocess','paramiko','cerebras'})
        for token in ('SdkRuntime','subprocess.run','cslc','ssh.exe'):self.assertNotIn(token,raw)
        self.assertFalse((d.HERE/'candidate-v1').exists(),'No candidate preparation before parent source review')
        self.assertEqual(identical:=sum(self.new[n]==self.old[n] for n in self.new),1002)

if __name__=='__main__':unittest.main(verbosity=2)
