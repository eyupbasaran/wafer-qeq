"""Independent saved-FP32-trace checker. Never imports or calls the solver.

Source I/O and reference loading are deliberately absent. The parent-controlled
actual-evidence entrypoint may supply authenticated saved arrays after termination.
"""
from independent_association import SegmentedBlockAudit, kahan_rows
from collections import Counter
import math
import numpy as np

F = np.float32
TOL = F(5e-7)
UNIT = F(2.0**-24)


def check(value, why):
    if not bool(value):
        raise AssertionError(why)


def same(a, b, why):
    a, b = np.asarray(a), np.asarray(b)
    check(a.dtype == b.dtype and a.shape == b.shape, why + ' shape/dtype')
    check(np.array_equal(a.view(np.uint32), b.view(np.uint32)), why + ' bits')


def sum32(v):
    return np.sum(np.ascontiguousarray(v, dtype=F), dtype=F)


def mul(a, b):
    return np.multiply(a, b, dtype=F)


def add(a, b):
    return np.add(a, b, dtype=F)


def sub(a, b):
    return np.subtract(a, b, dtype=F)


def div(a, b):
    return np.divide(F(a), F(b), dtype=F)


def dot(a, b):
    return sum32(mul(a, b))


def norm(a):
    return np.sqrt(dot(a, a), dtype=F)


def project(a, passes=2):
    for _ in range(passes):
        a = sub(a, div(sum32(a), len(a)))
    return a


def pairwise_rows(H, x):
    """Separate row-by-row implementation; no production grouping is reused."""
    y = np.empty(H.shape[0], dtype=F)
    for row in range(H.shape[0]):
        lo, hi = H.indptr[row:row+2]
        width = 1 << (max(1, int(hi-lo))-1).bit_length()
        lane = np.zeros(width, dtype=F)
        lane[:hi-lo] = mul(H.data[lo:hi], x[H.indices[lo:hi]])
        while len(lane) > 1:
            lane = add(lane[::2], lane[1::2])
        y[row] = lane[0]
    return y


class Ledger:
    """Declarative arithmetic-cost grammar, separate from numerical evaluation."""
    def __init__(self, H, arm):
        self.c = Counter()
        self.nnz = H.nnz
        widths = [1 << (max(1, int(n))-1).bit_length() for n in np.diff(H.indptr)]
        self.tree_adds = sum(w-1 for w in widths)
        self.pad = sum(widths)-H.nnz
        self.arm = arm
        self.blocked = SegmentedBlockAudit(H) if arm == 'blocked' else None

    def inc(self, key, n=1): self.c[key] += n
    def vector(self, kind, purpose): self.inc('vector32_'+kind+'_'+purpose)
    def sum(self, p):
        self.inc('sum32_'+p); self.inc('global_scalar_reductions_fp32')
    def divide(self, p): self.inc('division32_'+p)
    def dot(self, p):
        self.inc('dot32_'+p); self.vector('multiply', 'dot_products'); self.sum(p)
    def norm(self, p): self.dot(p); self.inc('sqrt32_'+p)
    def projection(self, p, passes=2):
        for _ in range(passes):
            self.inc('projection32_'+p); self.sum('projection_'+p)
            self.divide('projection_'+p); self.vector('subtract', 'projection_'+p)
    def h(self, p):
        self.inc('H32_'+p); self.inc('coefficient_multiplications_'+p, self.nnz)
        if p == 'checkpoint' and self.arm == 'blocked':
            stats = self.blocked.stats
            self.inc('blocked_checkpoint_H_attempts')
            self.inc('local_block_product_attempts', 40)
            self.inc('local_block_products_completed', 40)
            self.inc('blocked_active_products_completed', self.nnz)
            self.inc('blocked_local_tree_additions_completed', stats['local_tree_additions'])
            self.inc('blocked_global_tree_additions_completed', stats['global_tree_additions'])
            self.inc('blocked_checkpoint_H_completed')
            self.inc('blocked_local_padding_lanes_checkpoint', stats['local_positive_zero_padding'])
            self.inc('blocked_global_padding_lanes_checkpoint', stats['global_positive_zero_padding'])
        elif p == 'checkpoint' and self.arm == 'kahan_hq':
            self.inc('kahan_products_checkpoint')
            self.inc('kahan_add_sub_operations_checkpoint', 4*self.nnz)
        elif p == 'checkpoint' and self.arm == 'pairwise':
            self.inc('pairwise_tree_additions_checkpoint', self.tree_adds)
            self.inc('pairwise_padding_lanes_checkpoint', self.pad)
        else:
            self.inc('csr_products_'+p); self.inc('csr_logical_accumulated_entries_'+p, self.nnz)
    def prec(self):
        self.inc('base_inverse_actions'); self.inc('base_inverse_vector32_multiplications')
        self.sum('constraint'); self.divide('constraint'); self.vector('multiply', 'constraint')
        self.vector('subtract', 'constraint'); self.dot('rho'); self.inc('constrained_inverse_actions')
    def setup(self):
        self.projection('initial'); self.vector('negate', 'initial')
        self.norm('recursive_denominator'); self.sum('constraint_setup')
    def step(self):
        self.projection('search'); self.h('krylov'); self.dot('pHp')
        self.projection('operator', 1); self.dot('pPHp'); self.divide('alpha')
        for p in ('q_update', 'r_update'): self.vector('multiply', p)
        self.vector('add', 'q_update'); self.vector('subtract', 'r_update')
        self.projection('residual'); self.inc('completed_updates')
        self.norm('recursive_norm'); self.divide('recursive_ratio')
    def checkpoint(self, den, l1):
        self.projection('charge_checkpoint'); self.h('checkpoint')
        self.vector('add', 'checkpoint_gradient'); self.projection('replacement')
        self.vector('negate', 'replacement'); self.norm('online_norm')
        if den != 0: self.divide('online_ratio')
        self.inc('vector32_abs_online_charge'); self.sum('online_charge')
        self.sum('online_abs_charge'); self.inc('scalar32_abs_online_charge')
        if l1 != 0: self.divide('online_neutrality')
    def equals(self, observed, why):
        check(dict(self.c) == observed, why + ': ' + repr((dict(self.c), observed)))


def true_quality(H, chi, q, qref):
    """Offline only: represented H32/chi32, after the solver has terminated."""
    q64 = q.astype(np.float64)
    g = H.astype(np.float64) @ q64 + chi.astype(np.float64)
    r = g - math.fsum(g)/len(g)
    c = chi.astype(np.float64); c = c-math.fsum(c)/len(c)
    denominator = math.sqrt(math.fsum(float(v)*float(v) for v in c))
    numerator = math.sqrt(math.fsum(float(v)*float(v) for v in r))
    eta = numerator/denominator if denominator else numerator
    charge_sum = math.fsum(q64); l1 = math.fsum(abs(v) for v in q64)
    xi = abs(charge_sum)/l1 if l1 else (0.0 if np.all(q64 == 0) else math.inf)
    err = float(np.max(np.abs(q64-qref)))
    return dict(eta_true=eta, max_charge_error=err, charge_sum=charge_sum, xi_true=xi,
                joint_pass=bool(eta <= 1e-6 and err <= 1e-6 and xi <= 2**-24),
                old_absolute_neutrality_pass=bool(abs(charge_sum) <= 1e-10))


def audit_trace(H, chi, B, w, arm, a, record, maxiter=200, qref=None, guard=lambda:None, q_initial=None):
    """Check completed online/cap records without an iterative solver replay.

    Numerical-breakdown partials are intentionally a separate, non-success
    disposition; this checker rejects them instead of inventing missing history.
    """
    guard()
    check(arm == 'kahan_hq', 'one previous-charge Kahan arm')
    check(record['status'] in ('ONLINE_CANDIDATE_RETURNED', 'ITERATION_CAP',
          'CAP_WITHOUT_ONLINE_CANDIDATE', 'ZERO_RHS_ONLINE_CHECK_FAIL'), 'completed status')
    check(H.dtype == F and H.has_canonical_format and H.has_sorted_indices, 'H contract')
    for name, v in a.items():
        if name == 'ordinary_beta_step': check(v.dtype == np.int64, 'integer step IDs')
        else: check(v.dtype == F and np.isfinite(v).all(), name+' FP32 finite')
    check(chi.dtype == B.dtype == w.dtype == F and np.all(B > 0), 'input ABI')
    same(B, w, 'Jacobi w')
    n = len(chi); ledger = Ledger(H, arm); ledger.setup()
    r = np.negative(project(chi), dtype=F); den = norm(r); d = sum32(w)
    same(a['initial_projected_rhs'], r[None, :], 'fixed projected-chi denominator RHS')
    same(a['denominator'], np.asarray(den), 'denominator'); same(a['d'], np.asarray(d), 'd')
    check(isinstance(q_initial, np.ndarray) and q_initial.dtype == F and
          q_initial.shape == (n,) and np.isfinite(q_initial).all(), 'explicit initial-charge audit input')
    same(a['initial_q_input'], q_initial[None, :], 'candidate-owned incoming charge bits')
    q = q_initial.copy(); p = None; rho = None
    prec_index = cp_index = beta_index = restart_index = 0
    seen_candidates = []; quality = []; audit_h = 0
    events = record['preconditioner_events']; cps = record['checkpoints']; steps = record['steps']

    def prec(residual, origin, step):
        nonlocal prec_index
        ev = events[prec_index]
        check(ev == dict(origin=origin, step=step, trace_index=prec_index), 'preconditioner event')
        y = mul(B, residual); z = sub(y, mul(w, div(sum32(y), d))); rh = dot(residual, z)
        for name, v in [('r', residual), ('y', y), ('z', z), ('rho', rh)]:
            same(a['prec_'+name][prec_index], np.asarray(v), 'preconditioner '+name)
        check(rh > 0 and np.isfinite(rh), 'positive rho'); ledger.prec(); prec_index += 1
        return z, rh

    def checkpoint(k, why, recursive_eta, q_before, r_before):
        nonlocal cp_index, audit_h
        guard()
        cp = cps[cp_index]
        check(cp['step'] == k and cp['reasons'] == why, 'checkpoint step/reasons')
        check(cp['recursive_eta'] == (None if recursive_eta is None else float(recursive_eta)), 'checkpoint recursive ratio')
        ledger.equals(cp['counts_before'], 'checkpoint before ledger')
        q_after = project(q_before)
        if arm == 'blocked':
            partial, hp = ledger.blocked.apply(q_after)
            same(a['checkpoint_block_partials'][cp_index], partial, 'every blocked row partial')
        elif arm == 'kahan_hq':
            hp = kahan_rows(H, q_after)
        else:
            hp = pairwise_rows(H, q_after) if arm == 'pairwise' else H @ q_after
        audit_h += 1
        g = add(hp, chi); fresh = np.negative(project(g), dtype=F)
        eta = div(norm(fresh), den) if den else norm(fresh)
        s = sum32(q_after); l1 = sum32(np.abs(q_after)); xi = div(abs(s), l1) if l1 else F(0)
        values = dict(q_before=q_before, r_before=r_before, q_after=q_after,
            Hq32=hp, g32=g, r_fresh32=fresh, eta32=eta, charge_sum32=s, charge_l1_32=l1, xi32=xi)
        for name, v in values.items(): same(a['checkpoint_'+name][cp_index], np.asarray(v), 'checkpoint '+name)
        for key, v in [('eta_online', eta), ('charge_sum_online', s), ('charge_l1_online', l1), ('xi_online', xi)]:
            check(cp[key] == float(v), key+' JSON exact32')
        candidate = bool(eta <= TOL and xi <= UNIT)
        check(cp['online_candidate'] is candidate, 'online predicate')
        if candidate: seen_candidates.append(k)
        ledger.checkpoint(den, l1); ledger.equals(cp['counts_after_online'], 'checkpoint online ledger')
        if qref is not None:
            quality.append(dict(step=k, **true_quality(H, chi, q_after, qref))); audit_h += 1
        cp_index += 1
        guard()
        return q_after, fresh, cp

    ledger.inc('initial_paid_checkpoints')
    before_initial = dict(ledger.c)
    q, r, cp = checkpoint(0, ['INITIAL_PAID_CHECKPOINT'], None, q, r)
    check(cp.get('initial_r_before_semantics') ==
          'negative two-pass projected chi, used only for denominator setup', 'initial placeholder explicitly labeled')
    check(cp['restart'] is False and 'counts_after_restart' not in cp, 'initial checkpoint is not a restart')
    initialization = {key: value-before_initial.get(key, 0) for key, value in ledger.c.items()
                      if value-before_initial.get(key, 0)}
    check(record['initialization_counts'] == initialization, 'all paid initial-checkpoint primitive costs')
    same(a['initial_r'], r[None, :], 'fresh initial residual starts recurrence')
    initial_accept = cp['online_candidate']
    if initial_accept or den == 0:
        check(not steps and not events, 'initial return has no update/preconditioner')
        check(record['status'] == ('ONLINE_CANDIDATE_RETURNED' if initial_accept else
                                   'ZERO_RHS_ONLINE_CHECK_FAIL'), 'initial return disposition')
    else:
        p, rho = prec(r, 'INITIAL', 0)
        for index, event in enumerate(steps):
            guard()
            k = index+1
            check(event['step'] == k and event['completed'] is True and k <= maxiter, 'contiguous completed steps')
            values = dict(q_before=q, r_before=r, p_candidate=p, rho=rho)
            for name, v in values.items(): same(a['step_'+name][index], np.asarray(v), 'step input '+name)
            p2 = project(p); hp = H @ p2; audit_h += 1
            php = dot(p2, hp); v = project(hp, 1); pv = dot(p2, v)
            check(php > 0 and pv > 0, 'positive curvatures')
            alpha = div(rho, pv); q_next = add(q, mul(alpha, p2)); r_next = project(sub(r, mul(alpha, v)))
            eta = div(norm(r_next), den)
            values = dict(p=p2, Hp=hp, pHp=php, PHp=v, pPHp=pv, alpha=alpha,
                          q_after=q_next, r_after=r_next, recursive_eta=eta)
            for name, z in values.items(): same(a['step_'+name][index], np.asarray(z), 'step result '+name)
            ledger.step(); q, r = q_next, r_next
            why = (['PERIOD16'] if k % 16 == 0 else []) + (['RECURSIVE_CANDIDATE'] if eta <= TOL else []) + (['CAP'] if k == maxiter else [])
            if why:
                q, fresh, cp = checkpoint(k, why, eta, q, r)
                if cp['online_candidate'] or k == maxiter:
                    check(index == len(steps)-1, 'first online/cap stop is terminal')
                    check(not cp['restart'] and 'counts_after_restart' not in cp, 'terminal no restart')
                    check(event['transition'] == ('RETURN_ONLINE_CANDIDATE' if cp['online_candidate'] else 'RETURN_CAP'), 'terminal transition')
                    continue
                check(cp['restart'] is True and event['transition'] == 'RESTART', 'checkpoint restart')
                same(a['replacement_r32'][restart_index], fresh, 'replacement is same checkpoint residual')
                restart_index += 1; r = fresh
                ledger.inc('residual_replacements'); ledger.inc('restarts'); p, rho = prec(r, 'RESTART', k)
                ledger.equals(cp['counts_after_restart'], 'restart ledger')
            else:
                check(event['transition'] == 'BETA' and index < len(steps)-1, 'ordinary transition continues')
                z, next_rho = prec(r, 'RECURRENCE', k); beta = div(next_rho, rho)
                check(int(a['ordinary_beta_step'][beta_index]) == k, 'beta step link')
                same(a['ordinary_beta'][beta_index], np.asarray(beta), 'beta')
                same(a['ordinary_rho_next'][beta_index], np.asarray(next_rho), 'next rho')
                beta_index += 1; ledger.divide('beta'); ledger.vector('multiply', 'p_update'); ledger.vector('add', 'p_update')
                p = add(z, mul(beta, p2)); rho = next_rho
    check(cp_index == len(cps) and prec_index == len(events), 'all event coverage')
    for key, value in a.items():
        if key.startswith('step_'): check(len(value) == len(steps), key+' full step coverage')
        elif key.startswith('prec_'): check(len(value) == prec_index, key+' full prec coverage')
        elif key.startswith('checkpoint_'): check(len(value) == cp_index, key+' full checkpoint coverage')
        elif key.startswith('ordinary_'): check(len(value) == beta_index, key+' full beta coverage')
        elif key == 'replacement_r32': check(len(value) == restart_index, 'all replacements')
    if seen_candidates:
        check(seen_candidates == [cps[-1]['step']] and record['status'] == 'ONLINE_CANDIDATE_RETURNED', 'first online candidate status')
    else:
        check(record['status'] != 'ONLINE_CANDIDATE_RETURNED', 'no false online status')
        check((len(steps) == maxiter) or den == 0, 'cap or zero branch')
    same(a['last_q'], q, 'returned charge')
    ledger.equals(record['counts'], 'final full cost ledger')
    return dict(status='PASS_INDEPENDENT_COMPLETE_TRACE', updates=len(steps), checkpoints=cp_index,
        restarts=restart_index, beta_steps=beta_index, first_online_step=seen_candidates[0] if seen_candidates else None,
        initial_checkpoint_accepted=initial_accept, initialization_counts=initialization,
        audit_only_H_applications=audit_h, audit_krylov_H_applications=len(steps),
        audit_blocked_H_equivalents=cp_index if arm == 'blocked' else 0,
        audit_kahan_H_equivalents=cp_index if arm == 'kahan_hq' else 0,
        audit_canonical_H_products=cp_index if qref is not None else 0,
        checkpoint_quality=quality,
        endpoint_quality=quality[-1] if quality else None, counts=dict(ledger.c))
