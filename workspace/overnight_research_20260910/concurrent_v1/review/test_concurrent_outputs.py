"""Independent CPU-only negative controls for concurrent readback validation."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import types
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORKSPACE=ROOT.parents[1]
OLD=WORKSPACE/'halo_transport_prototype_20260909/paired_spmv_v1'
FIXTURE=OLD/'host/evidence-v1/spmv-fixture.json'
OLD_REVIEW=OLD/'review/test_actual_spmv_outputs.py'
DRIVER=ROOT/'simulator_driver.py'
OUTPUT=None

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

numerical=module(OLD_REVIEW,'existing_independent_exact_reference')
driver=module(DRIVER,'reviewed_concurrent_driver')
# Independently enumerated for this fixed owner graph; does not call edge_phase.
PHASES=(((0,1),(0,3),(2,1),(2,3)),
        ((1,0),(1,2),(3,0),(3,2)),((0,2),),((2,0),))

def independent_raw(fixture):
    raw=numerical.independent_outputs(fixture)
    phase=np.zeros((4,3,4,6),dtype=np.uint32)
    arrival=np.full((4,3,4,2,9),0xdeadbeef,dtype=np.uint32)
    sources=np.full((4,3,4,2),0xffffffff,dtype=np.uint32)
    for epoch_index,epoch in enumerate(fixture['epochs']):
        packets={(p['source_owner'],p['destination_owner']):p['words'] for p in epoch['packets']}
        for p,edges in enumerate(PHASES):
            for owner in range(4):
                sent=[d for s,d in edges if s==owner]
                received=[s for s,d in edges if d==owner]
                sm=sum(1<<d for d in sent)
                rm=sum(1<<s for s in received)
                role=1 if sent else 2 if received else 0
                phase[owner,epoch_index,p]=[role,sm,rm,sm,rm,len(received)]
                for index,source in enumerate(received):
                    words=packets[source,owner]
                    sources[owner,epoch_index,p,index]=source
                    arrival[owner,epoch_index,p,index,:len(words)]=words
    raw['phase_history']=phase.reshape(4,72)
    raw['arrival_history']=arrival.reshape(4,216)
    raw['arrival_source']=sources.reshape(4,24)
    return raw


class ConcurrentOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads(FIXTURE.read_bytes())
        cls.raw=independent_raw(cls.fixture)

    def fresh(self):return {k:v.copy() for k,v in self.raw.items()}

    def assert_rejected(self,raw):
        result=driver.validate(self.fixture,raw)
        self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')
        return result

    def test_all_independent_outputs_pass(self):
        result=driver.validate(self.fixture,self.raw)
        self.assertEqual(result['status'],'PASS_TINY_CONCURRENT_PAIRED_SPMV',result)
        self.assertEqual(len(driver.validate_concurrent(self.fixture,self.raw)),145)

    def test_explicit_schedule_covers_exact_peer_batches(self):
        scheduled=[edge for phase in PHASES for edge in phase]
        actual=[(p['source_owner'],p['destination_owner']) for p in self.fixture['epochs'][0]['packets']]
        self.assertEqual(len(scheduled),10)
        self.assertEqual(sorted(scheduled),sorted(actual))
        for phase,edges in enumerate(PHASES):
            self.assertFalse({s for s,d in edges}&{d for s,d in edges})
            for source,destination in edges:
                self.assertEqual(driver.edge_phase(source,destination),phase)

    def test_every_two_source_arrival_can_reverse_independently(self):
        # Twelve independent sink/epoch cases; source ordering is not imposed.
        for epoch in range(3):
            for owner,phase in ((1,0),(3,0),(0,1),(2,1)):
                with self.subTest(owner=owner,epoch=epoch,phase=phase):
                    raw=self.fresh()
                    packets=raw['arrival_history'].reshape(4,3,4,2,9)
                    sources=raw['arrival_source'].reshape(4,3,4,2)
                    packets[owner,epoch,phase]=packets[owner,epoch,phase,::-1].copy()
                    sources[owner,epoch,phase]=sources[owner,epoch,phase,::-1].copy()
                    self.assertEqual(driver.validate(self.fixture,raw)['status'],'PASS_TINY_CONCURRENT_PAIRED_SPMV')

    def test_each_phase_role_mask_or_completion_word_corruption_fails(self):
        for field in range(6):
            raw=self.fresh()
            raw['phase_history'].reshape(4,3,4,6)[1,0,0,field]^=1
            result=self.assert_rejected(raw)
            self.assertFalse(result['checks']['phase_roles_masks_and_completion'])

    def test_duplicate_wrong_and_missing_live_source_fail(self):
        for value in (0,1,0xffffffff):
            raw=self.fresh()
            raw['arrival_source'].reshape(4,3,4,2)[1,0,0,1]=value
            self.assert_rejected(raw)

    def test_wrong_source_payload_tag_and_data_fail_without_changing_legacy_outputs(self):
        for word in (0,1,2):
            raw=self.fresh()
            raw['arrival_history'].reshape(4,3,4,2,9)[1,0,0,0,word]^=1
            result=self.assert_rejected(raw)
            self.assertTrue(result['checks']['direct_global_gather_all_bits'])
            self.assertTrue(result['checks']['all_receive_buffers'])

    def test_swapped_source_labels_without_swapped_payloads_fail(self):
        raw=self.fresh()
        sources=raw['arrival_source'].reshape(4,3,4,2)
        sources[1,0,0]=sources[1,0,0,::-1].copy()
        result=self.assert_rejected(raw)
        self.assertTrue(result['checks']['arrival_source_set_o1_e0_p0'])

    def test_unused_arrival_payload_or_source_sentinel_corruption_fails(self):
        # Owner0 is a source inphase0: both arrival slots must stay poisoned.
        for name in ('arrival_history','arrival_source'):
            raw=self.fresh()
            raw[name].flat[0]^=1
            self.assert_rejected(raw)

    def test_synthetic_short_packet_tail_corruption_fails_host_validator(self):
        # Additional in-memory host-validator control: shorten source0's packet
        # (the real fixture separately contains a six-word source1->0 packet).
        fixture=copy.deepcopy(self.fixture)
        packet=next(p for p in fixture['epochs'][0]['packets']
                    if p['source_owner']==0 and p['destination_owner']==1)
        packet['words']=packet['words'][:6]
        raw=self.fresh()
        arrival=raw['arrival_history'].reshape(4,3,4,2,9)
        arrival[1,0,0,0,6:]=0xdeadbeef
        self.assertTrue(all(driver.validate_concurrent(fixture,raw).values()))
        arrival[1,0,0,0,8]^=1
        checks=driver.validate_concurrent(fixture,raw)
        self.assertFalse(checks['arrival_payload_o1_e0_p0_s0'])

    def test_real_six_word_packet_tail_is_preserved_and_corruption_fails(self):
        packet=next(p for p in self.fixture['epochs'][0]['packets']
                    if p['source_owner']==1 and p['destination_owner']==0)
        self.assertEqual(len(packet['words']),6)
        self.assertEqual(sum(o['device_arrays']['config'][0] for o in self.fixture['owners']),29)
        for epoch in range(3):
            raw=self.fresh()
            arrival=raw['arrival_history'].reshape(4,3,4,2,9)
            np.testing.assert_array_equal(arrival[0,epoch,1,0,6:],np.full(3,0xdeadbeef,dtype=np.uint32))
            arrival[0,epoch,1,0,8]^=1
            result=self.assert_rejected(raw)
            self.assertFalse(result['checks'][f'arrival_payload_o0_e{epoch}_p1_s0'])

    def test_signed_type_wrong_width_and_shape_are_rejected(self):
        for name in ('phase_history','arrival_history','arrival_source'):
            for mutation in ('signed','wide','shape'):
                raw=self.fresh()
                if mutation=='signed':raw[name]=raw[name].view(np.int32)
                elif mutation=='wide':raw[name]=raw[name].astype(np.uint64)
                else:raw[name]=raw[name].ravel()
                with self.subTest(name=name,mutation=mutation):
                    with self.assertRaisesRegex(ValueError,'Concurrent readback shape/dtype'):
                        driver.validate(self.fixture,raw)

    def test_noop_concurrent_readback_is_rejected(self):
        raw=self.fresh()
        for name in ('phase_history','arrival_history','arrival_source'):
            raw[name][:]=0xa5a5a5a5
        self.assert_rejected(raw)

    def test_actual_d2h_extension_is_not_uploaded_and_corruption_is_captured(self):
        test=self
        class FakeRuntime:
            latest=None
            def __init__(self,*args,**kwargs):
                self.stops=0;FakeRuntime.latest=self
                test.assertEqual(len(args),1);test.assertEqual(kwargs,{})
            def load(self):pass
            def run(self):pass
            def get_id(self,name):return name
            def memcpy_h2d(self,name,wire,x,y,w,h,length,**kwargs):
                test.assertIn(name,driver.H2D)
                test.assertNotIn(name,('phase_history','arrival_history','arrival_source'))
            def launch(self,name,**kwargs):test.assertEqual(name,'start')
            def memcpy_d2h(self,wire,name,x,y,w,h,length,**kwargs):
                test.assertTrue(np.all(wire.view(np.uint32)==0xa5a5a5a5))
                test.assertEqual((x,y,w,h,length),(0,0,2,2,test.raw[name].shape[1]))
                wire[:]=numerical.col_wire(test.raw[name])
                if name=='arrival_source':wire[1]^=1
            def stop(self):self.stops+=1
        loader=lambda:(FakeRuntime,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='column'))
        output=OUTPUT/'corrupt-readback';output.mkdir()
        raw=driver.run_session(Path('fake-build'),self.fixture,output,sdk_loader=loader)
        self.assertEqual(FakeRuntime.latest.stops,1)
        self.assert_rejected(raw)
        with np.load(output/'raw.npz',allow_pickle=False) as captured:
            self.assertEqual(set(captured.files),set(driver.D2H))
            np.testing.assert_array_equal(captured['arrival_source'],raw['arrival_source'])


def main():
    global OUTPUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();OUTPUT=args.output;OUTPUT.mkdir(exist_ok=False)
    before=hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ConcurrentOutputTests))
    after=hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    record={'status':'PASS_INDEPENDENT_CONCURRENT_OUTPUT_TESTS' if result.wasSuccessful() and before==after else 'FAIL',
            'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
            'driver_sha256_before':before,'driver_sha256_after':after,
            'fixture_sha256':hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
            'review_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Local test doubles and independent fixed phase table. No SDK or remote operation.'}
    with (OUTPUT/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
    with (OUTPUT/'tests.txt').open('x',encoding='utf8') as handle:handle.write(stream.getvalue())
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1

if __name__=='__main__':raise SystemExit(main())
