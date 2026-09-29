import unittest
import numpy as np
import derive as d
import native_sum as s

class SourceTests(unittest.TestCase):
    def test_geometry_only_reversible_both_arms(self):
        for abi in (5,6):
            meta,source=d.parent(abi);new,counts=d.kernel(source['kernel.csl'])
            self.assertIn(b'const N: u16 = 105;',new)
            self.assertIn(b'pilot_status = @zeros([24]u32)',new)
            self.assertIn(b'pilot_reduce(24,',new);self.assertIn(b'if (s == 25)',new)
            self.assertIn(b'PILOT_ONLINE_TOL: f32 = 5.0e-7;',new)
            self.assertEqual(source['kernel.csl'].count(b'pilot_reduce('),new.count(b'pilot_reduce('))
            self.assertEqual(source['kernel.csl'].count(b'error();'),new.count(b'error();'))
            lay=d.layout(source['layout.csl']);self.assertEqual(lay.count(b'@set_tile_code('),35)
            self.assertNotIn(b'pe_0035.csl',lay)
    def test_fullmatrix_roundtrip_and_common_H(self):
        arms,arrays,provenance=d.packet()
        self.assertEqual(arrays['csr_values'].shape,(35,196))
        self.assertEqual(int(arrays['csr_rowptr'][:,-1].sum()),4239)
        self.assertEqual(set(arms),{5,6})
    def test_gather_allowners_two_epochs(self):
        m=d.module(d.MODEL,'qualified_copy_model',d.MODEL_SHA)
        for policy in ('fifo_send_first','fifo_recv_first','random_17','random_43'):
            sim=m.Simulation(7,5,policy)
            for epoch in (1,2):
                result=sim.run_epoch(m.inputs(7,5,epoch),epoch)
                self.assertTrue(result['all_owner_bits_equal'])
                self.assertEqual(result['completed_owners'],35)
                self.assertEqual(result['payload_words'],105*34)
    def test_sum_oracle_and_bounds(self):
        rng=np.random.Generator(np.random.PCG64(17))
        vectors=[np.zeros(105,dtype='f4'),np.arange(105,dtype='f4'),np.resize(np.array([2**25,1,-2**25],dtype='f4'),105)]
        vectors += [rng.uniform(-20,20,105).astype('f4') for _ in range(6)]
        for v in vectors:
            local=np.array([np.float32(np.float32(v[i]+v[i+1])+v[i+2]) for i in range(0,105,3)],dtype='f4').reshape(5,7)
            rows=[]
            for y in range(5):
                total=local[y,6]
                for x in range(6):total=np.float32(total+local[y,x])
                rows.append(total)
            total=rows[4]
            for y in range(4):total=np.float32(total+rows[y])
            self.assertEqual(s.sum_rows(v).view('u4'),total.view('u4'))
        for invalid in (np.zeros(104,dtype='f4'),np.zeros(105,dtype='f8'),np.full(105,np.inf,dtype='f4')):
            with self.assertRaises(ValueError):s.sum_rows(invalid)
    def test_changed_parent_geometry_fails_closed(self):
        _,source=d.parent(5)
        with self.assertRaises(ValueError):d.kernel(source['kernel.csl'].replace(b'const N: u16 = 3000;',b'const N: u16 = 3001;'))
if __name__=='__main__':unittest.main()
