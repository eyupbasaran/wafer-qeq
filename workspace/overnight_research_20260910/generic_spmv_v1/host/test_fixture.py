"""Generic ABI packing, reciprocal send/receive and bounded host receive tests."""
from pathlib import Path
import hashlib
import io
import json
import unittest
import numpy as np
import build_fixture as b

HERE=Path(__file__).resolve().parent
PATH=HERE/'evidence-v1/fixture.json'
FROZEN='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766'


def unpack(values):
    result=[]
    for word in values:result.extend((word&65535,word>>16))
    return result


def packet(fixture,source,group):
    a=fixture['owners'][source]['device_arrays'];begin,end=a['send_group_ptr'][group:group+2]
    words=np.full(9,b.POISON,dtype=np.uint32)
    for entry,index in enumerate(range(begin,end)):
        encoded=a['send_entry'][index];local=encoded&65535;slot=encoded>>16
        words[3*entry:3*entry+3]=[(1<<16)|slot,a['owned_bits'][2*local],a['owned_bits'][2*local+1]]
    return words


class Receiver:
    def __init__(self,fixture,owner):
        self.owner=owner;self.a=fixture['owners'][owner]['device_arrays']
        _,self.h,_,_,self.i=self.a['config'];self.sources=unpack(self.a['recv_group_owner_packed'])[:self.i]
        self.starts=unpack(self.a['recv_group_start_packed'])[:self.i+1]
        self.seen=set();self.slots=set();self.phase_physical=[0]*12
        self.staged=np.full((3+fixture['capacities']['H_MAX'],2),b.POISON,dtype=np.uint32)
        self.staged[:3]=np.asarray(self.a['owned_bits'],dtype=np.uint32).reshape(3,2)

    def receive(self,phase,words):
        require=b.require;words=np.asarray(words)
        require(words.shape==(9,) and words.dtype==np.uint32,'fixed9u32')
        self.phase_physical[phase]+=1
        tag=int(words[0]);slot=tag&65535
        require(tag>>16==1 and 3<=slot<3+self.h,'firsttag')
        index=int(np.searchsorted(self.starts,slot-3,side='right')-1)
        require(0<=index<self.i and slot==3+self.starts[index],'intervalfirstslot')
        source=self.sources[index];count=self.starts[index+1]-self.starts[index]
        require(b.phase(source,self.owner)==phase,'wrongphase')
        require(index not in self.seen,'duplicatepeer')
        require(1<=count<=3 and np.all(words[3*count:]==b.POISON),'lengthortail')
        for entry in range(count):
            require(int(words[3*entry])==((1<<16)|(slot+entry)),'orderedintervaltags')
            require(slot+entry not in self.slots,'duplicateslot')
        for entry in range(count):
            self.staged[slot+entry]=words[3*entry+1:3*entry+3];self.slots.add(slot+entry)
        self.seen.add(index)

    def finish(self):
        b.require(self.phase_physical==self.a['recv_phase_batches'],'physicalphasecounts')
        b.require(len(self.seen)==self.i and len(self.slots)==self.h,'incompletegroupsorslots')
        return self.staged.ravel()


class GenericTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if hashlib.sha256(PATH.read_bytes()).hexdigest()!=FROZEN:raise ValueError('frozenfixture')
        cls.f=json.loads(PATH.read_bytes());cls.transfers=[]
        for owner in cls.f['owners']:
            a=owner['device_arrays'];peers=unpack(a['send_peer_packed'])[:a['config'][2]]
            for index,dest in enumerate(peers):cls.transfers.append((b.phase(owner['owner'],dest),owner['owner'],dest,index))

    def test_pack16_exact_ranges_and_odd_padding(self):
        self.assertEqual(b.pack16([1,2,65534],3),[0x00020001,0xfffffffe])
        self.assertEqual(unpack(b.pack16([],5)),[65535]*6)
        for values in ([-1],[65536],[1.0],[True]):
            with self.assertRaises(ValueError):b.pack16(values,1)
        with self.assertRaises(ValueError):b.pack16([1,2],1)

    def test_global_capacities_and_exact_array_lengths(self):
        for owner in self.f['owners']:
            arrays=owner['device_arrays']
            self.assertEqual(set(arrays),set(self.f['h2d_extents']))
            for name,extent in self.f['h2d_extents'].items():
                self.assertEqual(len(arrays[name]),extent)
                self.assertTrue(all(type(x)is int and 0<=x<=0xffffffff for x in arrays[name]))

    def test_all_padding_and_packed_csr_slots(self):
        for owner in self.f['owners']:
            a=owner['device_arrays'];n,h,o,d,i=a['config']
            for name,active in [('csr_slot_packed',n),('send_peer_packed',o),('recv_group_owner_packed',i),('recv_group_start_packed',i+1)]:
                self.assertTrue(all(x==65535 for x in unpack(a[name])[active:]))
            self.assertEqual(unpack(a['csr_slot_packed'])[:n],owner['csr_combined_slots'])
            self.assertEqual(a['csr_value_bits'][:n],owner['csr_values_fp32_bits'])
            self.assertTrue(all(x==0 for x in a['csr_value_bits'][n:]))
            self.assertTrue(all(x==0 for x in a['send_group_ptr'][o+1:]))
            self.assertTrue(all(x==0xffffffff for x in a['send_entry'][d:]))
            self.assertEqual(unpack(a['recv_group_start_packed'])[i],h)

    def test_receive_intervals_and_reciprocal_groups(self):
        total=0
        for phase,source,dest,group in self.transfers:
            a=self.f['owners'][source]['device_arrays'];target=self.f['owners'][dest]
            start,end=a['send_group_ptr'][group:group+2];entries=a['send_entry'][start:end]
            self.assertTrue(1<=len(entries)<=3)
            local=[e&65535 for e in entries];slots=[e>>16 for e in entries]
            self.assertEqual(local,sorted(set(local)));self.assertEqual(slots,list(range(slots[0],slots[0]+len(slots))))
            globals_needed=[target['halo_columns'][s-3] for s in slots]
            self.assertEqual(globals_needed,[3*source+j for j in local])
            total+=len(entries)
        self.assertEqual(len(self.transfers),1228);self.assertEqual(total,2887)

    def test_host_reversed_arrival_gathers_all64_owners(self):
        receivers=[Receiver(self.f,p) for p in range(64)]
        for phase in range(12):
            for q,source,dest,group in reversed(self.transfers):
                if q==phase:receivers[dest].receive(q,packet(self.f,source,group))
        for owner,receiver in enumerate(receivers):
            np.testing.assert_array_equal(receiver.finish(),self.f['expected_staged_bits'][owner])

    def test_no_local_source_sink_overlap_and_coverage_all12phases(self):
        for phase in range(12):
            senders={s for q,s,d,g in self.transfers if q==phase};sinks={d for q,s,d,g in self.transfers if q==phase}
            self.assertTrue(senders);self.assertTrue(sinks);self.assertFalse(senders&sinks)
        self.assertEqual([sum(q==p for q,s,d,g in self.transfers) for p in range(12)], [324,324,141,141,79,79,34,34,21,21,15,15])

    def test_bad_first_tag_middle_interval_and_duplicates(self):
        q,s,d,g=next(row for row in self.transfers if self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]+1]-self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]]>=2)
        good=packet(self.f,s,g)
        for first in (b.POISON,0,(1<<16)|2,int(good[0])+1):
            corrupt=good.copy();corrupt[0]=first
            with self.assertRaises(ValueError):Receiver(self.f,d).receive(q,corrupt)
        receiver=Receiver(self.f,d);receiver.receive(q,good)
        with self.assertRaisesRegex(ValueError,'duplicatepeer'):receiver.receive(q,good)

    def test_wrong_phase_changed_tail_and_nonconsecutive_tags(self):
        q,s,d,g=next(row for row in self.transfers if self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]+1]-self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]]==1)
        good=packet(self.f,s,g)
        with self.assertRaisesRegex(ValueError,'wrongphase'):Receiver(self.f,d).receive((q+1)%12,good)
        corrupt=good.copy();corrupt[3]=123
        with self.assertRaisesRegex(ValueError,'tail'):Receiver(self.f,d).receive(q,corrupt)
        q,s,d,g=next(row for row in self.transfers if self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]+1]-self.f['owners'][row[1]]['device_arrays']['send_group_ptr'][row[3]]>=2)
        corrupt=packet(self.f,s,g);corrupt[3]=corrupt[0]
        with self.assertRaisesRegex(ValueError,'orderedinterval'):Receiver(self.f,d).receive(q,corrupt)

    def test_missing_group_cannot_finish(self):
        receiver=Receiver(self.f,0)
        with self.assertRaises(ValueError):receiver.finish()

    def test_reference_shapes_domain_and_pair_counts(self):
        r=self.f['spmv_reference']
        for name in b.FIELDS:
            bits=np.asarray(r['expected_bits'][name],dtype=np.uint32);self.assertEqual(bits.shape,(64,6))
            value=bits.view(np.float32).astype(np.float64);reference=np.asarray(r['fp64_reference'][name]);bound=np.asarray(r['absolute_error_bound'][name])
            self.assertTrue(np.isfinite(value).all());self.assertTrue(np.all(np.abs(value-reference)<=bound))
        counts=np.asarray(r['counts']);self.assertEqual(counts.shape,(64,3));self.assertEqual(counts[:,2].sum(),7180)
        np.testing.assert_array_equal(counts[:,0]+counts[:,1],counts[:,2])


def main():
    out=HERE/'tests-v1';out.mkdir(exist_ok=False)
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(GenericTests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (out/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    f=json.loads(PATH.read_bytes())
    explicit=4*(sum(f['h2d_extents'].values())+sum(v[0] for v in f['d2h_spec'].values()))+72
    record={'status':'PASS_GENERIC_HOST_TESTS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'fixture_sha256':b.sha(PATH),'script_sha256':b.sha(Path(__file__)),
        'uniform_input_output_arrays_plus_txrx_bytes':explicit,
        'memory_caveat':'Only explicitlynamedH2D+D2Harraysandtwo9wordpacketbuffers; extra scratch/control,code,library,stackunqualified.',
        'scope':'Hostpacking/interval/reciprocity/receivechecks only; no newsolver orremote execution.'}
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
