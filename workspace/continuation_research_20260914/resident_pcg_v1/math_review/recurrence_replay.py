"""Local trace-consistency checker, not a native scalar accuracy certificate.

Uses actual saved sums/div/sqrt outputs; it never substitutes host arithmetic
for a native scalar result. The optional reduction callback must independently
implement the authenticated inter-PE association on ordered local3 sums.
No files, source solver imports, SDK, process, matrix product, or network calls.
"""
import numpy as np

F = np.float32


def require(ok, label):
    if not bool(ok):
        raise ValueError(label)


def fp32_array(value, shape, label):
    require(isinstance(value, np.ndarray) and value.dtype == np.dtype('f4') and value.shape == shape,
            label + ': explicit FP32 shape')
    require(np.isfinite(value).all(), label + ': finite')
    return value.copy()


def same(actual, expected, label):
    actual, expected = np.asarray(actual), np.asarray(expected)
    require(actual.dtype == expected.dtype == np.dtype('f4') and actual.shape == expected.shape,
            label + ': dtype/shape')
    require(np.array_equal(actual.view('u4'), expected.view('u4')), label + ': bits')


def add(a, b): return np.add(a, b, dtype=F)
def sub(a, b): return np.subtract(a, b, dtype=F)
def mul(a, b): return np.multiply(a, b, dtype=F)


def audit_trace(chi, B, w, trace, native_reduce=None):
    """Check a completed two-update, non-early-candidate pilot trace.

    Required keys: sums[24], divisions[19], roots[3], p/hp/q/r[2,N], all f4.
    Optional keys: local_sums[24,N//3], division_inputs[19,2], root_inputs[3].
    Returned expected operands can bind raw-bit ABI records in the outer audit.
    native_reduce(local_sums) -> explicit np.float32 must be independently
    authenticated. Without it, global reduction correctness is UNVERIFIED.
    Division/sqrt equation errors are diagnostic and do not create a tolerance.
    """
    n = len(chi)
    require(n > 0 and n % 3 == 0, 'Complete three-word owners')
    chi = fp32_array(chi, (n,), 'chi')
    B = fp32_array(B, (n,), 'B')
    w = fp32_array(w, (n,), 'w')
    same(B, w, 'w=B')
    require(np.all(B > 0), 'Positive B')
    sums = fp32_array(trace['sums'], (24,), 'sums')
    divisions = fp32_array(trace['divisions'], (19,), 'divisions')
    roots = fp32_array(trace['roots'], (3,), 'roots')
    vectors = {key: fp32_array(trace[key], (2, n), key) for key in ('p', 'hp', 'q', 'r')}
    recorded_locals = None
    if 'local_sums' in trace:
        recorded_locals = fp32_array(trace['local_sums'], (24, n // 3), 'local_sums')
    si = di = qi = 0
    all_locals, division_inputs, root_inputs, div_errors, sqrt_errors = [], [], [], [], []

    def total(v):
        nonlocal si
        v = fp32_array(v, (n,), 'SUM operands')
        lanes = v.reshape(-1, 3)
        local = add(add(lanes[:, 0], lanes[:, 1]), lanes[:, 2])
        require(np.isfinite(local).all(), 'Finite ordered local3 sums')
        if recorded_locals is not None:
            same(recorded_locals[si], local, 'Local SUM slot ' + str(si))
        if native_reduce is not None:
            expected = np.asarray(native_reduce(local.copy()))
            same(np.asarray(sums[si]), expected, 'Native SUM slot ' + str(si))
        result = sums[si]
        all_locals.append(local)
        si += 1
        return result

    def divide(a, b):
        nonlocal di
        a, b = F(a), F(b)
        require(np.isfinite(a) and np.isfinite(b) and b != 0, 'Division input domain')
        result = divisions[di]
        division_inputs.append([a, b])
        # Binary32 products promoted to binary64 are exact here; diagnostic only.
        error = abs(float(result) * float(b) - float(a))
        scale = abs(float(a))
        div_errors.append(dict(slot=di, equation_absolute_error=error,
                               equation_relative_error=error / scale if scale else None))
        di += 1
        return result

    def root(a):
        nonlocal qi
        a = F(a)
        result = roots[qi]
        require(np.isfinite(a) and a >= 0 and result >= 0, 'Square-root domain')
        root_inputs.append(a)
        error = abs(float(result) * float(result) - float(a))
        sqrt_errors.append(dict(slot=qi, equation_absolute_error=error,
                                equation_relative_error=error / float(a) if a else None))
        qi += 1
        return result

    def project(v, passes):
        for _ in range(passes):
            v = sub(v, divide(total(v), F(n)))
            require(np.isfinite(v).all(), 'Finite projected vector')
        return v

    def prec(r, d):
        y = mul(B, r)
        z = sub(y, mul(w, divide(total(y), d)))
        rho = total(mul(r, z))
        require(np.isfinite(z).all() and rho > 0, 'Positive finite constrained-Jacobi action')
        return z, rho

    with np.errstate(over='raise', invalid='raise', divide='raise'):
        r = np.negative(project(chi, 2), dtype=F)
        den = root(total(mul(r, r)))
        d = total(w)
        require(den > 0 and d > 0, 'Nonzero pilot denominator and positive d')
        p_candidate, rho = prec(r, d)
        q = np.zeros(n, dtype=F)
        for k in range(2):
            p = project(p_candidate, 2)
            same(vectors['p'][k], p, 'Actual H input ' + str(k + 1))
            hp = vectors['hp'][k]
            require(total(mul(p, hp)) > 0, 'Positive pTHp')
            v = project(hp, 1)
            pv = total(mul(p, v))
            require(pv > 0, 'Positive pTPHp')
            alpha = divide(rho, pv)
            q = add(q, mul(alpha, p))
            r = project(sub(r, mul(alpha, v)), 2)
            same(vectors['q'][k], q, 'q update ' + str(k + 1))
            same(vectors['r'][k], r, 'r update ' + str(k + 1))
            eta = divide(root(total(mul(r, r))), den)
            require(eta >= 0, 'Nonnegative recursive eta')
            if k == 0:
                require(eta > F(5e-7), 'Early checkpoint request must terminate this pilot')
                z, newrho = prec(r, d)
                beta = divide(newrho, rho)
                p_candidate = add(z, mul(beta, p))
                rho = newrho
        require((si, di, qi) == (24, 19, 3), 'Closed mathematical scalar count')
    division_inputs = np.asarray(division_inputs, dtype=F)
    root_inputs = np.asarray(root_inputs, dtype=F)
    if 'division_inputs' in trace:
        same(trace['division_inputs'], division_inputs, 'Division operand records')
    if 'root_inputs' in trace:
        same(trace['root_inputs'], root_inputs, 'Square-root operand records')
    return dict(status='PASS_TWO_UPDATE_TRACE_CONSISTENCY_ONLY',
                local_contributions_checked=recorded_locals is not None,
                global_reduction_checked=native_reduce is not None,
                scalar_accuracy_certified=False, hp_numerical_audit_included=False,
                checkpoint_requested_after_update2=bool(eta <= F(5e-7)),
                division_diagnostics=div_errors, sqrt_diagnostics=sqrt_errors,
                expected_division_inputs=division_inputs, expected_root_inputs=root_inputs,
                expected_local_sums=np.asarray(all_locals, dtype=F))
