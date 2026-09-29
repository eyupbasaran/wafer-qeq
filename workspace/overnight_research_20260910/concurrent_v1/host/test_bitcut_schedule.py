"""Deterministic bitcut ownership/receive/arrival ABI tests; host only."""
import copy
import io
import itertools
import json
from pathlib import Path
import unittest
import numpy as np
import bitcut_schedule as b
import device_contract as d

HERE=Path(__file__).resolve().parent


class BitcutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads(b.SOURCE.read_bytes());cls.phases=b.schedule_for(cls.fixture)
        cls.p0=[e for e in cls.phases[0]['edges'] if e['destination']==1]

    def receiver(self,epoch=1,phase=0,owner=1):
        return b.AnyOrderReceiver(owner,epoch,phase,self.fixture)

    def test_all_small_nonpower2_owner_counts(self):
        for n in (2,3,4,5,7,9,17,33,65):
            phases=[[] for _ in range(2*(n-1).bit_length())]
            for s in range(n):
                for target in range(n):
                    if s==target:continue
                    phase=b.phase_of(s,target);phases[phase].append((s,target))
                    bit=phase//2;self.assertEqual((s>>bit)&1,phase%2)
                    self.assertNotEqual((s>>bit)&1,(target>>bit)&1)
                    self.assertEqual(s%2**bit,target%2**bit)
            self.assertEqual(sum(map(len,phases)),n*(n-1))
            for pairs in phases:self.assertFalse({s for s,_ in pairs}&{t for _,t in pairs})

    def test_toy_exact_phase_edge_sets(self):
        want=[{(0,1),(0,3),(2,1),(2,3)}, {(1,0),(1,2),(3,0),(3,2)}, {(0,2)}, {(2,0)}]
        for phase,expected in zip(self.phases,want):
            self.assertEqual({(e['source'],e['destination']) for e in phase['edges']},expected)
        self.assertEqual([p['maximum_per_owner_batch_count'] for p in self.phases],[2,2,1,1])

    def test_all_valid_receiver_local_arrival_permutations(self):
        result=b.validate_all_toy_arrival_orders(self.fixture,self.phases)
        self.assertEqual(result['receiver_order_cases'],60)
        self.assertEqual(result['batches_in_parser_cases'],54)

    def test_two_sender_arrival_orders_have_identical_results(self):
        outputs=[]
        for order in itertools.permutations(self.p0):
            receiver=self.receiver()
            for edge in order:receiver.receive(b.packet_buffer(1,edge,self.fixture))
            outputs.append(receiver.finish())
        self.assertEqual(len(outputs),2);self.assertEqual(outputs[0],outputs[1])

    def test_bad_first_tag_guard(self):
        good=b.packet_buffer(1,self.p0[0],self.fixture)
        for badtag in (0,b.POISON,(1<<16)|2,(1<<16)|65535,(2<<16)|3):
            with self.subTest(tag=badtag):
                packet=good.copy();packet[0]=badtag;r=self.receiver()
                with self.assertRaises(ValueError):r.receive(packet)
                self.assertFalse(r.source_seen);self.assertFalse(r.slot_seen)

    def test_wrong_phase_sender(self):
        edge=next(e for e in self.phases[1]['edges'] if e['destination']==0)
        with self.assertRaisesRegex(ValueError,'phase'):
            self.receiver(owner=0).receive(b.packet_buffer(1,edge,self.fixture))

    def test_duplicate_source_and_missing_sources(self):
        r=self.receiver();packet=b.packet_buffer(1,self.p0[0],self.fixture);r.receive(packet)
        with self.assertRaisesRegex(ValueError,'duplicate source'):r.receive(packet)
        with self.assertRaisesRegex(ValueError,'missing source'):r.finish()

    def test_mixed_source_tag_transaction_rejection(self):
        edge=max(self.p0,key=lambda e:e['entry_count']);packet=b.packet_buffer(1,edge,self.fixture)
        other=next(e for e in self.p0 if e['source']!=edge['source'])
        packet[3]=(1<<16)|other['destination_combined_slots'][0];r=self.receiver()
        with self.assertRaisesRegex(ValueError,'mixed-source'):r.receive(packet)
        self.assertFalse(r.source_seen);self.assertFalse(r.slot_seen)

    def test_duplicate_slot_and_stale_later_tag(self):
        edge=max(self.p0,key=lambda e:e['entry_count'])
        for mode in ('duplicate','epoch'):
            packet=b.packet_buffer(1,edge,self.fixture)
            packet[3]=packet[0] if mode=='duplicate' else packet[3]^(1<<16)
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.receiver().receive(packet)

    def test_missing_payload_and_changed_poison_tail(self):
        short=min(self.p0,key=lambda e:e['entry_count'])
        packet=b.packet_buffer(1,short,self.fixture)
        if short['entry_count']<3:
            packet[short['entry_count']*3]=123
            with self.assertRaisesRegex(ValueError,'tail'):self.receiver().receive(packet)
        packet=b.packet_buffer(1,self.p0[0],self.fixture);packet[0]=b.POISON
        with self.assertRaises(ValueError):self.receiver().receive(packet)
        with self.assertRaisesRegex(ValueError,'9u32'):self.receiver().receive(packet[:6])

    def test_full_fp32_bits_survive_any_order(self):
        for epoch in range(1,4):
            r=self.receiver(epoch=epoch)
            for edge in reversed(self.p0):r.receive(b.packet_buffer(epoch,edge,self.fixture))
            received=r.finish()
            for slot,pair in received.items():
                global_word=self.fixture['owners'][1]['halo_columns'][slot-3]
                self.assertEqual(pair,tuple(self.fixture['epochs'][epoch-1][k][global_word] for k in ('global_rhs_s_bits','global_rhs_t_bits')))

    def test_phase_history_abi_masks_and_padding(self):
        contract=d.derive_contract(self.fixture)
        self.assertEqual(len(contract['expected_phase_history']),4)
        self.assertTrue(all(len(x)==72 for x in contract['expected_phase_history']))
        for owner in range(4):
            reshaped=np.array(contract['expected_phase_history'][owner]).reshape(3,4,6)
            for epoch in range(3):
                for phase in range(4):
                    role,send,receive,done,seen,count=reshaped[epoch,phase]
                    self.assertFalse(send and receive);self.assertEqual(send,done);self.assertEqual(receive,seen)
                    self.assertEqual(role,1 if send else (2 if receive else 0))
                    self.assertEqual(count,int(receive).bit_count())
                    expected=contract['expected_arrival_sets'][owner][epoch][phase]
                    self.assertEqual(len(expected),count)
                    self.assertEqual({e['source_owner'] for e in expected},{i for i in range(4) if receive&(1<<i)})

    def test_base_fixture_and_numerical_references_unchanged(self):
        generated=b.build_fixture();generated.pop('communication_schedule');generated.pop('concurrency_source_fixture_sha256')
        self.assertEqual(generated,self.fixture)
        self.assertEqual(b.sha(b.SOURCE),b.SOURCE_SHA)

    def test_saved_water_conservation_against_per_owner_peer_counts(self):
        saved=json.loads((HERE/'evidence-v1/result.json').read_bytes())['water_phase_loads']
        counts=json.loads((b.COUNTS_DIR/'counts.json').read_bytes())
        byname={r['name']:r for r in counts['records']}
        for record in saved['records']:
            per=byname[record['name']]['per_owner']
            self.assertEqual(record['directed_peer_batches'],sum(p['outbound_peers'] for p in per))
            self.assertEqual(sum(p['peer_batches'] for p in record['phases']),record['directed_peer_batches'])
            self.assertEqual(sum(p['paired_scalar_entries'] for p in record['phases']),sum(p['halo_inputs'] for p in per))
            self.assertEqual(record['bitcut_phases'],20)


def main():
    out=HERE/'tests-v1';out.mkdir(exist_ok=False)
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(BitcutTests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (out/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    record={'status':'PASS_HOST_BITCUT_TESTS' if result.wasSuccessful() else 'FAIL',
        'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
        'fixture_sha256':b.sha(b.SOURCE),'script_sha256':b.sha(Path(__file__)),
        'scope':'Local schedule/parser/ABI/savedcount tests only; no remote, simulator or numerical solve.'}
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
