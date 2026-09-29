"""Pinned 50x30 SDK ADD association, with exact integer binary32 rounding.

native_reduce_words is pure standard-library Python. native_reduce is a small
NumPy adapter for recurrence_replay. No NumPy sum, pairwise reduction, solver,
SDK execution, or network is used. Normal/zero arithmetic only; unsupported
nonfinite or nonzero-subnormal inputs/intermediates raise, never certify.
"""
import hashlib
from pathlib import Path

WIDTH, HEIGHT = 50, 30
SOURCE_PINS = {
    'third_party/cerebras_allreduce/pe.csl': '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
    'third_party/cerebras_allreduce/layout.csl': 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3',
    'layout.csl': '68ea9f4a513db2c9e7be71028dc78b6246aa9c0aeeaa7ac404e1b1f7388096d4',
}


class UnsupportedReduction(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise UnsupportedReduction(message)


def authenticate_sources(source_root):
    """Read-only authentication; caller must separately authenticate hook/kernel.

    The pilot hook must return before any root prebroadcast modification.
    This pin set deliberately does not authenticate a changing math kernel.
    """
    source_root = Path(source_root)
    records = {}
    for relative, expected in SOURCE_PINS.items():
        content = (source_root / relative).read_bytes()
        actual = hashlib.sha256(content).hexdigest()
        require(actual == expected, 'Source identity mismatch: ' + relative)
        records[relative] = dict(bytes=len(content), sha256=actual)
    return records


def _integer_at_min_subnormal(word):
    require(type(word) is int and 0 <= word < 2**32, 'Explicit uint32 Python integer')
    exponent, fraction = (word >> 23) & 255, word & 0x7fffff
    require(exponent != 255, 'Nonfinite reduction input/intermediate')
    require(exponent != 0 or fraction == 0, 'Nonzero subnormal reduction input/intermediate')
    if exponent == 0:
        return 0
    integer = ((1 << 23) + fraction) << (exponent - 1)
    return -integer if word & (1 << 31) else integer


def add_words(left, right):
    """One exact binary32 round-to-nearest-ties-even addition; no wider FP sum."""
    integer = _integer_at_min_subnormal(left) + _integer_at_min_subnormal(right)
    if integer == 0:
        # RNE exact cancellation gives +0, except -0 plus -0 gives -0.
        return 0x80000000 if left == right == 0x80000000 else 0
    sign = 0x80000000 if integer < 0 else 0
    magnitude = abs(integer)
    require(magnitude >= 1 << 23, 'Nonzero subnormal reduction result')
    shift = max(0, magnitude.bit_length() - 24)
    significand = magnitude >> shift
    if shift:
        remainder = magnitude - (significand << shift)
        half = 1 << (shift - 1)
        if remainder > half or (remainder == half and significand & 1):
            significand += 1
    if significand == 1 << 24:
        significand >>= 1
        shift += 1
    exponent = shift + 1
    require(exponent < 255, 'Reduction overflow')
    require(1 << 23 <= significand < 1 << 24, 'Normal significand')
    return sign | (exponent << 23) | (significand - (1 << 23))


def native_reduce_words(local_words):
    """Flat physical order index=50*y+x; exactly 1500 already-local-summed words.

    Each row starts at its rightmost OWN value then receives x=0..48. The
    rightmost column starts at its bottom OWN row sum then receives y=0..28.
    There is no implicit zero and no arithmetic during broadcast.
    """
    require(len(local_words) == WIDTH * HEIGHT, 'Exactly 1500 local values')
    local_words = list(local_words)
    for value in local_words:
        _integer_at_min_subnormal(value)
    rows = []
    for y in range(HEIGHT):
        result = local_words[y * WIDTH + WIDTH - 1]
        for x in range(WIDTH - 1):
            result = add_words(result, local_words[y * WIDTH + x])
        rows.append(result)
    result = rows[-1]
    for y in range(HEIGHT - 1):
        result = add_words(result, rows[y])
    return result


def native_reduce(local_values):
    """recurrence_replay adapter: explicit float32[1500] -> numpy.float32."""
    import numpy as np
    require(isinstance(local_values, np.ndarray) and local_values.dtype == np.dtype('f4')
            and local_values.shape == (1500,), 'Explicit float32[1500] input')
    word = native_reduce_words(local_values.copy().view('u4').tolist())
    return np.asarray([word], dtype='u4').view('f4')[0]

