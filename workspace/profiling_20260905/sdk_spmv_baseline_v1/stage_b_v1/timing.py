"""Host-only U48 decoder for a future matched timestamp protocol.

No timestamp acquisition, frequency conversion or performance evidence here.
The current native correctness harness deliberately does not call this module.
"""
import numpy as np

MODULUS, HALF = 1 << 48, 1 << 47
HEIGHT, WIDTH = 7, 15


def require(condition, message):
    if not condition: raise ValueError(message)


def decode_u48(words):
    require(isinstance(words, np.ndarray) and words.dtype == np.uint16
            and words.shape == (HEIGHT, WIDTH, 3), 'Expected [7,15,3] uint16 words')
    # Reconstruct with Python integers BEFORE shifting. The resulting U48
    # values and all differences below then fit exactly in signed int64.
    result = np.empty((HEIGHT, WIDTH), dtype=np.int64)
    for py, px in np.ndindex((HEIGHT, WIDTH)):
        result[py, px] = (int(words[py, px, 0]) + (int(words[py, px, 1]) << 16)
                          + (int(words[py, px, 2]) << 32))
    return result


def analyze_intervals(time_words, reference_words, *, max_reference_span_cycles):
    """Decode timestamps under the pinned SDK bottom-right sync convention.

    The caller must independently guarantee that this acquisition fits the
    supplied reference span (<2^47), with matching timer boundaries and sync.
    Raw modular clocks alone cannot prove that one or more full wraps did not
    occur. The function enforces consistency with that prerequisite.
    """
    require(type(max_reference_span_cycles) is int
            and 0 < max_reference_span_cycles < HALF, 'Invalid reference-span bound')
    require(isinstance(time_words, np.ndarray) and time_words.dtype == np.uint16
            and time_words.shape == (HEIGHT, WIDTH, 6), 'Expected [7,15,6] uint16 timestamp pairs')
    start, end = decode_u48(time_words[..., :3]), decode_u48(time_words[..., 3:])
    ref = decode_u48(reference_words)
    py, px = np.indices((HEIGHT, WIDTH))
    delay = (WIDTH + HEIGHT - 2) - (px + py)
    aligned_reference = (ref - delay) % MODULUS
    relative_start = (start - aligned_reference) % MODULUS
    relative_end = (end - aligned_reference) % MODULUS
    require(np.all(relative_start <= relative_end), 'Reversed or ambiguous local interval')
    require(np.all(relative_end <= max_reference_span_cycles), 'Timestamp exceeds reference-span bound')
    local = relative_end - relative_start
    require(np.all(local > 0), 'Nonpositive or uninitialized local interval')
    makespan = int(relative_end.max()) - int(relative_start.min())
    return {'schema': 'qeq-sdk-u48-host-decoder-v1',
            'rectangle_envelope_cycles': makespan,
            'local_duration_cycles': local.tolist(),
            'mean_local_duration_cycles': float(local.mean()),
            'relative_start_cycles': relative_start.tolist(), 'relative_end_cycles': relative_end.tolist(),
            'reference_span_bound_cycles': max_reference_span_cycles,
            'alignment': 'Pinned SDK bottom-right reference minus Manhattan propagation distance',
            'caveat': 'Requires externally established sync, time-window and matched boundary provenance; does not measure PCG-ready redistribution or validate instrumentation overhead.'}
