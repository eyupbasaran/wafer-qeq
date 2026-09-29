"""Independent saved ABI8 terminal audit. No solver, SDK, transport or acceptance custody."""
import hashlib
import importlib.util
import math
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'runtime_tools/abi5/audit.py'
PARENT_SHA = '2f7fefc601356d37749a21feed1f9b30f146b1e857741159b8acdd60e58af419'
N, OWNERS = 105, 35
F = np.float32
POISON = np.uint32(0xdeadbeef)
SPEC = {name: (extent, 'u4') for name, extent in dict(
    aux_input_bits=6, aux_status=32, aux_vectors=54, aux_scalars=24, aux_phase_counts=48,
    operator_lifecycle=4, input_bits=6, output_bits=6, run_config=3, status=18,
    precheck_result=4, ready_result=4, done_result=4, sum_input_bits=2,
    sum_result_bits=4, sum_status=8, csr_values=16, csr_rowptr=4).items()}
SPEC.update(aux_time=(6, 'u2'), time_words=(6, 'u2'), csr_columns=(16, 'u2'))


def need(value, label):
    if not bool(value): raise ValueError(label)


def parent():
    raw = PARENT.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PARENT_SHA, 'Pinned independent CHO endpoint helper')
    name = 'paired_aux_retained_endpoint'
    spec = importlib.util.spec_from_file_location(name, PARENT)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    exec(compile(raw, str(PARENT), 'exec'), module.__dict__)
    return module


def load_problem():
    return parent().load_problem()


def normalize(capture):
    need(set(capture) == set(SPEC), 'Closed ABI8 terminal subset')
    out = {}
    for name, (extent, dtype) in SPEC.items():
        a = capture[name]
        need(isinstance(a, np.ndarray) and a.dtype == np.dtype(dtype) and a.shape in
             ((35, extent), (5, 7, extent)), 'Terminal shape/dtype ' + name)
        out[name] = a.reshape(35, extent).copy()
    return out


def ledger(capture, problem):
    p = parent(); c = normalize(capture); status = c['aux_status']
    s = list(map(int, status[-1])); reason = s[11]
    need(np.all(status[:, [0, 1, 2, 11, 21, 31]] == status[-1, [0, 1, 2, 11, 21, 31]]),
         'All-owner terminal lifecycle/reason consensus')
    need(s[0] == 1 and s[1] == 0 and s[2] == 101 and s[21] == 1 and s[31] == 8, 'Completed ABI8 terminal shape')
    need(1 <= reason <= 5, 'Known terminal classification')
    base = dict(reason=reason, updates={'s': s[5], 't': s[6]}, correction_rounds=s[10],
                checks=s[9], H_traversals=s[3], solver_guarded_SUM_calls=s[8],
                native_execution_proven=False, complete_runtime_matrix_persistence_verified=False)
    if reason == 5:
        return c, dict(base, status='REPORTED_NUMERICAL_OR_PROTOCOL_ERROR', clean=False,
                       representative_root_counts_only=True, local_error_counts=status[:, 7].tolist())
    need(np.all(status == status[-1]), 'All-owner clean auxiliary terminal status consensus')
    need(s[5] <= 400 and s[6] <= 400 and s[10] <= 8 and s[3] <= 825 and s[8] <= 4096, 'Fixed resource caps')
    need(s[7] == 0 and s[22] == 1 and s[3] == s[4], 'Clean completed consensus and H callbacks')
    H, S, U, C, R, W, A, G, FR, I, E = s[3], s[8], s[5]+s[6], s[9], s[10], s[12], s[13], s[16], s[17], s[18], s[20]
    need(C == R+1 and 1 <= C <= 9 and FR == R, 'Paid check and fresh-group chronology')
    need(1 <= G <= R+1 and G+1 <= I <= 2*G and s[19] == I, 'Independent PCG invocation/zero-H census')
    need(0 <= E <= min(I, U), 'Only nonempty inner solves elide terminal directions')
    need(W <= U <= 2*W and s[14] == U, 'Useful ordinary products and traversal census')
    need(A == FR+C and H == W+A and FR+C <= s[15] <= 2*FR+C, 'Accurate products and traversal census')
    need(S == 4+2*G+2*W+FR+8*C, 'Native solver ADD phase grammar including startup')
    need(s[28] == s[30] == 0 and s[29] in (0, 1), 'Reserved and global unchanged fields')
    phase = c['aux_phase_counts']; need(np.all(phase == phase[-1]), 'All-owner phase census')
    expected = np.zeros(48, dtype='u4')
    expected[[0, 1, 2]] = 1; expected[[10, 11]] = G; expected[[20, 21]] = W
    expected[30:38] = C; expected[40] = FR
    need(np.array_equal(phase[-1], expected) and int(expected.sum())+1 == S, 'Exact successful phase multiplicities')
    need(s[23] == 1 and s[24] == 0 and s[25] == 2, 'Terminal product is single-lane accurate charge H')
    need(np.all(c['operator_lifecycle'] == np.array([H, H, H, 0], dtype='u4')), 'All-owner H lifecycle')
    need(np.all(c['run_config'] == np.array([H, 1, 1], dtype='u4')), 'Last H mode/mask/epoch')
    for name in ('csr_values', 'csr_columns', 'csr_rowptr'):
        need(np.array_equal(c[name], problem['prefix'][name]), 'Frozen matrix prefix ' + name)
    input_expected = np.concatenate((problem['chi32_permuted'].reshape(35, 3), problem['B32_permuted'].reshape(35, 3)), axis=1).view('u4')
    need(np.array_equal(c['aux_input_bits'], input_expected), 'Immutable chi/B words')
    hstatus = c['status']
    for owner, actual in enumerate(hstatus):
        expected_h = np.array([1, 1, 0, 5, H, 1, 1, 1, 1, 3, int(c['csr_rowptr'][owner, 3]), 1,
                               int(owner == 34), int(owner == 34), 3, 7, 1, 1], dtype='u4')
        need(np.array_equal(actual, expected_h), 'Final H per-owner protocol')
    expected_pre = np.array([H, 1, 1, 0], dtype='f4').view('u4')
    expected_done = np.array([35, 35*H, 35, 0], dtype='f4').view('u4')
    need(np.all(c['precheck_result'] == expected_pre), 'Final H precheck')
    need(np.all(c['ready_result'] == expected_done) and np.all(c['done_result'] == expected_done), 'Final H guarded census')
    for owner, actual in enumerate(c['sum_status']):
        expected_sum = np.array([1, 1, 0, S, 35, int(owner == 34), 1, 7], dtype='u4')
        need(np.array_equal(actual, expected_sum), 'Final four-word SUM lifecycle')
    words = c['sum_result_bits'].view('f4')
    need(np.all(words == words[-1]) and words[-1, 1] == 0 and words[-1, 2] == 35 and words[-1, 3] == 0,
         'Final L1 SUM scientific and guard lanes')
    need(np.all(c['input_bits'][:, 3:] == POISON) and np.all(c['output_bits'][:, 3:] == POISON), 'Inactive final H lane remains poisoned')
    clocks = dict(resident=p.clock(c['aux_time'], 'Auxiliary resident'), last_H=p.clock(c['time_words'], 'Final charge H'))
    return c, dict(base, status='PASS_CLEAN_AUXILIARY_TERMINAL_LEDGER', clean=True,
                   ordinary_traversals=W, ordinary_useful_products=U, accurate_traversals=A,
                   accurate_useful_products=s[15], useful_H_products=U+s[15], PCG_groups=G,
                   PCG_invocations=I, zero_H_elisions=s[19], terminal_direction_elisions=E,
                   all_collective_invocations=S+3*H+1, H_guard_ADD_calls=2*H, H_guard_MAX_calls=H,
                   terminal_MAX_calls=1, phase_counts=expected.tolist(), clocks=clocks,
                   scalar_divisions=s[26], scalar_sqrts=s[27])


def audit_terminal(capture, problem):
    p = parent(); numerical, f, red = p.helpers()
    c, counts = ledger(capture, problem)
    base = dict(terminal=counts, native_execution_proven=False, hardware_execution=False,
                whole_trajectory_replayed=False, PCG_recurrence_replayed=False,
                timing_benchmark_qualified=False, full_solver_qualified=False,
                requires_actual_compile_raw_session_receipt_and_ACK=True)
    if not counts['clean']:
        return dict(base, status='AUDITED_REPORTED_ERROR_OUTCOME', endpoint_acceptance_evaluated=False)
    need(np.all(c['aux_scalars'] == c['aux_scalars'][-1]), 'Broadcast scalar consensus')
    s = f.regular(c['aux_scalars'][-1].copy().view('f4'))
    v = f.regular(c['aux_vectors'].view('f4'))
    vector = lambda offset: f.regular(v[:, offset:offset+3].reshape(105).copy())
    base_s, base_t, q, qraw, raw_hq, gradient = [vector(offset) for offset in (0, 3, 6, 9, 12, 15)]
    need(not np.any(c['aux_vectors'] == POISON), 'Every exported terminal vector overwritten')
    need(np.array_equal(c['input_bits'][:, :3].reshape(105), q.view('u4')) and
         np.array_equal(c['output_bits'][:, :3].reshape(105), raw_hq.view('u4')), 'Actual last H input/output aliases')
    need(s[0] >= 0 and s[1] >= 0 and s[3] >= 0 and s[4] >= 0, 'Charge metric domains')
    def total(a):
        a = f.regular(a).reshape(35, 3)
        return red.native_reduce(f.add(f.add(a[:, 0], a[:, 1]), a[:, 2]))
    diagnostics = []
    def quotient(value, numerator, denominator, label):
        need(denominator != 0, 'Nonzero divisor in ' + label)
        diagnostics.append(dict(label=label, observed=float(value), numerator=float(numerator), denominator=float(denominator),
                                equation_absolute_error=abs(float(value)*float(denominator)-float(numerator))))
        return value
    quotient(s[5], total(base_s), total(base_t), 'Auxiliary reconstruction')
    f.same(qraw, f.sub(base_s, f.mul(s[5], base_t)), 'Reconstructed qraw from actual s/t and captured ratio')
    replay_q = qraw.copy()
    for slot in (6, 7): replay_q = f.sub(replay_q, quotient(s[slot], total(replay_q), F(105), 'Charge projection'))
    f.same(q, replay_q, 'Conditional P2 charge replay')
    replay_g = f.add(raw_hq, problem['chi32_permuted'])
    for slot in (8, 9): replay_g = f.sub(replay_g, quotient(s[slot], total(replay_g), F(105), 'Gradient projection'))
    f.same(gradient, replay_g, 'Conditional raw-Hq to P2 gradient replay')
    f.same(np.asarray(s[2]), np.asarray(total(q)), 'Charge sum association')
    f.same(np.asarray(s[3]), np.asarray(total(np.abs(q))), 'Charge L1 association')
    f.same(np.asarray(s[3]), np.asarray(c['sum_result_bits'][-1].view('f4')[0]), 'Actual final guarded L1 result')
    if s[3]: quotient(s[4], abs(s[2]), s[3], 'Scaled neutrality')
    else: need(s[2] == s[4] == 0 and np.all(q == 0), 'Exact zero-charge branch')
    online = bool(s[1] <= F(5e-7) and s[4] <= F(2**-24)); reason = counts['reason']
    need(online == (reason == 1), 'Fixed online gate and terminal reason agree')
    if reason == 2: need(counts['updates'] == {'s': 400, 't': 400}, 'Both-budget cap reason')
    if reason == 3: need(counts['correction_rounds'] == 8 and counts['updates'] != {'s': 400, 't': 400}, 'Round-cap precedence')
    if reason == 4: need(int(c['aux_status'][-1, 29]) == 1 and counts['correction_rounds'] < 8 and
                         counts['updates'] != {'s': 400, 't': 400}, 'Stagnation precedence')
    U = counts['ordinary_useful_products']; I = counts['PCG_invocations']; C = counts['checks']; E = counts['terminal_direction_elisions']
    Z = 1+2*I+U+C-counts['scalar_sqrts']
    need(0 <= Z <= I, 'Initialization zero-bnorm and sqrt census')
    min_div = 2+(I-Z)+3*U-E+5*C+(C if s[0] > 0 else 0)
    need(min_div <= counts['scalar_divisions'] <= min_div+C, 'Division census with zero-L1 uncertainty')
    original = q[problem['inverse']].copy(); den = numerical.norm(numerical.project(problem['chi']))
    if den > 0:
        quality, exact_hq = numerical.quality(problem, original)
    else:
        exact_hq = problem['h64'] @ original.astype('f8')
        exact_g = numerical.project(exact_hq + problem['chi'])
        qsum = math.fsum(map(float, original)); l1 = math.fsum(map(float, np.abs(original)))
        xi = abs(qsum)/l1 if l1 else 0.0
        error = float(np.max(np.abs(original.astype('f8')-problem['reference'])))
        quality = dict(true_projected_relative_residual=None, projected_gradient_norm=numerical.norm(exact_g),
                       charge_max_abs_error=error, scaled_neutrality=xi,
                       endpoint_joint_pass=bool(np.all(exact_g == 0) and error <= 1e-6 and xi <= 2**-24),
                       zero_denominator_policy='Exact projected gradient zero; no invented relative residual')
    discrepancy = raw_hq[problem['inverse']].astype('f8')-exact_hq
    accepted = bool(reason == 1 and quality['endpoint_joint_pass'])
    status = ('PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT' if accepted else 'FAIL_INDEPENDENT_ENDPOINT_GATES') if reason == 1 else 'AUDITED_SCIENTIFIC_NONACCEPTANCE'
    return dict(base, status=status, endpoint_acceptance_evaluated=True, online_candidate_reported=online,
                online_and_independent_endpoint_pass=accepted, completed_scientific_nonacceptance=reason in (2, 3, 4),
                endpoint=quality, conditional_replay=dict(charge_and_gradient_bits_replayed=True,
                    conditioned_on_actual_s_t_Hq_and_captured_divisions=True, division_diagnostics=diagnostics,
                    division_accuracy_certified=False, sqrt_accuracy_certified=False,
                    eta_squared_equation_error=abs(float(s[1])**2*(float(s[0]) if s[0] else 1.0)**2-float(total(f.mul(gradient, gradient))))),
                final_Hq_error=dict(raw_max_abs_error=float(np.max(np.abs(discrepancy))),
                    projected_error_relative=numerical.norm(numerical.project(discrepancy))/den if den else None, descriptive_only=True),
                thresholds=dict(online_eta=5e-7, offline_eta=1e-6, charge_error=1e-6, neutrality=2**-24))
