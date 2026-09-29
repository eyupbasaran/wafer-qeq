"""Toy memory semantics only; not a CSL/DSR/compiler simulator."""
import numpy as np


def fill_and_insert(storage, offset, n, owner, inputs, *, scalar):
    if storage.dtype != np.dtype('u4') or storage.ndim != 1 or inputs.dtype != np.dtype('u4') or inputs.shape != (3,):
        raise ValueError('Closed raw-word arrays')
    if offset < 0 or n <= 0 or n % 3 or offset+n > len(storage) or not 0 <= owner < n//3:
        raise ValueError('Fill and owned span bounds')
    magnitudes = inputs & np.uint32(0x7fffffff)
    if np.any((magnitudes >= 0x7f800000) | ((magnitudes != 0) & (magnitudes < 0x00800000))):
        raise ValueError('Existing regular input domain')
    out = storage.copy()
    if scalar:
        for j in range(n): out[offset+j] = np.uint32(0)
    else:
        # Contract of synchronous scalar +0 broadcast to the contiguous N-word DSD.
        out[offset:offset+n] = np.uint32(0)
    for j in range(3):
        out[offset+3*owner+j] = np.uint32(0) if magnitudes[j] == 0 else inputs[j]
    return out
