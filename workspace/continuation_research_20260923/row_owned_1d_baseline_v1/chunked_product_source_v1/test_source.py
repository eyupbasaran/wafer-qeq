"""Tiny synthetic/source tests only; no full matrix, SDK or scientific solve."""
import unittest
import numpy as np
import derive as d


def bits(x):
    return np.asarray(x, dtype=np.float32).view(np.uint32)


def regular(x):
    b = int(bits(x)); m = b & 0x7fffffff
    return (b & 0x7f800000) != 0x7f800000 and (m == 0 or m >= 0x00800000)


def row(values, x, columns, chunked):
    """Independent toy recurrence; explicitly materialized binary32 products."""
    products = []
    loads = []
    if chunked:
        for begin in range(0, len(values), d.CHUNK):
            end = min(begin + d.CHUNK, len(values))
            scratch = np.array([x[columns[j]] for j in range(begin, end)], dtype=np.float32)
            # Native proposal is in place with scratch as the first source.
            with np.errstate(all='ignore'):
                np.multiply(scratch, values[begin:end], out=scratch)
            products.extend(scratch)
            loads.append((begin, end - begin))
    else:
        for value, col in zip(values, columns):
            with np.errstate(all='ignore'):
                products.append(np.float32(np.float32(value) * np.float32(x[col])))
    errors = 0
    def check(x):
        nonlocal errors
        if not regular(x):
            errors += 1
            return np.float32(0)
        return np.float32(x)
    def add(a, b):
        with np.errstate(all='ignore'):
            return check(np.float32(np.float32(a) + np.float32(b)))
    def sub(a, b):
        neg = np.asarray(int(bits(b)) ^ 0x80000000, dtype=np.uint32).view(np.float32)
        return add(a, neg)
    total = np.float32(0); correction = np.float32(0)
    trace = []
    for raw in products:
        p = check(raw)
        updated = add(total, p)
        delta = add(sub(total, updated), p) if abs(total) >= abs(p) else add(sub(p, updated), total)
        correction = add(correction, delta)
        total = updated
        trace.append((int(bits(total)), int(bits(correction)), errors))
    result = add(total, correction)
    return dict(product_bits=bits(products).tolist(), trace=trace, output=int(bits(result)),
                errors=errors, terms=len(products), chunks=loads)


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.raw = d.inputs()
        cls.changed = d.transform(cls.raw)

    def test_reversal_recovers_every_parent_byte(self):
        self.assertEqual(d.reverse(self.changed), self.raw)
        self.assertEqual((d.PARENT/'source/kernel.csl').read_bytes(), self.raw)

    def test_only_declared_source_sections_change(self):
        old = self.raw.decode(); new = self.changed.decode()
        self.assertEqual(len(d.replacements()), 3)
        marker = '// EXACT-COPY-GATHER-PROTOTYPE-BEGIN'
        self.assertEqual(old[old.index(marker):], new[new.index(marker):])
        self.assertEqual(self.manifest['source_file_count'], 1004)
        self.assertNotIn('@export_symbol', d.STATE + d.FUNCTION + d.NEW_LOOP)

    def test_exact_single_scratch_and_synchronous_product(self):
        self.assertEqual(d.STATE.count('@zeros('), 1)
        self.assertIn('@zeros([PRODUCT_CHUNK]f32)', d.STATE)
        self.assertEqual(d.CHUNK, 64)
        self.assertEqual(d.FUNCTION.count('@load_to_dsr('), 3)
        self.assertIn('@fmuls(dst, src0, src1);', d.FUNCTION)
        self.assertNotIn('async', d.FUNCTION)
        self.assertNotIn('@fmac', self.changed.decode())
        self.assertIn('@set_dsd_length(chunk_values_dsd, count)', d.FUNCTION)
        self.assertIn('@set_dsd_length(chunk_products_dsd, count)', d.FUNCTION)

    def test_per_product_checks_counters_and_accumulation_remain(self):
        old = d.OLD_LOOP[d.OLD_LOOP.index('            const updated:'):d.OLD_LOOP.rindex('        }')]
        new = d.NEW_LOOP[d.NEW_LOOP.index('                const updated:'):d.NEW_LOOP.index('            }\n            k += count;')]
        self.assertEqual(new, ''.join('    ' + line if line.strip() else line for line in old.splitlines(True)))
        self.assertIn('checked(chunk_products[j])', d.NEW_LOOP)
        self.assertEqual(d.NEW_LOOP.count('status[10] += 1;'), 1)
        self.assertNotIn('sum: f32', d.NEW_LOOP)
        self.assertNotIn('correction: f32', d.NEW_LOOP)

    def test_edited_parent_rejected(self):
        with self.assertRaises(ValueError):
            d.transform(self.raw + b'\n')


class TinyArithmetic(unittest.TestCase):
    def equal(self, values, x, columns):
        values=np.asarray(values,dtype=np.float32);x=np.asarray(x,dtype=np.float32)
        self.assertTrue(all(regular(v) for v in values));self.assertTrue(all(regular(v) for v in x))
        a=row(values,x,columns,False);b=row(values,x,columns,True)
        for field in ('product_bits','trace','output','errors','terms'):
            self.assertEqual(a[field],b[field],field)
        return b

    def test_empty_one_boundary_and_ragged_tails(self):
        for n in (0,1,63,64,65,127,128,129):
            with self.subTest(n=n):
                values=[np.float32((j%7-3)/8) for j in range(n)]
                x=[np.float32((j%11-5)/16) for j in range(max(n,1))]
                result=self.equal(values,x,list(reversed(range(n))))
                self.assertEqual(sum(length for _,length in result['chunks']),n)
                self.assertTrue(all(1<=length<=64 for _,length in result['chunks']))

    def test_signed_zeros_and_repeated_columns(self):
        self.equal([0.,-0.,1.,-1.,0.,-0.],[0.,-0.,2.,-2.],[1,0,1,0,2,3])

    def test_correction_carries_across_chunk_boundary(self):
        values=[0.]*63+[2.**24,1.,-(2.**24),3.]
        result=self.equal(values,[1.],[0]*len(values))
        self.assertEqual(result['output'],int(bits(np.float32(4.))))
        self.assertEqual(result['chunks'],[(0,64),(64,3)])

    def test_product_error_policy_stays_fail_closed(self):
        # Inputs obey the policy; overflow and nonzero subnormal products do not.
        result=self.equal([2.**127,2.**-126,2.],[2.,0.5,1.],[0,1,2])
        self.assertEqual(result['errors'],2)
        self.assertEqual(result['output'],int(bits(np.float32(2.))))

    def test_nontrivial_normal_products_are_bitwise_equal(self):
        values=np.array([0x3f800001,0x3f7fffff,0xbf800001,0x4a000003]*33,dtype=np.uint32).view(np.float32)
        x=np.array([0x3f000003,0xbf400001,0x3eaaaaab,0x3f7ffffd],dtype=np.uint32).view(np.float32)
        self.equal(values,x,[j%4 for j in range(len(values))])


if __name__ == '__main__':
    unittest.main(verbosity=2)
