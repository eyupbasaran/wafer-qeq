"""Exact rational constrained CG model; no OpenMM or external dependencies."""
from fractions import Fraction as F


def dot(a, b):
    assert len(a) == len(b)
    return sum((x*y for x, y in zip(a, b)), F(0))


def mv(a, x):
    return [dot(row, x) for row in a]


def project(x):
    mean = sum(x, F(0))/len(x)
    return [value-mean for value in x]


def prec(x, weights):
    """M(D)x = Dx - D1(1^T Dx)/(1^T D1), preserving the constraint."""
    assert len(x) == len(weights) and all(w > 0 for w in weights)
    mean = dot(weights, x)/sum(weights, F(0))
    return [w*(value-mean) for w, value in zip(weights, x)]


def diag(values):
    return [[F(value) if i == j else F(0) for j in range(len(values))]
            for i, value in enumerate(values)]


def solve(a, v, weights, tolerance, unsafe=False):
    """Source-inspired recurrence in exact arithmetic, with separate exit reasons."""
    n = len(v)
    assert n > 1 and len(a) == n and all(len(row) == n for row in a)
    assert tolerance >= 0
    q = [F(0)]*n
    g = [-value for value in v]
    gate = n*tolerance*tolerance
    initial = dot(project(g), project(g))
    trace = []
    if initial <= gate:
        return {'reason': 'residual', 'q': q, 'norm2': initial, 'trace': trace}
    p = [-value for value in prec(g, weights)]
    for _ in range(n+1):
        ap = mv(a, p)
        apnorm = dot(ap, ap)
        curvature = dot(p, ap)
        row = {'q_before': list(q), 'g_before': list(g), 'p': list(p),
               'ap': ap, 'apnorm2': apnorm, 'curvature': curvature}
        trace.append(row)
        if unsafe and apnorm <= gate:
            row['exit'] = 'direction_image_success'
            return {'reason': row['exit'], 'q': q,
                    'norm2': dot(project(g), project(g)), 'trace': trace}
        if apnorm <= 0 or curvature <= 0:
            row['exit'] = 'breakdown'
            return {'reason': row['exit'], 'q': q,
                    'norm2': dot(project(g), project(g)), 'trace': trace}
        alpha = -dot(p, g)/curvature
        q = project([x+alpha*d for x, d in zip(q, p)])
        g = [x+alpha*d for x, d in zip(g, ap)]
        assert g == [x-y for x, y in zip(mv(a, q), v)]
        assert sum(q, F(0)) == 0
        norm = dot(project(g), project(g))
        row.update(alpha=alpha, q_after=list(q), norm2=norm)
        if norm <= gate:
            row['exit'] = 'residual'
            return {'reason': 'residual', 'q': q, 'norm2': norm, 'trace': trace}
        pg = prec(g, weights)
        beta = dot(pg, ap)/curvature
        p = project([beta*d-z for d, z in zip(p, pg)])
        row['beta'] = beta
    return {'reason': 'iteration_limit', 'q': q,
            'norm2': dot(project(g), project(g)), 'trace': trace}


def fixture(seed):
    """Small deterministic SPD cases; not electrostatic or chemical samples."""
    n = 4 if seed % 2 == 0 else 6
    g = [[F(((i+2)*(j+3)+seed*(i+j+1)) % 11-5) for j in range(n)]
         for i in range(n)]
    a = [[sum((g[k][i]*g[k][j] for k in range(n)), F(0)) + (i == j)
          for j in range(n)] for i in range(n)]
    v = project([F((i*7+seed*3) % 13-6, 7) for i in range(n)])
    weights = [1/a[i][i] for i in range(n)]
    return a, v, weights


def serial(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, dict):
        return {key: serial(item) for key, item in value.items()}
    if isinstance(value, list):
        return [serial(item) for item in value]
    return value
