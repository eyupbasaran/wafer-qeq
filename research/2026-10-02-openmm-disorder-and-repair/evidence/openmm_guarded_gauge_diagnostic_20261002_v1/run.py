"""Factorial diagnostic of guarded exit and projected-alpha on four exposed states."""
import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import time

R = Path(__file__).resolve().parent
W = R.parent
OLD = W / 'openmm_cg_gauge_replay_20261002_v1'
ALPHA = W / 'openmm_gauge_alpha_intervention_20261002_v1'
N = 32768
TAU = 1e-4
spec = importlib.util.spec_from_file_location('preserved_replay', OLD / 'run.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
P.R = R
P.G.ROOT = R
P.G.END = dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    with (R / name).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2)


def q_input(folder, name):
    payload = (folder / (name + '.bin')).read_bytes()
    assert len(payload) == 44 + 8 * N and payload[:8] == b'CPRBV1\0\0'
    n, points, factor, point, low, high = struct.unpack('<IIdIdd', payload[8:44])
    assert (n, points, factor, point) == (128, 1, 1.01, 0)
    return low, high, list(struct.unpack('<32768d', payload[44:]))


def bits(values):
    return struct.pack('<32768d', *values)


def run_case(fixture, arm, digest, old_case):
    low, high, q = q_input(OLD, fixture + '-00-initial')
    ev = P.Evaluator(fixture + '-' + arm, low, high, digest)
    grad = ev(q, 'initial')
    assert bits(grad) == bits(P.records(OLD, fixture + '-00-initial')[0]['gradient'])
    proj = P.project(grad)
    target = N * TAU * TAU
    trace = [{'phase': 'initial', 'recursive_rms': math.sqrt(P.norm2(proj) / N),
              'true_rms': P.true_rms(grad), 'charge_sum_e': math.fsum(q)}]
    reason = 'initial_residual_success' if P.norm2(proj) <= target else None
    first_direction_exact = None
    first_step_matches_prior = None
    updates = 0
    if reason is None:
        grad0 = ev([0.0] * N, 'zero')
        assert bits(grad0) == bits(P.records(OLD, fixture + '-01-zero')[0]['gradient'])
        qstep = [-x for x in proj]
        for iteration in range(16):
            rawap = ev(qstep, 'iter-' + str(iteration).zfill(2))
            if iteration == 0:
                first_direction_exact = bits(rawap) == bits(P.records(OLD, fixture + '-02-iter-00')[0]['gradient'])
                assert first_direction_exact
            ap = [x - y for x, y in zip(rawap, grad0)]
            norm = P.norm2(ap)
            row = {'iteration': iteration, 'ap_squared_norm': norm,
                   'ap_rms': math.sqrt(norm / N) if math.isfinite(norm) and norm >= 0 else None,
                   'would_trigger_old_small_Ap_success': norm <= target,
                   'recursive_rms_before': math.sqrt(P.norm2(P.project(grad)) / N)}
            if not norm > 0.0 or not math.isfinite(norm):
                reason = 'guarded_failure_direction_norm'
                row['exit'] = reason
                trace.append(row)
                break
            curvature = P.source_sum(p * a for p, a in zip(qstep, ap))
            row['curvature'] = curvature
            if not curvature > 0.0 or not math.isfinite(curvature):
                reason = 'guarded_failure_curvature'
                row['exit'] = reason
                trace.append(row)
                break
            inv = 1.0 / curvature
            alpha = 0.0
            numerator_gradient = grad if arm == 'guarded-exit' else proj
            for p, g in zip(qstep, numerator_gradient):
                alpha -= p * g
            alpha *= inv
            if not math.isfinite(alpha):
                reason = 'diagnostic_abort_nonfinite_alpha'
                row['exit'] = reason
                trace.append(row)
                break
            qnew = P.neutrality([x + alpha * p for x, p in zip(q, qstep)])
            if not all(math.isfinite(x) for x in qnew):
                reason = 'diagnostic_abort_nonfinite_charges'
                row['exit'] = reason
                trace.append(row)
                break
            q = qnew
            updates += 1
            if iteration == 0:
                if arm == 'guarded-exit':
                    assert alpha == old_case['trace'][1]['alpha']
                    # Every preserved original replay stopped after the first update.
                    prior = json.loads((OLD / (fixture + '-RESULT.json')).read_text(encoding='utf-8'))
                    first_step_matches_prior = bits(q) == bits(prior['charges_e'])
                else:
                    _, _, priorq = q_input(ALPHA, fixture + '-projected-alpha')
                    first_step_matches_prior = bits(q) == bits(priorq)
                assert first_step_matches_prior
            grad = [g + alpha * a for g, a in zip(grad, ap)]
            proj = P.project(grad)
            error = P.norm2(proj)
            row.update(alpha=alpha, recursive_rms_after=math.sqrt(error / N), charge_sum_e=math.fsum(q))
            if error <= target:
                reason = 'recursive_residual_success'
                row['exit'] = reason
                trace.append(row)
                break
            beta = P.source_sum(g * a for g, a in zip(proj, ap)) * inv
            if not math.isfinite(beta):
                reason = 'diagnostic_abort_nonfinite_beta'
                row['exit'] = reason
                trace.append(row)
                break
            qstep = P.project([beta * p - g for p, g in zip(qstep, proj)])
            row['beta'] = beta
            trace.append(row)
        if reason is None:
            reason = 'diagnostic_iteration_cap'
    final_gradient = ev(q, 'final')
    rms = P.true_rms(final_gradient)
    new = fixture in ['unequal-neg', 'unequal-pos-gauge']
    folder = W / ('openmm_gauge_factorial_20261002_v1' if new else 'openmm_official_response_challenge_20261002_v1')
    cold = P.records(folder, fixture + '-cg-cold')[1]['charges_e']
    dq = max(abs(x - y) for x, y in zip(q, cold))
    success = reason in ['initial_residual_success', 'recursive_residual_success']
    return {'fixture': fixture, 'arm': arm, 'reason': reason, 'reports_success': success,
            'updates': updates, 'readbacks': ev.calls, 'native_rms': rms, 'native_rms_over_tolerance': rms / TAU,
            'passes_native_residual': rms <= TAU, 'false_success': success and rms > TAU,
            'cold_charge_max_abs_difference_e': dq, 'cold_charge_gate_passed': dq <= 1e-7,
            'first_direction_words_equal_to_prior': first_direction_exact,
            'first_step_words_equal_to_prior': first_step_matches_prior,
            'old_official_replay_qualified': old_case['qualifies_numerically_corresponding'],
            'charge_sum_e': math.fsum(q), 'trace': trace, 'charges_e': q,
            'initial_input_sha256': sha(OLD / (fixture + '-00-initial.bin'))}


def main():
    start = time.monotonic()
    protocol = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    deadline = dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
    assert (deadline - P.G.now()).total_seconds() > 7020
    assert (P.G.END - P.G.now()).total_seconds() > 4800 + 300
    assert shutil.disk_usage(R).free > 12 * 1024**3 and P.G.guard_free() > 5 * 1024**3
    digest = sha(P.EXE)
    assert digest == '8fe0b26edf29f49010659df289b0fbd93620a3ba280ebd30ac37f979eec708b2'
    old = json.loads((OLD / 'RESULTS.json').read_text(encoding='utf-8'))
    sources = [R / 'protocol.json', Path(__file__), OLD / 'run.py', OLD / 'RESULTS.json',
               W / 'local_log_integrity_20261002_v1/guard_v2.py',
               W / 'openmm_reference_repair_20261002_v1/guarded-exit.patch']
    write('ADMISSION.json', {'utc': P.G.now().isoformat(), 'whole_bound_seconds': 7020,
          'source_sha256': {p.relative_to(W).as_posix(): sha(p) for p in sources},
          'reader_sha256': digest, 'new_native_compilation': False, 'official_solver_calls': 0, 'integration_steps': 0})
    results = []
    for fixture in protocol['fixtures']:
        old_case = next(c for c in old['cases'] if c['fixture'] == fixture)
        for arm in protocol['arms']:
            assert time.monotonic() - start < 4800
            result = run_case(fixture, arm, digest, old_case)
            write(fixture + '-' + arm + '-RESULT.json', result)
            compact = {k: v for k, v in result.items() if k != 'charges_e'}
            results.append(compact)
            print(json.dumps({k: v for k, v in compact.items() if k != 'trace'}), flush=True)
    assert sum(c['readbacks'] for c in results) <= 152
    write('RESULTS.json', {'utc': P.G.now().isoformat(), 'cases': results,
          'native_evaluations': sum(c['readbacks'] for c in results),
          'false_successes': sum(c['false_success'] for c in results),
          'true_residual_passes': sum(c['passes_native_residual'] for c in results),
          'seconds': time.monotonic() - start, 'official_solver_calls': 0, 'integration_steps': 0,
          'limits': protocol['limits']})


if __name__ == '__main__':
    main()
