"""Backend-independent native correctness protocol, qualified with test doubles.

This module deliberately has no SDK import, compiler, SSH, endpoint option or
runtime CLI. It is not a device launch tool. A separately reviewed simulator
adapter and qualified build are required before using it with a real backend.
"""
from __future__ import annotations

import numpy as np

from inputs import MATRIX_NAMES, N, decode_output, require

CALLS = tuple((label, rhs) for label in ('event_001', 'event_023', 'event_046', 'event_001')
              for rhs in range(2))
SENTINEL = np.float32(123.25)


def check_wire(actual, expected, name):
    require(isinstance(actual, np.ndarray) and actual.dtype == expected.dtype
            and actual.shape == expected.shape, 'Echo schema mismatch: ' + name)
    # Upper bits of a MEMCPY_16BIT D2H host word are not metadata.
    normalized = actual & np.uint32(65535) if actual.dtype == np.uint32 else actual
    require(normalized.tobytes() == expected.tobytes(), 'Echo value mismatch: ' + name)


def save_raw(capture, label, arrays):
    # A storage callback must not mutate the evidence later used for checking.
    capture(label, {name: value.copy() for name, value in arrays.items()})


def run_protocol(backend, bundle, validate_pair, capture):
    """Eight scalar calls in one caller-owned session; no reset or retry.

    Backend protocol: upload(name,wire), download(name,template), launch(name).
    All methods must block. Session setup/teardown is intentionally outside this
    routine. capture(label,arrays) must preserve a fresh raw record or raise.
    Raw bytes are offered to capture before semantic/numerical checks. A failure
    propagates immediately; no subsequent scientific call is made.
    validate_pair(label, Y[N,2]) supplies the prespecified numerical gate.
    """
    expected_names = set(MATRIX_NAMES)
    require(set(bundle['matrix']) == expected_names, 'Wrong matrix fields')
    require(all(label in bundle['cases'] for label, _ in CALLS), 'Missing case')
    backend.launch('f_enable_tsc')  # Required for the module's internal timestamps; not read.
    for name in MATRIX_NAMES:
        backend.upload(name, bundle['matrix'][name].copy())
    sentinel = np.full(N, SENTINEL, dtype=np.float32)
    backend.upload('y_local_buf', sentinel.copy())
    initial = {name: backend.download(name, bundle['matrix'][name].copy()).copy() for name in MATRIX_NAMES}
    initial['y_sentinel'] = backend.download('y_local_buf', sentinel.copy()).copy()
    save_raw(capture, 'matrix-input-echo', initial)
    for name in MATRIX_NAMES: check_wire(initial[name], bundle['matrix'][name], name)
    check_wire(initial['y_sentinel'], sentinel, 'initial y sentinel')
    reports, outputs, pending = [], [], {}
    for index, (label, rhs) in enumerate(CALLS):
        wire = bundle['cases'][label]['x_wire'][rhs].copy()
        backend.upload('x_tx_buf', wire.copy())
        before = backend.download('x_tx_buf', wire.copy()).copy()
        save_raw(capture, f'call-{index:02d}-input', {'x_wire': before})
        check_wire(before, wire, 'x before launch')
        backend.launch('f_spmv')
        raw = {'y_wire': backend.download('y_local_buf', wire.copy()).copy(),
               'x_wire_after': backend.download('x_tx_buf', wire.copy()).copy()}
        raw.update({name: backend.download(name, bundle['matrix'][name].copy()).copy() for name in MATRIX_NAMES})
        save_raw(capture, f'call-{index:02d}-output', raw)
        check_wire(raw['x_wire_after'], wire, 'x after launch')
        for name in MATRIX_NAMES: check_wire(raw[name], bundle['matrix'][name], name)
        y = decode_output(raw['y_wire'])
        require(np.isfinite(y).all(), 'Nonfinite native output')
        outputs.append(y)
        pending[rhs] = y
        if rhs == 1:
            pair = np.column_stack((pending[0], pending[1]))
            report = validate_pair(label, pair)
            require(isinstance(report, dict) and report.get('accepted') is True,
                    'Numerical validator did not accept pair')
            reports.append({'label': label, 'validation': report})
            pending = {}
    repeats = [outputs[rhs].tobytes() == outputs[6 + rhs].tobytes() for rhs in range(2)]
    return {'schema': 'qeq-sdk-native-correctness-protocol-v1',
            'status': 'protocol-finished-numerical-checks-accepted',
            'scalar_calls': len(CALLS), 'pair_checks': reports,
            'first_pair_repeat_bitwise_equal_by_rhs': repeats,
            'repeat_bits_are_acceptance_gate': False,
            'measurement_kind': 'correctness-only; backend execution identity must be supplied externally',
            'performance_result': None}
