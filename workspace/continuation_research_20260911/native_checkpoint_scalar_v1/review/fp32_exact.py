"""Finite binary32 RN-even oracle: integer arithmetic only, no float oracle.

The previously qualified dyadic implementation supplies add/sub/mul. Division
rounds an exact rational; square root compares the exact squared midpoint.
Overflow, zero division and negative square roots fail rather than create a
finite approximation. Signed zero and subnormals are supported; the optional
strict contract rejects every FTZ-sensitive operand or exact intermediate.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import importlib.util
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE_PATH=HERE.parents[2]/'continuation_research_20260910/native192_compensated_v1/review/neumaier_oracle.py'
BASE_SHA='9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574'
with BASE_PATH.open('rb') as _f:
    if hashlib.file_digest(_f,'sha256').hexdigest()!=BASE_SHA:raise ValueError('Pinned integer binary32 helper')
_spec=importlib.util.spec_from_file_location('qualified_dyadic_binary32',BASE_PATH)
base=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(base)
SIGN=base.SIGN
ArithmeticRangeError=base.ArithmeticRangeError
checked_bits=base.checked_bits
dyadic=base.dyadic
add_bits=base.add_bits
sub_bits=base.sub_bits
mul_bits=base.mul_bits
from_float=base.from_float
to_float=base.to_float
_EXTRA=ContextVar('division_sqrt_contract',default=None)


@contextmanager
def arithmetic_contract(*,require_normal_or_zero=True):
    with base.arithmetic_contract(require_normal_or_zero=require_normal_or_zero) as record:
        record.update(divisions=0,square_roots=0,division_subnormal_exact_results=0,sqrt_subnormal_exact_results=0)
        token=_EXTRA.set(record)
        try:yield record
        finally:_EXTRA.reset(token)


def _integer(value,label,positive=False):
    if type(value) is not int or (positive and value<=0):raise ValueError(label)


def floor_log2_ratio(n,d):
    _integer(n,'Positive numerator',True);_integer(d,'Positive denominator',True)
    k=n.bit_length()-d.bit_length()
    if (n < (d<<k)) if k>=0 else ((n<<-k)<d):k-=1
    return k


def _shift_ratio(n,d,e):
    return (n<<e,d) if e>=0 else (n,d<<-e)


def _underflow(k,operation):
    record=_EXTRA.get()
    if record is not None and k < -126:
        record[operation+'_subnormal_exact_results']+=1
        if record['require_normal_or_zero']:
            raise ArithmeticRangeError('FTZ-sensitive exact '+operation+' result')


def round_ratio(n,d,e=0,*,negative_zero=False):
    """RN-even of exact n/d * 2**e, with d positive."""
    _integer(n,'Integer numerator');_integer(d,'Positive denominator',True);_integer(e,'Integer exponent')
    if n==0:return SIGN if negative_zero else 0
    sign=-1 if n<0 else 1;n=abs(n)
    k=floor_log2_ratio(n,d)+e;_underflow(k,'division')
    quantum=max(k-23,-149)
    numerator,denominator=_shift_ratio(n,d,e-quantum)
    q,r=divmod(numerator,denominator)
    if 2*r>denominator or (2*r==denominator and q&1):q+=1
    return base.round_dyadic(sign*q,quantum,negative_zero=sign<0)


def div_bits(a,b):
    record=_EXTRA.get()
    if record is not None:record['divisions']+=1
    am,ae=dyadic(a);bm,be=dyadic(b)
    if bm==0:raise ArithmeticRangeError('Division by signed zero')
    sign=bool((a^b)&SIGN)
    numerator=-abs(am) if sign else abs(am)
    return round_ratio(numerator,abs(bm),ae-be,negative_zero=sign)


def round_sqrt_ratio(n,d=1,e=0):
    """RN-even of sqrt(n/d * 2**e), n>=0, d>0.

    At output quantum 2**q let r=floor(sqrt(N/D)). The nearest rounding
    decision is exactly 4*N versus D*(2*r+1)**2, with parity resolving ties.
    No approximate root or floating-point midpoint participates.
    """
    _integer(n,'Nonnegative radicand');_integer(d,'Positive denominator',True);_integer(e,'Integer exponent')
    if n<0:raise ArithmeticRangeError('Negative square root')
    if n==0:return 0
    k=(floor_log2_ratio(n,d)+e)//2;_underflow(k,'sqrt')
    quantum=max(k-23,-149)
    numerator,denominator=_shift_ratio(n,d,e-2*quantum)
    r=math.isqrt(numerator//denominator)
    left=4*numerator;right=denominator*(2*r+1)**2
    if left>right or (left==right and r&1):r+=1
    return base.round_dyadic(r,quantum)


def sqrt_bits(a):
    record=_EXTRA.get()
    if record is not None:record['square_roots']+=1
    m,e=dyadic(a)
    if m==0:return a # sqrt(-0) is -0, sqrt(+0) is +0.
    if m<0:raise ArithmeticRangeError('Negative square root')
    return round_sqrt_ratio(m,1,e)


def abs_bits(a):return checked_bits(a)&~SIGN
def neg_bits(a):return checked_bits(a)^SIGN


def less_equal(a,b):
    """Finite IEEE comparison, treating signed zeros as equal."""
    am,ae=dyadic(a);bm,be=dyadic(b);e=min(ae,be)
    return (am<<(ae-e)) <= (bm<<(be-e))
