"""Independent CHO105 represented-operator fixture/reference; LOCAL ONLY.

This does not execute a candidate PCG recurrence, compiler, or simulator.
The resulting archive is never eligible for a remote runtime payload.
"""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name] = '1'
import hashlib
import json
import math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT/'wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
RAW = ROOT/'waferqeq-lammps-export/exports/waferqeq_qeq_0.wqeq'
OUT = HERE/'reference-LOCAL-ONLY-v1'
PINS = {
    RAW: '7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2',
    DATA/'arrays.npz': '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83',
    DATA/'manifest.json': '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'}


def need(test, message):
    if not bool(test):
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    need(not OUT.exists(), 'Fresh local-only reference namespace')
    for path, pin in PINS.items():
        need(sha(path) == pin, 'Pinned source '+str(path))
    text = RAW.read_text(encoding='utf-8').splitlines()
    need(text[0] == 'WAFERQEQ_QEQ_SYSTEM 1', 'Export schema')
    need('timestep 0' in text and 'n_atoms 105' in text and 'n_offdiag_entries 2067' in text, 'Exact frame extent')
    ai = text.index('atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge')+1
    ei = text.index('offdiag tag_i tag_j dx dy dz value')+1
    H = np.zeros((105,105), dtype=np.float64); chi = np.empty(105, dtype=np.float64)
    tags = []
    for row in text[ai:ai+105]:
        fields = row.split()
        tag = int(fields[0]); tags.append(tag)
        chi[tag-1] = float(fields[2]); H[tag-1,tag-1] = float(fields[3])
        # Deliberately do not parse b_s, b_t, history, solved s/t or saved charge.
    need(tags == list(range(1,106)), 'Original complete atom order')
    for row in text[ei:ei+2067]:
        fields = row.split(); i, j = int(fields[0])-1, int(fields[1])-1
        value = float(fields[5])
        need(0 <= i < 105 and 0 <= j < 105 and math.isfinite(value), 'Finite complete edge')
        H[i,j] += value; H[j,i] += value
    with np.load(DATA/'arrays.npz', allow_pickle=False) as z:
        archive_H = z['hessian'][0].copy(); archive_chi = z['electronegativity'][0].copy()
    need(np.array_equal(H, archive_H) and np.array_equal(chi, archive_chi), 'Independent raw reconstruction equals archived operator')
    H32 = H.astype('<f4'); chi32 = chi.astype('<f4')
    need(np.isfinite(H32).all() and np.isfinite(chi32).all() and np.array_equal(H32,H32.T), 'Finite symmetric represented operator')
    need(np.all(H32.diagonal() > 0), 'Positive represented diagonal')
    B32 = np.divide(np.float32(1), H32.diagonal(), dtype=np.float32)
    inputs = np.concatenate((chi32.reshape(35,3), B32.reshape(35,3)),axis=1).view('<u4').reshape(7,5,6)
    H64, c64 = H32.astype(np.float64), chi32.astype(np.float64)
    K = np.empty((106,106)); K[:105,:105] = H64; K[:105,105] = 1; K[105,:105] = 1; K[105,105] = 0
    ref = np.linalg.solve(K, np.r_[-c64,0.0]); qref = ref[:105]
    # Independent accumulation for the reference equation and neutrality.
    grad = np.array([math.fsum(float(H64[i,j])*float(qref[j]) for j in range(105)) + c64[i] for i in range(105)])
    r = grad - math.fsum(grad)/105
    cp = c64 - math.fsum(c64)/105
    eta = math.sqrt(math.fsum(x*x for x in r)/math.fsum(x*x for x in cp))
    xi = abs(math.fsum(qref))/math.fsum(abs(x) for x in qref)
    kkt_inf = float(np.max(np.abs(K@ref-np.r_[-c64,0.0])))
    need(eta <= 1e-11 and xi <= 1e-11 and kkt_inf <= 1e-10, 'Represented reference equation/neutrality')
    # A floating-point spectral diagnostic, expressly not a rigorous certificate.
    spectrum = np.linalg.eigvalsh(H64)
    OUT.mkdir()
    with (OUT/'reference.npz').open('xb') as stream:
        np.savez_compressed(stream, H32=H32, chi32=chi32, B32=B32,
                            pilot_input_bits=inputs, q_reference=qref, multiplier=ref[105:])
    result = dict(status='PASS_LOCAL_ONLY_EXACT_CHO105_REFERENCE',
                  atoms=105,frame=0,owners=35,width=5,height=7,rows_per_owner=3,
                  H_nnz=int(np.count_nonzero(H32)),reference_eta=eta,
                  reference_scaled_neutrality=xi,reference_KKT_inf=kkt_inf,
                  spectral_diagnostic_min=float(spectrum[0]),spectral_diagnostic_max=float(spectrum[-1]),
                  rigorous_SPD_certificate=False,candidate_solver_executed=False,
                  saved_source_charge_or_history_parsed=False,remote_payload_eligible=False,
                  artifact_sha256=sha(OUT/'reference.npz'),
                  source_identities={str(path.relative_to(ROOT)):pin for path,pin in PINS.items()},
                  script_sha256=sha(Path(__file__)))
    with (OUT/'result.json').open('x',encoding='utf-8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    for path,pin in PINS.items():
        need(sha(path) == pin, 'Frozen source unchanged')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
