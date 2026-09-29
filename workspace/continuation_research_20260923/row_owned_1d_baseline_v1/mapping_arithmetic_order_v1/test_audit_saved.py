"""Independent audit unit tests; no production products/reference evaluation."""
import copy
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import audit_saved as a

def fixture():
    h=sparse.csr_matrix((np.asarray([2**25,1,-2**25,2,3,4,5,6],dtype='f4'),
        np.asarray([0,1,2,1,2,3,4,5]),np.asarray([0,3,4,5,6,7,8])),shape=(6,6))
    p=np.asarray([0,2,1,5,4,3],dtype='i8');inv=np.argsort(p);d=np.zeros((2,6),dtype=bool)
    for newrow,oldrow in enumerate(p):d[newrow//3,inv[h.indices[h.indptr[oldrow]:h.indptr[oldrow+1]]]]=True
    masks=np.zeros((2,2,1),dtype='<u4');prefix=np.zeros((2,3),dtype='<u2')
    for owner in range(2):
        for sy in range(2):
            masks[owner,sy,0]=sum(int(d[owner,3*sy+j])<<j for j in range(3))
            prefix[owner,sy+1]=prefix[owner,sy]+int(d[owner,3*sy:3*sy+3].sum())
    return h,p,dict(local_masks=masks,local_rank_prefix=prefix,demand_bits_little=np.packbits(d,axis=1,bitorder='little'))

class Tests(unittest.TestCase):
    def test_independent_reference_cancellation(self):
        h,_,_=fixture();q=np.ones(6,dtype='f4');ref=a.canonical_fp64(h,q)
        np.testing.assert_array_equal(ref,[1,2,3,4,5,6])
        y=ref.astype('f4');m=a.fp64_metrics(ref,y,np.arange(6,dtype='f4'),q)
        self.assertEqual(m['product_error_norm'],0.);self.assertEqual(m['projected_product_error_relative'],0.)
        a.compare_metrics(m,a.fp64_metrics(ref,y,np.arange(6,dtype='f4'),q))
        bad=copy.deepcopy(m);bad['host_fp64_proxy_residual']+=1e-6
        with self.assertRaises(ValueError):a.compare_metrics(bad,m)
        bad=copy.deepcopy(m);bad['actual_device_stop_qualified']=True
        with self.assertRaises(ValueError):a.compare_metrics(bad,m)

    def test_inverse_not_forward_and_signed_zero_pairing(self):
        p=np.asarray([2,0,1],dtype='i8');inv=a.permutation(p);np.testing.assert_array_equal(inv,[1,2,0])
        seed=np.asarray([-0.,1,2],dtype='f4');original=np.empty_like(seed);original[p]=seed
        np.testing.assert_array_equal(original.view('u4'),seed[inv].view('u4'))
        with self.assertRaises(ValueError):a.permutation(np.asarray([0,0],dtype='i8'))

    def test_all_padded_compact_hashes_and_order(self):
        h,p,t=fixture();r1,p1=a.compact_records(h,p,t,5,'original_term_order');r2,p2=a.compact_records(h,p,t,5,'mapped_sorted')
        self.assertEqual(p1,p2);self.assertEqual(p1['terms_checked'],8)
        self.assertNotEqual(r1[0]['csr_columns'],r2[0]['csr_columns'])
        self.assertNotEqual(r1[0]['csr_values'],r2[0]['csr_values'])
        self.assertEqual(r1[0]['csr_rowptr'],a.arr_id(np.asarray([0,3,4,5],dtype='<u4'))['sha256'])
        # Second owner has three entries, then two padding zeros: independent literal hash.
        self.assertEqual(r1[1]['csr_values'],a.arr_id(np.asarray([6,5,4,0,0],dtype='<f4'))['sha256'])
        bad={k:v.copy() for k,v in t.items()};bad['local_rank_prefix'][0,1]+=1
        with self.assertRaises(ValueError):a.compact_records(h,p,bad,5,'mapped_sorted')
        with self.assertRaises(ValueError):a.compact_records(h,p,t,4,'mapped_sorted')

    def test_all280_pairs_include_bit_only_difference(self):
        products={(n,o,arm):np.zeros((5,3),dtype='f4') for n in a.NAMES for o in a.ORDERS for arm in a.ARMS}
        products[('rcm','mapped_sorted','naive')][2,0]=np.float32(-0.)
        pairs=a.differences(products);self.assertEqual(len(pairs),280)
        changed=[v for v in pairs if v['different_u32_words']]
        self.assertEqual(len(changed),7);self.assertTrue(all(v['max_abs_difference']==0 for v in changed))
        self.assertTrue(all(v['arm']=='naive' and v['checkpoint_update']==48 for v in changed))

    def test_evidence_identity_rejects_changed_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'evidence.json';p.write_bytes(b'{}');e=a.Evidence();raw=e.get(p,sha=a.ident(b'{}')['sha256'])
            self.assertEqual(raw,b'{}');p.write_bytes(b'[]')
            with self.assertRaises(ValueError):e.recheck()
            with self.assertRaises(ValueError):e.get(p,pin=a.ident(b'{}'))

    def test_no_model_import_and_fixed_scope(self):
        raw=(a.HERE/'audit_saved.py').read_text()
        self.assertNotIn('import screen',raw);self.assertNotIn('row_product(',raw);self.assertNotIn('P.update',raw)
        self.assertEqual(a.STEPS,(16,32,48,51,52));self.assertEqual(len(a.NAMES)*len(a.ORDERS)*len(a.ARMS)*len(a.STEPS),80)

if __name__=='__main__':unittest.main(verbosity=2)
