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
        restart_reasons = reasons(step, eta, maxiter)
        why = ['ALL_UPDATE_GATE']
        if why:
            checked_q, fresh, cp = checkpoint(step, why, eta, q, r)
            if cp['online_candidate']:
                state['steps'][-1]['transition'] = 'RETURN_ONLINE_CANDIDATE'
                return checked_q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='FP32_ONLINE_GATE'), state
            if step == maxiter:
                state['steps'][-1]['transition'] = 'RETURN_CAP'
                return checked_q, dict(status='ITERATION_CAP', reason=why), state
        # Extra failed acceptance probes do not perturb the recurrence.
        # Original PERIOD16 / recursive-trigger residual replacement is retained.
        if restart_reasons:
            q = checked_q
            r = fresh
            save(state, 'replacement_r32', r)
            cp['restart'] = True
            cp['restart_reasons'] = restart_reasons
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
