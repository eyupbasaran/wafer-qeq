"""FP32-only maintained Jacobi recurrence and independent-of-reference stopping.

Adapted from qualified stabilize.py c99f0169d5852b356b63d91e2b2a59386fb6aeade3fa0fe948e270699d17efa8.
No loaders, reference values, wider arithmetic, process launches or source entrypoint.
"""
from collections import Counter
import numpy as np
from blocked_model import BlockedRows
from kahan_model import KahanRows

ARMS = ('csr', 'pairwise', 'blocked', 'kahan_hq')
ONLINE_TOL = np.float32(5e-7)
U32 = np.float32(2.**-24)
PERIOD = 16
MAXITER = 200


def require(value, message):
    if not bool(value):
        raise ValueError(message)


class NumericalBreakdown(ValueError):
    """A finite-precision arithmetic/positivity failure after valid setup."""


def require_numeric(value, message):
    if not bool(value):
        raise NumericalBreakdown(message)


class PairwiseRows:
    """Canonical FP32 products, per-row next-power-of-two +0 padding."""
    def __init__(self, H):
        require(H.format == 'csr' and H.dtype == np.float32, 'FP32 CSR tree input')
        require(H.has_sorted_indices and H.has_canonical_format, 'Canonical tree rows')
        lengths = np.diff(H.indptr).astype(np.int64)
        widths = np.array([1 << (max(1, int(n))-1).bit_length() for n in lengths], dtype=np.int64)
        self.n = H.shape[0]
        self.groups = []
        self.active_products = int(H.nnz)
        self.additions = int(np.sum(widths-1))
        self.padding = int(np.sum(widths)-H.nnz)
        self.maximum_width = int(widths.max()) if len(widths) else 1
        self.scratch_bytes_per_processed_row = 4*self.maximum_width
        for width in np.unique(widths):
            rows = np.flatnonzero(widths == width)
            positions = H.indptr[rows, None]+np.arange(int(width))[None, :]
            active = positions < H.indptr[rows+1, None]
            ids = positions[active]
            self.groups.append((rows, int(width), active, H.indices[ids].copy(), H.data[ids].copy()))

    def __call__(self, vector):
        require(vector.dtype == np.float32 and vector.shape == (self.n,), 'FP32 tree vector')
        out = np.empty(self.n, dtype=np.float32)
        for rows, width, active, columns, values in self.groups:
            terms = np.zeros((len(rows), width), dtype=np.float32)
            terms[active] = np.multiply(values, vector[columns], dtype=np.float32)
            while terms.shape[1] > 1:
                terms = np.add(terms[:, 0::2], terms[:, 1::2], dtype=np.float32)
            out[rows] = terms[:, 0]
        return out


class Ops:
    """The prior FP32 primitive order, without its host certificates/helpers."""
    def __init__(self, H, chi, B, w, arm):
        require(arm in ARMS, 'Fixed arm')
        require(H.format == 'csr' and H.shape[0] == H.shape[1] > 0, 'Square CSR')
        require(H.has_sorted_indices and H.has_canonical_format, 'Canonical CSR')
        require(H.dtype == chi.dtype == B.dtype == w.dtype == np.float32, 'FP32 input contract')
        n = H.shape[0]
        require(chi.shape == B.shape == w.shape == (n,), 'Jacobi vectors only')
        require(all(np.isfinite(v).all() for v in (H.data, chi, B, w)), 'Finite inputs')
        require(np.all(B > 0) and np.array_equal(B.view(np.uint32), w.view(np.uint32)), 'Preserved positive Jacobi w=B1')
        self.H = H
        self.chi = chi
        self.B = B
        self.w = w
        self.arm = arm
        self.count = Counter()
        self.tree = PairwiseRows(H) if arm == 'pairwise' else None
        self.blocked = BlockedRows(H) if arm == 'blocked' else None
        self.kahan = KahanRows(H) if arm == 'kahan_hq' else None
        self.partial_history = []

    def sum32(self, v, purpose):
        self.count['sum32_'+purpose] += 1
        self.count['global_scalar_reductions_fp32'] += 1
        return np.sum(np.ascontiguousarray(v, dtype=np.float32), dtype=np.float32)

    def dot(self, a, b, purpose):
        self.count['dot32_'+purpose] += 1
        return self.sum32(self.mul(a, b, 'dot_products'), purpose)

    def div(self, a, b, purpose):
        self.count['division32_'+purpose] += 1
        return np.divide(np.float32(a), np.float32(b), dtype=np.float32)

    def norm(self, v, purpose):
        value = self.dot(v, v, purpose)
        self.count['sqrt32_'+purpose] += 1
        return np.sqrt(value, dtype=np.float32)

    def mul(self, a, b, purpose):
        self.count['vector32_multiply_'+purpose] += 1
        return np.multiply(a, b, dtype=np.float32)

    def add(self, a, b, purpose):
        self.count['vector32_add_'+purpose] += 1
        return np.add(a, b, dtype=np.float32)

    def sub(self, a, b, purpose):
        self.count['vector32_subtract_'+purpose] += 1
        return np.subtract(a, b, dtype=np.float32)

    def neg(self, a, purpose):
        self.count['vector32_negate_'+purpose] += 1
        return np.negative(a, dtype=np.float32)

    def project(self, v, purpose, passes=1):
        require(v.dtype == np.float32, 'Projection dtype')
        for _ in range(passes):
            self.count['projection32_'+purpose] += 1
            mean = self.div(self.sum32(v, 'projection_'+purpose), len(v), 'projection_'+purpose)
            v = self.sub(v, mean, 'projection_'+purpose)
        return v

    def Hproduct(self, v, purpose):
        require(v.dtype == np.float32, 'FP32 matrix vector')
        self.count['H32_'+purpose] += 1
        self.count['coefficient_multiplications_'+purpose] += int(self.H.nnz)
        if purpose == 'checkpoint' and self.kahan is not None:
            self.count['kahan_products_checkpoint'] += 1
            self.count['kahan_add_sub_operations_checkpoint'] += 4*int(self.H.nnz)
            out = self.kahan(v)
        elif purpose == 'checkpoint' and self.blocked is not None:
            self.count['blocked_checkpoint_H_attempts'] += 1
            out, partials = self.blocked.apply(v, counts=self.count)
            self.count['blocked_checkpoint_H_completed'] += 1
            self.count['blocked_local_padding_lanes_checkpoint'] += self.blocked.stats['local_positive_zero_padding']
            self.count['blocked_global_padding_lanes_checkpoint'] += self.blocked.stats['global_positive_zero_padding']
            self.partial_history.append(partials.copy())
        elif purpose == 'checkpoint' and self.tree is not None:
            self.count['pairwise_tree_additions_checkpoint'] += self.tree.additions
            self.count['pairwise_padding_lanes_checkpoint'] += self.tree.padding
            out = self.tree(v)
        else:
            self.count['csr_products_'+purpose] += 1
            # This records logical CSR accumulation, not uninspected hardware instructions.
            self.count['csr_logical_accumulated_entries_'+purpose] += int(self.H.nnz)
            out = self.H @ v
        require(out.dtype == np.float32, 'Sparse product dtype')
        return out

    def precondition(self, r, d):
        self.count['base_inverse_actions'] += 1
        self.count['base_inverse_vector32_multiplications'] += 1
        y = np.multiply(self.B, r, dtype=np.float32)
        c = self.div(self.sum32(y, 'constraint'), d, 'constraint')
        z = self.sub(y, self.mul(self.w, c, 'constraint'), 'constraint')
        rho = self.dot(r, z, 'rho')
        self.count['constrained_inverse_actions'] += 1
        return y, z, rho

    def online(self, q, den):
        hp = self.Hproduct(q, 'checkpoint')
        raw = self.add(hp, self.chi, 'checkpoint_gradient')
        fresh = self.neg(self.project(raw, 'replacement', 2), 'replacement')
        num = self.norm(fresh, 'online_norm')
        eta = self.div(num, den, 'online_ratio') if den != 0 else num
        self.count['vector32_abs_online_charge'] += 1
        charge_sum = self.sum32(q, 'online_charge')
        l1 = self.sum32(np.abs(q), 'online_abs_charge')
        self.count['scalar32_abs_online_charge'] += 1
        if l1 == 0:
            require(np.all(q == 0), 'Zero L1 requires zero charge')
            xi = np.float32(0)
        else:
            xi = self.div(np.abs(charge_sum), l1, 'online_neutrality')
        require_numeric(np.isfinite(hp).all() and np.isfinite(fresh).all() and
                all(np.isfinite(v) for v in (eta, charge_sum, l1, xi)), 'Finite online quantities')
        return hp, raw, fresh, eta, charge_sum, l1, xi


def reasons(k, eta, maxiter):
    result = []
    if k % PERIOD == 0:
        result.append('PERIOD16')
    if eta <= ONLINE_TOL:
        result.append('RECURSIVE_CANDIDATE')
    if k == maxiter:
        result.append('CAP')
    return result


def save(state, key, value):
    state['trace'].setdefault(key, []).append(np.asarray(value).copy())


def iterate(H, chi, B, w, arm, q_initial, maxiter=MAXITER, state=None, guard=None):
    require(type(maxiter) is int and 0 < maxiter <= MAXITER, 'Bounded update cap')
    state = {} if state is None else state
    guard = (lambda: None) if guard is None else guard
    guard()
    op = Ops(H, chi, B, w, arm)
    state.update(op=op, trace={}, checkpoints=[], preconditioners=[], steps=[], counts=op.count)
    require(arm == 'kahan_hq', 'One fixed previous-charge Kahan arm')
    require(isinstance(q_initial, np.ndarray) and q_initial.dtype == np.float32 and
            q_initial.shape == chi.shape and np.isfinite(q_initial).all(), 'Explicit finite FP32 initial charge')
    q = q_initial.copy()
    save(state, 'initial_q_input', q)
    state['last_q'] = q.copy()
    r = op.neg(op.project(chi, 'initial', 2), 'initial')
    den = op.norm(r, 'recursive_denominator')
    d = op.sum32(w, 'constraint_setup')
    state.update(denominator=den, d=d)
    save(state, 'initial_projected_rhs', r)
    require_numeric(np.isfinite(den) and np.isfinite(d) and d > 0, 'Positive finite setup')

    def prec(residual, origin, step):
        y, z, rho = op.precondition(residual, d)
        state['preconditioners'].append(dict(origin=origin, step=step,
            trace_index=len(state['preconditioners'])))
        for key, value in [('prec_r', residual), ('prec_y', y), ('prec_z', z), ('prec_rho', rho)]:
            save(state, key, value)
        require_numeric(np.isfinite(z).all() and np.isfinite(rho) and rho > 0, 'Nonpositive/nonfinite r^T C r')
        return z, rho

    def checkpoint(step, why, recursive_eta, q, r):
        guard()
        before = dict(op.count)
        save(state, 'checkpoint_q_before', q)
        save(state, 'checkpoint_r_before', r)
        q = op.project(q, 'charge_checkpoint', 2)
        state['last_q'] = q.copy()
        save(state, 'checkpoint_q_after', q)
        hp, raw, fresh, eta, s, l1, xi = op.online(q, den)
        for key, value in [('checkpoint_Hq32', hp), ('checkpoint_g32', raw),
                           ('checkpoint_r_fresh32', fresh), ('checkpoint_eta32', eta),
                           ('checkpoint_charge_sum32', s), ('checkpoint_charge_l1_32', l1),
                           ('checkpoint_xi32', xi)]:
            save(state, key, value)
        passed = bool(eta <= ONLINE_TOL and xi <= U32)
        record = dict(step=step, reasons=why, recursive_eta=None if recursive_eta is None else float(recursive_eta),
            eta_online=float(eta), charge_sum_online=float(s), charge_l1_online=float(l1),
            xi_online=float(xi), online_candidate=passed, counts_before=before,
            counts_after_online=dict(op.count), restart=False)
        state['checkpoints'].append(record)
        state['endpoint_online'] = dict(eta_online=float(eta), charge_sum_online=float(s),
            charge_l1_online=float(l1), xi_online=float(xi))
        return q, fresh, record

    # At step zero checkpoint_r_before is the projected RHS, not a preexisting
    # recurrence residual. Only the freshly evaluated residual starts PCG.
    op.count['initial_paid_checkpoints'] += 1
    before_initial = dict(op.count)
    q, r, initial_check = checkpoint(0, ['INITIAL_PAID_CHECKPOINT'], None, q, r)
    initial_check['initial_r_before_semantics'] = 'negative two-pass projected chi, used only for denominator setup'
    state['initialization_counts'] = {key: value-before_initial.get(key, 0)
                                      for key, value in op.count.items() if value-before_initial.get(key, 0)}
    save(state, 'initial_r', r)
    if initial_check['online_candidate']:
        return q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='INITIAL_FP32_ONLINE_GATE'), state
    if den == 0:
        return q, dict(status='ZERO_RHS_ONLINE_CHECK_FAIL', reason='ZERO_PROJECTED_RHS'), state

    z, rho = prec(r, 'INITIAL', 0)
    p = z.copy()
    for step in range(1, maxiter+1):
        guard()
        state['steps'].append(dict(step=step, completed=False, transition=None))
        for key, value in [('step_q_before', q), ('step_r_before', r),
                           ('step_p_candidate', p), ('step_rho', rho)]:
            save(state, key, value)
        p = op.project(p, 'search', 2)
        save(state, 'step_p', p)
        hp = op.Hproduct(p, 'krylov')
        save(state, 'step_Hp', hp)
        php = op.dot(p, hp, 'pHp')
        save(state, 'step_pHp', php)
        require_numeric(np.isfinite(hp).all() and np.isfinite(php) and php > 0, 'Nonpositive/nonfinite p^T H p')
        v = op.project(hp, 'operator')
        save(state, 'step_PHp', v)
        pv = op.dot(p, v, 'pPHp')
        save(state, 'step_pPHp', pv)
        require_numeric(np.isfinite(pv) and pv > 0, 'Nonpositive/nonfinite p^T P H p')
        alpha = op.div(rho, pv, 'alpha')
        save(state, 'step_alpha', alpha)
        q = op.add(q, op.mul(alpha, p, 'q_update'), 'q_update')
        r = op.project(op.sub(r, op.mul(alpha, v, 'r_update'), 'r_update'), 'residual', 2)
        state['last_q'] = q.copy()
        for key, value in [('step_q_after', q), ('step_r_after', r)]:
            save(state, key, value)
        require_numeric(np.isfinite(q).all() and np.isfinite(r).all(), 'Nonfinite iterate')
        op.count['completed_updates'] += 1
        state['steps'][-1]['completed'] = True
        eta = op.div(op.norm(r, 'recursive_norm'), den, 'recursive_ratio')
        save(state, 'step_recursive_eta', eta)
        require_numeric(np.isfinite(eta), 'Finite recursive candidate ratio')
        why = reasons(step, eta, maxiter)
        if why:
            q, fresh, cp = checkpoint(step, why, eta, q, r)
            if cp['online_candidate']:
                state['steps'][-1]['transition'] = 'RETURN_ONLINE_CANDIDATE'
                return q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='FP32_ONLINE_GATE'), state
            if step == maxiter:
                state['steps'][-1]['transition'] = 'RETURN_CAP'
                return q, dict(status='ITERATION_CAP', reason=why), state
            r = fresh
            save(state, 'replacement_r32', r)
            cp['restart'] = True
            op.count['residual_replacements'] += 1
            op.count['restarts'] += 1
            z, rho = prec(r, 'RESTART', step)
            p = z.copy()
            cp['counts_after_restart'] = dict(op.count)
            state['steps'][-1]['transition'] = 'RESTART'
        else:
            z, newrho = prec(r, 'RECURRENCE', step)
            save(state, 'ordinary_rho_next', newrho)
            beta = op.div(newrho, rho, 'beta')
            save(state, 'ordinary_beta', beta)
            save(state, 'ordinary_beta_step', np.int64(step))
            p = op.add(z, op.mul(beta, p, 'p_update'), 'p_update')
            rho = newrho
            state['steps'][-1]['transition'] = 'BETA'
    raise AssertionError('Every cap returns through a checkpoint')


def arrays(state):
    result = {key: np.asarray(value) for key, value in state.get('trace', {}).items()}
    for key in ('last_q', 'denominator', 'd'):
        if key in state:
            result[key] = np.asarray(state[key])
    if state.get('op') is not None and state['op'].arm == 'blocked':
        result['checkpoint_block_partials'] = np.asarray(state['op'].partial_history, dtype=np.float32)
    return result

