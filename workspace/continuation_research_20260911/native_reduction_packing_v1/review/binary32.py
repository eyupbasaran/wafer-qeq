"""Finite binary32 addition by exact integers and ties-to-even rounding.

No NumPy summation, host floating-point arithmetic oracle, or device imports.
The default rejects subnormal operands/results rather than assuming SDK FTZ.
"""
import struct

SIGN = 0x80000000


def checked(bits, normal_only=True):
    if type(bits) is not int or not 0 <= bits <= 0xffffffff:
        raise ValueError('Python uint32 bit pattern required')
    magnitude = bits & 0x7fffffff
    if magnitude >= 0x7f800000:
        raise ValueError('Nonfinite binary32 operand')
    if normal_only and 0 < magnitude < 0x00800000:
        raise ValueError('Unqualified subnormal operand')
    return bits


def literal(value):
    """Fixture-literal conversion only; not the arithmetic implementation."""
    return checked(struct.unpack('<I', struct.pack('<f', value))[0])


def dyadic(bits, normal_only=True):
    bits = checked(bits, normal_only)
    e, f = (bits >> 23) & 255, bits & 0x7fffff
    m, exponent = ((1 << 23) | f, e - 150) if e else (f, -149)
    return (-m if bits & SIGN else m), exponent


def add(a, b, normal_only=True):
    am, ae = dyadic(a, normal_only)
    bm, be = dyadic(b, normal_only)
    exponent = min(ae, be)
    integer = (am << (ae-exponent)) + (bm << (be-exponent))
    if integer == 0:
        return SIGN if a == SIGN and b == SIGN else 0
    sign = SIGN if integer < 0 else 0
    integer = abs(integer)
    top = integer.bit_length()-1+exponent
    if normal_only and top < -126:
        raise ValueError('Unqualified subnormal exact intermediate')
    quantum = max(top-23, -149)
    shift = exponent-quantum
    if shift >= 0:
        significand = integer << shift
    else:
        denominator = 1 << -shift
        significand, remainder = divmod(integer, denominator)
        if 2*remainder > denominator or (2*remainder == denominator and significand & 1):
            significand += 1
    if significand == 0:
        return sign
    if significand >= 1 << 24:
        significand >>= 1
        quantum += 1
    if quantum == -149 and significand < 1 << 23:
        return sign | significand
    encoded_exponent = quantum+150
    if encoded_exponent >= 255:
        raise ValueError('Binary32 overflow')
    if not (1 <= encoded_exponent <= 254 and 1 << 23 <= significand < 1 << 24):
        raise AssertionError('Internal rounding invariant')
    return sign | (encoded_exponent << 23) | (significand-(1 << 23))


def fold_seeded(bits, normal_only=True):
    """First element is the existing accumulator, not an added +0 seed."""
    if not bits:
        raise ValueError('Nonempty seeded fold')
    total = checked(bits[0], normal_only)
    for value in bits[1:]:
        total = add(total, value, normal_only)
    return total
