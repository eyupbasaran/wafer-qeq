"""Source-only and small offline transfer tests; no compiler/SDK or scientific solve."""
import copy
import re
import sys
import unittest
sys.dont_write_bytecode=True
import numpy as np
import derive as d
import model as m


def function(text,name):
    start=text.index('fn '+name+'(');brace=text.index('{',start);level=1;end=brace+1
    while level:
        if text[end]=='{':level+=1
        elif text[end]=='}':level-=1
        end+=1
    return text[start:end]


class Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta,cls.old,cls.new,cls.diff,cls.finish=d.derive()
        cls.a=cls.old['kernel.csl'].decode().replace('\r\n','\n');cls.b=cls.new['kernel.csl'].decode()

    def test_only_kernel_and_no_complete_candidate(self):
        self.assertEqual({n for n in self.old if self.old[n]!=self.new[n]},{'kernel.csl'})
        self.assertEqual(self.old['layout.csl'],self.new['layout.csl'])
        self.assertFalse((d.HERE/'candidate-v1').exists())

    def test_exact_solver_and_arithmetic_preserved(self):
        marker='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN'
        self.assertEqual(self.a.split(marker)[1],self.b.split(marker)[1])
        for name in ('complete_rows','fp_add','fp_mul','fp_sub','validate_input_matrix','begin_done',
                     'before_root_broadcast','start_operator'):
            self.assertEqual(function(self.a,name),function(self.b,name),name)
        self.assertEqual(self.a.count('timestamp.get_timestamp'),self.b.count('timestamp.get_timestamp'))
        self.assertEqual(self.b.count('sys_mod.unblock_cmd_stream();'),1)

    def test_preserved_seed_validation_and_completion_body(self):
        begin=self.a.index('        for (@range(u16, N)) |j| { global_q[j] = 0.0; }')
        end=self.a.index('        reduce_mod.allreduce(3000',begin)
        self.assertIn(self.a[begin:end],self.b)
        self.assertNotIn('allreduce(3000',self.b)
        self.assertIn('status[8] += 1;',self.finish)
        self.assertIn('if (status[2] == 0) { complete_rows(); }',self.finish)
        self.assertIn('begin_done();',self.finish)
        self.assertEqual(self.b.count('finish_gather();'),1)

    def test_explicit_resource_separation_and_phase_guards(self):
        fragment=self.b.split('// EXACT-COPY-GATHER-PROTOTYPE-BEGIN',1)[1].split('// EXACT-COPY-GATHER-PROTOTYPE-END',1)[0]
        self.assertEqual(set(map(int,re.findall(r'@get_color\((\d+)\)',fragment))),{0,1,2,3,4,5,6,8})
        self.assertEqual(set(map(int,re.findall(r'@get_input_queue\((\d+)\)',fragment))),{2,4,5,6})
        self.assertEqual(set(map(int,re.findall(r'@get_output_queue\((\d+)\)',fragment))),{2,3,4,5})
        self.assertEqual(set(map(int,re.findall(r'@get_local_task_id\((\d+)\)',fragment))),{14,15,16})
        self.assertIn('!exchange_send_retired or !exchange_recv_retired',fragment)
        self.assertIn('exchange_completed_epochs != operator_lifecycle[1]',fragment)
        self.assertNotIn('mem4d',fragment);self.assertNotIn('get_xdsr',fragment)
        self.assertNotIn('@zeros([N]',fragment);self.assertNotIn('exchange_dummy',fragment)

    def test_all_eight_explicit_mov_helpers_and_routes(self):
        fragment=self.b.split('// EXACT-COPY-GATHER-PROTOTYPE-BEGIN',1)[1].split('// EXACT-COPY-GATHER-PROTOTYPE-END',1)[0]
        self.assertEqual(fragment.count('@mov32('),8)
        self.assertEqual(fragment.count('@initialize_queue('),8)
        self.assertEqual(fragment.count('@bind_local_task('),3)
        self.assertEqual(fragment.count('.extent = 3,'),4)
        self.assertEqual(fragment.count('.extent = 120,'),4)
        self.assertIn('exchange_stage_index < 39',fragment)
        self.assertIn('exchange_stage_index < 24',fragment)
        self.assertIn('exchange_row_stages != 39',fragment)
        self.assertIn('exchange_column_stages != 24',fragment)

    def test_transfer_model_and_source_coordinate_anchors(self):
        for expression in ('3 * (40 * py + px - k)','3 * (40 * py + px + k)',
                           '3 * (40 * py + px - k - 1)','3 * (40 * py + px + k + 1)',
                           '120 * (py - k)','120 * (py + k)','120 * (py - k - 1)','120 * (py + k + 1)'):
            self.assertIn(expression,self.b)
        self.assertEqual(m.request(40,25,41,1,0,True,0),((41,42),123,3))
        self.assertEqual(m.request(40,25,42,1,0,False,0),((41,42),123,3))
        self.assertEqual(m.request(40,25,41,2,0,True,0),((41,81),120,120))
        self.assertEqual(m.request(40,25,81,2,0,False,0),((41,81),120,120))


class Offline(unittest.TestCase):
    def test_both_retirement_orders_and_duplicate_rejection(self):
        for order in ((True,False),(False,True)):
            r=m.Retirement();self.assertFalse(r.retire(order[0]));self.assertTrue(r.retire(order[1]))
            with self.assertRaises(ValueError):r.retire(order[0])
            r=m.Retirement();r.retire(order[0])
            with self.assertRaises(ValueError):r.retire(order[0])

    def test_boundary_noops_and_all_directed_matching_descriptors(self):
        for w,h in ((2,2),(3,4),(40,25)):
            for axis,limit in ((1,w-1),(2,h-1)):
                for k in range(limit):
                    sends={};recvs={}
                    for owner in range(w*h):
                        for state in (0,1):
                            for send,out in ((True,sends),(False,recvs)):
                                value=m.request(w,h,owner,axis,k,send,state)
                                if value:
                                    edge,base,length=value;self.assertNotIn(edge,out);out[edge]=(base,length)
                                    self.assertGreaterEqual(base,0);self.assertLessEqual(base+length,3*w*h)
                    self.assertEqual(sends,recvs)
        self.assertIsNone(m.request(40,25,0,1,0,False,0))
        self.assertIsNone(m.request(40,25,999,2,0,True,0))

    def test_small_asynchronous_repeated_epochs_and_signed_zero(self):
        overlap=False
        for policy in ('fifo_send_first','fifo_recv_first','random_17','random_43'):
            sim=m.Simulation(4,3,policy)
            for epoch in (1,2):
                values=m.inputs(4,3,epoch);self.assertTrue(np.any(values==0x80000000));self.assertTrue(np.any(values==0))
                result=sim.run_epoch(values,epoch)
                self.assertTrue(result['all_owner_bits_equal']);self.assertTrue(result['all_owner_tags_equal'])
                self.assertEqual(result['payload_words'],36*11)
                overlap|=result['row_and_column_overlap_observed']
        self.assertTrue(overlap)

    def test_wrong_epoch_rejected(self):
        sim=m.Simulation(2,2,'random_17')
        with self.assertRaisesRegex(ValueError,'Sequential'):sim.run_epoch(m.inputs(2,2,2),2)


if __name__=='__main__':unittest.main(verbosity=2)
