"""Complete frozen CHO105 frame0 solver inputs; no charges/reference solves."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3]
DATA = WORK/'wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
PINS = {
    'manifest.json':'2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b',
    'arrays.npz':'1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83',
    'source-evidence.npz':'9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74',
}
N, W, H, L, CAPACITY = 105, 7, 5, 3, 196


def need(ok, label):
    if not bool(ok): raise ValueError(label)


def identity(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size < 16*1024**2, 'Bounded regular input')
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def reconstruct(atom_ids, diagonal, tags_i, tags_j, edge_values):
    n = len(atom_ids)
    need(len(set(map(int,atom_ids))) == n, 'Unique original atom identities')
    need(len(tags_i) == len(tags_j) == len(edge_values), 'Complete edge records')
    rows = {int(tag):row for row,tag in enumerate(atom_ids)}
    h = np.diag(np.asarray(diagonal,dtype='f8').copy())
    for ti,tj,v in zip(tags_i,tags_j,edge_values):
        i,j = rows[int(ti)],rows[int(tj)]
        if i == j: h[i,i] += 2.0*float(v)
        else:
            h[i,j] += float(v)
            h[j,i] += float(v)
    return h


def regular(a):
    need(a.dtype == np.dtype('f4'), 'Explicit stored FP32')
    mag = a.view('u4') & np.uint32(0x7fffffff)
    need(np.all((mag == 0) | ((mag >= 0x00800000) & (mag < 0x7f800000))), 'Finite normal or zero FP32')


def represent(h64, chi64):
    need(h64.dtype == chi64.dtype == np.dtype('f8') and h64.ndim == 2
         and h64.shape == (len(chi64),len(chi64)), 'Full FP64 system')
    need(np.isfinite(h64).all() and np.isfinite(chi64).all()
         and np.array_equal(h64,h64.T), 'Finite exact source symmetry')
    dense = h64.astype('f4');chi = chi64.astype('f4')
    regular(dense);regular(chi)
    need(np.array_equal(dense != 0,h64 != 0) and np.array_equal(dense,dense.T), 'Cast preserves complete pattern and symmetry')
    need(np.all(np.diag(dense) > 0), 'Positive represented diagonal')
    # Match the preserved water preparation: reciprocal in FP64, then one FP32 cast.
    b = (1.0/np.diag(dense).astype('f8')).astype('f4');regular(b)
    need(np.all(b > 0), 'Finite positive stored Jacobi inverse')
    h = sparse.csr_matrix(dense);h.sort_indices()
    return h,chi,b,b.copy()


def load_frame():
    before = {name:identity(DATA/name) for name in PINS}
    need(all(before[name]['sha256'] == sha for name,sha in PINS.items()), 'Exact frozen dataset bytes')
    m = json.loads((DATA/'manifest.json').read_bytes())
    need(m['dataset_id'] == 'lammps-reaxff-cho105-exact-v1' and m['atom_count'] == N
         and m['frame_count'] == 16 and m['objective'] == 'chi^T q + 0.5 q^T H q'
         and m['payload_sha256'] == PINS['arrays.npz']
         and m['source_evidence']['payload_sha256'] == PINS['source-evidence.npz'], 'Exact physical-data manifest')
    need(m['license']['generated_dataset_redistribution_status'] == 'local-only-pending-review'
         and m['source']['qeq']['total_charge'] == 0.0, 'Local-only neutral-system scope')
    with np.load(DATA/'arrays.npz',allow_pickle=False) as z:
        need(z['hessian'].shape == (16,N,N) and z['electronegativity'].shape == (16,N), 'All105 atoms, no principal extraction')
        need(z['frame_index'][0] == z['source_timestep'][0] == 0 and z['total_charge'][0] == 0.0, 'Predetermined complete neutral frame0')
        h64 = z['hessian'][0].copy();chi64 = z['electronegativity'][0].copy()
        ids = z['atom_ids'].copy();types = z['atom_types'].copy();atomic = z['atomic_numbers'].copy()
    with np.load(DATA/'source-evidence.npz',allow_pickle=False) as z:
        need(np.array_equal(ids,z['atom_ids']) and np.array_equal(chi64,z['source_chi'][0]), 'Source atom order and chi agree')
        start,end = map(int,z['edge_offsets'][:2])
        reconstructed = reconstruct(ids,z['source_eta'][0],z['edge_tag_i'][start:end],z['edge_tag_j'][start:end],z['edge_value'][start:end])
    need(np.array_equal(reconstructed,h64), 'Every original periodic edge reconstructed without deduplication')
    need(ids.shape == types.shape == atomic.shape == (N,)
         and dict(zip(*np.unique(atomic,return_counts=True))) == {1:60,6:25,8:20}, 'Complete CHO composition')
    h32,chi32,b,w = represent(h64,chi64)
    lengths = np.diff(h32.indptr);grouped = lengths.reshape(H*W,L).sum(axis=1)
    need(h32.nnz == 4239 and int(grouped.max()) == CAPACITY and int(lengths.max()) == 66, 'Fixed complete-frame CSR census')
    need({name:identity(DATA/name) for name in PINS} == before, 'Source preserved throughout load')
    provenance = dict(dataset_id=m['dataset_id'],frame=0,atom_count=N,frame_source=m['source']['input']['frames'][0],
        files={name:dict(path=str(DATA/name),**value) for name,value in before.items()},
        license=m['license'],units=m['units'],force_field=m['source']['force_field'],engine=m['source']['engine'],
        qeq=m['source']['qeq'],objective=m['objective'],total_charge=0.0,coordinate_order='original atom array order; identity permutation',
        complete_system=True,principal_submatrix=False,source_charges_read=False,geometry=dict(width=W,height=H,rows_per_owner=L,owners=W*H),
        nnz=int(h32.nnz),max_row_nnz=int(lengths.max()),capacity=CAPACITY,owner_nnz=grouped.tolist(),
        coefficient_max_abs_cast_error=float(np.max(np.abs(h32.toarray().astype('f8')-h64))),
        chi_max_abs_cast_error=float(np.max(np.abs(chi32.astype('f8')-chi64))),
        B_construction='FP64 reciprocal of represented FP32 diagonal, then cast FP32',
        molecular_connectivity_claimed=False,chemical_force_accuracy_established=False)
    return dict(h64=h64,chi64=chi64,h32=h32,chi32=chi32,B32=b,w32=w,capacity=CAPACITY,provenance=provenance)
