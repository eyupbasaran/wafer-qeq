"""A-priori, conditional FP32 SpMV error gate; exact dyadic input arithmetic.

No I/O, solver, SDK or device execution. This module cannot confer device
qualification: source single-consumption and target arithmetic remain external
obligations. No observed SDK output selects or enlarges the bound.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib

import numpy as np

U = Fraction(1, 2**24)
MIN_NORMAL = Fraction(1, 2**126)
MAX_FINITE = Fraction((2**24 - 1) * 2**104)
SOURCE_COMMIT = '06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1'
DEVICE_GATE_READY = False


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def exact_f32(value):
    """Python binary64 contains every finite binary32 exactly."""
    return Fraction.from_float(float(value))


def ratio(value):
    return {'numerator': str(value.numerator), 'denominator': str(value.denominator)}


def upper_float(value):
    """Presentation-only outward binary64 conversion; decisions use Fraction."""
    result = float(value)
    if Fraction.from_float(result) < value:
        result = float(np.nextafter(np.float64(result), np.float64(np.inf)))
    return result


def gamma(depth):
    require(type(depth) is int and depth > 0 and depth * U < 1, 'Invalid rounding depth')
    return depth * U / (1 - depth * U)


def _valuation(value):
    """Exponent q for nonzero exact dyadic value = odd integer * 2**q."""
    numerator = abs(value.numerator)
    denominator = value.denominator
    require(numerator > 0 and denominator & (denominator - 1) == 0, 'Expected nonzero dyadic')
    return (numerator & -numerator).bit_length() - 1 - (denominator.bit_length() - 1)


def _validate_inputs(H, P, active_mask, width, height):
    require(isinstance(H, np.ndarray) and H.dtype == np.float32 and H.ndim == 2
            and H.shape[0] == H.shape[1] and H.shape[0] > 0, 'H must be square FP32')
    require(isinstance(P, np.ndarray) and P.dtype == np.float32 and P.shape == (H.shape[0], 2), 'P must be FP32[N,2]')
    require(type(active_mask) is int and 0 <= active_mask <= 3, 'Mask must be an integer in 0..3')
    require(all(type(x) is int and 0 < x <= 65535 for x in (width, height)), 'Invalid geometry')
    for name, value in (('H', H), ('P', P)):
        require(np.all(np.isfinite(value)), 'Nonfinite ' + name)
        words = np.ascontiguousarray(value).view(np.uint32)
        require(not np.any(((words & 0x7F800000) == 0) & ((words & 0x007FFFFF) != 0)),
                'Subnormal input outside certified domain: ' + name)
    for rhs in range(2):
        if not active_mask & (1 << rhs):
            require(not np.any(P[:, rhs].copy().view(np.uint32)), 'Inactive P must be bitwise positive zero')


@dataclass(frozen=True)
class Oracle:
    n: int
    width: int
    height: int
    active_mask: int
    max_local_terms: int
    depth: int
    exact: tuple
    abs_sum: tuple
    bound: tuple
    grid_exponent: tuple
    input_hashes: tuple

    def report(self):
        entries = []
        for row in range(self.n):
            for rhs in range(2):
                value, scale, limit = self.exact[row][rhs], self.abs_sum[row][rhs], self.bound[row][rhs]
                entries.append({'row': row, 'rhs': rhs, 'active': bool(self.active_mask & (1 << rhs)),
                                'exact_reference': ratio(value), 'reference_float64_display': float(value),
                                'sum_abs_products': ratio(scale), 'bound': ratio(limit),
                                'bound_float64_upper_display': upper_float(limit),
                                'product_grid_exponent': self.grid_exponent[row][rhs],
                                'cancellation_zero_exact_nonzero_scale': value == 0 and scale != 0})
        return {'schema': 'qeq-sdk-spmv-exact-fp32-oracle-v1',
                'status': 'host-input-domain-certified-source-model-conditional',
                'device_gate_ready': DEVICE_GATE_READY, 'source_commit': SOURCE_COMMIT,
                'nrows': self.n, 'width': self.width, 'height': self.height, 'active_mask': self.active_mask,
                'input_hashes': dict(self.input_hashes),
                'roundoff': ratio(U), 'max_rounding_depth': self.depth, 'gamma': ratio(gamma(self.depth)),
                'depth_parts': {'separate_product': 1, 'local_accumulations': self.max_local_terms,
                                'north_south_merge': 1, 'output_accumulations': self.width},
                'underflow_certificate': 'No subnormal inputs; nonzero exact product grid exponent >=-126 for each output.',
                'overflow_certificate': 'For every output, sum(abs(exact products))/(1-depth*u) <= max finite FP32.',
                'acceptance_formula': 'abs(exact_value_of_captured_FP32 - exact_reference) <= gamma_depth * sum_abs_products',
                'missing_device_obligations': ['Bounded single-consumption source traversal and complete transfers.',
                    'FP32 normal arithmetic satisfies round-to-nearest error model, or tighter, including any FMA lowering.',
                    'No value-changing conversion, extra arithmetic path, race or duplicate contribution.'],
                'entries': entries}

    def validate_output(self, output):
        return validate_output(output, self)


def build_oracle(H, P, active_mask, *, width=15, height=7):
    """Certify the input range and construct exact reference and a-priori bounds.

    The depth is a source-graph upper bound, not a count of all operations:
    one product + ceil(N/width) local accumulations + one N/S merge + at
    most width additions into the output. A fused product-add has fewer
    roundings and is covered. The schedule itself is a separate obligation.
    """
    _validate_inputs(H, P, active_mask, width, height)
    n = H.shape[0]
    bx = (n + width - 1) // width
    depth = bx + width + 2
    g = gamma(depth)
    hf = [[exact_f32(value) for value in row] for row in H]
    pf = [[exact_f32(value) for value in row] for row in P]
    exact, scales, bounds, grids = [], [], [], []
    for row in range(n):
        er, sr, br, qr = [], [], [], []
        for rhs in range(2):
            terms = [hf[row][col] * pf[col][rhs] for col in range(n)]
            value, scale = sum(terms, Fraction()), sum(map(abs, terms), Fraction())
            exponents = [_valuation(term) for term in terms if term]
            exponent = min(exponents) if exponents else None
            require(exponent is None or exponent >= -126,
                    f'Underflow grid certificate failed at row{row}/rhs{rhs}')
            require(scale * (1 + g) <= MAX_FINITE,
                    f'Overflow certificate failed at row{row}/rhs{rhs}')
            er.append(value); sr.append(scale); br.append(g * scale); qr.append(exponent)
        exact.append(tuple(er)); scales.append(tuple(sr)); bounds.append(tuple(br)); grids.append(tuple(qr))
    identities = tuple((name, hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest())
                       for name, value in (('H_fp32_c_order', H), ('P_fp32_c_order', P)))
    return Oracle(n, width, height, active_mask, bx, depth, tuple(exact), tuple(scales), tuple(bounds), tuple(grids), identities)


def validate_output(output, oracle):
    """Check canonical active outputs numerically; inactive outputs require +0.

    Returns a conditional numerical report with passed=True/False. Malformed,
    nonfinite or inactive-nonzero captures raise ValueError. passed=True never
    overrides device_gate_ready=False or establishes complete device validity.
    """
    require(isinstance(oracle, Oracle), 'Expected Oracle')
    require(isinstance(output, np.ndarray) and output.dtype == np.float32
            and output.shape == (oracle.n, 2), 'Output must be FP32[N,2]')
    require(np.all(np.isfinite(output)), 'Nonfinite captured output')
    words = np.ascontiguousarray(output).view(np.uint32)
    require(not np.any(((words & 0x7F800000) == 0) & ((words & 0x007FFFFF) != 0)),
            'Subnormal captured output contradicts the certified product-grid model')
    for rhs in range(2):
        if not oracle.active_mask & (1 << rhs):
            require(not np.any(output[:, rhs].copy().view(np.uint32)), 'Inactive output must be bitwise positive zero')
    rows = []
    for row in range(oracle.n):
        for rhs in range(2):
            error = abs(exact_f32(output[row, rhs]) - oracle.exact[row][rhs])
            bound = oracle.bound[row][rhs]
            rows.append({'row': row, 'rhs': rhs, 'error': ratio(error), 'error_float64_display': float(error),
                         'bound': ratio(bound), 'bound_float64_upper_display': upper_float(bound),
                         'passed': error <= bound,
                         'error_over_bound_display': float(error / bound) if bound else (0.0 if not error else None)})
    passed = all(item['passed'] for item in rows)
    return {'schema': 'qeq-sdk-spmv-conditional-numerical-check-v1', 'passed': passed,
            'status': 'within-conditional-forward-error-bound' if passed else 'outside-forward-error-bound',
            'device_gate_ready': DEVICE_GATE_READY, 'active_mask': oracle.active_mask,
            'captured_fp32_c_order_sha256': hashlib.sha256(np.ascontiguousarray(output).tobytes()).hexdigest(),
            'max_absolute_error': max(item['error_float64_display'] for item in rows),
            'failed_entries': [item for item in rows if not item['passed']], 'entries': rows,
            'zero_policy': 'Active signed zeros are numerical equals; inactive inputs and outputs require positive-zero bits.',
            'scope': 'Exact FP32-input SpMV numerical check only; not QEq convergence, chemistry, source safety or device qualification.'}
