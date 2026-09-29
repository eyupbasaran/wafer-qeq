"""Independent dense-graph, rational-bound and preserved-input tests."""
from pathlib import Path
from fractions import Fraction
import copy
import hashlib
import io
import json
import unittest
import numpy as np
import spmv_fixture

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'evidence-v1/spmv-fixture.json'
FROZEN='88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db'
FIELDS=('local_history','remote_history','combined_history','csr_order_history')


def separate_dense():
    pairs=((0,3),(1,3),(2,4),(0,9),(1,10),(2,11),(3,6),(4,7),(5,8),
           (6,9),(7,10),(8,11),(0,6),(1,7),(2,8),(0,1),(3,4),(6,7),(9,10))
    weights=(.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375,.5,.125,.25,.375)
    matrix=np.zeros((12,12),dtype=np.float32)
    for (i,j),value in zip(pairs,weights):matrix[i,j]=matrix[j,i]=value
    for i in range(12):matrix[i,i]=np.float32(1+sum(float(x) for x in matrix[i]))
    return matrix


def dense_oracle(a,global_bits,owner,row,rhs,epoch):
    i=3*owner+row;x=global_bits[epoch,:,rhs].view(np.float32)
    local=[];remote=[];full=[]
    for j in range(12):
        if a[i,j]!=0:
            pair=(a[i,j],x[j]);full.append(pair)
            (local if j//3==owner else remote).append(pair)
    def accumulator(pairs):
        acc=np.float32(0)
        for value,vec in pairs:
            product=np.multiply(value,vec,dtype=np.float32)
            acc=np.add(acc,product,dtype=np.float32)
        return acc
    l,r=accumulator(local),accumulator(remote)
    return {'local_history':(l,local),'remote_history':(r,remote),
            'combined_history':(np.add(l,r,dtype=np.float32),full),
            'csr_order_history':(accumulator(full),full)}


class NumericalFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wire=FIXTURE.read_bytes()
        if hashlib.sha256(wire).hexdigest()!=FROZEN:raise ValueError('Frozen numerical fixture changed')
        cls.f=json.loads(wire);cls.ref=cls.f['spmv_reference'];cls.a=separate_dense()
        cls.bits=np.asarray([np.column_stack([e['global_rhs_s_bits'],e['global_rhs_t_bits']]) for e in cls.f['epochs']],dtype=np.uint32)

    def test_base_fixture_is_preserved_except_declared_additions(self):
        old=json.loads(spmv_fixture.SOURCE.read_bytes());current=copy.deepcopy(self.f)
        current['schema']=current.pop('base_schema')
        self.assertEqual(current.pop('source_fixture_sha256'),spmv_fixture.SOURCE_SHA)
        current.pop('spmv_reference')
        for owner in current['owners']:
            for field in ('csr_rowptr','csr_slots','csr_value_bits'):owner['device_arrays'].pop(field)
        self.assertEqual(current,old)

    def test_exact_csr_input_arrays_and_padding(self):
        for owner in self.f['owners']:
            d=owner['device_arrays'];n=len(owner['csr_combined_slots'])
            self.assertEqual(d['csr_rowptr'],owner['csr_rowptr'])
            self.assertEqual(len(d['csr_slots']),14);self.assertEqual(len(d['csr_value_bits']),14)
            self.assertEqual(d['csr_slots'][:n],owner['csr_combined_slots'])
            self.assertEqual(d['csr_value_bits'][:n],owner['csr_values_fp32_bits'])
            self.assertEqual(d['csr_slots'][n:],[65535]*(14-n))
            self.assertEqual(d['csr_value_bits'][n:],[0]*(14-n))
            for key in ('csr_rowptr','csr_slots','csr_value_bits'):
                self.assertTrue(all(type(v)is int and 0<=v<=0xffffffff for v in d[key]))

    def test_all288_fp32_bits_with_independent_dense_row_loop(self):
        checked=0
        for owner in range(4):
            for epoch in range(3):
                for row in range(3):
                    for rhs in range(2):
                        at=epoch*6+row*2+rhs
                        expected=dense_oracle(self.a,self.bits,owner,row,rhs,epoch)
                        for field,(value,_) in expected.items():
                            self.assertEqual(self.ref['expected_bits'][field][owner][at],int(value.view(np.uint32)))
                            checked+=1
        self.assertEqual(checked,288)

    def test_all_fp64_references_scales_and_prospective_bounds(self):
        u=Fraction(1,16777216)
        for owner in range(4):
            for epoch in range(3):
                for row in range(3):
                    for rhs in range(2):
                        at=epoch*6+row*2+rhs
                        oracle=dense_oracle(self.a,self.bits,owner,row,rhs,epoch)
                        for field,(value,pairs) in oracle.items():
                            products=[Fraction(float(a))*Fraction(float(x)) for a,x in pairs]
                            exact=sum(products,Fraction());scale=sum(map(abs,products),Fraction())
                            ref=self.ref['fp64_reference'][field][owner][at]
                            self.assertEqual(ref,float(exact))
                            self.assertEqual(self.ref['scales_abs_product_sum'][field][owner][at],float(scale))
                            rounding=abs(Fraction(ref)-exact)
                            self.assertEqual(self.ref['fp64_reference_rounding_error'][field][owner][at],float(rounding))
                            k=2*len(pairs)+(field=='combined_history')
                            bound=Fraction(self.ref['absolute_error_bound'][field][owner][at])
                            rational=(k*u/(1-k*u))*scale+rounding
                            self.assertGreaterEqual(bound,rational)
                            self.assertLessEqual(abs(Fraction(float(value))-Fraction(ref)),bound)

    def test_pair_counts_are_not_doubled_for_two_rhs(self):
        for owner in range(4):
            local=sum(self.a[i,j]!=0 for i in range(3*owner,3*owner+3) for j in range(3*owner,3*owner+3))
            all_entries=sum(self.a[i,j]!=0 for i in range(3*owner,3*owner+3) for j in range(12))
            self.assertEqual(self.ref['counts'][owner],[int(local),int(all_entries-local),int(all_entries)]*3)
        self.assertEqual(sum(c[2] for c in self.ref['counts']),50)

    def test_existing_order_difference_is_exactly_one_ulp(self):
        differences=[]
        for owner in range(4):
            for at,(a,b) in enumerate(zip(self.ref['expected_bits']['combined_history'][owner],self.ref['expected_bits']['csr_order_history'][owner])):
                if a!=b:differences.append((owner,at,a,b))
        self.assertEqual(differences,[(1,15,3226468360,3226468359)])
        self.assertEqual(len(self.ref['order_differences']),1)

    def test_active_fp32_intermediates_are_normal_or_zero(self):
        tiny=np.finfo(np.float32).tiny
        for owner in range(4):
            for epoch in range(3):
                for row in range(3):
                    for rhs in range(2):
                        expected=dense_oracle(self.a,self.bits,owner,row,rhs,epoch)
                        for value,pairs in expected.values():
                            acc=np.float32(0)
                            for a,x in pairs:
                                product=np.float32(a*x);acc=np.float32(acc+product)
                                for q in (a,x,product,acc,value):
                                    self.assertTrue(np.isfinite(q) and (q==0 or abs(q)>=tiny))

    def test_cancellation_bound_uses_product_scale_not_output(self):
        # Deliberate diagnostic unit case, not a modification of frozen vectors.
        a=np.array([1,1,1],dtype=np.float32);x=np.array([1e20,1,-1e20],dtype=np.float32)
        ref,scale,bound,_=spmv_fixture.exact_reference(a,x,7)
        got=spmv_fixture.f32_reduce(a,x)
        self.assertEqual(ref,1.0);self.assertEqual(float(got),0.0)
        self.assertGreater(scale,1e20)
        self.assertLessEqual(abs(float(got)-ref),bound)

    def test_positive_zero_start_and_separate_signedzero_transport(self):
        got=spmv_fixture.f32_reduce(np.array([1],dtype=np.float32),np.array([-0.0],dtype=np.float32))
        self.assertEqual(int(got.view(np.uint32)),0)
        self.assertEqual(int(np.array([-0.0],dtype=np.float32).view(np.uint32)[0]),0x80000000)

    def test_references_are_never_device_input_arrays(self):
        for owner in self.f['owners']:
            self.assertFalse(set(FIELDS)&set(owner['device_arrays']))
            self.assertFalse({'spmv_counts','fp64_reference','absolute_error_bound'}&set(owner['device_arrays']))
        self.assertEqual(set(self.ref['expected_bits']),set(FIELDS))


def main():
    out=HERE/'numerical-tests-v1';out.mkdir(exist_ok=False)
    before=hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(NumericalFixtureTests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (out/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    after=hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    record={'status':'PASS_INDEPENDENT_NUMERICAL_FIXTURE' if result.wasSuccessful() and before==after else 'FAIL',
            'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
            'fixture_sha256':after,'fixture_unchanged':before==after,
            'test_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Local dense/rationaltoy checks only; no SDK, device, scientific solver or timing.'}
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
