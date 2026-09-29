"""Standalone exact-copy source tests; no SDK, compiler, or scientific cases."""
from pathlib import Path
import re
import sys
import unittest
sys.dont_write_bytecode=True
import prepare as p


def function(text,name):
    a=text.index('fn '+name+'(');b=text.index('{',a);level=1;i=b+1
    while level:
        if text[i]=='{':level+=1
        elif text[i]=='}':level-=1
        i+=1
    return text[a:i]


class Standalone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.old,cls.new,cls.diff,cls.engine_diff=p.derive()
        cls.a=cls.old['kernel.csl'].decode().replace('\r\n','\n');cls.b=cls.new['kernel.csl'].decode()

    def test_exact_complete_source_parent_and_single_file_change(self):
        self.assertEqual(len(self.old),1004)
        self.assertEqual({n for n in self.old if self.old[n]!=self.new[n]},{'kernel.csl'})
        self.assertEqual(self.old['layout.csl'],self.new['layout.csl'])
        self.assertEqual(len([n for n in self.old if n.startswith('matrix/')]),1000)

    def test_identical_all_input_matrix_numeric_and_timing_functions(self):
        for name in ('error','regular','checked','fp_add','fp_sub','fp_mul','abs','validate_input_matrix',
                     'complete_rows','begin_done','before_root_broadcast','external_completion','start'):
            self.assertEqual(function(self.a,name),function(self.b,name),name)
        self.assertEqual(self.a.count('timestamp.'),self.b.count('timestamp.'))
        self.assertEqual(self.b.count('sys_mod.unblock_cmd_stream();'),1)

    def test_identical_exports_and_scalar_collective_configuration(self):
        self.assertEqual(self.a.split('var values_ptr:',1)[1],self.b.split('var values_ptr:',1)[1])
        a=self.a.split('const reduce_mod =',1)[1].split('fn start()',1)[0]
        b=self.b.split('const reduce_mod =',1)[1].split('fn start()',1)[0]
        self.assertEqual(a,b)
        self.assertNotIn('pilot_',self.b);self.assertNotIn('operator_lifecycle',self.b)

    def test_original_seed_and_gather_validation_are_exact(self):
        a=self.a.index('        for (@range(u16, N)) |j| { global_q[j] = 0.0; }')
        b=self.a.index('        reduce_mod.allreduce(3000',a)
        self.assertIn(self.a[a:b],self.b)
        a=self.a.index('    if (phase == GATHER) {\n');b=self.a.index('    if (phase == DONE)',a)
        body=self.a[a:b][len('    if (phase == GATHER) {\n'):-len('        return;\n    }\n')]
        body=''.join(line[4:] for line in body.splitlines(True))
        self.assertEqual(function(self.b,'finish_gather'),'fn finish_gather() void {\n'+body+'}')
        self.assertNotIn('allreduce(3000',self.b)

    def test_single_epoch_transport_adaptation_only(self):
        engine=self.b.split('// EXACT-COPY-GATHER-PROTOTYPE-BEGIN',1)[1].split('// EXACT-COPY-GATHER-PROTOTYPE-END',1)[0]
        self.assertEqual(engine.count('exchange_completed_epochs != 0 or run_config[0] != 1'),2)
        self.assertIn('exchange_completed_epochs += 1;',engine)
        self.assertEqual(engine.count('@mov32('),8)
        self.assertEqual(engine.count('@bind_local_task('),3)
        self.assertIn('!exchange_send_retired or !exchange_recv_retired',engine)
        self.assertNotIn('sys_mod.unblock',engine)

    def test_no_hidden_expected_product_and_no_fullsolve(self):
        self.assertNotIn(p.Q55_SHA,self.b)
        self.assertNotIn('8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60',self.b)
        self.assertNotIn('PILOT_',self.b)
        self.assertEqual(self.parent['epoch'],1);self.assertEqual(self.parent['external_starts_max'],1)

    def test_source_model_gates_remain_existing_and_qualified_only_locally(self):
        review,_=p.gate()
        self.assertFalse(review['compiled_fit_proven'])
        self.assertFalse(review['native_execution'])
        self.assertFalse(review['sdk_resource_reservations_qualified'])

    def test_future_frozen_candidate_or_safe_absence(self):
        target=p.HERE/'candidate-v1'
        if target.exists():
            result=p.check_candidate(target)
            self.assertEqual(result['unchanged_source_files'],1003)
            self.assertEqual(result['changed_sources'],['kernel.csl'])
        else:self.assertFalse(target.exists())


if __name__=='__main__':unittest.main(verbosity=2)
