"""Bounded host FP64 feasibility check; no claim of measured WSE performance."""
from pathlib import Path
import hashlib
import json
import time
import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import solve_triangular
from scipy.sparse.linalg import LinearOperator, cg

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'workload_pilot' / 'water3000_reconstruction_v1'
START = time.perf_counter()
A = sparse.load_npz(SOURCE / 'candidate_hessian_csr.npz').astype(np.float64)
z = np.load(SOURCE / 'candidate_vectors.npz', allow_pickle=False)
N = A.shape[0]
ROWS_PER_OWNER = 12


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def morton_order(positions):
    fractional = np.mod(positions / np.diag(z['cell']), 1.0)
    q = np.minimum((fractional * 1024).astype(np.uint64), 1023)
    code = np.zeros(len(q), dtype=np.uint64)
    for b in range(10):
        for axis in range(3):
            code |= ((q[:, axis] >> np.uint64(b)) & np.uint64(1)) << np.uint64(3*b+axis)
    return np.argsort(code, kind='stable')


def owner_metrics(B, rows_per_owner=ROWS_PER_OWNER):
    # Each owner holds 12 rows for every preconditioner in this sweep.
    halo_counts, local_counts, matrix_bytes = [], [], []
    for start in range(0, N, rows_per_owner):
        stop = min(start + rows_per_owner, N)
        row = B[start:stop]
        cols = row.indices
        remote = np.unique(cols[(cols < start) | (cols >= stop)])
        halo_counts.append(len(remote))
        local_counts.append(int(np.sum((cols >= start) & (cols < stop))))
        # FP32 values, globally addressable u16 column indices, u32 row pointers.
        matrix_bytes.append(int(row.nnz * 6 + (stop-start+1)*4))
    return {
        'owners': len(halo_counts),
        'rows_per_owner': rows_per_owner,
        'unique_remote_inputs_total': int(sum(halo_counts)),
        'unique_remote_inputs_mean': float(np.mean(halo_counts)),
        'unique_remote_inputs_max': int(max(halo_counts)),
        'local_nnz_total': int(sum(local_counts)),
        'local_nnz_fraction': float(sum(local_counts)/B.nnz),
        'row_matrix_storage_fp32_u16_bytes_mean': float(np.mean(matrix_bytes)),
        'row_matrix_storage_fp32_u16_bytes_max': int(max(matrix_bytes)),
        'matrix_plus_two_rhs_halo_bytes_max': int(max(m+8*h for m,h in zip(matrix_bytes,halo_counts))),
        'memory_caveat': 'Structural estimate only; excludes program, runtime, routing, counters, owner vectors, alignment, additional scratch. Counts halo values for two simultaneous RHS. Not a device allocation.',
    }


def preconditioner(B, block_size):
    t0 = time.perf_counter()
    if block_size == 1:
        diagonal = B.diagonal()
        assert np.all(diagonal > 0)
        return LinearOperator((N,N), matvec=lambda x: x/diagonal, dtype=np.float64), {
            'block_size': 1, 'kind': 'Jacobi',
            'minimum_block_eigenvalue': float(diagonal.min()),
            'cholesky_all_pass': True,
            'factorization_inverse_residual_max': 0.0,
            'dense_factor_fp32_entries_per_owner': ROWS_PER_OWNER,
            'dense_inverse_fp32_entries_per_owner': ROWS_PER_OWNER,
            'prep_host_seconds': time.perf_counter()-t0,
        }
    assert N % block_size == 0 and ROWS_PER_OWNER % block_size == 0
    inverse = np.empty((N//block_size,block_size,block_size))
    minimum, maximum_residual, maximum_asymmetry = np.inf, 0.0, 0.0
    identity = np.eye(block_size)
    # Build the exact block inverse using Cholesky + triangular solves once.
    # Applying the cached inverse is equivalent up to recorded FP64 error.
    for k,start in enumerate(range(0,N,block_size)):
        block = B[start:start+block_size,start:start+block_size].toarray()
        assert np.array_equal(block,block.T)
        eigen = np.linalg.eigvalsh(block)
        minimum = min(minimum,float(eigen[0]))
        assert eigen[0] > 0
        L = np.linalg.cholesky(block)
        Linv = solve_triangular(L,identity,lower=True,check_finite=False)
        inv = Linv.T @ Linv
        assert np.linalg.eigvalsh(inv)[0] > 0
        inverse[k] = inv
        maximum_residual = max(maximum_residual,float(np.max(np.abs(block@inv-identity))))
        maximum_asymmetry = max(maximum_asymmetry,float(np.max(np.abs(inv-inv.T))))
    M = LinearOperator((N,N),matvec=lambda x: np.einsum('bij,bj->bi',inverse,x.reshape(-1,block_size)).reshape(-1),dtype=np.float64)
    return M, {
        'block_size': block_size,
        'kind': 'exact block Jacobi, cached inverse from Cholesky triangular solves',
        'minimum_block_eigenvalue': minimum,
        'cholesky_all_pass': True,
        'inverse_blocks_positive_eigenvalues': True,
        'factorization_inverse_residual_max': maximum_residual,
        'inverse_symmetry_error_max': maximum_asymmetry,
        'dense_factor_fp32_entries_per_owner': ROWS_PER_OWNER*(block_size+1)//2,
        'dense_inverse_fp32_entries_per_owner': ROWS_PER_OWNER*block_size,
        'prep_host_seconds': time.perf_counter()-t0,
    }


types_ok = bool(np.array_equal(z['atom_types'],np.tile([1,2,2],N//3)))
ids_ok = bool(np.array_equal(z['atom_ids'],np.arange(1,N+1)))
triplets = z['positions'].reshape(-1,3,3)
d = triplets[:,1:]-triplets[:,:1]
cell_lengths = np.diag(z['cell'])
d -= cell_lengths*np.rint(d/cell_lengths)
distances = np.linalg.norm(d,axis=-1)
triplets_geometrically_plausible = bool(np.all((distances > 0.7)&(distances < 1.3)))
assert types_ok and ids_ok
orders = {
    'identity': np.arange(N),
    'atom_coordinate_morton': morton_order(z['positions']),
}
records = []
completed = True
for ordering,perm in orders.items():
    B = A[perm][:,perm].tocsr()
    metrics = owner_metrics(B)
    for size in [1,3,6,12]:
        if time.perf_counter()-START > 145:
            completed = False
            break
        M,pinfo = preconditioner(B,size)
        solutions = {}
        solves = []
        for rhs_name in ['b_s','b_t']:
            rhs = z[rhs_name][perm]
            niter = [0]
            def callback(x):
                niter[0] += 1
            t0 = time.perf_counter()
            x,info = cg(B,rhs,M=M,rtol=5e-6,atol=0.0,maxiter=500,callback=callback)
            elapsed = time.perf_counter()-t0
            true_relative = float(np.linalg.norm(rhs-B@x)/np.linalg.norm(rhs))
            assert info == 0 and true_relative <= 5e-6
            solves.append({'rhs':rhs_name,'iterations':niter[0],'cg_info':int(info),'true_relative_residual':true_relative,'host_solve_seconds':elapsed})
            solutions[rhs_name] = x
        s,t = solutions['b_s'],solutions['b_t']
        coefficient = -np.sum(s)/np.sum(t)
        q = s+coefficient*t
        pinfo['factor_plus_matrix_plus_two_rhs_halo_bytes_max'] = metrics['matrix_plus_two_rhs_halo_bytes_max']+4*pinfo['dense_factor_fp32_entries_per_owner']
        pinfo['inverse_plus_matrix_plus_two_rhs_halo_bytes_max'] = metrics['matrix_plus_two_rhs_halo_bytes_max']+4*pinfo['dense_inverse_fp32_entries_per_owner']
        record = {'ordering':ordering,'preconditioner':pinfo,'ownership':metrics,'solves':solves,'sum_charge_roundoff':float(np.sum(q)),'qeq_stationarity_l2':float(np.linalg.norm(B@q+z['chi'][perm]-coefficient))}
        if size <= 6:
            alternative = owner_metrics(B,6)
            alternative['factor_plus_matrix_plus_two_rhs_halo_bytes_max'] = alternative['matrix_plus_two_rhs_halo_bytes_max']+2*pinfo['dense_factor_fp32_entries_per_owner']
            alternative['interpretation'] = 'Same host preconditioner blocks/iteration counts also correspond to six rows per owner, with 500 owners. Structural alternative only, not a simulated configuration.'
            record['six_rows_per_owner_alternative'] = alternative
        records.append(record)
        print(ordering,size,[(v['rhs'],v['iterations'],v['true_relative_residual']) for v in solves],flush=True)

payload = {
    'schema':'cpu-block-spatial-feasibility-v1',
    'status':'all_planned_complete' if completed else 'bounded_partial',
    'precision':'FP64 host only',
    'numpy_version':np.__version__,'scipy_version':scipy.__version__,
    'matrix_sha256':sha(SOURCE/'candidate_hessian_csr.npz'),
    'vectors_sha256':sha(SOURCE/'candidate_vectors.npz'),
    'script_sha256':sha(Path(__file__)),
    'matrix_shape':list(A.shape),'matrix_nnz':int(A.nnz),
    'triplet_validation':{'sequential_atom_ids':ids_ok,'O_H_H_type_pattern':types_ok,'periodic_OH_distance_min':float(distances.min()),'periodic_OH_distance_max':float(distances.max()),'all_triplets_geometrically_plausible':triplets_geometrically_plausible,'interpretation':'Molecule-order candidate rejected: NPZ has no molecule-ID field and some consecutive OHH triplets have remote H atoms. Identity is only an input ordering, not authenticated molecule grouping.'},
    'fixed_ownership':'250 logical owners, 12 rows each; varying preconditioner subblock size does not alter owner count within an ordering.',
    'rtol':5e-6,'atol':0.0,'initial_guess':'zero','maxiter':500,
    'matrix_caveat':'Source-faithful reconstruction candidate; not exact exported LAMMPS trajectory, chemically qualified dataset, or global SPD certificate. Local block SPD is independently checked.',
    'performance_caveat':'Iteration counts and structural costs only. Host timings are provenance, not WSE timing, speedup, or calibrated cycle estimates. Methods change arithmetic/factor storage; global solve counts do not prove latency.',
    'records':records,'elapsed_host_seconds':time.perf_counter()-START,
}
with (HERE/'results_v1.json').open('x',encoding='utf-8') as f:
    json.dump(payload,f,indent=2)
print('TOTAL_SECONDS',payload['elapsed_host_seconds'],flush=True)
