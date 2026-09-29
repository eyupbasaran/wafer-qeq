"""Independent finite IEEE binary32 oracle; no NumPy, input files, or FMA.

Operands are uint32 bit patterns. Integer dyadics implement round-to-nearest,
ties-to-even, including subnormals and signed zero. Overflow is an explicit
unsupported-arithmetic failure, never silently accepted as a finite result.
"""

from __future__ import annotations

import struct
from contextlib import contextmanager
from contextvars import ContextVar


SIGN = 0x80000000
MASK = 0xFFFFFFFF
_CONTRACT = ContextVar("arithmetic_contract", default=None)


class ArithmeticRangeError(ValueError):
    pass


@contextmanager
def arithmetic_contract(*, require_normal_or_zero: bool):
    """Track primitives and reject FTZ-sensitive operands/exact intermediates.

    An exact nonzero intermediate below 2**-126 is rejected even if its RN32
    representation would be zero or the smallest normal. This deliberately
    avoids assuming a particular device underflow mode.
    """
    record = {"require_normal_or_zero": require_normal_or_zero,
              "additions": 0, "multiplications": 0,
              "subnormal_operands": 0, "subnormal_exact_results": 0}
    token = _CONTRACT.set(record)
    try:
        yield record
    finally:
        _CONTRACT.reset(token)


def checked_bits(bits: int) -> int:
    if type(bits) is not int or not 0 <= bits <= MASK:
        raise ValueError("expected a Python uint32 bit pattern")
    if bits & 0x7F800000 == 0x7F800000:
        raise ArithmeticRangeError("nonfinite binary32 operand")
    record = _CONTRACT.get()
    if record is not None and 0 < (bits & ~SIGN) < 0x00800000:
        record["subnormal_operands"] += 1
        if record["require_normal_or_zero"]:
            raise ArithmeticRangeError("FTZ-sensitive subnormal operand")
    return bits


def from_float(value: float) -> int:
    """Convenience for fixture literals; oracle arithmetic does not use this."""
    try:
        return checked_bits(struct.unpack("<I", struct.pack("<f", value))[0])
    except OverflowError as exc:
        raise ArithmeticRangeError("binary32 overflow") from exc


def to_float(bits: int) -> float:
    return struct.unpack("<f", struct.pack("<I", checked_bits(bits)))[0]


def dyadic(bits: int) -> tuple[int, int]:
    """Return exact signed significand and base-two exponent."""
    bits = checked_bits(bits)
    exponent = (bits >> 23) & 255
    fraction = bits & 0x7FFFFF
    m, e = ((1 << 23) | fraction, exponent - 150) if exponent else (fraction, -149)
    return (-m if bits & SIGN else m), e


def _round_positive(m: int, shift: int) -> int:
    if shift >= 0:
        return m << shift
    denominator = 1 << -shift
    q, r = divmod(m, denominator)
    if 2 * r > denominator or (2 * r == denominator and q & 1):
        q += 1
    return q


def round_dyadic(m: int, exponent: int, *, negative_zero: bool = False) -> int:
    if m == 0:
        return SIGN if negative_zero else 0
    sign = SIGN if m < 0 else 0
    m = abs(m)
    k = m.bit_length() - 1 + exponent
    record = _CONTRACT.get()
    if record is not None and k < -126:
        record["subnormal_exact_results"] += 1
        if record["require_normal_or_zero"]:
            raise ArithmeticRangeError("FTZ-sensitive exact nonzero intermediate below minimum normal")
    quantum = max(k - 23, -149)
    n = _round_positive(m, exponent - quantum)
    if n == 0:
        return sign
    if n >= 1 << 24:
        n >>= 1
        quantum += 1
    if quantum == -149 and n < 1 << 23:
        return sign | n
    encoded_exponent = quantum + 150
    if encoded_exponent >= 255:
        raise ArithmeticRangeError("rounded binary32 overflow")
    if not (1 <= encoded_exponent <= 254 and 1 << 23 <= n < 1 << 24):
        raise AssertionError("internal binary32 rounding invariant")
    return sign | (encoded_exponent << 23) | (n - (1 << 23))


def add_bits(a: int, b: int) -> int:
    if _CONTRACT.get() is not None:
        _CONTRACT.get()["additions"] += 1
    am, ae = dyadic(a)
    bm, be = dyadic(b)
    e = min(ae, be)
    m = (am << (ae - e)) + (bm << (be - e))
    return round_dyadic(m, e, negative_zero=(a == SIGN and b == SIGN))


def sub_bits(a: int, b: int) -> int:
    checked_bits(b)
    return add_bits(a, b ^ SIGN)


def mul_bits(a: int, b: int) -> int:
    if _CONTRACT.get() is not None:
        _CONTRACT.get()["multiplications"] += 1
    am, ae = dyadic(a)
    bm, be = dyadic(b)
    return round_dyadic(am * bm, ae + be, negative_zero=bool((a ^ b) & SIGN))


def neumaier_step(sum_bits: int, correction_bits: int, value_bits: int) -> dict:
    """Four separately rounded adds/subtractions; no sum/correction finalization."""
    s, c, x = map(checked_bits, (sum_bits, correction_bits, value_bits))
    t = add_bits(s, x)
    sum_magnitude_larger = (s & ~SIGN) >= (x & ~SIGN)
    error = add_bits(sub_bits(s, t), x) if sum_magnitude_larger else add_bits(sub_bits(x, t), s)
    return {
        "input_bits": x,
        "sum_bits": t,
        "correction_bits": add_bits(c, error),
        "correction_increment_bits": error,
        "sum_magnitude_larger": sum_magnitude_larger,
    }


def finalize(sum_bits: int, correction_bits: int) -> int:
    return add_bits(sum_bits, correction_bits)


def accumulate(values: list[int], mode: int, *, finalize_result: bool = True) -> dict:
    if type(mode) is not int or mode not in (0, 1):
        raise ValueError("arithmetic mode must be 0 ordinary or 1 compensated")
    s = c = 0
    trace = []
    for raw in values:
        x = checked_bits(raw)
        if mode:
            step = neumaier_step(s, c, x)
            s, c = step["sum_bits"], step["correction_bits"]
        else:
            s = add_bits(s, x)
            step = {"input_bits": x, "sum_bits": s, "correction_bits": 0}
        trace.append(step)
    return {
        "sum_bits": s,
        "correction_bits": c,
        "value_bits": (finalize(s, c) if mode else s) if finalize_result else None,
        "trace": trace,
        "rounded_additions": len(values) * (4 if mode else 1) + (mode if finalize_result else 0),
    }


def directional_merge(sum_n: int, correction_n: int, sum_s: int, correction_s: int, mode: int) -> dict:
    values = list(map(checked_bits, (sum_n, correction_n, sum_s, correction_s)))
    if mode == 1 and type(mode) is int:
        return accumulate(values, 1)
    if mode == 0 and type(mode) is int:
        if correction_n or correction_s:
            raise ValueError("ordinary directional corrections must remain positive zero")
        merged = add_bits(sum_n, sum_s)
        return {"sum_bits": merged, "correction_bits": 0, "value_bits": merged,
                "trace": [], "rounded_additions": 1}
    raise ValueError("arithmetic mode must be 0 or 1")


def evaluate_directional(north_operands: list[tuple[int, int]], south_operands: list[tuple[int, int]], mode: int) -> dict:
    north_products = [mul_bits(a, b) for a, b in north_operands]
    south_products = [mul_bits(a, b) for a, b in south_operands]
    north = accumulate(north_products, mode, finalize_result=False)
    south = accumulate(south_products, mode, finalize_result=False)
    # Local directional states are merged before their individual finalizations.
    merged = directional_merge(north["sum_bits"], north["correction_bits"],
                               south["sum_bits"], south["correction_bits"], mode)
    return {"north_products": north_products, "south_products": south_products,
            "north": north, "south": south, "merged": merged,
            "partial_bits": merged["value_bits"]}


def replay_owner(partial_bits: list[int], mode: int) -> dict:
    """Arrival order is an explicit input; one FP32 word per source partial."""
    return accumulate(partial_bits, mode)


