"""Independent dense-graph and 2-D transfer-layout checks of saved fixture bytes.

No imports of the host fixture generator or an SDK/runtime package.
"""
from pathlib import Path
import hashlib
import io
import json
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'evidence-v1/toy-fixture.json'
FIXTURE_SHA='39eea19f09521fd0a6125caac5ffbe560b88a5ac7eb51a7efc4b5e2b2e58e1a2'


def read_fixture():
    wire=FIXTURE.read_bytes()
    if hashlib.sha256(wire).hexdigest()!=FIXTURE_SHA:
        raise ValueError('Fixture changed')
    return json.loads(wire)


def independent_dense():
    pairs=((0,3),(1,3),(2,4),(0,9),(1,10),(2,11),(3,6),(4,7),(5,8),
           (6,9),(7,10),(8,11),(0,6),(1,7),(2,8),(0,1),(3,4),(6,7),(9,10))
    weights=(.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375)
    a=np.zeros((12,12),dtype=np.float32)
    for (i,j),weight in zip(pairs,weights):a[i,j]=a[j,i]=weight
    for i in range(12):a[i,i]=1+sum(float(v) for v in a[i])
    return a


def independent_expected(fixture):
    a=independent_dense()
    # Owner id is x+2*y. Each owner-local row remains consecutive globally.
    global_bits=np.zeros((3,12,2),dtype=np.uint32)
    for owner in fixture['owners']:
        index=owner['owner']
        global_bits[:,index*3:(index+1)*3,:]=np.asarray(owner['device_arrays']['owned_bits'],dtype=np.uint32).reshape(3,3,2)
    expected=np.full((4,3,12,2),0xdeadbeef,dtype=np.uint32)
    halos=[]
    for owner in range(4):
        owned=list(range(3*owner,3*owner+3))
        used={j for i in owned for j in range(12) if a[i,j]!=0}
        halo=sorted(used-set(owned));halos.append(halo)
        expected[owner,:,:3+len(halo),:]=global_bits[:,owned+halo,:]
    return a,global_bits,halos,expected


class DeviceFixtureAbiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=read_fixture()
        cls.a,cls.bits,cls.halos,cls.expected=independent_expected(cls.fixture)

    def test_owner_xy_transfer_order(self):
        # SDK row-major rectangles pack each PE's contiguous length, x then y.
        owner_words=np.asarray([o['device_arrays']['owned_bits'] for o in self.fixture['owners']],dtype=np.uint32)
        packed=owner_words.reshape(2,2,18).ravel(order='C')
        for y in range(2):
            for x in range(2):
                owner=x+2*y;entry=self.fixture['owners'][owner]
                self.assertEqual(entry['owner'],owner)
                self.assertEqual(entry['coordinates_xy'],[x,y])
                np.testing.assert_array_equal(packed[18*owner:18*(owner+1)],entry['device_arrays']['owned_bits'])

    def test_all_h2d_inputs_exact_u32_and_metadata(self):
        lengths={'config':1,'send_count':4,'send_local_slot':12,'send_destination_slot':12,
                 'recv_count':4,'expected_source':12,'owned_bits':18}
        for owner in self.fixture['owners']:
            oid=owner['owner'];d=owner['device_arrays']
            for key,length in lengths.items():
                self.assertEqual(len(d[key]),length)
                self.assertTrue(all(type(x)is int and 0<=x<2**32 for x in d[key]))
            self.assertEqual(d['config'],[len(self.halos[oid])])
            expected_source=[0xffffffff]*3+[g//3 for g in self.halos[oid]]
            expected_source += [0xffffffff]*(12-len(expected_source))
            self.assertEqual(d['expected_source'],expected_source)
            for source in range(4):
                self.assertEqual(d['recv_count'][source],sum(g//3==source for g in self.halos[oid]))
            for destination in range(4):
                eligible=[g for g in self.halos[destination] if g//3==oid]
                self.assertEqual(d['send_count'][destination],len(eligible))
                slots=[g%3 for g in eligible]
                targets=[3+self.halos[destination].index(g) for g in eligible]
                self.assertEqual(d['send_local_slot'][3*destination:3*destination+len(eligible)],slots)
                self.assertEqual(d['send_destination_slot'][3*destination:3*destination+len(eligible)],targets)

    def test_expected_staging_from_dense_gather(self):
        for owner in self.fixture['owners']:
            oid=owner['owner']
            np.testing.assert_array_equal(owner['device_arrays']['expected_staged_bits'],self.expected[oid].ravel())
        for e in self.fixture['epochs']:
            index=e['epoch']-1
            np.testing.assert_array_equal(e['global_rhs_s_bits'],self.bits[index,:,0])
            np.testing.assert_array_equal(e['global_rhs_t_bits'],self.bits[index,:,1])

    def test_every_saved_packet_against_dense_subscriptions(self):
        for e in self.fixture['epochs']:
            epoch=e['epoch'];seen=set()
            for packet in e['packets']:
                source=packet['source_owner'];destination=packet['destination_owner']
                data=np.asarray(packet['words'],dtype=np.uint32).reshape(-1,3)
                for tag,s,t in data:
                    self.assertEqual(int(tag)>>16,epoch)
                    slot=int(tag)&65535;self.assertGreaterEqual(slot,3)
                    word=self.halos[destination][slot-3]
                    self.assertEqual(word//3,source)
                    self.assertNotIn((destination,slot),seen);seen.add((destination,slot))
                    np.testing.assert_array_equal([s,t],self.bits[epoch-1,word])
            self.assertEqual(len(seen),sum(map(len,self.halos)))

    def test_saved_csr_against_independent_dense(self):
        for owner in self.fixture['owners']:
            oid=owner['owner'];columns=list(range(3*oid,3*oid+3))+self.halos[oid]
            values=np.asarray(owner['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
            for row in range(3):
                reconstructed=np.zeros(12,dtype=np.float32)
                for k in range(owner['csr_rowptr'][row],owner['csr_rowptr'][row+1]):
                    reconstructed[columns[owner['csr_combined_slots'][k]]]=values[k]
                np.testing.assert_array_equal(reconstructed,self.a[3*oid+row])


def main():
    output=HERE/'abi-recheck-v1';output.mkdir(exist_ok=False)
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(DeviceFixtureAbiTests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (output/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    record={'status':'PASS_INDEPENDENT_FIXTURE_ABI' if result.wasSuccessful() else 'FAIL',
            'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
            'fixture_sha256':hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Saved fixture and dense12row graph; no fixture generator import, SDK, remote, or sparse-water operation.'}
    if record['fixture_sha256']!=FIXTURE_SHA:record['status']='FAIL'
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));return 0 if record['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
