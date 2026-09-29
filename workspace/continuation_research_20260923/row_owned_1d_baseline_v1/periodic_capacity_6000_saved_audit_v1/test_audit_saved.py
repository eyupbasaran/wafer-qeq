import copy,unittest
import numpy as np
from scipy import sparse
import audit_saved as a

def toy():
    xyz=np.array([[.5,1,1],[9.5,1,1],[5,5,5],[6,5,5],[2,8,2],[3,8,2]],dtype='f8');lengths=np.full(3,10.,dtype='f8')
    dense=np.diag(np.arange(11,17,dtype='f4'));dense[0,1]=dense[1,0]=.75;dense[2,3]=dense[3,2]=1.25
    original=sparse.csr_matrix(dense);lift=np.zeros((12,12),dtype='f4')
    for tile in (0,1):
        for i in range(6):
            for j in np.flatnonzero(dense[i]):
                sheet=(tile-int(np.rint((xyz[j,0]-xyz[i,0])/10)))%2;lift[6*tile+i,6*sheet+j]=dense[i,j]
    old=np.array([2,0,1,5,3,4],dtype='i8');p=np.concatenate([old.reshape(2,1,3),old.reshape(2,1,3)+6],axis=1).reshape(-1)
    mapped=sparse.csr_matrix(lift[p][:,p]);q=np.tile(np.array([.125,-.25,.5,-.75,0.,-0.],dtype='f4'),2)
    return original,mapped,p,old,xyz,lengths,q

def masks(local):
    width=local.shape[-1];padded=np.pad(local,((0,0),(0,0),(0,(-width)%32)))
    return np.packbits(padded.astype('u1'),axis=2,bitorder='little').view('<u4')
def tables(demand,width,height):
    owners=width*height;row=3*width;local=demand.reshape(owners,height,row);far=np.zeros((owners,height+1,row),dtype=bool)
    rx=np.zeros((owners,height-1),dtype='<u2');tx=np.zeros((owners,height+1),dtype='<u2')
    for o in range(owners):
        y,x=divmod(o,width)
        for sy in range(height):
            ys=range(y+1,height) if sy<=y else range(y)
            for yy in ys:far[o,sy]|=local[yy*width+x,sy]
            tx[o,sy]=far[o,sy].sum()
            if sy!=y:rx[o,sy if sy<y else sy-1]=(local[o,sy]|far[o,sy]).sum()
        for yy in range(y):far[o,height]|=local[yy*width+x,y]
        tx[o,height]=far[o,height].sum()
    ranks=np.c_[np.zeros(owners,dtype='<u2'),np.cumsum(local.sum(axis=2),axis=1)].astype('<u2')
    return dict(local_masks=masks(local),farther_masks=masks(far),local_rank_prefix=ranks,incoming_counts=rx,outgoing_counts=tx),local,far

class Tests(unittest.TestCase):
    def test_lift_all_coefficients_crossing_sheet_and_q(self):
        h,m,p,old,x,l,q=toy();a.mapping_copy(p,old,1,2);inv=np.argsort(p).astype('i8');a.permutation(p,inv,12)
        proof=a.lifted_rows(h,m,p,x,l,q);self.assertEqual(proof['coefficients_checked'],2*h.nnz);self.assertTrue(proof['no_new_product'])
        bad=m.copy();bad.data[0]=np.nextafter(bad.data[0],np.float32(np.inf))
        with self.assertRaisesRegex(ValueError,'coefficient bit'):a.lifted_rows(h,bad,p,x,l,q)
        qbad=q.copy();qbad[-1]=1
        with self.assertRaisesRegex(ValueError,'repeated q'):a.lifted_rows(h,m,p,x,l,qbad)
    def test_wrong_sheet_and_fixed_mapping_rejected(self):
        h,m,p,old,x,l,q=toy();inv=np.argsort(p);bad=m.tolil();row=int(inv[0]);goodcol=int(inv[7]);wrongcol=int(inv[1])
        bad[row,wrongcol]=bad[row,goodcol];bad[row,goodcol]=0;bad=bad.tocsr();bad.sort_indices()
        with self.assertRaisesRegex(ValueError,'sheet parity'):a.lifted_rows(h,bad,p,x,l,q)
        wrong=p.copy();wrong[[0,1]]=wrong[[1,0]]
        with self.assertRaisesRegex(ValueError,'mapping copies'):a.mapping_copy(wrong,old,1,2)
    def test_raw_zero_inventory_and_failures(self):
        raw=b'header\noffdiag tag_i tag_j dx dy dz value\n1 2 1 0 0 .75\n4 5 1 0 0 0\nend\n'
        np.testing.assert_array_equal(a.zero_pairs(raw,6,2),[[3,4]])
        for bad in (raw.replace(b'end\n',b''),raw.replace(b'4 5',b'1 2'),raw.replace(b'.75',b'nan')):
            with self.assertRaises(ValueError):a.zero_pairs(bad,6,2)
    def test_actual_csr_demand_union_rank_and_tail(self):
        h,m,p,old,x,l,q=toy();d=np.zeros((4,12),dtype=bool)
        for owner in range(4):d[owner,m.indices[m.indptr[3*owner]:m.indptr[3*owner+3]]]=True
        tab,local,far=tables(d,2,2);out=a.decode_and_union(tab,m,2,2,a.helper());np.testing.assert_array_equal(out[0],local)
        for key in ('local_masks','farther_masks','local_rank_prefix','incoming_counts'):
            bad={k:v.copy() for k,v in tab.items()};bad[key].flat[-1]^=1
            with self.assertRaises(ValueError):a.decode_and_union(bad,m,2,2,a.helper())
    def test_dependency_reciprocity_and_known_dense_graph(self):
        tab,local,far=tables(np.ones((4,12),dtype=bool),2,2);out=a.dependency_summary(local,far,2,2)
        self.assertEqual(out['message_events'],8);self.assertEqual(out['dependency_edges'],16);self.assertEqual(out['abstract_longest_message_dependency_chain'],2)
        self.assertFalse(out['native_liveness_proven']);bad=far.copy();bad[0,0]=False
        with self.assertRaisesRegex(ValueError,'reciprocal'):a.dependency_summary(local,bad,2,2)
    def test_initializers_include_padding_and_compact_inverse(self):
        h,m,p,old,x,l,q=toy();d=np.zeros((4,12),dtype=bool);cap=int(np.diff(m.indptr[::3]).max())+2;glob=[];comp=[]
        for owner in range(4):
            lo,hi=map(int,(m.indptr[3*owner],m.indptr[3*owner+3]));ids=m.indices[lo:hi];d[owner,ids]=True
            values=np.zeros(cap,dtype='<f4');cols=np.zeros(cap,dtype='<u2');slots=np.zeros(cap,dtype='<u2');values[:hi-lo]=m.data[lo:hi];cols[:hi-lo]=ids
            inverse=np.flatnonzero(d[owner]);slots[:hi-lo]=[list(inverse).index(j) for j in ids];ptr=(m.indptr[3*owner:3*owner+4]-lo).astype('<u4')
            shared=dict(owner=owner,nnz=hi-lo,csr_values=a.ahash(values),csr_rowptr=a.ahash(ptr));glob.append(dict(**shared,csr_columns=a.ahash(cols)));comp.append(dict(**shared,csr_columns=a.ahash(slots),compact_slots=len(inverse)))
        self.assertEqual(a.initializers(m,d,cap,glob,comp),m.nnz);bad=copy.deepcopy(comp);bad[1]['csr_columns']='0'*64
        with self.assertRaisesRegex(ValueError,'compact initializer'):a.initializers(m,d,cap,glob,bad)
    def test_pure_census_dense_small_case_accounts_headers(self):
        tab,local,far=tables(np.ones((4,12),dtype=bool),2,2);pure=a.helper()
        q=pure.scalar_counts(local,far,tab['incoming_counts'],tab['outgoing_counts'],9,1,100)
        self.assertEqual(q['payload'],36);self.assertEqual(q['headers'],4);self.assertEqual(q['allgather'],36);self.assertLess(q['reduction'],0)
        self.assertEqual(pure.link_loads(tab['incoming_counts'],2,2,3,1)['sum_directed_link_words'],40)

if __name__=='__main__':unittest.main()
