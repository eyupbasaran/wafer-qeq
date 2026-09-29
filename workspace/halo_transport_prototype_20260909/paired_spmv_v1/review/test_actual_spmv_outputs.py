"""Independent local test double for actual device-output SpMV validation.

No SDK imports, compiler, subprocess, network or mutation of preserved v1.
Numerical expectations are derived from an independently specified dense graph
and exact rational arithmetic, without the new fixture generator/oracle import.
"""
from pathlib import Path
from fractions import Fraction
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import types
import unittest
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DRIVER = ROOT / 'simulator_driver.py'
spec = importlib.util.spec_from_file_location('independent_spmv_driver', DRIVER)
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
FIELDS = ('local_history', 'remote_history', 'combined_history', 'csr_order_history')
FIXTURE = None
OUTPUT = None


def decode(word):
    word = int(word)
    exponent, mantissa = (word >> 23) & 255, word & 0x7fffff
    if exponent == 255:
        raise ValueError('Nonfinite input')
    shift = -149 if exponent == 0 else exponent - 150
    if exponent:
        mantissa += 1 << 23
    value = Fraction(mantissa) * (Fraction(2) ** shift)
    return -value if word & 0x80000000 else value


def round_bits(value):
    """Round an exact finite rational to normal binary32, nearest ties to even."""
    if not value:
        return 0  # Every accumulator begins at +0; exact cancellation gives +0.
    sign = 0x80000000 if value < 0 else 0
    value = abs(value)
    exponent = value.numerator.bit_length() - value.denominator.bit_length()
    if value < Fraction(2) ** exponent:
        exponent -= 1
    if not -126 <= exponent <= 127:
        raise ValueError('Toy arithmetic left normal-or-zero contract')
    scaled = value * Fraction(2) ** (23 - exponent)
    mantissa, remainder = divmod(scaled.numerator, scaled.denominator)
    twice = 2 * remainder
    if twice > scaled.denominator or (twice == scaled.denominator and mantissa & 1):
        mantissa += 1
    if mantissa == 1 << 24:
        mantissa >>= 1
        exponent += 1
    if exponent > 127:
        raise ValueError('Toy arithmetic overflow')
    return sign | ((exponent + 127) << 23) | (mantissa - (1 << 23))


def graph():
    edges = ((0,3),(1,3),(2,4),(0,9),(1,10),(2,11),(3,6),(4,7),(5,8),
             (6,9),(7,10),(8,11),(0,6),(1,7),(2,8),(0,1),(3,4),(6,7),(9,10))
    weights = (1,2,3,4,1,2,3,4,1,2,3,4,1,2,3,4,1,2,3)
    a = [[Fraction(0) for _ in range(12)] for _ in range(12)]
    for (i,j), numerator in zip(edges, weights):
        a[i][j] = a[j][i] = Fraction(numerator, 8)
    for i in range(12):
        a[i][i] = 1 + sum(a[i])
    return a


def col_wire(a):
    a = np.asarray(a)
    return np.asarray([a[x+2*y,k] for k in range(a.shape[1])
                       for x in range(2) for y in range(2)], dtype=a.dtype)


def independent_outputs(fixture):
    a = graph()
    bits = np.asarray([[list(zip(e['global_rhs_s_bits'], e['global_rhs_t_bits']))]
                       for e in fixture['epochs']], dtype=np.uint32).reshape(3,12,2)
    halos = []
    staged = np.full((4,3,12,2), 0xdeadbeef, dtype=np.uint32)
    raw = {name: np.zeros((4,3,3,2), dtype=np.uint32) for name in FIELDS}
    counts = np.zeros((4,3,3), dtype=np.uint32)
    for owner in range(4):
        owned = list(range(3*owner, 3*owner+3))
        used = {j for i in owned for j in range(12) if a[i][j]}
        halo = sorted(used - set(owned))
        halos.append(halo)
        staged[owner,:,:3+len(halo),:] = bits[:,owned+halo,:]
        for epoch in range(3):
            for row, globalrow in enumerate(owned):
                columns = [j for j in range(12) if a[globalrow][j]]
                local = [j for j in columns if j in owned]
                remote = [j for j in columns if j not in owned]
                counts[owner,epoch] += np.asarray([len(local), len(remote), len(columns)],dtype=np.uint32)
                for rhs in range(2):
                    def dot(indices):
                        accumulator = 0
                        for col in indices:
                            product = round_bits(a[globalrow][col] * decode(bits[epoch,col,rhs]))
                            accumulator = round_bits(decode(accumulator) + decode(product))
                        return accumulator
                    left, right = dot(local), dot(remote)
                    raw['local_history'][owner,epoch,row,rhs] = left
                    raw['remote_history'][owner,epoch,row,rhs] = right
                    raw['combined_history'][owner,epoch,row,rhs] = round_bits(decode(left)+decode(right))
                    raw['csr_order_history'][owner,epoch,row,rhs] = dot(columns)
    raw = {name:value.reshape(4,18).view(np.float32) for name,value in raw.items()}
    raw.update(halo_bits_history=staged.reshape(4,72),
               seen_history=np.asarray([[(1<<(3+len(h)))-1]*3 for h in halos],dtype=np.uint32),
               error_history=np.zeros((4,24),dtype=np.uint32),
               config_result=np.tile(np.asarray([4,0,0],dtype=np.float32),(4,1)),
               spmv_counts=counts.reshape(4,9))
    status = []
    for o in fixture['owners']:
        sc,rc = o['device_arrays']['send_count'],o['device_arrays']['recv_count']
        status.append([1,3,4,3*sum(c>0 for c in sc),3*sum(c>0 for c in rc),3*sum(sc),3*sum(rc),0])
    raw['status'] = np.asarray(status,dtype=np.uint32)
    phases = np.asarray([[4,4*k,0] for k in range(1,13)],dtype=np.float32).ravel()
    raw['barrier_history'] = np.tile(phases,(4,1))
    tx = np.full((4,3,4,9),0xdeadbeef,dtype=np.uint32)
    rx = np.full_like(tx,0xdeadbeef)
    for e,epoch in enumerate(fixture['epochs']):
        for packet in epoch['packets']:
            s,d,w = packet['source_owner'],packet['destination_owner'],packet['words']
            tx[s,e,d,:len(w)] = w
            rx[d,e,s,:len(w)] = w
    raw['tx_history'],raw['rx_history'] = tx.reshape(4,108),rx.reshape(4,108)
    return raw


class ActualOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_bytes())
        cls.raw = independent_outputs(cls.fixture)

    def fresh_raw(self):
        return {key:value.copy() for key,value in self.raw.items()}

    def test_exact_rational_rounder_known_ties(self):
        self.assertEqual(round_bits(Fraction(1)+Fraction(1,2**24)),0x3f800000)
        self.assertEqual(round_bits(Fraction(1)+Fraction(3,2**24)),0x3f800002)
        self.assertEqual(round_bits(-Fraction(1)-Fraction(3,2**24)),0xbf800002)

    def test_independent_graph_outputs_pass_all_checks(self):
        result = driver.validate(self.fixture,self.raw)
        self.assertTrue(result['status'].startswith('PASS'), result)
        self.assertTrue(all(result['checks'].values()))

    def test_all_fp64_references_and_bounds_against_exact_graph_products(self):
        a = graph()
        reference = self.fixture['spmv_reference']
        unit = Fraction(1,2**24)
        for owner in range(4):
            owned = set(range(owner*3,owner*3+3))
            for epoch_index,epoch in enumerate(self.fixture['epochs']):
                for row in range(3):
                    globalrow = owner*3+row
                    columns = [j for j in range(12) if a[globalrow][j]]
                    for rhs,key in enumerate(('global_rhs_s_bits','global_rhs_t_bits')):
                        at = epoch_index*6+row*2+rhs
                        for name in FIELDS:
                            select = [j for j in columns if
                                      name not in ('local_history','remote_history') or
                                      (j in owned)==(name=='local_history')]
                            products = [a[globalrow][j]*decode(epoch[key][j]) for j in select]
                            real = sum(products,Fraction(0))
                            scale = sum(map(abs,products),Fraction(0))
                            fp64 = float(real)
                            fp64_error = abs(Fraction.from_float(fp64)-real)
                            k = 2*len(select)+(name=='combined_history')
                            bound_exact = (k*unit/(1-k*unit))*scale+fp64_error
                            bound_saved = reference['absolute_error_bound'][name][owner][at]
                            self.assertEqual(reference['fp64_reference'][name][owner][at],fp64)
                            self.assertEqual(reference['scales_abs_product_sum'][name][owner][at],float(scale))
                            self.assertGreaterEqual(Fraction.from_float(bound_saved),bound_exact)
                            upper = 0.0 if not bound_exact else float(np.nextafter(float(bound_exact),np.inf))
                            self.assertLessEqual(bound_saved,upper)

    def test_every_numeric_output_single_bit_is_rejected(self):
        for name in FIELDS:
            with self.subTest(name=name):
                raw = self.fresh_raw()
                raw[name].view(np.uint32).flat[0] ^= 1
                result = driver.validate(self.fixture,raw)
                self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')

    def test_passing_transport_cannot_hide_wrong_arithmetic(self):
        raw = self.fresh_raw()
        raw['combined_history'][:] = np.float32(0)
        result = driver.validate(self.fixture,raw)
        self.assertTrue(result['checks']['direct_global_gather_all_bits'])
        self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')

    def test_numeric_shape_and_dtype_are_enforced(self):
        for name in FIELDS:
            for mutation in ('shape','dtype'):
                with self.subTest(name=name,mutation=mutation):
                    raw = self.fresh_raw()
                    raw[name] = raw[name].reshape(2,36) if mutation=='shape' else raw[name].astype(np.float64)
                    with self.assertRaisesRegex(ValueError,'SpMV output dtype/shape'):
                        driver.validate(self.fixture,raw)

    def test_unwritten_d2h_poison_is_rejected_for_every_numeric_field(self):
        for name in FIELDS:
            with self.subTest(name=name):
                raw = self.fresh_raw()
                raw[name].view(np.uint32)[:] = 0xa5a5a5a5
                result = driver.validate(self.fixture,raw)
                self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')

    def test_owner_epoch_rhs_and_component_swaps_are_rejected(self):
        for mutation in ('owner','epoch','rhs','components'):
            with self.subTest(mutation=mutation):
                raw = self.fresh_raw()
                if mutation=='components':
                    raw['local_history'],raw['remote_history'] = raw['remote_history'],raw['local_history']
                else:
                    array = raw['combined_history'].reshape(4,3,3,2)
                    axis = {'owner':0,'epoch':1,'rhs':3}[mutation]
                    raw['combined_history'] = np.flip(array,axis=axis).copy().reshape(4,18)
                self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_nan_and_inf_device_outputs_fail(self):
        for name in FIELDS:
            for value in (np.nan,np.inf,-np.inf):
                with self.subTest(name=name,value=value):
                    raw = self.fresh_raw()
                    raw[name].flat[0] = value
                    result = driver.validate(self.fixture,raw)
                    self.assertFalse(result['checks'][name+'_finite_fp64_error_bound'])

    def test_fp64_bound_checks_observation_even_if_exact_bits_oracle_is_changed(self):
        for name in FIELDS:
            with self.subTest(name=name):
                raw = self.fresh_raw()
                raw[name].flat[0] = np.float32(1000000)
                fixture = copy.deepcopy(self.fixture)
                fixture['spmv_reference']['expected_bits'][name][0][0] = int(raw[name].view(np.uint32).flat[0])
                result = driver.validate(fixture,raw)
                self.assertFalse(result['checks'][name+'_finite_fp64_error_bound'])
                self.assertEqual(result['status'],'FAIL_OUTPUT_CHECKS')

    def test_counts_detect_doubling_the_pair(self):
        raw = self.fresh_raw()
        raw['spmv_counts'] *= 2
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_split_and_csr_order_references_are_observably_distinct(self):
        split = self.raw['combined_history'].view(np.uint32)
        full = self.raw['csr_order_history'].view(np.uint32)
        self.assertGreater(np.count_nonzero(split != full),0)
        raw = self.fresh_raw()
        raw['combined_history'] = raw['csr_order_history'].copy()
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')

    def test_numeric_outputs_come_from_poisoned_d2h_and_are_saved_before_validation(self):
        test = self
        expected = self.raw
        class FakeRuntime:
            latest = None
            def __init__(self,*args,**kwargs):
                self.stops = 0
                self.uploaded = set()
                FakeRuntime.latest = self
                test.assertEqual(len(args),1)
                test.assertEqual(kwargs,{})
            def load(self): pass
            def run(self): pass
            def get_id(self,name): return name
            def memcpy_h2d(self,name,wire,x,y,w,h,length,**kwargs):
                test.assertNotIn(name,FIELDS)
                test.assertEqual(wire.dtype,np.uint32)
                arrays = np.asarray([o['device_arrays'][name] for o in test.fixture['owners']],dtype=np.uint32)
                np.testing.assert_array_equal(wire,col_wire(arrays))
                self.uploaded.add(name)
            def launch(self,name,**kwargs):
                test.assertEqual(self.uploaded,set(driver.H2D))
                test.assertEqual(name,'start')
            def memcpy_d2h(self,wire,name,x,y,w,h,length,**kwargs):
                test.assertTrue(np.all(wire.view(np.uint32)==0xa5a5a5a5))
                test.assertEqual(wire.dtype,expected[name].dtype)
                test.assertEqual((x,y,w,h,length),(0,0,2,2,expected[name].shape[1]))
                wire[:] = col_wire(expected[name])
                if name=='combined_history':
                    wire.view(np.uint32)[0] ^= 1
            def stop(self): self.stops += 1
        loader = lambda:(FakeRuntime,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='column'))
        output = OUTPUT/'corrupt-readback'
        output.mkdir()
        raw = driver.run_session(Path('fake-build'),self.fixture,output,sdk_loader=loader)
        self.assertEqual(FakeRuntime.latest.stops,1)
        self.assertEqual(driver.validate(self.fixture,raw)['status'],'FAIL_OUTPUT_CHECKS')
        with np.load(output/'raw.npz',allow_pickle=False) as captured:
            self.assertEqual(set(captured.files),set(driver.D2H))
            np.testing.assert_array_equal(captured['combined_history'].view(np.uint32),raw['combined_history'].view(np.uint32))


def main():
    global FIXTURE, OUTPUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--fixture',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    FIXTURE,OUTPUT = args.fixture,args.output
    OUTPUT.mkdir(exist_ok=False)
    before = hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ActualOutputTests)
    result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    after = hashlib.sha256(DRIVER.read_bytes()).hexdigest()
    record = dict(status='PASS_INDEPENDENT_ACTUAL_OUTPUT_TESTS' if result.wasSuccessful() and before==after else 'FAIL',
                  tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  driver_sha256_before=before,driver_sha256_after=after,
                  fixture_sha256=hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                  review_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope='Local exact-rational dense-graph reference and SDK test double only. No device execution.')
    with (OUTPUT/'tests.txt').open('x',encoding='utf8') as handle: handle.write(stream.getvalue())
    with (OUTPUT/'result.json').open('x',encoding='utf8') as handle: json.dump(record,handle,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful(): print(stream.getvalue())
    return 0 if record['status'].startswith('PASS') else 1


if __name__=='__main__':
    raise SystemExit(main())
