"""Independent audit of already saved FSAI states; never imports/runs a solver."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
            'BLIS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
from scipy import sparse

START = time.perf_counter()
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'continuation_research_20260928/research_redteam_v1/fsai_screen_v1'
E = SOURCE / 'evidence-v1'
B = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997'
OUT = HERE / 'fsai-review-v1.json'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def need(test, label):
    if not bool(test):
        raise AssertionError(label)
    if time.perf_counter() - START > 110:
        raise TimeoutError('110-second saved-evidence audit budget')


def read(path):
    return json.loads(path.read_bytes())


def close(a, b, label, atol=2e-13, rtol=2e-12):
    need(np.allclose(a, b, rtol=rtol, atol=atol), label)


def project(x):
    return x - np.sum(x, dtype=np.float64) / len(x)


def independent_quality(H, chi, q, ref):
    # Original-order CSR products accumulated with math.fsum, independently of
    # the candidate's SciPy sparse multiplication and permutation arithmetic.
    hq = np.array([math.fsum(float(H.data[k]) * float(q[H.indices[k]])
                            for k in range(H.indptr[i], H.indptr[i + 1]))
                   for i in range(H.shape[0])])
    g = hq + chi
    r = g - math.fsum(g) / len(g)
    c = chi - math.fsum(chi) / len(chi)
    eta = math.sqrt(math.fsum(x*x for x in r) / math.fsum(x*x for x in c))
    l1 = math.fsum(abs(x) for x in q)
    xi = abs(math.fsum(q)) / l1 if l1 else 0.0
    err = float(np.max(np.abs(q-ref)))
    return dict(eta=eta, max_charge_error=err, scaled_neutrality=xi,
                joint_pass=bool(eta <= 1e-6 and err <= 1e-6 and xi <= 2**-24))


def main():
    need(not OUT.exists(), 'Fresh review output')
    need(sha(SOURCE/'screen.py') == 'c02ab377884446a655e0c3f90cc478c5ddac5e2c211417b90b3dbba813850cfe', 'Reviewed source')
    need(sha(SOURCE/'FREEZE.json') == '1900703ba1fce1b34cf8a920478e333fb4bd5f7dfbb4006cf9f6b48afca2390c', 'Reviewed freeze')
    need(sha(E/'result.json') == '4dd68f30bd96b39f05f57c6ba88925eb692ab403934abafae81e7b959e448c72', 'Terminal result')
    pins = read(SOURCE/'FREEZE.json')['files']
    for name, pin in pins.items():
        need(sha(ROOT/name) == pin, 'Frozen identity: '+name)
    result = read(E/'result.json')
    need(result['status'] == 'COMPLETE_FIXED_FP64_HOST_SCREEN', 'Completed operation')
    need(read(E/'tests.json') == {'groups': 6, 'status': 'PASS_SYNTHETIC_ONLY'}, 'Synthetic groups')
    need(not result['native_result'] and not result['novelty_claim'] and not result['global_SPD_certificate'], 'Claim boundaries')
    H0 = sparse.load_npz(B/'solver-only/h32_csr.npz').astype(np.float64)
    with np.load(B/'solver-only/solver-inputs.npz', allow_pickle=False) as f:
        chi0 = f['chi'].astype(np.float64)
    with np.load(E/'factors.npz', allow_pickle=False) as f:
        saved = {name: f[name].copy() for name in f.files}
    need(sha(E/'factors.npz') == result['factor_stats']['factors_sha256'], 'Factor custody')
    p, inv = saved['permutation'], saved['inverse']
    need(np.array_equal(np.sort(p), np.arange(3000)) and np.array_equal(inv[p], np.arange(3000)), 'Permutation')
    H = H0[p, :][:, p].tocsr(); H.sort_indices()
    chi = chi0[p]
    G = sparse.csr_matrix((saved['G_data'], saved['G_indices'], saved['G_indptr']), shape=H.shape)
    GT = sparse.csr_matrix((saved['GT_data'], saved['GT_indices'], saved['GT_indptr']), shape=H.shape)
    graph = sparse.csr_matrix((np.ones(len(saved['graph_indices']), dtype=np.int8),
                               saved['graph_indices'], saved['graph_indptr']), shape=H.shape)
    transpose = G.T.tocsr(); transpose.sort_indices()
    for field in ('data', 'indices', 'indptr'):
        need(np.array_equal(getattr(GT, field), getattr(transpose, field)), 'Exact transpose '+field)
    need(np.array_equal(saved['G32_data'], G.data.astype(np.float32)), 'Exact FP32 cast')
    need(np.isfinite(G.data).all() and np.all(G.diagonal() > 0), 'Positive finite triangular factor')
    need((graph-graph.T).nnz == 0 and np.max(np.diff(graph.indptr)) <= 31, 'Graph degree and symmetry')
    need(np.max(np.diff(G.indptr)) <= 32 and np.max(np.diff(GT.indptr)) <= 32, 'Two factor row bounds')
    # Independently reconstruct only the graph membership. No factor solves.
    d = H.diagonal(); choices = []
    for i in range(3000):
        lo, hi = H.indptr[i:i+2]
        pairs = [(int(j), abs(float(a))/math.sqrt(float(d[i]*d[j])))
                 for j, a in zip(H.indices[lo:hi], H.data[lo:hi]) if j != i]
        pairs.sort(key=lambda item: (-item[1], int(p[item[0]])))
        choices.append({j for j, score in pairs[:31]})
    max_stationarity = 0.0; max_normalization = 0.0
    for i in range(3000):
        neighbors = set(graph.indices[graph.indptr[i]:graph.indptr[i+1]])
        need(neighbors == {j for j in choices[i] if i in choices[j]}, 'Exact mutual pattern')
        lo, hi = G.indptr[i:i+2]; ids = G.indices[lo:hi]; row = G.data[lo:hi]
        need(np.array_equal(ids, sorted(j for j in neighbors if j < i)+[i]), 'Fixed oriented factor pattern')
        A = H[ids, :][:, ids].toarray()
        residual = A @ row
        # A*g = e_last/g_last and g*A*g=1 characterize the saved normalized row.
        target = np.zeros(len(ids)); target[-1] = 1/row[-1]
        stationarity = float(np.max(np.abs(residual-target)))
        normalization = abs(float(row @ residual)-1)
        max_stationarity = max(max_stationarity, stationarity)
        max_normalization = max(max_normalization, normalization)
        need(stationarity <= 1e-10 and normalization <= 1e-10, 'Saved factor local equations')
    terminal = read(E/'candidates-terminal.json')
    need(terminal['reference_reads'] == 0, 'Declared terminal reference boundary')
    refpath = B/'reference/reference-vectors.npz'
    need(sha(refpath) == result['reference_sha256'], 'Pinned reference identity')
    with np.load(refpath, allow_pickle=False) as f:
        ref = f['q_kkt'].copy()
    reference_quality = independent_quality(H0, chi0, ref, ref)
    need(reference_quality['eta'] <= 1e-11 and reference_quality['scaled_neutrality'] <= 1e-11, 'Reference equation')
    summaries = []
    for record in result['arms']:
        kind = record['kind']; k = record['updates']
        candidate = read(E/(kind+'-candidate.json'))
        need(candidate == next(x for x in terminal['candidates'] if x['kind'] == kind), 'Durable terminal record')
        need(candidate == {key: value for key, value in record.items() if key not in ('quality', 'accepted_total_H_gate')}, 'Posthoc-only result changes')
        tracefile = E/(kind+'-trace.npz')
        need(sha(tracefile) == record['trace_sha256'], 'Trace custody')
        with np.load(tracefile, allow_pickle=False) as f:
            states = {name: f[name].copy() for name in f.files}
        need(np.array_equal(states['q'][0], np.zeros(3000)), 'Cold zero start')
        need(np.array_equal(states['final_q'], states['q'][-1]), 'Terminal endpoint identity')
        need(states['q'].shape == (k+1,3000) and states['r'].shape == (k+1,3000), 'q/r trace shapes')
        need(all(states[name].shape == (k,3000) for name in ('p','z','Hp')), 'p/z/Hp trace shapes')
        need(record['counts']['Hp'] == k and record['counts']['true_Hq'] == k+1 and record['counts']['H_total'] == 2*k+1, 'All H charged')
        pre = record['preconditioner']
        need(pre['actions'] == k and pre['scalar_sum_reductions'] == k+1, 'All actions and constraint sums charged')
        w = (GT @ (G @ np.ones(3000))) if kind == 'fsai' else 1/H.diagonal()
        close(states['preconditioner_w'], w, 'Saved constrained inverse w')
        close(pre['d'], np.sum(w), 'Constraint denominator')
        if kind == 'fsai':
            need(pre['factor_products'] == 2*k+2, 'Startup and update factor products')
            need(pre['factor_coefficient_products'] == (k+1)*(G.nnz+GT.nnz), 'All factor coefficients charged')
        else:
            need(pre['diagonal_coefficient_products'] == (k+1)*3000, 'All Jacobi coefficients charged')
        close(states['r'][0], -project(chi), 'Initial residual')
        # Check each saved local transition directly. No recurrence is advanced
        # from a computed state, and no candidate code is imported or executed.
        den = np.linalg.norm(project(chi))
        maximum_eta = 0.0
        for i, row in enumerate(record['trace']):
            eta = np.linalg.norm(project(H @ states['q'][i]+chi))/den
            close(eta, row['true_eta'], 'Saved true residual', atol=2e-15)
            need(eta > 5e-7 if i < k else eta <= 5e-7, 'First acceptable stop')
            maximum_eta = max(maximum_eta, abs(eta-row['true_eta']))
            if not i:
                continue
            j = i-1; r = states['r'][j]; z = states['z'][j]; pstate = states['p'][j]
            mr = GT @ (G @ r) if kind == 'fsai' else r/H.diagonal()
            close(z, mr-w*(np.sum(mr)/np.sum(w)), 'Constrained action')
            close(states['Hp'][j], project(H @ pstate), 'Saved projected Hp')
            close(row['rho'], r@z, 'Saved rho', atol=1e-18)
            close(row['curvature'], pstate@states['Hp'][j], 'Saved curvature', atol=1e-18)
            close(row['alpha'], row['rho']/row['curvature'], 'Saved alpha')
            close(states['q'][i], project(states['q'][j]+row['alpha']*pstate), 'Saved q transition')
            close(states['r'][i], project(r-row['alpha']*states['Hp'][j]), 'Saved r transition')
            if j == 0:
                close(pstate, z, 'Initial direction')
            else:
                previous = record['trace'][j]
                close(previous['beta'], row['rho']/previous['rho'], 'Saved beta', atol=1e-18)
                close(pstate, project(z+previous['beta']*states['p'][j-1]), 'Saved direction transition')
        endpoint = independent_quality(H0, chi0, states['final_q'][inv], ref)
        need(endpoint['joint_pass'], 'Independent endpoint quality')
        need(record['accepted_total_H_gate'] == (endpoint['joint_pass'] and 2*k+1 <= 12), 'Strict 12-total-H gate')
        summaries.append(dict(kind=kind,updates=k,total_H=2*k+1,factor_products=pre['factor_products'],
                              endpoint=endpoint,accepted_total_H_gate=record['accepted_total_H_gate'],
                              maximum_saved_eta_difference=maximum_eta))
    for name, pin in pins.items():
        need(sha(ROOT/name) == pin, 'Frozen identity unchanged: '+name)
    result_out = dict(status='PASS_INDEPENDENT_FSAI_SAVED_STATE_AUDIT',arms=summaries,
                      source_sha256=sha(SOURCE/'screen.py'),input_result_sha256=sha(E/'result.json'),
                      factor_sha256=sha(E/'factors.npz'),reference_quality=reference_quality,
                      factor_stationarity_max=max_stationarity,factor_normalization_max=max_normalization,
                      G_nnz=G.nnz,GT_nnz=GT.nnz,
                      update_reduction_fraction=1-summaries[1]['updates']/summaries[0]['updates'],
                      H_reduction_fraction=1-summaries[1]['total_H']/summaries[0]['total_H'],
                      solver_rerun=False,native_admission=False,global_SPD_certificate=False,
                      source_reference_order_reviewed=True,OS_reference_access_trace=False,
                      wall_seconds=time.perf_counter()-START)
    with OUT.open('x', encoding='utf-8') as stream:
        json.dump(result_out, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(result_out))


if __name__ == '__main__':
    main()
