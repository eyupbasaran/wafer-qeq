"""Fixed FP32 pure-auxiliary iterative refinement; no file or reference access.

API: run_frame(..., state=None, emit=None) returns status/reason, s/t/q arrays,
updates {s,t}, refinement_rounds, checks/solves/events metadata, and counts.
emit(kind, label, arrays, metadata) receives NPZ-ready arrays and JSON metadata.
Counts have auxiliary (elementary PCG/replacement work), charge (unchanged
core.Ops counters, including denominator setup), and extra (predict/reconstruct/
RHS/correction-add work). Trace snapshots are instrumentation, not solver-copy
traffic; trace_copy_elements separately records them in extra.

Statuses: FIRST_ACCEPTED, BOTH_UPDATE_CAP, ROUND_CAP, STAGNATION,
NUMERICAL_BREAKDOWN. Only FIRST_ACCEPTED permits driver-owned history commit.
After every paid charge check precedence is ACCEPT, BOTH_UPDATE_CAP, ROUND_CAP,
STAGNATION. Inner PCG target precedes its update cap, including the last update.
Known positive-zero initial H is elided in the optimized derivative; all elisions are counted.
The source bnorm/eta and terminal Jacobi remain paid. Optimized terminal beta/d is skipped only when unused; its saved beta is an explicit zero sentinel.
"""
from collections import Counter
import numpy as np

F = np.float32
MAX_UPDATES = 400
MAX_ROUNDS = 8
SOURCE_TOL = F(1e-6)
RHO_FRACTION = F(0.01)
STATUSES = ('FIRST_ACCEPTED', 'BOTH_UPDATE_CAP', 'ROUND_CAP', 'STAGNATION',
            'NUMERICAL_BREAKDOWN')


class NumericalBreakdown(ValueError):
    pass


def require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def numeric(ok, message):
    if not bool(ok):
        raise NumericalBreakdown(message)


def finite(value):
    return bool(np.isfinite(value).all())


def samebits(a, b):
    return bool(np.array_equal(a.view(np.uint32), b.view(np.uint32)))


def run_frame(H, chi, B, w, sh, th, core, guard=lambda: None, state=None,
              emit=None):
    """One frame; histories never mutate. See module docstring and event schema.

prediction/predictor: sh,th,s0,t0,b_s,b_t,projected_rhs,den.
solve/<rhs>-initial or <rhs>-refine-NN: b,x0,Hx0,bnorm,rho_target,
 x,r,z,d,Hd,rho,eta,alpha,beta,dHd. Vector states are [updates+1,n],
 Hd [updates,n]; scalar states/steps are corresponding one-dimensional arrays.
residual/<rhs>-residual-NN: x,Hx,r,z,rho0,rho_target; a frozen record has x only.
commit/round-NN: s_before,t_before,delta_s,delta_t,s,t.
check/check-NN: qraw,u,sum_s,sum_t,q,Hq,g,r_fresh,eta,charge_sum,l1,xi,den.
Every event carries counts_before/counts_after and cumulative updates. Solves
also report kind/target_mode/status/budget/updates; residual disposition is
ACTIVE, EXACT_ZERO, or BUDGET_EXHAUSTED. Records are emitted before return.
Failure while a solve is active emits its partial trace; state retains any
unfinished unit for driver-side resource/exception capture.
"""
    state = {} if state is None else state
    emit = (lambda kind, label, arrays, metadata: None) if emit is None else emit
    require(sh.dtype == th.dtype == F and sh.shape == th.shape == (4, chi.size),
            'Four private FP32 history slots')
    require(finite(sh) and finite(th), 'Finite histories')
    require(core.ONLINE_TOL == F(5e-7) and core.U32 == F(2**-24),
            'Frozen final charge tolerances')
    guard()
    op = core.Ops(H, chi, B, w, 'kahan_hq')
    n = chi.size
    aux, extra = Counter(), Counter()
    updates = dict(s=0, t=0)
    result = dict(status='STARTED', reason=None, s=None, t=None, q=None,
                  updates=updates, refinement_rounds=0, checks=[], solves=[], events=[])
    state.update(result)

    def counts():
        return dict(auxiliary=dict(aux), charge=dict(op.count), extra=dict(extra))

    def sync():
        result['counts'] = counts()
        state.update(result)

    def snapshot(value):
        array = np.asarray(value).copy()
        extra['trace_copy_elements'] += int(array.size)
        return array

    def event(kind, label, arrays, metadata, before):
        sync()
        record = dict(metadata, kind=kind, label=label,
                      counts_before=before, counts_after=counts(),
                      cumulative_updates=dict(updates))
        emit(kind, label, arrays, record)
        result['events'].append(record)
        if kind == 'solve': result['solves'].append(record)
        if kind == 'check': result['checks'].append(record)
        sync()
        return record

    def mul(a, b, category='vector_multiplies'):
        out = np.multiply(a, b, dtype=F)
        aux[category] += int(np.size(out))
        return out

    def add(a, b):
        out = np.add(a, b, dtype=F); aux['vector_add_sub'] += int(np.size(out))
        return out

    def sub(a, b):
        out = np.subtract(a, b, dtype=F); aux['vector_add_sub'] += int(np.size(out))
        return out

    def dot(a, b):
        terms = mul(a, b, 'dot_scalar_multiplies')
        aux['logical_sum_reductions'] += 1
        return _matched_sum(np.ascontiguousarray(terms))

    def sqrt(value):
        aux['scalar_square_roots'] += 1
        return np.sqrt(value, dtype=F)

    def div(a, b):
        aux['scalar_divisions'] += 1
        return np.divide(a, b, dtype=F)

    def inverse(r):
        aux['inverse_actions'] += 1
        return mul(r, B, 'inverse_scalar_multiplies')

    def csr(v, role):
        guard(); aux[role] += 1; aux['source_returned_matvecs'] += 1
        aux['H_coefficient_multiplies'] += int(H.nnz)
        out = _matched_product(H,v,'naive',role)
        numeric(out.dtype == F and finite(out), 'Finite FP32 CSR result')
        return out

    def kahan(v):
        guard(); aux['fresh_residual_H_products'] += 1
        aux['H_coefficient_multiplies'] += int(H.nnz)
        aux['neumaier_fresh_residual_products'] += 1
        out = op.kahan(v)
        numeric(out.dtype == F and finite(out), 'Finite FP32 Kahan residual product')
        return out

    def pcg(rhs, b, x0, role, round_index, rho_target=F(0)):
        before = counts()
        budget = MAX_UPDATES - updates[rhs]
        require(budget > 0, 'No invocation for an exhausted RHS')
        label = rhs + ('-initial' if role == 'initial' else f'-refine-{round_index:02d}')
        target_mode = 'SOURCE_ETA_1E6' if role == 'initial' else 'RHO_FRACTION_001'
        trace = {key: [] for key in ('x','r','z','d','Hd','rho','eta','alpha','beta','dHd')}
        saved = dict(b=snapshot(b), x0=snapshot(x0), rho_target=np.asarray(rho_target, dtype=F))
        state['active_solve'] = dict(label=label, arrays=saved, trace=trace, role=role)
        state['phase'] = label
        local_updates = 0

        def pack():
            out = dict(saved)
            for key, values in trace.items():
                shape = (-1, n) if key in ('x','r','z','d','Hd') else (-1,)
                out[key] = np.asarray(values, dtype=F).reshape(shape)
            return out

        def endpoint():
            for key, value in (('x',x),('r',r),('z',z),('d',d),('rho',rho),('eta',eta)):
                numeric(finite(value), 'Finite PCG endpoint ' + key)
                trace[key].append(snapshot(value))
            numeric(rho >= 0 and (rho > 0 or np.all(r == 0)),
                    'Zero preconditioned rho with nonzero residual')

        def target():
            return bool(eta <= SOURCE_TOL) if role == 'initial' else bool(rho <= rho_target)

        try:
            aux['pcg_invocations'] += 1
            aux['initial_x_copy_elements'] += n
            x = x0.copy()
            if np.all(x.view(np.uint32)==0):
                hx = np.zeros(n,dtype=F)
                aux['elided_positive_zero_initial_H_products'] += 1
            else:
                hx = csr(x, 'initial_H_products')
            aux['source_initializations' if role == 'initial' else 'correction_initializations'] += 1
            saved['Hx0'] = snapshot(hx)
            r = sub(b, hx); z = inverse(r)
            d = z.copy(); aux['initial_d_copy_elements'] += n
            bnorm = sqrt(dot(b,b)); rho = dot(r,z)
            numeric(finite(bnorm) and finite(rho) and rho >= 0,
                    'Finite nonnegative PCG initialization')
            saved['bnorm'] = np.asarray(bnorm, dtype=F)
            if bnorm == 0:
                numeric(np.all(r == 0), 'Zero RHS norm with nonzero residual')
                eta = F(0)
            else:
                eta = div(sqrt(rho), bnorm)
            endpoint()
            while not target() and local_updates < budget:
                state['phase'] = label
                aux['attempted_updates'] += 1
                hd = csr(d, 'krylov_H_products'); curvature = dot(d,hd)
                numeric(finite(curvature) and curvature > 0 and rho > 0,
                        'Positive active residual and curvature')
                alpha = div(rho,curvature)
                x = add(x,mul(alpha,d)); r = sub(r,mul(alpha,hd))
                z = inverse(r); newrho = dot(r,z)
                numeric(finite(newrho) and newrho >= 0, 'Finite nonnegative updated rho')
                eta = div(sqrt(newrho),bnorm)
                terminal_inner = bool(eta <= SOURCE_TOL) if role == 'initial' else bool(newrho <= rho_target)
                terminal_inner = terminal_inner or local_updates+1 >= budget
                if terminal_inner:
                    beta = F(0)  # unused trace sentinel; d stays at its last used value
                    aux['elided_terminal_direction_updates'] += 1
                else:
                    beta = div(newrho,rho); d = add(z,mul(beta,d))
                rho = newrho
                for key,value in (('Hd',hd),('alpha',alpha),('beta',beta),('dHd',curvature)):
                    trace[key].append(snapshot(value))
                local_updates += 1; updates[rhs] += 1; aux['completed_updates'] += 1
                endpoint()
                sync()
            status = 'INNER_CANDIDATE' if target() else 'INNER_UPDATE_CAP'
            record = event('solve', label, pack(), dict(rhs=rhs, role=role, round=round_index,
                target_mode=target_mode, status=status, budget=budget, updates=local_updates), before)
            state['active_solve'] = None
            return x, record
        except (NumericalBreakdown, FloatingPointError) as error:
            event('solve', label, pack(), dict(rhs=rhs, role=role, round=round_index,
                target_mode=target_mode, status='NUMERICAL_BREAKDOWN', budget=budget,
                updates=local_updates, error=str(error)), before)
            raise

    try:
        with np.errstate(over='raise', invalid='raise', divide='raise', under='ignore'):
            before = counts(); state['phase'] = 'prediction'
            s = np.subtract(np.multiply(F(4),np.add(sh[0],sh[2],dtype=F),dtype=F),
                np.add(np.multiply(F(6),sh[1],dtype=F),sh[3],dtype=F),dtype=F)
            t = np.add(th[2],np.multiply(F(3),np.subtract(th[0],th[1],dtype=F),dtype=F),dtype=F)
            numeric(finite(s) and finite(t), 'Finite predictions')
            extra['predictor_multiplies'] += 3*n; extra['predictor_add_sub'] += 5*n
            b_s = np.negative(chi,dtype=F); b_t = np.full(n,-1,dtype=F)
            extra['rhs_s_negations'] += n; extra['rhs_t_fill_elements'] += n
            projected_rhs = op.neg(op.project(chi,'initial',2),'initial')
            den = op.norm(projected_rhs,'recursive_denominator')
            numeric(finite(den) and den >= 0, 'Finite checkpoint denominator')
            result.update(s=s,t=t)
            event('prediction','predictor',dict(sh=sh,th=th,s0=s,t0=t,b_s=b_s,b_t=b_t,
                projected_rhs=projected_rhs,den=np.asarray(den,dtype=F)),dict(),before)
            for rhs,b in (('s',b_s),('t',b_t)):
                result[rhs],_ = pcg(rhs,b,result[rhs],'initial',0)

            unchanged = False
            for round_index in range(MAX_ROUNDS+1):
                result['refinement_rounds'] = round_index
                before = counts(); state['phase'] = f'check-{round_index:02d}'
                ss = _matched_sum(np.ascontiguousarray(result['s']))
                ts = _matched_sum(np.ascontiguousarray(result['t']))
                extra['reconstruction_reductions'] += 2
                numeric(finite(ss) and finite(ts) and ts != 0, 'Finite nonzero auxiliary t sum')
                u = np.divide(ss,ts,dtype=F); extra['reconstruction_divisions'] += 1
                qraw = np.subtract(result['s'],np.multiply(u,result['t'],dtype=F),dtype=F)
                extra['reconstruction_multiplies'] += n; extra['reconstruction_subtracts'] += n
                numeric(finite(u) and finite(qraw), 'Finite reconstructed charge')
                q = op.project(qraw,'charge_checkpoint',2)
                result['q'] = q
                guard(); hp,raw,fresh,eta,charge_sum,l1,xi = op.online(q,den)
                accepted = bool(eta <= core.ONLINE_TOL and xi <= core.U32)
                event('check',f'check-{round_index:02d}',dict(qraw=qraw,u=np.asarray(u),
                    sum_s=np.asarray(ss),sum_t=np.asarray(ts),q=q,Hq=hp,g=raw,r_fresh=fresh,
                    eta=np.asarray(eta),charge_sum=np.asarray(charge_sum),l1=np.asarray(l1),
                    xi=np.asarray(xi),den=np.asarray(den)),dict(round=round_index,
                    accepted=accepted,eta=float(eta),xi=float(xi),auxiliaries_unchanged=unchanged),before)
                # The paid check always precedes every terminal predicate.
                if accepted:
                    result.update(status='FIRST_ACCEPTED',reason='UNCHANGED_FINAL_CHARGE_GATE'); break
                if all(v == MAX_UPDATES for v in updates.values()):
                    result.update(status='BOTH_UPDATE_CAP',reason='CUMULATIVE_400_PER_RHS'); break
                if round_index == MAX_ROUNDS:
                    result.update(status='ROUND_CAP',reason='EIGHT_REFINEMENT_ROUNDS'); break
                if unchanged:
                    result.update(status='STAGNATION',reason='BOTH_AUXILIARY_BITS_UNCHANGED'); break

                next_round = round_index + 1
                round_before = counts()
                old = dict(s=result['s'],t=result['t'])
                deltas,dispositions = {},{}
                for rhs,b in (('s',b_s),('t',b_t)):
                    before = counts(); state['phase'] = f'{rhs}-residual-{next_round:02d}'
                    residual_arrays = dict(x=result[rhs])
                    state['active_residual'] = residual_arrays
                    try:
                        if updates[rhs] == MAX_UPDATES:
                            disposition = 'BUDGET_EXHAUSTED'
                        else:
                            hx = kahan(result[rhs]); residual_arrays['Hx'] = hx
                            r = sub(b,hx); residual_arrays['r'] = r
                            z = inverse(r); residual_arrays['z'] = z
                            rho0 = dot(r,z); residual_arrays['rho0'] = np.asarray(rho0)
                            numeric(finite(r) and finite(z) and finite(rho0) and rho0 >= 0,
                                    'Finite replacement residual')
                            exact_zero = bool(np.all(r == 0))
                            numeric(rho0 > 0 or exact_zero, 'Zero fresh rho with nonzero residual')
                            target = mul(RHO_FRACTION,rho0,'scalar_multiplies')
                            disposition = 'EXACT_ZERO' if exact_zero else 'ACTIVE'
                            residual_arrays['rho_target'] = np.asarray(target)
                    except (NumericalBreakdown,FloatingPointError) as error:
                        event('residual',f'{rhs}-residual-{next_round:02d}',residual_arrays,
                            dict(rhs=rhs,round=next_round,disposition='NUMERICAL_BREAKDOWN',
                                 error=str(error)),before)
                        raise
                    event('residual',f'{rhs}-residual-{next_round:02d}',residual_arrays,
                        dict(rhs=rhs,round=next_round,disposition=disposition),before)
                    state['active_residual'] = None
                    dispositions[rhs] = disposition
                    if disposition == 'ACTIVE':
                        zero = np.zeros(n,dtype=F); aux['correction_zero_start_fill_elements'] += n
                        delta,_ = pcg(rhs,r,zero,'refinement',next_round,target)
                        result[rhs] = np.add(result[rhs],delta,dtype=F)
                        extra['correction_commit_adds'] += n
                        numeric(finite(result[rhs]), 'Finite auxiliary correction commit')
                    else:
                        delta = np.zeros(n,dtype=F); extra['skipped_delta_fill_elements'] += n
                    deltas[rhs] = delta
                unchanged = samebits(old['s'],result['s']) and samebits(old['t'],result['t'])
                event('commit',f'round-{next_round:02d}',dict(s_before=old['s'],t_before=old['t'],
                    delta_s=deltas['s'],delta_t=deltas['t'],s=result['s'],t=result['t']),
                    dict(round=next_round,dispositions=dispositions,unchanged=unchanged,
                         counts_scope='entire_round_including_nested_residual_and_solve_events'),round_before)
    except (NumericalBreakdown, FloatingPointError, core.NumericalBreakdown) as error:
        result.update(status='NUMERICAL_BREAKDOWN',reason=str(error))
    sync()
    return result
