import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy import sparse
import screen as s
import prepare
P=s.parent()

def toy(w=3,h=2):
    n=w*h*3;a=np.eye(n,dtype='f4')*4
    for j in range(n-1):a[j,j+1]=a[j+1,j]=np.float32(-.125)
    xyz=np.column_stack((np.arange(n)%3,np.arange(n)//3,np.arange(n)%2)).astype('f8')
    return sparse.csr_matrix(a),np.arange(n,dtype='i8')[::-1],xyz,np.zeros(3),np.eye(3)*20,np.arange(1,n+1,dtype='i8')

class Tests(unittest.TestCase):
    def test_all_four_toy_mappings_round_trip(self):
        for w,h in ((2,2),(3,2)):
            args=toy(w,h)
            for name in s.NAMES:
                p=s.mapping(name,*args,w,h);out,inv=s.permute(args[0],p)
                self.assertEqual(out.nnz,args[0].nnz);self.assertTrue(np.array_equal(inv[p],np.arange(w*h*3)))
    def test_geometry_fixed_periodic_wrap_and_ties(self):
        a=list(toy());first=s.mapping('geometric_rcb',*a,3,2);a[2]=a[2]+np.array([20,-40,60])
        self.assertTrue(np.array_equal(first,s.mapping('geometric_rcb',*a,3,2)))
        a[2][:]=0;p=s.mapping('geometric_rcb',*a,3,2)
        self.assertEqual(len(np.unique(p)),18)
    def test_invalid_permutation_and_geometry(self):
        a=toy();bad=np.zeros(18,dtype='i8')
        with self.assertRaises(ValueError):s.permute(a[0],bad)
        cell=np.eye(3);cell[0,1]=1
        with self.assertRaises(ValueError):s.geometric_rcb(a[2],a[3],cell,a[5],3,2)
    def test_bitset_rank_matches_actions_and_model(self):
        for d in (np.zeros((6,18),dtype=bool),np.ones((6,18),dtype=bool),np.random.Generator(np.random.PCG64(7)).random((6,18))<.23):
            schedule=P.Schedule(d,3,2);tables,proof=s.bitsets(schedule)
            self.assertTrue(proof['all_transcoded_bits_equal']);self.assertTrue(P.dependency_dag(schedule)['acyclic'])
            self.assertEqual(proof['bytes_per_PE'],sum(a.nbytes//6 for a in tables.values()))
            for rhs in (1,2):
                vals=np.arange(18*rhs,dtype='u4').reshape(18,rhs)+0x3f000000;vals[0]=0x80000000;vals[-1]=0
                for order in (False,True):
                    sim=P.Simulation(schedule,rhs)
                    for epoch in (1,2):self.assertTrue(sim.run(vals,epoch,order)['all_demanded_bits_equal'])
    def test_scan_empty_transit_local_and_tail_fault(self):
        local=s.mask(np.array([1,0,1,0,0],dtype=bool));far=s.mask(np.array([0,1,1,0,1],dtype=bool))
        vals=np.array([[0,0x80000000],[3,4],[5,6],[7,8]],dtype='u4')
        target,keep,forward=s.scan(local,far,9,vals,5)
        np.testing.assert_array_equal(target,[9,10]);np.testing.assert_array_equal(keep,vals[[0,2]]);np.testing.assert_array_equal(forward,vals[[1,2,3]])
        far[0]|=np.uint32(1<<31)
        with self.assertRaisesRegex(ValueError,'tail'):s.scan(local,far,9,vals,5)
    def test_bad_packet_length_and_corrupt_action(self):
        with self.assertRaises(ValueError):s.scan(s.mask(np.ones(3,dtype=bool)),s.mask(np.zeros(3,dtype=bool)),0,np.zeros((2,2),dtype='u4'),3)
        d=np.ones((6,18),dtype=bool);q=P.Schedule(d,3,2);q.actions[0,1][0]=0
        with self.assertRaises(ValueError):s.bitsets(q)
    def test_CSR_capacity_dynamic_padded_identities(self):
        h=toy()[0];cap=max(int(h.indptr[i+3]-h.indptr[i]) for i in range(0,18,3));rows=s.initializers(h,cap)
        self.assertEqual(len(rows),6);self.assertEqual(sum(a['nnz'] for a in rows),h.nnz)
        self.assertNotEqual(cap,1310)
    def test_compact_CSR_replacement_inverse_and_negative_masks(self):
        h=toy()[0];d=np.zeros((6,18),dtype=bool)
        for owner in range(6):d[owner,h.indices[h.indptr[3*owner]:h.indptr[3*owner+3]]]=True
        q=P.Schedule(d,3,2);tables,_=s.bitsets(q)
        cap=max(int(h.indptr[i+3]-h.indptr[i]) for i in range(0,18,3))
        global_rows=s.initializers(h,cap);compact,proof=s.compact_initializers(h,cap,tables,3,2)
        self.assertEqual(proof['compact_column_entries_checked'],h.nnz)
        self.assertFalse(proof['rank_lookup_per_nonzero']);self.assertFalse(proof['extra_runtime_global_ID_table'])
        for a,b in zip(global_rows,compact):
            self.assertEqual(a['csr_values'],b['csr_values']);self.assertEqual(a['csr_rowptr'],b['csr_rowptr'])
        bad={k:v.copy() for k,v in tables.items()};bad['local_rank_prefix'][0,-1]+=1
        with self.assertRaises(ValueError):s.compact_initializers(h,cap,bad,3,2)
        bad={k:v.copy() for k,v in tables.items()};bad['local_masks'][0,0][0]&=np.uint32(0xfffffffe)
        bad['local_rank_prefix'][0,1:]-=1
        with self.assertRaisesRegex(ValueError,'CSR column'):s.compact_initializers(h,cap,bad,3,2)
    def test_tables_968_formula_and_no_hidden_state(self):
        # Formula only; never construct production demand or permutations in tests.
        tablebytes=25*4*4+26*4*4+26*2+(24+26)*2
        self.assertEqual(tablebytes,968)
        q=P.Schedule(np.ones((6,18),dtype=bool),3,2);t,p=s.bitsets(q)
        c=s.census(q,p['bytes_per_PE'],17,dict(conservative_other_allocation=25000),2)
        for r in c['per_PE']:
            self.assertEqual(r['uniform_CSR_bytes'],118);self.assertEqual(r['static_proxy_plus4096'],25000+118+r['bitset_exchange_bytes']+4096)
        self.assertFalse(c['RHS2_fullsolver_fit'])
    def test_prepare_exclusive_and_no_construction(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);raw=b'fixed';inputpath=root/'input';inputpath.write_bytes(raw)
            for n in s.SOURCES:(root/n).write_bytes(n.encode())
            (root/'tests-v2').mkdir();(root/'tests-v2/result.json').write_text(json.dumps(dict(passed=True,returncode=0,known_terminated=True,failure=None)))
            ids={n:s.ident((root/n).read_bytes())['sha256'] for n in s.SOURCES}
            (root/'tests-v2/stdout.txt').write_text(json.dumps(dict(tested_source_sha256=ids))+'\n');(root/'tests-v2/stderr.txt').write_text('OK')
            with patch.object(prepare,'HERE',root),patch.object(s,'PINS',{'toy':(inputpath,s.ident(raw)['sha256'])}),patch.object(s,'mapping',side_effect=AssertionError('No production construction in prepare')):
                with patch('builtins.print'):plan=prepare.prepare(root/'plan.json')
                self.assertEqual(plan['names'],list(s.NAMES));self.assertEqual(plan['thresholds']['minimum_link_word_reduction_both_widths'],.25)
                with self.assertRaises(ValueError):prepare.prepare(root/'plan.json')

if __name__=='__main__':
    print(json.dumps({'tested_source_sha256':{n:s.ident((s.HERE/n).read_bytes())['sha256'] for n in s.SOURCES}}),flush=True)
    unittest.main()
