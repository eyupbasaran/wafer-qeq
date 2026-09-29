"""Synthetic saved-state tests; never execute the resident solver or SDK."""
import copy
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import audit as a

def reduce1000(v):
    assert v.shape==(1000,) and v.dtype==np.dtype('f4')
    rows=[]
    for y in range(25):
        value=v[40*y+39]
        for x in range(39):value=np.float32(value+v[40*y+x])
        rows.append(value)
    value=rows[-1]
    for y in range(24):value=np.float32(value+rows[y])
    return value

def fake_helper(name):
    if name=='native_reduce_model.py':return SimpleNamespace(native_reduce=reduce1000)
    if name=='protocol_adapter.py':return SimpleNamespace(check_protocol=lambda c:dict(status='SYNTHETIC_PROTOCOL_FOR_TEST_ONLY'))
    raise ValueError(name)

def fixture(error=0):
    h=sparse.eye(3000,dtype='f4',format='csr')*np.float32(2)
    chi=np.tile(np.asarray([-1,0,1],dtype='f4'),1000)
    B=np.full(3000,.5,dtype='f4');q=np.tile(np.asarray([.1,-.05,-.05],dtype='f4'),1000)
    s=np.zeros(12,dtype='f4');r=chi.copy()
    for _ in range(2):r=a.sub(r,np.float32(a.total(r)/np.float32(3000)))
    s[0]=np.float32(np.sqrt(a.total(a.mul(r,r))));s[1]=a.total(B)
    hq=a.add(a.mul(np.float32(2),q),np.float32(error));r=a.add(hq,chi)
    for field in (3,8):s[field]=np.float32(a.total(r)/np.float32(3000));r=a.sub(r,s[field])
    r=a.neg(r);s[4]=np.float32(np.sqrt(a.total(a.mul(r,r)))/s[0])
    s[5]=a.total(q);s[6]=a.total(np.abs(q));s[7]=np.float32(abs(s[5])/s[6])
    y=a.mul(B,r);s[9]=np.float32(a.total(y)/s[1]);z=a.sub(y,a.mul(B,s[9]));s[2]=a.total(a.mul(r,z));p=z.copy()
    for field in (10,11):s[field]=np.float32(a.total(p)/np.float32(3000));p=a.sub(p,s[field])
    hp=a.mul(np.float32(2),p)
    status=np.asarray([1,0,101,3,3,1,5,0,30,1,1,2,1,1,1,0,16,1,30,19,3,0,0,4],dtype='u4')
    capture=dict(pilot_input_bits=np.concatenate((chi.reshape(1000,3),B.reshape(1000,3)),axis=1).view('u4'),
        pilot_status=np.tile(status,(1000,1)),pilot_scalars=np.tile(s.view('u4'),(1000,1)),
        pilot_vectors=np.concatenate([v.reshape(1000,3) for v in (q,r,p,hp)],axis=1).view('u4'),
        pilot_snapshots=np.concatenate([v.reshape(1000,3) for v in (np.zeros(3000,dtype='f4'),q,hq)],axis=1).view('u4'),
        pilot_time=np.zeros((1000,6),dtype='u2'))
    return capture,h,chi,B

class Tests(unittest.TestCase):
    def setUp(self):
        self.mock=patch.object(a,'helper',side_effect=fake_helper);self.mock.start()
        self.args=fixture()
    def tearDown(self):self.mock.stop()

    def test_valid_conditional_replay(self):
        result=a.audit(*self.args)
        self.assertEqual(result['status'],'PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY')
        self.assertTrue(result['checkpoint_gradient_and_restart_bitwise'])
        for name in ('native_execution_proven','performance_claimed','native_division_accuracy_certified',
            'native_sqrt_accuracy_certified','initial_update_independently_replayed','charge_projection_bitwise_replayed',
            'initial_Hp_independently_audited','all_floating_operations_independently_replayed','H_products_arithmetic_replayed'):
            self.assertIs(result[name],False)
        self.assertEqual(len(result['products']),2)

    def test_wrong_fresh_residual_or_restart_rejected(self):
        for offset in (3,6):
            args=copy.deepcopy(self.args);args[0]['pilot_vectors'][0,offset]^=np.uint32(1)
            with self.assertRaisesRegex(ValueError,'bitwise'):a.audit(*args)

    def test_changed_raw_hq_rejected(self):
        args=copy.deepcopy(self.args);args[0]['pilot_snapshots'][0,6]=np.float32(2).view('u4')
        with self.assertRaisesRegex(ValueError,'Fresh r'):a.audit(*args)

    def test_all_three_lanes_and_l3_offsets(self):
        for field,index in (('pilot_input_bits',5),('pilot_vectors',5),('pilot_vectors',8),('pilot_snapshots',8)):
            args=copy.deepcopy(self.args);args[0][field][1,index]=np.float32(2).view('u4')
            with self.subTest(field=field,index=index),self.assertRaises(ValueError):a.audit(*args)

    def test_wrong_geometry_abi_or_counters(self):
        for index,value in ((3,2),(6,1),(8,29),(10,0),(19,18),(23,3)):
            args=copy.deepcopy(self.args);args[0]['pilot_status'][:,index]=value
            with self.assertRaises(ValueError):a.audit(*args)
        args=copy.deepcopy(self.args);args[0]['pilot_snapshots']=np.zeros((1000,8),dtype='u4')
        with self.assertRaises(ValueError):a.audit(*args)

    def test_consensus_and_nonfinite_fail(self):
        for field,word in (('pilot_scalars',np.uint32(0x7f800000)),('pilot_snapshots',np.uint32(1))):
            args=copy.deepcopy(self.args);args[0][field][0,0]=word
            with self.assertRaises(ValueError):a.audit(*args)

    def test_descriptive_product_metrics_are_not_acceptance(self):
        args=fixture(error=8)
        result=a.audit(*args)
        self.assertGreater(result['products'][0]['product_max_absolute_error'],7.9)
        self.assertTrue(result['products'][0]['descriptive_only'])
        self.assertFalse(result['products'][0]['numerical_acceptance_certified'])
        self.assertFalse(result['native_execution_proven'])

    def test_unobserved_initial_states_not_mislabelled_as_replayed(self):
        args=copy.deepcopy(self.args)
        args[0]['pilot_snapshots'][:,:6]=np.full((1000,6),7,dtype='f4').view('u4')
        result=a.audit(*args)
        self.assertFalse(result['initial_update_independently_replayed'])
        self.assertFalse(result['charge_projection_bitwise_replayed'])
        self.assertFalse(result['initial_Hp_independently_audited'])

    def test_native_protocol_is_a_required_independent_gate(self):
        def broken(name):
            if name=='protocol_adapter.py':return SimpleNamespace(check_protocol=lambda c: (_ for _ in ()).throw(ValueError('native protocol')))
            return fake_helper(name)
        with patch.object(a,'helper',side_effect=broken),self.assertRaisesRegex(ValueError,'native protocol'):a.audit(*self.args)

    def test_unfilled_snapshot_poison_fails_even_if_finite(self):
        for offset in range(9):
            args=copy.deepcopy(self.args);args[0]['pilot_snapshots'][0,offset]=np.uint32(0xdeadbeef)
            with self.subTest(offset=offset),self.assertRaisesRegex(ValueError,'snapshot words overwritten'):a.audit(*args)

    def test_local_three_lane_leftfold_is_explicit(self):
        v=np.zeros(3000,dtype='f4');v[:3]=[1e8,-1e8,1]
        self.assertEqual(a.total(v),np.float32(1))
        self.assertNotEqual(np.float32(v[0]+np.float32(v[1]+v[2])),a.total(v))

    def test_actual_pinned_reduction_helper_on_synthetic_inputs(self):
        self.mock.stop()
        try:
            actual=a.helper('native_reduce_model.py')
            self.assertEqual((actual.WIDTH,actual.HEIGHT),(40,25))
            for phase in (0,1,2):
                values=np.asarray([((i+phase)%17-8)*.125 for i in range(1000)],dtype='f4')
                a.same(np.asarray(actual.native_reduce(values)),np.asarray(reduce1000(values)),'Actual helper synthetic association')
            protocol=a.helper('protocol_adapter.py')
            abi=protocol.capture_abi();self.assertEqual(len(abi),28)
            self.assertEqual(abi['pilot_snapshots'],(9,'u4'))
            self.assertEqual(abi['pilot_vectors'],(12,'u4'))
            with self.assertRaisesRegex(ValueError,'Closed complete'):protocol.check_protocol(self.args[0])
        finally:self.mock.start()

if __name__=='__main__':unittest.main()
