import unittest
from memory_model import align4, data_ledger, factors, summarize, evaluate_record, validate_counts

P={'owner':0,'rows':3,'total_nnz':20,'halo_inputs':4,'source_peers':2,
   'outbound_deliveries':6,'outbound_peers':2}

class MemoryModelTests(unittest.TestCase):
    def test_alignment(self):
        self.assertEqual([align4(n) for n in (0,1,2,3,4,5,42)], [0,4,4,4,4,8,44])
        with self.assertRaises(ValueError): align4(-1)

    def test_factor_representations(self):
        self.assertEqual([factors(6,k) for k in ('jacobi','cholesky','dense_inverse')],[24,84,144])

    def test_known_complete_ledger(self):
        ledger=data_ledger(P)
        self.assertEqual(sum(ledger.values()),1032)
        self.assertEqual(ledger['paired_solver_vectors_b_x_r_z_p_ap_fresh_r'],168)
        self.assertEqual(ledger['owned_plus_halo_two_rhs_staging'],56)

    def test_history_increment(self):
        self.assertEqual(sum(data_ledger(P,history=True).values())-sum(data_ledger(P).values()),96)

    def test_peer_batched_metadata_and_staging(self):
        ledger=data_ledger(P,communication='peer_major')
        self.assertEqual(ledger['tx_rx_packet_staging'],72)
        self.assertEqual(ledger['send_peer_ids_u16'],4)
        self.assertEqual(ledger['send_peer_offsets_u32'],12)
        self.assertEqual(sum(ledger.values()),1072)

    def test_odd_index_array_alignment(self):
        ledger=data_ledger({**P,'total_nnz':21})
        self.assertEqual(ledger['matrix_u16_slot_indices_aligned'],44)
        self.assertEqual(sum(ledger.values())-sum(data_ledger(P).values()),8)

    def test_outbound_not_inbound(self):
        ledger=data_ledger({**P,'outbound_deliveries':100})
        self.assertEqual(ledger['owned_plus_halo_two_rhs_staging'],56)
        self.assertEqual(ledger['send_destination_owner_u16'],200)

    def test_real_joint_maximum_not_sum_of_maxima(self):
        result=summarize([{'owner':0,'data_bytes':10,'ledger':{'matrix':10,'halo':0}},
                          {'owner':1,'data_bytes':10,'ledger':{'matrix':0,'halo':10}}])
        self.assertEqual(result['maximum_data_bytes'],10)

    def test_nonnegative_remaining_is_not_fit(self):
        result=summarize([{'owner':0,'data_bytes':10,'ledger':{'data':10}}])
        self.assertEqual(result['data_fit_status'],'UNCOMPILED_REMAINING_BUDGET')

    def test_bytes_alone_reject(self):
        result=summarize([{'owner':0,'data_bytes':49156,'ledger':{'data':49156}}])
        self.assertEqual(result['data_fit_status'],'DATA_ALONE_REJECT')
        self.assertEqual(result['owners_data_alone_over_capacity'],1)

    def test_insufficient_capacity_and_u16_range(self):
        with self.assertRaises(ValueError): data_ledger(P,halo_capacity=3)
        with self.assertRaises(ValueError): data_ledger({**P,'halo_inputs':65535})
        with self.assertRaises(ValueError): data_ledger(P,communication='invented')
        with self.assertRaises(ValueError): data_ledger({**P,'total_nnz':20.5})
        with self.assertRaises(ValueError): data_ledger(P,halo_capacity=True)

    def test_failed_or_incomplete_counts_rejected(self):
        with self.assertRaises(ValueError): validate_counts({'status':'FAIL'})
        with self.assertRaises(ValueError): validate_counts({'schema':'exact-water3000-per-owner-counts-v1',
            'status':'PASS_COUNTS_ONLY','records':[]})

    def test_global_padding_is_explicit(self):
        rec={'name':'test','ordering':'identity','rows_per_owner':3,'owner_count':2,
             'global':{'max_row_nnz':445},'per_owner':[P,{**P,'owner':1,'total_nnz':22,'halo_inputs':8,'outbound_deliveries':4}]}
        result=evaluate_record(rec)
        cases=result['halo_contract_cases']
        specialized=next(c for c in cases if c['communication']=='source_major' and not c['history'] and c['allocation']=='owner_specialized')
        uniform=next(c for c in cases if c['communication']=='source_major' and not c['history'] and c['allocation']=='uniform_global_capacities')
        self.assertGreater(uniform['maximum_data_bytes'],specialized['maximum_data_bytes'])
        self.assertEqual(len({p['data_bytes'] for p in uniform['owners']}),1)
        self.assertEqual(result['current_backend']['partial_lower_bound_bytes'],42848)

if __name__=='__main__': unittest.main(verbosity=2)
