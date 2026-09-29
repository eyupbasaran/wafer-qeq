"""Synthetic-only unit tests; never loads a project matrix."""
import unittest
import numpy as np
from layout_model import ownership, encode_tag, count_blocks, validate_csr, stock_bytes, summarize


class LayoutTests(unittest.TestCase):
    def test_rectangular_lane_coverage(self):
        for w,h in [(1,1),(2,3),(3,2),(7,5),(8,8),(40,25)]:
            m=ownership(w,h)
            source=np.arange(w*h*3).reshape(w*h,3)
            original=source.copy(); target=np.full_like(source,-1)
            for k in m['fixed_points']: target[k]=source[k]
            edges=[]
            for phase in m['phases']:
                endpoints=[v for edge in phase for v in edge]
                self.assertEqual(len(endpoints),len(set(endpoints)))
                for s,d in phase: target[d]=source[s]; edges.append(s)
            self.assertEqual(sorted(edges+m['fixed_points']),list(range(w*h)))
            for y in range(h):
                for x in range(w):
                    self.assertEqual(target[y*w+x].tolist(),[3*(h*x+y)+j for j in range(3)])
            self.assertTrue(np.array_equal(source,original))

    def test_fixed_40x25(self):
        m=ownership(40,25)
        self.assertEqual(m['fixed_points'],[0,333,666,999])
        self.assertEqual(m['schedule_metrics']['phase_packets'],[496,496,4])
        self.assertEqual(m['schedule_metrics']['cycle_length_histogram'],{'1':4,'3':2,'9':2,'18':54})

    def test_tags(self):
        tags={encode_tag(e,k,o) for e in [0,1,65535] for k in range(64) for o in range(1000)}
        self.assertEqual(len(tags),3*64*1000)
        for args in [(-1,0,0),(65536,0,0),(0,64,0),(0,0,1024)]:
            with self.assertRaises(ValueError):encode_tag(*args)

    def test_identity_csr(self):
        n=12; data=np.ones(n,dtype=np.float32); idx=np.arange(n); ptr=np.arange(n+1)
        validate_csr(data,idx,ptr,n)
        counts=count_blocks(idx,ptr,n,3,2)
        self.assertEqual(counts['block_nnz'].tolist(),[[4,2,0],[0,2,4]])
        caps,mem=summarize(counts,n,3,2)
        self.assertEqual(caps['nnz'],4)
        self.assertEqual(mem['stored_matrix_entries'],12)
        self.assertEqual(mem['uniform_matrix_entry_slots'],24)

    def test_bad_csr(self):
        with self.assertRaises(ValueError):validate_csr(np.ones(3,dtype=np.float32),np.array([0,0,1]),np.array([0,2,3]),2)
        with self.assertRaises(ValueError):validate_csr(np.array([0,1],dtype=np.float32),np.array([0,1]),np.array([0,1,2]),2)
        with self.assertRaises(ValueError):validate_csr(np.ones(2,dtype=np.float64),np.array([0,1]),np.array([0,1,2]),2)
        with self.assertRaises(ValueError):validate_csr(np.ones(2,dtype=np.float32),np.array([0,1]),np.array([0,2,1]),2)

    def test_alignment(self):
        # Z,C,R odd: one matrix row array, 3 column arrays, 5 sparse-row arrays.
        self.assertEqual(stock_bytes(7,3,5),6*7+6*3+26*5+72+2*(1+3+5))


if __name__=='__main__':unittest.main()
