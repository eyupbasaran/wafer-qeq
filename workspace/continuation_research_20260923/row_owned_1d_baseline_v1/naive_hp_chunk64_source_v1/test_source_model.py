"""Tiny binary32 arithmetic/source tests only; no real matrix products or SDK."""
import unittest
import numpy as np
import derive as d
def bits(v):return int(np.asarray(v,dtype='f4').view('u4'))
def regular(v):
    b=bits(v);mag=b&0x7fffffff
    return (b&0x7f800000)!=0x7f800000 and (mag==0 or mag>=0x00800000)
def row(values,q,columns,chunked):
    values=np.asarray(values,dtype='f4');q=np.asarray(q,dtype='f4')
    if not all(regular(v) for v in values) or not all(regular(v) for v in q):raise ValueError('Input/matrix validation rejects invalid operand')
    products=[];chunks=[]
    with np.errstate(all='ignore'):
        if chunked:
            for start in range(0,len(values),64):
                n=min(64,len(values)-start);scratch=q[np.asarray(columns[start:start+n])].copy()
                np.multiply(scratch,values[start:start+n],out=scratch)
                products.extend(scratch);chunks.append((start,n))
        else:
            products=[np.float32(values[k]*q[col]) for k,col in enumerate(columns)]
    errors=0
    def checked(x):
        nonlocal errors
        if not regular(x):errors=min(65535,errors+1);return np.float32(0)
        return np.float32(x)
    total=np.float32(0);trace=[]
    for raw in products:
        p=checked(raw)
        with np.errstate(all='ignore'):total=checked(np.float32(total+p))
        trace.append((bits(p),bits(total),errors))
    return dict(output=bits(total),trace=trace,errors=errors,terms=len(products),chunks=chunks)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.manifest,cls.parent=d.inputs();cls.new=d.transform(cls.parent)
    def equal(self,v,q,col):
        a=row(v,q,col,False);b=row(v,q,col,True)
        for name in ('output','trace','errors','terms'):self.assertEqual(a[name],b[name],name)
        return b
    def test_reversible_source_and_exact_helper(self):
        self.assertEqual(d.reverse(self.new),self.parent)
        self.assertEqual(d.STATE,d.old.STATE);self.assertEqual(d.FUNCTION,d.old.FUNCTION)
        self.assertEqual(d.FUNCTION.count('@load_to_dsr'),3)
        self.assertIn('@fmuls(dst, src0, src1);',d.FUNCTION)
        self.assertNotIn('async',d.FUNCTION);self.assertNotIn('@fmac',self.new.decode())
        self.assertEqual(d.STATE.count('@zeros'),1)
    def test_protocol_profile_and_addition_unchanged(self):
        a=self.parent.decode();b=self.new.decode()
        self.assertEqual(a[a.index('fn finish_gather()'):],b[b.index('fn finish_gather()'):])
        self.assertIn('sum = fp_add(sum, product);',d.NEW_LOOP)
        self.assertEqual(d.NEW_LOOP.count('status[10] += 1;'),1)
        self.assertNotIn('var sum',d.NEW_LOOP);self.assertNotIn('correction',d.NEW_LOOP)
        for fn in ('checked','fp_add','fp_mul','validate_input_matrix','profile_at'):
            start=a.index('fn '+fn+'(');end=a.index('\n}',start)+2
            self.assertIn(a[start:end],b)
    def test_all_tails_and_noncontiguous_columns(self):
        for n in range(66):
            v=np.array([(j%9-4)/8 for j in range(n)],dtype='f4')
            q=np.array([(j%13-6)/16 for j in range(max(2*n,1))],dtype='f4')
            got=self.equal(v,q,list(range(0,2*n,2)))
            self.assertEqual(sum(x[1] for x in got['chunks']),n)
            self.assertTrue(all(1<=x[1]<=64 for x in got['chunks']))
    def test_forward_cancellation_across_chunk(self):
        v=[0.]*63+[2.**24,1.,-(2.**24),3.]
        got=self.equal(v,np.ones(len(v),dtype='f4'),list(range(len(v))))
        self.assertEqual(got['output'],bits(3.)) # Tree/compensated sum would give4.
        self.assertEqual(got['chunks'],[(0,64),(64,3)])
    def test_nonexact_products_zeros_and_multiple_chunks(self):
        v=np.array([0x3f800001,0x3f7fffff,0xbf800001,0x4a000003,0,0x80000000]*43,dtype='u4').view('f4')
        q=np.resize(np.array([0x3f000003,0xbf400001,0x3eaaaaab,0x3f7ffffd,0x80000000,0],dtype='u4').view('f4'),len(v))
        self.equal(v,q,list(range(len(v))))
    def test_product_and_add_error_semantics(self):
        # All operands pass input validation. Two products and the later sum
        # violate the regular-or-zero policy, each converted to+0 with an error.
        v=[2.**127,2.**-126,2.**127,2.**127,2.]
        got=self.equal(v,[2.,.5,1.,1.,1.],list(range(5)))
        self.assertEqual(got['errors'],3);self.assertEqual(got['output'],bits(2.))
        # Exactly representable tiny products may underflow all the way to zero;
        # zero is admitted and is not silently treated as a nonzero subnormal.
        got=self.equal([2.**-126],[2.**-126],[0]);self.assertEqual(got['errors'],0)
    def test_nan_inf_subnormal_input_rejected_before_arithmetic(self):
        for word in (0x7fc00001,0x7f800000,0xff800000,1,0x80000001):
            v=np.asarray(word,dtype='u4').view('f4')
            for mode in (False,True):
                with self.assertRaises(ValueError):row([v],[1.],[0],mode)
                with self.assertRaises(ValueError):row([1.],[v],[0],mode)
    def test_changed_parent_fails_closed(self):
        with self.assertRaises(ValueError):d.transform(self.parent+b'\n')
if __name__=='__main__':unittest.main(verbosity=2)
