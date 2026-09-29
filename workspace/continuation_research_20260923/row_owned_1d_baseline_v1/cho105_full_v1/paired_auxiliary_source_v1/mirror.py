"""Host control-flow mirror for toy/source tests, not a native prediction or CLI."""
from collections import Counter
import numpy as np

F = np.float32
ONLINE = F(5e-7)
NEUTRAL = F(2**-24)


def terminal(accepted, updates, round_index, unchanged):
    """Called only after a paid complete charge check."""
    if accepted:
        return 'FIRST_ACCEPTED'
    if tuple(updates) == (400, 400):
        return 'BOTH_UPDATE_CAP'
    if round_index == 8:
        return 'ROUND_CAP'
    if unchanged:
        return 'STAGNATION'
    return None


def regular(x):
    x = np.asarray(x)
    if x.dtype != np.dtype('f4') or not np.isfinite(x).all() or np.any((x != 0) & (np.abs(x) < np.finfo(F).tiny)):
        raise ValueError('Normal finite FP32 or zero')
    return x


def add(a, b): return regular(np.add(a, b, dtype=F))
def sub(a, b): return regular(np.subtract(a, b, dtype=F))
def mul(a, b): return regular(np.multiply(a, b, dtype=F))
def div(a, b): return regular(np.divide(a, b, dtype=F))[()]
def sqrt(a): return regular(np.sqrt(a, dtype=F))[()]


def run(chi, B, sum32, product, *, observer=None):
    """Fixed retained policy; injected toy/saved products, never reads a matrix/reference."""
    chi, B = regular(chi), regular(B)
    if chi.ndim != 1 or B.shape != chi.shape or np.any(B <= 0):
        raise ValueError('Matching positive diagonal inverse')
    n = len(chi); observe = (lambda *args: None) if observer is None else observer
    counts = Counter(); phase_counts = Counter(); solves = {}; checks = []; groups = []
    updates = [0, 0]; base = np.zeros((2, n), dtype=F)
    rhs_original = np.stack((np.negative(chi, dtype=F), np.full(n, -1, dtype=F)))
    changed = True

    def reduction(phase, terms):
        phase_counts[phase] += 1; counts['solver_SUM_calls'] += 1
        result = [F(0), F(0)]
        for lane, value in terms.items():
            result[lane] = F(sum32(np.ascontiguousarray(value)))
        return result

    def H(role, vectors):
        counts['H_traversals'] += 1
        counts['ordinary_traversals' if role == 'ordinary' else 'accurate_traversals'] += 1
        counts['ordinary_products' if role == 'ordinary' else 'accurate_products'] += len(vectors)
        out = {lane: regular(product(v, 'naive' if role == 'ordinary' else 'neumaier')) for lane, v in vectors.items()}
        observe('H', role, {lane: v.copy() for lane, v in vectors.items()}, out)
        return out

    def project(vector, first, second, changed_value=None):
        v = vector.copy()
        totals = reduction(first, {0: v})
        v = sub(v, div(totals[0], F(n)))
        totals = reduction(second, {0: v})
        return sub(v, div(totals[0], F(n)))

    counts['startup_guard'] += 1
    den_rhs = np.negative(project(chi, 0, 1), dtype=F)
    den = sqrt(reduction(2, {0: mul(den_rhs, den_rhs)})[0])

    def group(rhs, targets, round_index):
        nonlocal changed
        participating = tuple(sorted(rhs)); active = set(participating)
        x = np.zeros((2, n), dtype=F); r = np.zeros_like(x); z = np.zeros_like(x); d = np.zeros_like(x)
        rho = np.zeros(2, dtype=F); eta = np.zeros(2, dtype=F); local = [0, 0]
        records = {lane: {key: [] for key in ('x', 'r', 'z', 'd', 'Hd', 'rho', 'eta', 'alpha', 'beta', 'dHd')} for lane in participating}
        if participating:
            counts['PCG_groups'] += 1; counts['PCG_invocations'] += len(participating); counts['zero_H_elisions'] += len(participating)
            for lane in participating:
                r[lane] = sub(rhs[lane], F(0)); z[lane] = mul(r[lane], B); d[lane] = z[lane].copy()
            bnorm = np.asarray([sqrt(v) for v in reduction(10, {lane: mul(rhs[lane], rhs[lane]) for lane in participating})], dtype=F)
            rho[:] = reduction(11, {lane: mul(r[lane], z[lane]) for lane in participating})
        else:
            bnorm = np.zeros(2, dtype=F)

        def target(lane, value):
            return bool(eta[lane] <= F(1e-6)) if round_index == 0 else bool(value <= targets[lane])

        def endpoint(lane):
            if rho[lane] < 0 or (rho[lane] == 0 and np.any(r[lane] != 0)):
                raise ValueError('Zero rho with nonzero residual')
            for name, value in [('x', x[lane]), ('r', r[lane]), ('z', z[lane]), ('d', d[lane]), ('rho', rho[lane]), ('eta', eta[lane])]:
                records[lane][name].append(np.asarray(value).copy())

        for lane in participating:
            if bnorm[lane] == 0:
                if np.any(r[lane] != 0): raise ValueError('Zero RHS norm with nonzero residual')
                eta[lane] = F(0)
            else:
                eta[lane] = div(sqrt(rho[lane]), bnorm[lane])
            endpoint(lane)
            if target(lane, rho[lane]): active.remove(lane)
        ordinary_steps = 0
        while active:
            ordinary_steps += 1
            hd = H('ordinary', {lane: d[lane] for lane in sorted(active)})
            curv = reduction(20, {lane: mul(d[lane], hd[lane]) for lane in sorted(active)})
            alpha = {}
            for lane in sorted(active):
                if curv[lane] <= 0 or rho[lane] <= 0: raise ValueError('Nonpositive curvature/rho')
                alpha[lane] = div(rho[lane], curv[lane])
                x[lane] = add(x[lane], mul(alpha[lane], d[lane]))
                r[lane] = sub(r[lane], mul(alpha[lane], hd[lane]))
                z[lane] = mul(r[lane], B)
            newrho = reduction(21, {lane: mul(r[lane], z[lane]) for lane in sorted(active)})
            for lane in sorted(tuple(active)):
                eta[lane] = div(sqrt(newrho[lane]), bnorm[lane])
                updates[lane] += 1; local[lane] += 1
                if updates[lane] > 400: raise ValueError('Per-lane cap exceeded')
                if target(lane, newrho[lane]) or updates[lane] == 400:
                    beta = F(0); counts['terminal_direction_elisions'] += 1; active.remove(lane)
                else:
                    beta = div(newrho[lane], rho[lane]); d[lane] = add(z[lane], mul(beta, d[lane]))
                rho[lane] = newrho[lane]
                for name, value in [('Hd', hd[lane]), ('alpha', alpha[lane]), ('beta', beta), ('dHd', curv[lane])]:
                    records[lane][name].append(np.asarray(value).copy())
                endpoint(lane)
        changed = round_index == 0
        for lane in participating:
            old = base[lane].copy()
            base[lane] = x[lane] if round_index == 0 else add(base[lane], x[lane])
            changed |= not np.array_equal(old.view('u4'), base[lane].view('u4'))
            label = ('s' if lane == 0 else 't') + ('-initial' if round_index == 0 else f'-refine-{round_index:02d}')
            solves[label] = {name: np.asarray(values, dtype=F).reshape((-1, n) if name in ('x', 'r', 'z', 'd', 'Hd') else (-1,)) for name, values in records[lane].items()}
        groups.append({'round': round_index, 'updates': local, 'ordinary_traversals': ordinary_steps, 'participating': participating})

    group({0: rhs_original[0], 1: rhs_original[1]}, [F(0), F(0)], 0)
    for round_index in range(9):
        sums = reduction(30, {0: base[0], 1: base[1]})
        u = div(sums[0], sums[1]); qraw = sub(base[0], mul(u, base[1]))
        q = project(qraw, 31, 32, changed_value=changed)
        hq = H('charge', {0: q})[0]
        g = add(hq, chi); g = project(g, 33, 34)
        fresh = np.negative(g, dtype=F)
        norm = sqrt(reduction(35, {0: mul(fresh, fresh)})[0])
        eta = norm if den == 0 else div(norm, den)
        qsum = reduction(36, {0: q})[0]
        l1 = reduction(37, {0: np.abs(q)})[0]
        xi = F(0) if l1 == 0 else div(np.abs(qsum), l1)
        if l1 == 0 and np.any(q != 0): raise ValueError('Zero L1 with nonzero charge')
        accepted = bool(eta <= ONLINE and xi <= NEUTRAL)
        checks.append({'round': round_index, 'q': q.copy(), 'qraw': qraw.copy(), 'Hq': hq.copy(),
                       'g': g.copy(), 'r_fresh': fresh.copy(), 'eta': eta, 'xi': xi, 'accepted': accepted})
        reason = terminal(accepted, updates, round_index, not changed)
        if reason is not None:
            break
        eligible = tuple(lane for lane in (0, 1) if updates[lane] < 400)
        hx = H('fresh', {lane: base[lane] for lane in eligible})
        counts['fresh_groups'] += 1
        residual = {lane: sub(rhs_original[lane], hx[lane]) for lane in eligible}
        z = {lane: mul(residual[lane], B) for lane in eligible}
        rho = reduction(40, {lane: mul(residual[lane], z[lane]) for lane in eligible})
        targets = [F(0), F(0)]; active_rhs = {}
        for lane in eligible:
            if rho[lane] < 0 or (rho[lane] == 0 and np.any(residual[lane] != 0)):
                raise ValueError('Invalid fresh rho')
            targets[lane] = mul(F(.01), rho[lane])[()]
            if rho[lane] > 0: active_rhs[lane] = residual[lane]
        group(active_rhs, targets, round_index+1)
    counts['charge_checks'] = len(checks)
    counts['solver_SUM_calls'] += counts['startup_guard']
    counts['total_native_collectives'] = counts['solver_SUM_calls'] + 3*counts['H_traversals'] + 1
    return {'status': reason, 'updates': updates, 's': base[0].copy(), 't': base[1].copy(), 'q': q,
            'checks': checks, 'solves': solves, 'counts': dict(counts), 'phase_counts': dict(phase_counts), 'groups': groups,
            'native_prediction': False}
