"""Only tiny synthetic cells. No production plan, graph, product or solve."""
import unittest
import numpy as np
from scipy import sparse
import screen as s


def tiny():
    # One crossing-x edge, one interior edge, one raw zero edge.
    x=np.array([[.5,1.,1.],[9.5,1.,1.],[5.,5.,5.],[6.,5.,5.],
                [2.,8.,2.],[3.,8.,2.]],dtype='f8')
    lengths=np.full(3,10.,dtype='f8');h=np.diag(np.arange(11.,17.))
    h[0,1]=h[1,0]=.75;h[2,3]=h[3,2]=1.25
    return sparse.csr_matrix(h),x,lengths,np.array([[4,5]],dtype='i8')


class Tests(unittest.TestCase):
    def test_crossing_image_and_two_sheet_support(self):
        h,x,l,z=tiny();a=s.complete_support(h,x,l,z,1.5,block=2)
        self.assertEqual(a['raw_half_edges'],3)
        lifted,xx,ll,_=s.lift(h,x,l);tiled,proof=s.check_lift(h,lifted,x,xx,l,ll)
        zz=s.lifted_zero_pairs(z,x,l);b=s.complete_support(tiled,xx,ll,zz,1.5,block=3)
        self.assertEqual(b['raw_half_edges'],6);self.assertEqual(len(zz),2)
        self.assertTrue(proof['coefficient_bits_copied'])
        self.assertEqual(float(tiled[0,7]),.75);self.assertEqual(float(tiled[0,1]),0.)
        self.assertEqual(float(tiled[6,1]),.75)

    def test_original_operand_sequences_and_cast_commute(self):
        h,x,l,_=tiny();lifted,xx,ll,_=s.lift(h,x,l)
        q=np.array([0.,-0.,.125,-.25,.5,-1.],dtype='f4')
        self.assertTrue(np.array_equal(np.tile(q,2)[lifted.indices].view('u4'),np.tile(q[h.indices],2).view('u4')))
        a=lifted.astype('f4');b,_,_,_=s.lift(h.astype('f4'),x,l)
        a.sort_indices();b.sort_indices()
        self.assertTrue(np.array_equal(a.data.view('u4'),b.data.view('u4')))
        self.assertTrue(np.array_equal(a.indices,b.indices))
        bad=lifted.copy();bad.data[0]+=1
        with self.assertRaisesRegex(ValueError,'coefficient bits'):s.check_lift(h,bad,x,xx,l,ll)

    def test_support_catches_missing_extra_and_wrong_zero(self):
        h,x,l,z=tiny();bad=h.tolil();bad[0,1]=bad[1,0]=0;bad=bad.tocsr()
        with self.assertRaisesRegex(ValueError,'Complete cutoff support'):s.complete_support(bad,x,l,z,1.5)
        with self.assertRaisesRegex(ValueError,'Complete cutoff support'):s.complete_support(h,x,l,np.empty((0,2),dtype='i8'),1.5)
        with self.assertRaisesRegex(ValueError,'geometric edge'):s.complete_support(h,x,l,np.array([[0,2]],dtype='i8'),1.5)
        with self.assertRaisesRegex(ValueError,'Unique bounded'):s.complete_support(h,x,l,np.tile(z,(2,1)),1.5)

    def test_geometry_premises_and_cooperative_guard(self):
        h,x,l,z=tiny()
        with self.assertRaisesRegex(ValueError,'premise'):s.complete_support(h,x,l,z,5.)
        shifted=x.copy();shifted[0,0]=-1.
        with self.assertRaisesRegex(ValueError,'wrapped'):s.lift(h,shifted,l)
        def stop():raise RuntimeError('bound')
        with self.assertRaisesRegex(RuntimeError,'bound'):s.complete_support(h,x,l,z,1.5,guard=stop)
        near=x.copy();near[1]=near[0]+[1.5,0,0]
        with self.assertRaisesRegex(ValueError,'Stable cutoff'):s.complete_support(h,near,l,z,1.5)

    def test_fixed_two_copy_mapping_preserves_each_three_row_group(self):
        p=np.array([5,4,3,0,1,2,8,7,6,11,10,9],dtype='i8')
        q=s.fixed_mapping(p,2,2).reshape(2,4,3)
        self.assertTrue(np.array_equal(q[:,:2],p.reshape(2,2,3)))
        self.assertTrue(np.array_equal(q[:,2:],p.reshape(2,2,3)+12))
        self.assertTrue(np.array_equal(np.sort(q.reshape(-1)),np.arange(24)))
        with self.assertRaisesRegex(ValueError,'bijection'):s.fixed_mapping(np.zeros(12,dtype='i8'),2,2)

    def test_raw_zero_inventory_closed_and_sorted(self):
        raw=b'header\noffdiag tag_i tag_j dx dy dz value\n1 2 1 0 0 0.75\n3 4 1 0 0 0\nend\n'
        self.assertTrue(np.array_equal(s.raw_zero_pairs(raw,6,2),[[2,3]]))
        for bad in (raw.replace(b'3 4',b'1 2'),raw.replace(b'end\n',b''),raw.replace(b'0.75',b'nan')):
            with self.assertRaises(ValueError):s.raw_zero_pairs(bad,6,2)
        with self.assertRaisesRegex(ValueError,'inventory'):s.raw_zero_pairs(raw,6,3)

    def test_directed_link_formula_against_generic_schedule(self):
        parent=s.module(*s.PINS['parent'],'tiny_capacity_parent')
        sched=s.module(*s.PINS['schedule'],'tiny_capacity_schedule')
        demand=np.zeros((4,12),dtype=bool)
        for owner in range(4):demand[owner,[owner*3,(owner*3+7)%12]]=True
        schedule=sched.Schedule(demand,2,2);tables,_=parent.bitsets(schedule)
        for rhs in (1,2):
            actual=s.link_peak(tables['incoming_counts'],2,2,rhs)
            self.assertEqual(actual['total_link_words'],schedule.census(rhs)['total_link_words'])
            self.assertLessEqual(actual['max_directed_link_words'],actual['allgather_max_directed_link_words']+1)
        self.assertTrue(sched.dependency_dag(schedule)['acyclic'])

    def test_source_only_fixed_scope(self):
        source=s.read(s.HERE/'screen.py').decode();plan=s.read(s.HERE/'PLAN.md').decode()
        self.assertIn('geometry=[80,25]',source);self.assertIn('new_products=0',source)
        self.assertIn('tiled_SPD_proven=False',source);self.assertIn('attempts=1',source)
        self.assertIn('allgather_impossibility_proven=False',source)
        self.assertIn('Base SPD does NOT prove tiled SPD',plan)
        self.assertFalse((s.HERE/'plan-v1.json').exists());self.assertFalse((s.HERE/'result-v1').exists())


if __name__=='__main__':unittest.main()
