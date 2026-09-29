"""Host-only ABI27 endpoint/ledger audit. No native-execution or custody claim.

The preserved ABI5 numerical replay is reused with an explicit new status gate
and geometric ownership. No old source identity or old protocol is certified.
"""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
ROOT = WINDOW.parent
N, OWNERS = 3000, 1000
PINS = {
    'legacy': (ROOT / 'continuation_research_20260923/row_owned_1d_baseline_v1/full_audit_v1/audit.py',
        '1368c2708c3c7174c7c3cf934f04870451758a83198fd1fe94af0a942e5ef29b'),
    'static': (WINDOW / 'operator_harness_v2/contract.py',
        '844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8'),
    'oracle': (WINDOW / 'operator_harness_v1/prepare.py',
        '146d3bb658d719b1bf91d220d9c4a609e4458c591dff990dfdef71e60772c17f')}
INIT_SHA = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
INPUT_SHA = 'd292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a'
COMMON = {n: (e, 'u4') for n, e in dict(pilot_input_bits=6, pilot_status=24,
    pilot_vectors=12, pilot_snapshots=12, pilot_scalars=12, input_bits=3, output_bits=3,
    run_config=2, status=40, lifecycle=4, precheck_result=4, ready_result=4, done_result=4).items()}
COMMON.update(pilot_time=(6, 'u2'), time_words=(30, 'u2'), root_time=(6, 'u2'))


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(which):
    path, pin = PINS[which]
    raw = path.read_bytes(); need(digest(raw) == pin, 'Pinned audit dependency ' + which)
    spec = importlib.util.spec_from_file_location('resident27_' + which, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def archive(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        return {k: z[k].copy() for k in z.files}


def load_problem():
    old, static = load('legacy'), load('static')
    problem = old.load_problem()  # Authenticated original H32/chi and FP64 KKT reference.
    raw = (WINDOW / 'operator_harness_v1/fixture-v1/initialization.npz').read_bytes()
    need(digest(raw) == INIT_SHA, 'Exact geometric initialization')
    init = archive(raw)
    identities = problem['source_identities']
    identities['legacy_permutation_loaded_not_used_for_ownership'] = identities.pop('permutation')
    identities['geometric_initialization'] = dict(bytes=len(raw), sha256=digest(raw))
    p, inverse = init['permutation_new_to_old'], init['permutation_old_to_new']
    need(np.array_equal(np.sort(p), np.arange(N)) and np.array_equal(inverse[p], np.arange(N)), 'Geometric inverse')
    chi_original = problem['chi32_permuted'][problem['inverse']].copy()
    b_original = problem['B32_permuted'][problem['inverse']].copy()
    problem.update(p=p, inverse=inverse, chi32_permuted=chi_original[p].copy(),
        B32_permuted=b_original[p].copy(), initialization=init)
    raw = (HERE / 'inputs-v1/inputs.npz').read_bytes()
    need(digest(raw) == INPUT_SHA, 'Exact prepared cold input artifact')
    identities['geometric_cold_inputs'] = dict(bytes=len(raw), sha256=digest(raw))
    inp = archive(raw)
    expected = np.concatenate((problem['chi32_permuted'].reshape(OWNERS, 3),
        problem['B32_permuted'].reshape(OWNERS, 3)), axis=1).view('<u4')
    need(set(inp) == {'pilot_input_bits'} and np.array_equal(inp['pilot_input_bits'].reshape(OWNERS, 6), expected),
        'Prepared cold inputs equal independently authenticated original chi/B')
    problem['input_words'] = expected
    problem['mapped_h32'] = problem['h64'].astype('f4')[p, :][:, p].tocsr()
    problem['mapped_h32'].sort_indices()
    problem['static'] = {arm: {k: v.reshape(OWNERS, -1) for k, v in static.static_arrays(init, arm).items()}
                         for arm in ('dense', 'sparse')}
    return problem


def normalize(capture, problem, arm):
    need(arm in ('dense', 'sparse'), 'Declared transport arm')
    spec = dict(COMMON)
    spec.update({n: (v.shape[1], v.dtype.str) for n, v in problem['static'][arm].items()})
    need(set(capture) == set(spec), 'Closed ABI27 terminal set')
    normalized = {}
    for name, (extent, kind) in spec.items():
        a = capture[name]
        need(isinstance(a, np.ndarray) and a.dtype == np.dtype(kind) and
             a.shape in ((OWNERS, extent), (25, 40, extent)), 'Terminal ABI ' + name)
        normalized[name] = a.reshape(OWNERS, extent).copy()
    return normalized


def root_clock(words, label):
    need(np.all(words[:-1] == 0), 'Only root writes ' + label)
    pairs = words[-1].reshape(2, 3)
    ticks = [sum(int(a[j]) << (16 * j) for j in range(3)) for a in pairs]
    span = (ticks[1] - ticks[0]) % 2**48
    need(0 < span < 2**40, 'Positive bounded ' + label)
    return dict(start=ticks[0], end=ticks[1], cycles=span, performance_claimed=False)


def operator_status(init, arm, h):
    s = np.zeros((OWNERS, 40), dtype='u4')
    for owner in range(OWNERS):
        row = s[owner]
        for index, value in {0: 1, 1: 1, 3: 5, 4: h, 5: 1, 6: 1, 7: 1, 8: 1,
            9: 3, 10: int(init['csr_rowptr'][owner, 3]), 11: 1, 14: 3, 15: 27,
            16: 39, 17: 24, 38: 1, 39: 2 + 2*h}.items():
            row[index] = value
        if arm == 'sparse':
            x = owner % 40
            htx = (x+1 if x < 39 else 0) + (40-x if x > 0 else 0)
            tx = init['outgoing_counts'][owner].astype('i8')
            rx = init['incoming_counts'][owner].astype('i8')
            vtx, vrx = int(np.count_nonzero(tx)), int(np.count_nonzero(rx))
            row[18] = row[19] = htx + vtx; row[20] = row[21] = 39 + vrx
            row[22] = 3*htx + int(tx.sum()) + vtx; row[23] = 117 + int(rx.sum()) + vrx
            row[24] = 126 - row[18]; row[25] = 126 - row[20]
            row[26] = vtx; row[27] = vrx; row[28] = init['compact_slots'][owner]
    if arm == 'sparse':
        need(int(s[:, 22].sum()) == int(s[:, 23].sum()) == 1165210, 'Final H full sparse link census')
    return s


def status_audit(capture, problem, arm):
    c = normalize(capture, problem, arm)
    s = c['pilot_status']; r = s[-1]
    need(np.array_equal(c['pilot_input_bits'], problem['input_words']), 'Immutable original chi/B')
    for index, value in {0: 1, 1: 0, 2: 101, 13: 1, 23: 27}.items():
        need(np.all(s[:, index] == value), 'Terminal common field ' + str(index))
    need(np.all(s[:, 6] == r[6]) and int(r[6]) in (1, 2, 3, 4), 'Terminal reason consensus')
    reason = int(r[6])
    common = root_clock(c['root_time'], 'cold setup plus whole solver root bracket')
    pilot = root_clock(c['pilot_time'], 'post-setup pilot bracket')
    for index, bound in ((3, 400), (4, 400), (5, 200), (8, 8192), (9, 200), (18, 8192)):
        need(np.all(s[:, index] <= bound), 'Bounded counter ' + str(index))
    need(np.all(s[:, 4] <= s[:, 3]) and np.all(s[:, 18] <= s[:, 8]), 'Completed no more than launched')
    if reason == 3:
        return c, dict(reason=3, status='AUDITED_REPORTED_ERROR_OUTCOME', clean_checkpoint=False,
            endpoint_acceptance_evaluated=False, whole_solve_clock=common)
    need(np.all(s == r), 'All-owner clean terminal ledger')
    k, checkpoints, h, sums, divisions, roots = map(int, r[[5, 9, 3, 8, 19, 20]])
    zero = int(r[15]); need(zero in (0, 1), 'Zero RHS flag')
    for index, value in {4: h, 7: 0, 14: 1, 17: k, 18: sums, 21: 0, 22: 1}.items():
        need(int(r[index]) == value, 'Clean counter ' + str(index))
    if zero:
        need((k, checkpoints, h, sums, divisions, roots, int(r[10]), int(r[11]), int(r[12]), int(r[16])) ==
             (0, 1, 1, 15, 6, 2, 0, 0, 1, 8) and reason in (1, 4), 'Exact zero-RHS path')
    else:
        need(reason in (1, 2) and 1 <= k <= 200 and (k+15)//16 <= checkpoints <= k, 'Completed nonzero path')
        need(h == k + checkpoints and int(r[11]) == k and int(r[12]) == checkpoints and int(r[10]) == checkpoints-1, 'H ledger')
        need(sums == 11*k + 9*checkpoints + 5 and roots == 1+k+checkpoints and
             9*k + 4*checkpoints + 2 <= divisions <= 9*k + 5*checkpoints + 2, 'Strict P2 scalar ledger')
        trigger = int(r[16])
        need(0 < trigger < 8 and bool(trigger & 1) == (k % 16 == 0) and
             bool(trigger & 4) == (k == 200), 'Periodic/cap trigger bits')
        need(k == 200 or bool(trigger & 3), 'Periodic or recursive checkpoint')
        need(reason != 2 or k == 200, 'Cap only at 200')
    need(np.all(c['lifecycle'] == [1, h, h, 0]), 'One external start and all retired H')
    need(np.all(c['run_config'] == [h, 1]), 'Final checkpoint epoch/mode')
    need(np.array_equal(c['status'], operator_status(problem['initialization'], arm, h)), 'Every status40 word')
    for name, value in (('precheck_result', [1000, 1000, 0, 0]),
                        ('ready_result', [1000, 1000*h, 1000, 0]), ('done_result', [1000, 1000*h, 1000, 0])):
        need(np.all(c[name] == np.asarray(value, dtype='f4').view('u4')), 'Exact operator agreement ' + name)
    for name, expected in problem['static'][arm].items():
        need(np.array_equal(c[name], expected), 'Fixed static prefix ' + name)
    t = c['time_words'].reshape(OWNERS, 10, 3).astype('u8')
    tick = t[:, :, 0] + (t[:, :, 1] << 16) + (t[:, :, 2] << 32)
    delta = (tick[:, 1:7] - tick[:, :6]) % np.uint64(2**48)
    need(np.all(tick[:, 7:] == 0) and np.all(delta > 0) and np.all(delta < 2**40), 'Ordered setup and LAST-H clocks only')
    return c, dict(reason=reason, status='PASS_ABI27_COMPLETED_TERMINAL_LEDGER', clean_checkpoint=True,
        zero_rhs=bool(zero), updates=k, checkpoints=checkpoints, H_products=h, pilot_SUMs=sums,
        operator_agreements=2+2*h, divisions=divisions, square_roots=roots,
        whole_solve_clock=common, post_setup_pilot_clock=pilot,
        complete_runtime_matrix_persistence_verified=False, local_timing_scope='setup and last H only')


def audit_terminal(capture, problem, arm):
    legacy = load('legacy')
    # Replace only the protocol/ownership boundary in a fresh private module.
    # The legacy source file and its numerical function remain unchanged.
    def legacy_gate(cap, prob):
        checked, ledger = status_audit(cap, prob, arm)
        checked = dict(checked)
        checked['pilot_snapshots'] = checked['pilot_snapshots'][:, :9]
        return checked, ledger
    legacy.status_audit = legacy_gate
    result = legacy.audit_terminal(capture, problem)
    result.update(audit_schema='geometric-resident-ABI27-endpoint-v1', arm=arm,
        legacy_protocol_certified=False, native_execution_proven=False,
        complete_source_build_raw_session_receipt_ACK_required=True)
    if not result.get('endpoint_acceptance_evaluated'):
        return result
    c = normalize(capture, problem, arm)
    oracle = load('oracle')
    last_q = c['pilot_vectors'][:, :3].reshape(N).copy()
    actual_hq = c['pilot_snapshots'][:, 6:9].reshape(N).copy()
    expected_hq = oracle.neumaier(problem['mapped_h32'], last_q)
    need(np.array_equal(actual_hq, expected_hq), 'All 3000 final Neumaier Hq words exact')
    if not result['terminal']['zero_rhs']:
        first_p = c['pilot_snapshots'][:, 9:12].reshape(N).copy()
        oracle.regular(first_p)
        actual_hp = c['pilot_snapshots'][:, :3].reshape(N).copy()
        need(np.array_equal(actual_hp, oracle.neumaier(problem['mapped_h32'], first_p)), 'All 3000 first Neumaier Hp words exact')
    else:
        need(np.all(c['pilot_snapshots'][:, 9:] == 0xdeadbeef), 'No first p on zero RHS')
    result.update(first_Hp_exact_replay_from_actual_p=not result['terminal']['zero_rhs'],
        final_Hq_exact_replay_from_actual_q=True, intermediate_H_products_replayed=False,
        full_solver_qualified=False, publication_claim=False)
    return result
