"""Fast SUM versus independent integer oracle; no source-problem solve."""
import collections,importlib.util,unittest
import numpy as np
import native_sum as n
import prepare as p

def oracle():
    path=p.BENCH/'native_reduce_model.py'
    assert p.identity(path)['sha256']==p.ORACLE_SHA
    spec=importlib.util.spec_from_file_location('integer_oracle_for_fast_sum',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def word(value):return int(np.asarray(value,dtype='f4').view('u4'))

def full_oracle(values,o):
    words=values.view('u4').reshape(1000,3).tolist()
    local=[o.add_words(o.add_words(a,b),c) for a,b,c in words]
    return o.native_reduce_words(local)

class Tests(unittest.TestCase):
    def test_three_saved_benchmark_lanes_exact(self):
        o=oracle()
        with np.load(p.BENCH/'inputs.npz',allow_pickle=False) as z:bits=z['input_bits'].copy()
        self.assertEqual(bits.shape,(25,40,3))
        for lane in range(3):
            local=bits[:,:,lane].reshape(-1).copy()
            self.assertEqual(word(n.reduce_local(local.view('f4'))),o.native_reduce_words(local.tolist()))

    def test_all_local_and_global_associations_with_cancellation(self):
        o=oracle();gen=np.random.Generator(np.random.PCG64(17))
        rows=[np.zeros(3000,dtype='f4'),np.full(3000,np.float32(-0.),dtype='f4'),
              np.resize(np.array([2**24,1,-2**24],dtype='f4'),3000),
              np.resize(np.array([2**20,2**-8,-2**20,2**-7,3,-2,2**-9],dtype='f4'),3000)]
        for _ in range(8):
            integers=gen.integers(-128,129,3000);exponents=gen.integers(-8,9,3000)
            rows.append((integers*np.exp2(exponents)).astype('f4'))
        for values in rows:self.assertEqual(word(n.sum_rows(values)),full_oracle(values,o))
        self.assertTrue(any(word(n.sum_rows(v))!=word(np.sum(v,dtype='f4')) for v in rows))
        self.assertEqual(word(n.sum_rows(rows[1])),0x80000000)

    def test_unsupported_inputs_fail_closed(self):
        with self.assertRaises(ValueError):n.sum_rows(np.ones(3000,dtype='f8'))
        with self.assertRaises(ValueError):n.sum_rows(np.ones(2999,dtype='f4'))
        for value in (np.float32(np.nan),np.float32(np.inf),np.asarray([1],dtype='u4').view('f4')[0]):
            x=np.zeros(3000,dtype='f4');x[0]=value
            with self.assertRaises(ValueError):n.sum_rows(x)

    def test_underflowing_intermediate_fails_closed(self):
        x=np.zeros(3000,dtype='f4')
        x[0]=np.asarray([0x00800001],dtype='u4').view('f4')[0]
        x[1]=-np.asarray([0x00800000],dtype='u4').view('f4')[0]
        with self.assertRaises(ValueError):n.sum_rows(x)

    def test_one_logical_lane_counts_every_addition(self):
        class Base:pass
        op=n.make_ops(Base)();op.count=collections.Counter()
        value=op.sum32(np.ones(3000,dtype='f4'),'toy')
        self.assertEqual(value,np.float32(3000));self.assertEqual(op.count['global_scalar_reductions_fp32'],1)
        self.assertEqual(op.count['source_associated_local_FP32_additions'],2000)
        self.assertEqual(op.count['source_associated_global_FP32_additions'],999)

    def test_prospective_actual_bindings_and_narrow_derivative(self):
        plan=p.prospective();self.assertEqual(plan['case_id'],p.CASE)
        self.assertEqual(plan['online_tolerance'],5e-7)
        self.assertEqual(plan['derived_core'],p.original_plan()['derived_core'])
        text=p.runner_source().decode()
        self.assertIn('adapter.make_ops(native_sum.make_ops(core.Ops),model.modeled_spmv',text)
        self.assertEqual(text.count('native_sum.make_ops('),1)
        self.assertIn('derived_runner_sha256',text)

if __name__=='__main__':unittest.main(verbosity=2)
