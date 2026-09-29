"""Independent saved-trace replay; no solver import, adaptive solve, SDK or network."""
import os
for name in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[name] = '1'
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
PLAN_SHA = '61bd4d54fa59798a0cf6510de56635e05d86192716053eaf9ce6e85fd9250c3b'
RESULT_SHA = '7056917c17f7bdd37eabd0aa3230e4e978db932fcfc3986680b2c145e14c6fe6'
CASE = HERE / 'cases/frame997-constraint-residual-update'


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def pin(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence')
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def exact(a, b, label):
    a, b = np.asarray(a), np.asarray(b)
    need(a.dtype == b.dtype == np.float32 and a.shape == b.shape, label + ' ABI')
    need(np.array_equal(a.view('u4'), b.view('u4')), label + ' exact words')


def add(a, b): return np.add(a, b, dtype=np.float32)
def sub(a, b): return np.subtract(a, b, dtype=np.float32)
def mul(a, b): return np.multiply(a, b, dtype=np.float32)
def div(a, b): return np.divide(a, b, dtype=np.float32)
def neg(a): return np.negative(a, dtype=np.float32)


def product(h, v, accurate, guard):
    """Independent CSR-column-position replay with only active terms, no padding."""
    lengths = np.diff(h.indptr)
    out = np.zeros(h.shape[0], dtype=np.float32)
    carry = np.zeros_like(out)
    terms = mul(h.data, v[h.indices])
    visited = 0
    for column_position in range(int(lengths.max())):
        if column_position % 64 == 0:
            guard()
        rows = np.flatnonzero(lengths > column_position)
        term = terms[h.indptr[rows] + column_position]
        old = out[rows]
        updated = add(old, term)
        if accurate:
            correction = np.where(np.abs(old) >= np.abs(term),
                                  add(sub(old, updated), term),
                                  add(sub(term, updated), old))
            carry[rows] = add(carry[rows], correction)
        out[rows] = updated
        visited += len(rows)
    need(visited == h.nnz, 'All active CSR terms once')
    return add(out, carry) if accurate else out


def replay():
    started = time.monotonic()
    def guard(): need(time.monotonic() - started < 110, '110s replay bound')
    need(pin(HERE/'plan.json')['sha256'] == PLAN_SHA, 'Frozen plan')
    need(pin(CASE/'result.json')['sha256'] == RESULT_SHA, 'Preserved result')
    plan = json.loads((HERE/'plan.json').read_bytes())
    result = json.loads((CASE/'result.json').read_bytes())
    files = [HERE/'plan.json', CASE/'result.json', CASE/'vectors.npz', Path(__file__)]
    files += [Path(item['path']) for item in plan['inputs'].values()]
    before = {str(path): pin(path) for path in files}
    for item in plan['inputs'].values():
        need(pin(item['path']) == {k:item[k] for k in ('bytes','sha256')}, 'Frozen input')
    need(pin(CASE/'vectors.npz') == result['vectors'], 'Saved-vector custody')
    h = sparse.load_npz(plan['inputs']['h32_csr.npz']['path'])
    with np.load(plan['inputs']['permutation.npz']['path'], allow_pickle=False) as z:
        permutation = z['new_to_old'].copy()
    h = h[permutation, :][:, permutation].tocsr(); h.sort_indices()
    with np.load(plan['inputs']['solver-inputs.npz']['path'], allow_pickle=False) as z:
        chi, b = z['chi'][permutation].copy(), z['B'][permutation].copy()
        exact(b, z['w'][permutation], 'Jacobi B=w')
    with np.load(CASE/'vectors.npz', allow_pickle=False) as z:
        trace = {k: z[k].copy() for k in z.files}
    phases = iter(result['prospective_reduction_phases'])
    phases_checked = lanes_checked = words_checked = 0

    def check(a, key, i=None):
        nonlocal words_checked
        target = trace[key] if i is None else trace[key][i]
        exact(np.asarray(a), target, key)
        words_checked += target.size

    def phase(purposes, values):
        nonlocal phases_checked, lanes_checked
        record = next(phases)
        phases_checked += 1; lanes_checked += len(values)
        need(record['index'] == phases_checked and record['purposes'] == purposes,
             'All reduction purposes in order')
        exact(np.asarray(values, dtype='f4'), np.asarray(record['values'], dtype='f4'), 'Phase result')

    def total(v, purpose):
        value = np.sum(np.ascontiguousarray(v), dtype=np.float32)
        phase([purpose], [value]); return value

    def dot(a, b, purpose): return total(mul(a, b), purpose)

    def project(v, purpose):
        for _ in range(2): v = sub(v, div(total(v, 'projection_'+purpose), np.float32(len(v))))
        return v

    prec_index = 0
    def prec(r, origin, step, d):
        nonlocal prec_index
        i = prec_index; prec_index += 1
        need(result['preconditioners'][i] == dict(origin=origin, step=step, trace_index=i), 'Preconditioner trace link')
        y = mul(b, r); c = div(total(y, 'constraint'), d)
        z = sub(y, mul(b, c)); centered = sub(r, c)
        rho = np.sum(mul(r, z), dtype=np.float32)
        rr = np.sum(mul(centered, centered), dtype=np.float32)
        phase(['rho', 'recentered_norm'], [rho, rr])
        for key, value in [('prec_r',r), ('prec_y',y), ('prec_z',z), ('prec_c',c),
                           ('prec_rho',rho), ('prec_centered',centered), ('prec_rr',rr)]: check(value,key,i)
        return z, rho, centered, rr

    r = neg(project(chi, 'initial')); check(r,'initial_r',0)
    den = np.sqrt(dot(r,r,'recursive_denominator'), dtype=np.float32)
    d = total(b, 'constraint_setup'); check(den,'denominator'); check(d,'d')
    q = np.zeros_like(chi)
    p, rho, r, _ = prec(r, 'INITIAL', 0, d)
    checkpoints = {row['step']: (i,row) for i,row in enumerate(result['checkpoints'])}
    beta_index = restart_index = products_checked = 0
    for i, row in enumerate(result['steps']):
        guard(); k = i+1
        need(row['step'] == k and row['completed'], 'Contiguous completed update')
        for key,value in [('step_q_before',q),('step_r_before',r),('step_p_candidate',p),
                          ('step_p',p),('step_rho',rho)]: check(value,key,i)
        hp = product(h,p,False,guard); products_checked += 1
        check(hp,'step_Hp',i); check(hp,'step_PHp',i)
        php = dot(p,hp,'pHp'); check(php,'step_pHp',i); check(php,'step_pPHp',i)
        need(rho > 0 and php > 0, 'Positive CG curvature')
        alpha = div(rho,php); check(alpha,'step_alpha',i)
        q = add(q,mul(alpha,p)); r = sub(r,mul(alpha,hp))
        check(q,'step_q_after',i); check(r,'step_r_after',i)
        z,newrho,r,rr = prec(r,'POST_UPDATE',k,d)
        check(r,'step_r_recentered',i)
        eta = div(np.sqrt(rr,dtype=np.float32),den); check(eta,'step_recursive_eta',i)
        why = (['PERIOD16'] if k%16 == 0 else []) + (['RECURSIVE_CANDIDATE'] if eta <= np.float32(5e-7) else []) + (['CAP'] if k == 200 else [])
        need(bool(why) == (k in checkpoints), 'No missing or extra checkpoint')
        if why:
            ci, cp = checkpoints[k]; need(cp['reasons'] == why, 'Checkpoint trigger')
            check(q,'checkpoint_q_before',ci); check(r,'checkpoint_r_before',ci)
            q = project(q,'charge_checkpoint'); check(q,'checkpoint_q_after',ci)
            hq = product(h,q,True,guard); products_checked += 1
            raw = add(hq,chi); fresh = neg(project(raw,'replacement'))
            online = div(np.sqrt(dot(fresh,fresh,'online_norm'),dtype=np.float32),den)
            qsum = total(q,'online_charge'); l1 = total(np.abs(q),'online_abs_charge')
            xi = div(np.abs(qsum),l1) if l1 != 0 else np.float32(0)
            for key,value in [('checkpoint_Hq32',hq),('checkpoint_g32',raw),('checkpoint_r_fresh32',fresh),
                              ('checkpoint_eta32',online),('checkpoint_charge_sum32',qsum),
                              ('checkpoint_charge_l1_32',l1),('checkpoint_xi32',xi)]: check(value,key,ci)
            accepted = bool(online <= np.float32(5e-7) and xi <= np.float32(2**-24))
            need(cp['online_candidate'] == accepted, 'Exact online gate')
            need(float(eta) == cp['recursive_eta'] and float(online) == cp['eta_online'] and float(xi) == cp['xi_online'], 'Scalar report trace')
            if accepted:
                need(k == len(result['steps']) and not cp['restart'] and row['transition'] == 'RETURN_ONLINE_CANDIDATE', 'First accepted endpoint returned')
                check(q,'last_q'); break
            need(k < 200 and cp['restart'] and row['transition'] == 'RESTART', 'Recorded restart')
            check(fresh,'replacement_r32',restart_index); restart_index += 1
            p,rho,r,_ = prec(fresh,'RESTART',k,d)
        else:
            need(newrho > 0 and row['transition'] == 'BETA', 'Valid beta continuation')
            beta = div(newrho,rho)
            check(newrho,'ordinary_rho_next',beta_index); check(beta,'ordinary_beta',beta_index)
            need(trace['ordinary_beta_step'][beta_index] == k, 'Beta step index')
            beta_index += 1; p = add(z,mul(beta,p)); rho = newrho
    else: raise ValueError('Frozen accepted case must return through observed gate')
    need(next(phases, None) is None and lanes_checked == 262 and phases_checked == 205, 'Complete reduction replay')
    need(prec_index == 57 and products_checked == 57 and beta_index == 47 and restart_index == 4, 'Complete operation replay')
    need({str(path):pin(path) for path in files} == before, 'Preserved evidence unchanged')
    return dict(status='PASS_ALL_SAVED_RECURRENCE_AND_H_PRODUCTS_REPLAYED',
                exact_saved_words_checked=words_checked, H_products_replayed=products_checked,
                preconditioners_replayed=prec_index, logical_SUM_lanes=lanes_checked,
                prospective_SUM_phases=phases_checked, first_online_acceptance_verified=True,
                solver_invocations=0, native_execution=False, native_prediction=False,
                scope='Independent NumPy FP32 implementation of saved trace and every CSR product; same CPU reduction semantics, no native division/sqrt prediction.',
                input_files=before, wall_seconds_operational=time.monotonic()-started)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args(); need(not args.output.exists(),'Exclusive audit output')
    answer=replay()
    with args.output.open('x') as stream: json.dump(answer,stream,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in answer.items() if k != 'input_files'},indent=2))
