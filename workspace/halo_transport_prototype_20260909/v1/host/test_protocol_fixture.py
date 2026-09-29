"""Focused local protocol rejection, liveness, and independent arithmetic tests."""
import unittest
import numpy as np
import protocol_fixture as p


class ProtocolTests(unittest.TestCase):
    def receiver(self):
        r=p.Receiver(0,3,[3,4,9],[1,1,3]);r.begin(1,[1,2,3],[4,5,6]);return r

    def good(self):
        return p.pack(1,[3,4],[0,0x80000000],[0x1e3ce508,0x60ad78ec])

    def test_exact_signed_zero_and_extremes(self):
        r=self.receiver();r.receive(1,self.good());r.receive(3,p.pack(1,[5],[0x7f7fffff],[1]))
        s,t=r.finish();np.testing.assert_array_equal(s,[1,2,3,0,0x80000000,0x7f7fffff])
        self.assertEqual(t[-1],1)  # Smallest subnormal transported, not arithmetic.

    def test_nan_bits_transport_only(self):
        r=self.receiver();r.receive(1,p.pack(1,[3,4],[0x7fc01234,0xffc0abcd],[0x7f800001,0xff800001]))
        r.receive(3,p.pack(1,[5],[0],[0]));s,t=r.finish()
        self.assertEqual(s[3],0x7fc01234);self.assertEqual(t[4],0xff800001)

    def test_wrong_epoch(self):
        with self.assertRaisesRegex(ValueError,'epoch'):self.receiver().receive(1,p.pack(2,[3],[1],[2]))

    def test_slot_local_or_oob(self):
        for slot in (0,2,6,65535):
            with self.subTest(slot=slot),self.assertRaisesRegex(ValueError,'slot outside'):
                self.receiver().receive(1,p.pack(1,[slot],[1],[2]))

    def test_duplicate_across_messages(self):
        r=self.receiver();r.receive(1,self.good())
        with self.assertRaisesRegex(ValueError,'duplicate'):r.receive(1,p.pack(1,[3],[1],[2]))

    def test_duplicate_within_message_atomic(self):
        r=self.receiver()
        with self.assertRaisesRegex(ValueError,'duplicate'):r.receive(1,p.pack(1,[3,3],[1,2],[3,4]))
        self.assertFalse(r.seen.any())

    def test_missing(self):
        r=self.receiver();r.receive(1,self.good())
        with self.assertRaisesRegex(ValueError,'missing'):r.finish()

    def test_truncated(self):
        for count in (0,1,2,4,5):
            with self.subTest(count=count),self.assertRaisesRegex(ValueError,'truncated'):
                self.receiver().receive(1,self.good()[:count])

    def test_tag_corruption(self):
        r=self.receiver();msg=self.good();msg[0]^=np.uint32(1<<16)
        with self.assertRaisesRegex(ValueError,'epoch'):r.receive(1,msg)
        self.assertFalse(r.seen.any())

    def test_wrong_source(self):
        with self.assertRaisesRegex(ValueError,'wrong source'):self.receiver().receive(3,self.good())

    def test_tx_reuse_and_immutable_snapshot(self):
        tx=p.TxBuffer();a=self.good();snapshot=tx.begin(a);a[1]=999
        self.assertNotEqual(snapshot[1],999)
        with self.assertRaises(ValueError):snapshot[1]=333
        with self.assertRaisesRegex(ValueError,'reuse'):tx.begin(a)
        tx.complete();tx.begin(a);tx.complete()
        with self.assertRaisesRegex(ValueError,'without pending'):tx.complete()

    def test_rx_reuse_and_epoch_monotonicity(self):
        r=self.receiver()
        with self.assertRaisesRegex(ValueError,'reuse'):r.begin(2,[1,2,3],[1,2,3])
        r.receive(1,self.good());r.receive(3,p.pack(1,[5],[1],[2]));r.finish()
        with self.assertRaisesRegex(ValueError,'nonincreasing'):r.begin(1,[1,2,3],[1,2,3])
        r.begin(2,[1,2,3],[1,2,3]);self.assertFalse(r.seen.any())

    def test_invalid_encoding(self):
        for epoch in (0,65536,-1,True):
            with self.subTest(epoch=epoch),self.assertRaises(ValueError):p.pack(epoch,[3],[1],[2])
        with self.assertRaises(ValueError):p.pack(1,[65536],[1],[2])
        with self.assertRaises(ValueError):p.pack(1,[3],[-1],[2])
        with self.assertRaises(ValueError):p.pack(1,[3],[1.5],[2])

    def test_toy_graph_symmetry_diagonal_dominance(self):
        a=p.toy_matrix().toarray()
        np.testing.assert_array_equal(a,a.T)
        self.assertTrue(np.all(np.diag(a)>np.sum(np.abs(a),axis=1)-np.diag(a)))
        self.assertTrue(a[0,9]>0 and a[2,8]>0)  # Cross-corner traffic in both directions.

    def test_repeated_use_single_halo_delivery(self):
        fixture=p.build_fixture();owner=fixture['owners'][0]
        self.assertEqual(owner['halo_columns'].count(3),1)
        slot=3+owner['halo_columns'].index(3)
        self.assertGreater(owner['csr_combined_slots'].count(slot),1)
        groups=fixture['owners'][1]['send_groups'];group=next(g for g in groups if g['destination_owner']==0)
        self.assertEqual(group['source_local_slots'].count(0),1)

    def test_three_epochs_dense_independent_reference(self):
        fixture=p.build_fixture();dense=p.toy_matrix().toarray()
        for e in fixture['epochs']:
            for rhs in ('s','t'):
                x=np.asarray(e[f'global_rhs_{rhs}_bits'],dtype=np.uint32).view(np.float32)
                independent=[]
                for i in range(12):
                    acc=np.float32(0)
                    for j in range(12):
                        if dense[i,j]!=0:acc=np.float32(acc+np.float32(dense[i,j]*x[j]))
                    independent.append(acc)
                got=np.concatenate([np.asarray(o[f'expected_spmv_{rhs}_fp32_bits'],dtype=np.uint32) for o in e['owners']])
                np.testing.assert_array_equal(got,np.asarray(independent,dtype=np.float32).view(np.uint32))
                ref=np.concatenate([o[f'expected_spmv_{rhs}_fp64'] for o in e['owners']])
                np.testing.assert_allclose(ref,dense.astype(np.float64)@x.astype(np.float64),rtol=2e-16,atol=1e-30)

    def test_compile_friendly_arrays_match(self):
        fixture=p.build_fixture()
        for owner in fixture['owners']:
            d=owner['device_arrays'];self.assertEqual(len(d['owned_bits']),18)
            self.assertEqual(len(d['expected_staged_bits']),72)
            self.assertEqual(sum(d['recv_count']),len(owner['halo_columns']))
            for group in owner['send_groups']:
                dst=group['destination_owner'];k=d['send_count'][dst]
                self.assertEqual(d['send_local_slot'][3*dst:3*dst+k],group['source_local_slots'])
                self.assertEqual(d['send_destination_slot'][3*dst:3*dst+k],group['destination_combined_slots'])


if __name__=='__main__':unittest.main(verbosity=2)
