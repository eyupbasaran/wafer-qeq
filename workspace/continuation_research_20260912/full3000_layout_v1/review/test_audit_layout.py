"""Synthetic-only structural and ledger tests; no actual matrix access."""
import copy
from collections import Counter
import unittest
import numpy as np
import audit_layout as a


def toy():
    indices=[];indptr=[0]
    for row in range(12):
        cols=[row]+([11] if row==0 else [0] if row==5 else [])
        indices.extend(sorted(cols));indptr.append(len(indices))
    return np.asarray(indptr,np.int32),np.asarray(indices,np.int32),np.ones(len(indices),np.float32)


def ownership(width,height):
    destination,cycles,fixed=a.expected_ownership(width,height)
    phases=[[],[],[]]
    for cycle in cycles:
        if len(cycle)==1:continue
        for i,source in enumerate(cycle):
            phase=2 if len(cycle)%2 and i==len(cycle)-1 else i%2
            phases[phase].append([source,destination[source]])
    return dict(width=width,height=height,words_per_owner=3,destination=destination,cycles=cycles,
        phases=phases,fixed_points=fixed,tag=dict(epoch_bits=16,kind_bits=6,owner_bits=10),
        schedule_metrics=dict(cycle_length_histogram={str(k):v for k,v in sorted(Counter(map(len,cycles)).items())},
            phase_packets=list(map(len,phases)),remote_packets=width*height-len(fixed),application_words_per_packet=4,
            application_words=4*(width*height-len(fixed)),fixed_point_count=len(fixed)))


class StructuralTests(unittest.TestCase):
    def test_independent_rectangular_counts(self):
        arrays,caps=a.reconstruct_counts(12,4,3,*toy())
        self.assertEqual(arrays['block_nnz'].tolist(),[[3,1,0,1],[1,2,2,0],[0,0,1,3]])
        self.assertEqual(caps,dict(nnz=3,nonempty_rows=3,nonempty_cols=3,max_nnz_per_col=1))
        self.assertEqual(arrays['row_nnz'][0,3].tolist(),[1,0,0,0])
        self.assertEqual(arrays['col_nnz'][0,3].tolist(),[0,0,1])
        self.assertEqual(int(arrays['block_nnz'].sum()),14)

    def test_csr_duplicates_unsorted_and_pointer_rejected(self):
        ptr,idx,values=toy();idx=idx.copy();idx[1]=idx[0]
        with self.assertRaises(ValueError):a.reconstruct_counts(12,4,3,ptr,idx,values)
        ptr,idx,values=toy();idx=idx.copy();idx[:2]=idx[:2][::-1]
        with self.assertRaises(ValueError):a.reconstruct_counts(12,4,3,ptr,idx,values)
        ptr,idx,values=toy();ptr=ptr.copy();ptr[-1]-=1
        with self.assertRaises(ValueError):a.reconstruct_counts(12,4,3,ptr,idx,values)
        with self.assertRaises(ValueError):a.reconstruct_counts(12,4,3,*toy()[:2],toy()[2].astype('f8'))

    def test_zero_entry_is_structurally_preserved(self):
        ptr,idx,values=toy();values[0]=0
        counts,_=a.reconstruct_counts(12,4,3,ptr,idx,values)
        self.assertEqual(int(counts['block_nnz'].sum()),14)

    def test_owner_coverage_and_canonical_cycles(self):
        raw=ownership(40,25);metrics=a.check_ownership(raw,40,25)
        self.assertEqual(metrics['phase_packets'],[496,496,4])
        self.assertEqual(metrics['remote_packets'],996)
        self.assertEqual(raw['fixed_points'],[0,333,666,999])
        self.assertEqual(raw['destination'][1],40)
        self.assertEqual(raw['destination'][25],1)
        self.assertEqual(raw['destination'][40],601)

    def test_missing_reversed_overlap_and_wrong_tag_fail(self):
        raw=ownership(40,25);raw['phases'][0].pop()
        with self.assertRaises(ValueError):a.check_ownership(raw,40,25)
        raw=ownership(40,25);raw['phases'][0][0].reverse()
        with self.assertRaises(ValueError):a.check_ownership(raw,40,25)
        raw=ownership(40,25);raw['phases'][0].append(raw['phases'][1].pop(0))
        with self.assertRaises(ValueError):a.check_ownership(raw,40,25)
        raw=ownership(40,25);raw['tag']=dict(epoch_bits=16,kind_bits=8,owner_bits=8)
        with self.assertRaises(ValueError):a.check_ownership(raw,40,25)
        raw=ownership(40,25);raw['cycles']=raw['cycles'][1:]
        with self.assertRaises(ValueError):a.check_ownership(raw,40,25)

    def test_aligned_arrays_and_uniform_padding(self):
        self.assertEqual(a.stock_bytes(1,1,1,aligned=False),110)
        self.assertEqual(a.stock_bytes(1,1,1),128)
        arrays,caps=a.reconstruct_counts(12,4,3,*toy())
        memory=a.memory_counts(arrays,caps)
        self.assertEqual(memory['uniform_matrix_entry_slots'],36)
        self.assertEqual(memory['stored_matrix_entries'],14)
        self.assertEqual(memory['padded_matrix_entry_slots'],22)
        self.assertEqual(memory['stock_aligned_plus_counts_and_row_scratch_bytes'],a.stock_bytes(3,3,3)+12+16)
        self.assertGreaterEqual(memory['stock_aligned_uniform_bytes'],memory['per_pe_specialized_stock_max_bytes'])

    def test_occupancy_and_source_diagonal_contract(self):
        ptr,idx,data=toy();a.source_value_contract(ptr,idx,data,12)
        counts,_=a.reconstruct_counts(12,4,3,ptr,idx,data)
        self.assertEqual(a.occupancy_counts(counts)['entries'],dict(min=0,max=3,attaining_max_yx=[[0,0],[2,3]]))
        data[0]=0
        with self.assertRaises(ValueError):a.source_value_contract(ptr,idx,data,12)
        data[0]=-1
        with self.assertRaises(ValueError):a.source_value_contract(ptr,idx,data,12)


if __name__=='__main__':unittest.main()
