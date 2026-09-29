"""Host model of a proposed CSL range check; no SDK/runtime dependency."""
from __future__ import annotations

MASK32 = (1 << 32) - 1
POISON = 0x7FC00000


def segments(size: int, start: int, count: int):
    """Yield (bitmap index, u32 mask) without ever shifting by 32."""
    if not (0 < size <= 65535 and 0 < count <= 120 and count <= size
            and 0 <= start <= size - count):
        raise ValueError("range outside compact vector or descriptor extent")
    at, left = start, count
    while left:
        offset = at % 32
        take = min(left, 32 - offset)
        low = MASK32 if take == 32 else (1 << take) - 1
        mask = (low << offset) & MASK32
        yield at // 32, mask
        at += take
        left -= take


def preflight(words: list[int], size: int, start: int, count: int) -> bool:
    if len(words) != (size + 31) // 32:
        raise ValueError("wrong bitmap shape")
    # No bit or destination is modified during this complete first pass.
    return all(not (words[index] & mask)
               for index, mask in segments(size, start, count))


def regular(bits: int) -> bool:
    magnitude = bits & 0x7FFFFFFF
    return ((bits & 0x7F800000) != 0x7F800000
            and (magnitude == 0 or magnitude >= 0x00800000))


class Receiver:
    """Copies are synchronous; one serialized writer; failures remain sticky."""
    def __init__(self, size: int, debug: bool = False):
        self.size = size
        self.bitmap = [0] * ((size + 31) // 32)
        self.data = [POISON] * size
        self.stored = 0
        self.failed = False
        self.debug = debug

    def copy(self, start: int, values: list[int]) -> bool:
        try:
            free = preflight(self.bitmap, self.size, start, len(values))
        except ValueError:
            free = False
        if not free or (self.debug and not all(map(regular, values))):
            self.failed = True
            return False
        # Models the unchanged synchronous copy_run: payload then bitmap commit.
        self.data[start:start + len(values)] = values
        for index, mask in segments(self.size, start, len(values)):
            self.bitmap[index] |= mask
        self.stored += len(values)
        return True

    def accepted(self) -> bool:
        return (not self.failed and self.stored == self.size
                and all(self.bitmap[j // 32] & (1 << (j % 32))
                        and regular(self.data[j]) for j in range(self.size)))
