import unittest
import hashlib
import json
from pathlib import Path
import numpy as np
from schedule import Schedule, Simulation, need, packet_header, check_header, dependency_dag, topological_summary


def values(s,rhs,epoch):
    a=np.arange(s.n*rhs,dtype='u4').reshape(s.n,rhs)+np.uint32(0x3f000000+epoch*997)
    a[0]=0x80000000; a[-1]=0
    return a


class Tests(unittest.TestCase):
    def test_header_bits_reject_stale_wrong_row_width_count(self):
        value=packet_header(65535,24,120,2)
        self.assertEqual(value.dtype,np.dtype('u4'))
        check_header(value,65535,24,120,2)
        for args in ((65534,24,120,2),(65535,23,120,2),(65535,24,119,2),(65535,24,120,1)):
            with self.assertRaises(ValueError):check_header(value,*args)
        with self.assertRaises(ValueError):packet_header(0,24,120,2)

    def exercise(self,d,w,h):
        s=Schedule(d,w,h)
        self.assertTrue(dependency_dag(s)['acyclic'])
        for rhs in (1,2):
            for order in (False,True):
                sim=Simulation(s,rhs)
                for epoch in (1,2):
                    r=sim.run(values(s,rhs,epoch),epoch,order)
                    self.assertTrue(r['all_demanded_bits_equal'])
                    self.assertEqual(r['finished'],w*h)
                    self.assertTrue(r['local_stage_skew'])
        return s

    def test_dense_saturates_and_pays_headers(self):
        s=self.exercise(np.ones((6,18),dtype=bool),3,2)
        c=s.census(2)
        self.assertEqual(c['payload_words'],c['exact_allgather_payload_words'])
        self.assertGreater(c['total_link_words'],c['exact_allgather_payload_words'])
        self.assertEqual(c['vertical_union_fraction_mean'],1)

    def test_empty_remote_edges_skip_reciprocally(self):
        s=self.exercise(np.zeros((6,18),dtype=bool),2,3)
        c=s.census(1)
        self.assertEqual(c['vertical_messages'],0)
        self.assertEqual(c['max_exchange_bytes'],max(r['proposed_exchange_bytes'] for r in c['per_pe']))

    def test_asymmetric_gaps_and_remote_corners(self):
        d=np.zeros((9,27),dtype=bool)
        d[8,[0,1,5,7,8]]=True; d[0,[24,26]]=True
        d[4,[0,5,8,23,26]]=True; d[7,[10,11,12]]=True
        s=self.exercise(d,3,3)
        self.assertLess(s.census(1)['payload_ratio'],1)

    def test_fixed_random_demand(self):
        d=np.random.Generator(np.random.PCG64(19)).random((12,36))<.18
        self.exercise(d,4,3)

    def test_bad_forward_mask_fails(self):
        d=np.zeros((6,18),dtype=bool); d[4,0]=True
        s=Schedule(d,2,3)
        self.assertTrue((s.actions[2,0]&0x8000).any())
        s.actions[2,0][:]=0
        with self.assertRaisesRegex(ValueError,'Forward subset'):
            Simulation(s,1).run(values(s,1,1),1)

    def test_bad_descriptor_order_fails(self):
        s=Schedule(np.ones((6,18),dtype=bool),2,3)
        old=s.request
        def altered(owner,axis,k,send,state):
            r=old(owner,axis,k,send,state)
            if r and owner==0 and axis==1 and send:
                return r[0],r[1],r[2][::-1]
            return r
        s.request=altered
        with self.assertRaises(ValueError):Simulation(s,1).run(values(s,1,1),1)

    def test_epoch_reset_rejects_skip(self):
        s=Schedule(np.ones((4,12),dtype=bool),2,2)
        with self.assertRaisesRegex(ValueError,'Sequential reset'):
            Simulation(s,1).run(values(s,1,1),2)

    def test_dependency_cycle_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Acyclic'):
            topological_summary({0:{1},1:{2},2:{0}})
        with self.assertRaisesRegex(ValueError,'Acyclic'):
            topological_summary({0:{0}})
        self.assertEqual(topological_summary({0:{1},1:{2},2:set()})['abstract_longest_message_dependency_chain'],3)

    def test_storage_counts_all_buffers_and_metadata(self):
        s=Schedule(np.ones((6,18),dtype=bool),2,3)
        for rhs in (1,2):
            for r in s.census(rhs)['per_pe']:
                self.assertEqual(r['transient']['two_tx_two_rx_packets'],16*(1+rhs*r['max_packet_entries']))
                self.assertEqual(r['persistent']['receive_scatter_forward_actions_u16'],2*r['action_entries'])
                self.assertEqual(r['proposed_exchange_bytes'],sum(r['persistent'].values())+sum(r['transient'].values()))


if __name__=='__main__':
    here=Path(__file__).resolve().parent
    print(json.dumps({'tested_source_sha256':{n:hashlib.sha256((here/n).read_bytes()).hexdigest()
        for n in ('schedule.py','test_schedule.py')}}),flush=True)
    unittest.main()
