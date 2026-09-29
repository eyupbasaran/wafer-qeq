"""Independent integer/rational binary32 oracle for fixed-row arithmetic replay.

No fixture generator, scientific solver, SDK, network, or source loading.
"""
from fractions import Fraction
import numpy as np


def need(value, why):
    if not bool(value): raise AssertionError(why)


def decode(word):
    word = int(word); exponent = (word >> 23) & 255; mantissa = word & 0x7fffff
    need(exponent != 255, 'finite binary32')
    if exponent: mantissa |= 1 << 23
    value = Fraction(mantissa) * Fraction(2) ** (-149 if not exponent else exponent-150)
    return -value if word & 0x80000000 else value


def round32(value):
    if not value: return 0
    sign = 0x80000000 if value < 0 else 0; value = abs(value)
    exponent = value.numerator.bit_length()-value.denominator.bit_length()
    if value < Fraction(2)**exponent: exponent -= 1
    need(exponent <= 127, 'finite output range')
    shift = -149 if exponent < -126 else exponent-23
    scaled = value/Fraction(2)**shift
    mantissa, rem = divmod(scaled.numerator, scaled.denominator)
    if rem*2 > scaled.denominator or (rem*2 == scaled.denominator and mantissa & 1): mantissa += 1
    if exponent < -126:
        need(mantissa <= 1 << 23, 'subnormal rounding range')
        return sign | mantissa
    if mantissa == 1 << 24: mantissa >>= 1; exponent += 1
    need(exponent <= 127, 'normal rounding overflow')
    return sign | ((exponent+127)<<23) | (mantissa-(1<<23))


def multiply(a, b):
    a, b = int(a), int(b)
    if (a & 0x7fffffff)==0 or (b & 0x7fffffff)==0:
        decode(a); decode(b)
        return (a ^ b) & 0x80000000
    return round32(decode(a)*decode(b))


def add(a, b):
    a, b = int(a), int(b)
    if a == b == 0x80000000: return 0x80000000
    return round32(decode(a)+decode(b))


def row_model(coefficient_bits, vector_bits, active, width):
    c, x = np.asarray(coefficient_bits), np.asarray(vector_bits)
    need(c.dtype==x.dtype==np.uint32 and c.shape==x.shape==(512,), 'fixed input ABI')
    need(type(active) is int and 1<=active<=512, 'positive active row')
    need(width==1 << (active-1).bit_length(), 'per-row tree width')
    need(np.all(c[active:]==0) and np.all(x[active:]==0), 'positive-zero coefficient/input padding')
    products = np.asarray([multiply(a,b) for a,b in zip(c,x)],dtype=np.uint32)
    tree = np.zeros(1023,dtype=np.uint32); tree[:width] = products[:width]
    src = 0; dest = width; level = width
    while level>1:
        for k in range(level//2): tree[dest+k] = add(tree[src+2*k],tree[src+2*k+1])
        src = dest; level //= 2; dest += level
    need(dest == 2*width-1, 'level-major tree coverage')
    prefix = np.zeros(513,dtype=np.uint32)
    for k in range(512): prefix[k+1] = add(prefix[k],products[k])
    return dict(products=products,tree_nodes=tree,prefix=prefix)


def class_counts(words):
    a = np.asarray(words,dtype=np.uint32); magnitude = a & 0x7fffffff; exponent = (a >> 23) & 255
    return dict(total=int(a.size),positive_zero=int(np.sum(a==0)),negative_zero=int(np.sum(a==0x80000000)),
        subnormal=int(np.sum((exponent==0)&(magnitude!=0))),normal=int(np.sum((exponent>0)&(exponent<255))),
        nonfinite=int(np.sum(exponent==255)))
