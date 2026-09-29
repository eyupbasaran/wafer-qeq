"""Exact numerical-only gamma112 audit for a captured, evolving binary32 p.

Pure standard library; no file I/O, SDK, process, solver, or network calls.
Caller authenticates original-coordinate CSR, p/Hp ownership and native path.
Unsupported arithmetic assumptions raise UnsupportedCase, never count as PASS.
"""
from fractions import Fraction
import struct

DEPTH = 112
DENOMINATOR = (1 << 24) - DEPTH
GRID = -298
MAX_FINITE = ((1 << 24) - 1) << 104


class UnsupportedCase(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise UnsupportedCase(message)


def decode(word):
    need(type(word) is int and 0 <= word < (1 << 32), 'Expected uint32 Python integer')
    exponent, fraction = (word >> 23) & 255, word & 0x7fffff
    need(exponent != 255, 'Nonfinite FP32')
    need(exponent != 0 or fraction == 0, 'Nonzero subnormal FP32')
    if exponent == 0:
        return 0, 0
    return (-(fraction + (1 << 23)) if word >> 31 else fraction + (1 << 23)), exponent - 150


def quantum(mantissa, exponent):
    if not mantissa:
        return 0
    absolute = abs(mantissa)
    return exponent + (absolute & -absolute).bit_length() - 1


def scaled(mantissa, exponent):
    return mantissa << (exponent - GRID)


def audit_csr(indptr, indices, coefficient_bits, p_bits, hp_bits):
    """Audit exact frozen-matrix arithmetic for one original-coordinate p/Hp pair.

    All arguments are lists/tuples of Python int words/indices. A False accepted
    result means a supported numerical mismatch; unsupported assumptions raise.
    No array coercion, coordinate permutation or float64 dot is done here.
    """
    n = len(p_bits)
    need(n > 0 and len(hp_bits) == n and len(indptr) == n + 1, 'CSR/vector shape')
    need(all(type(v) is int for v in list(indptr) + list(indices)), 'Integer CSR indices')
    need(indptr[0] == 0 and indptr[-1] == len(indices) == len(coefficient_bits), 'CSR endpoints')
    need(all(a <= b for a, b in zip(indptr, indptr[1:])), 'Monotone CSR pointers')
    need(all(0 <= j < n for j in indices), 'CSR column bounds')
    a = [decode(v) for v in coefficient_bits]
    x = [decode(v) for v in p_bits]
    out = [decode(v) for v in hp_bits]
    minimum_input = min([0] + [quantum(m, e) for m, e in a + x if m])
    need(minimum_input >= -126, 'Input common quantum permits subnormal cancellation')
    failed, maximum_error, maximum_ratio, minimum_product = [], Fraction(0), Fraction(0), 0
    for row in range(n):
        lo, hi = indptr[row], indptr[row + 1]
        need(all(indices[k] < indices[k + 1] for k in range(lo, hi - 1)), 'Sorted unique CSR rows')
        exact, absolute, product_grid = 0, 0, 0
        for k in range(lo, hi):
            am, ae = a[k]
            xm, xe = x[indices[k]]
            product = am * xm
            if product:
                product_grid = min(product_grid, quantum(product, ae + xe))
            term = scaled(product, ae + xe)
            exact += term
            absolute += abs(term)
        minimum_product = min(minimum_product, product_grid)
        need(product_grid >= -126, 'Product grid permits subnormal cancellation')
        need(absolute * (DENOMINATOR + DEPTH) < (MAX_FINITE << -GRID) * DENOMINATOR,
             'Strict enlarged absolute-sum overflow bound')
        actual = scaled(*out[row])
        error = abs(actual - exact)
        if error * DENOMINATOR > DEPTH * absolute:
            failed.append(row)
        maximum_error = max(maximum_error, Fraction(error, 1 << -GRID))
        if absolute:
            maximum_ratio = max(maximum_ratio, Fraction(error * DENOMINATOR, DEPTH * absolute))
    return dict(accepted=not failed, entries=n, failed_entries=failed,
                depth=DEPTH, denominator=DENOMINATOR,
                minimum_input_quantum_exponent=minimum_input,
                minimum_product_quantum_exponent=minimum_product,
                strict_enlarged_overflow_bound=True,
                max_absolute_error=float(maximum_error), max_error_over_bound=float(maximum_ratio))


def float_bits(value):
    """Test/integration convenience; real captures should supply raw words."""
    return struct.unpack('<I', struct.pack('<f', value))[0]

