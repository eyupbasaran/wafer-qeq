"""Parent-gated exact source-row fixture. Never invokes an iterative solver/SDK."""
from pathlib import Path
import argparse, hashlib, json, time
import numpy as np
from scipy import sparse
import model

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/'resident_fp32_stopping_v1'
PINS = {
    'preparation-v1/solver-only/h32_csr.npz': '824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
    'preparation-v1/solver-only/manifest.json': '8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3',
    'batch-v1/batch.json': 'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf',
    'batch-v1/jacobi_pairwise_checkpoint/result.json': '783afe251722212530d55ce58adc3511e6a53f7de020b9cf1f9c8df8d5168439',
    'batch-v1/jacobi_pairwise_checkpoint/vectors.npz': 'b936d8a23ebce9ed1a5bdd3d458a49c7fc38c3379706ed69e741f1b085578b62',
    'review/actual-audit-v1/result.json': 'c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe',
}
PLAN_SHA = '2bbc4920d3962e6a2a0cf2ab367935025f91cbc430f679620c28791285d5dc65'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def selected_rows(H):
    model.require(H.shape == (3000, 3000) and H.format == 'csr', 'Exact source shape/format')
    counts = np.diff(H.indptr)
    excluded = {0, 1499, 2999}
    candidates = [i for i in range(3000) if i not in excluded]
    maximum = max(int(counts[i]) for i in candidates)
    fourth = next(i for i in candidates if int(counts[i]) == maximum)
    return [0, 1499, 2999, fourth]


def authenticate():
    model.require(sha(HERE/'PLAN.md') == PLAN_SHA, 'Frozen root plan')
    for name, value in PINS.items():
        model.require(sha(SOURCE/name) == value, 'Source identity: '+name)
    result = json.loads((SOURCE/'batch-v1/jacobi_pairwise_checkpoint/result.json').read_bytes())
    audit = json.loads((SOURCE/'review/actual-audit-v1/result.json').read_bytes())
    batch = json.loads((SOURCE/'batch-v1/batch.json').read_bytes())
    model.require(batch['status'] == 'COMPLETE_TWO_RESIDENT_STOPPING_CONTROLS', 'Actual completed two-case batch')
    model.require(result['status'] == 'ONLINE_CANDIDATE_RETURNED' and result['counts']['completed_updates'] == 58, 'Exact first return')
    model.require(result['vectors_sha256'] == PINS['batch-v1/jacobi_pairwise_checkpoint/vectors.npz'], 'Result vector binding')
    case = next(c for c in audit['cases'] if c['case_id'] == 'jacobi_pairwise_checkpoint')
    model.require(audit['status'] == 'PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT' and
        case['status'] == 'PASS_INDEPENDENT_COMPLETE_TRACE' and case['first_online_step'] == 58 and
        case['endpoint_quality']['joint_pass'] is True, 'Actual independent candidate qualification')
    model.require(case['result_sha256'] == PINS['batch-v1/jacobi_pairwise_checkpoint/result.json'] and
        case['vectors_sha256'] == result['vectors_sha256'], 'Audit result/vector binding')
    return result


def build(output):
    started = time.perf_counter()
    output.mkdir(exist_ok=False)
    sources = {name: sha(HERE/name) for name in ('PLAN.md', 'model.py', 'build_fixture.py')}
    write(output/'intent.json', dict(source_pins=PINS, local_sources=sources, source_solves=0))
    result = authenticate()
    H = sparse.load_npz(SOURCE/'preparation-v1/solver-only/h32_csr.npz')
    model.require(H.dtype == np.float32 and H.has_canonical_format and H.has_sorted_indices and H.nnz == 1259866, 'Exact canonical H32')
    with np.load(SOURCE/'batch-v1/jacobi_pairwise_checkpoint/vectors.npz', allow_pickle=False) as z:
        q = z['last_q'].copy()
        post = z['checkpoint_q_after'][-1].copy()
        saved_hq = z['checkpoint_Hq32'][-1].copy()
    model.require(q.dtype == np.float32 and q.shape == (3000,) and np.isfinite(q).all() and
        np.array_equal(q.view('u4'), post.view('u4')), 'Last q equals exact postprojection q')
    model.require(result['checkpoints'][-1]['step'] == 58 and result['checkpoints'][-1]['online_candidate'] is True, 'Returned checkpoint selection')
    rows = selected_rows(H)
    coefficients, values, columns = [], [], np.full((4, 512), -1, dtype=np.int32)
    for owner, row in enumerate(rows):
        lo, hi = H.indptr[row:row+2]
        ids = H.indices[lo:hi]
        model.require(1 <= len(ids) <= 512, 'Prespecified rows fit actual device capacity')
        coefficients.append(H.data[lo:hi].copy())
        values.append(q[ids].copy())
        columns[owner, :len(ids)] = ids
    arrays = model.make_arrays(rows, coefficients, values)
    arrays.update(selected_rows=np.asarray(rows, dtype=np.int32), source_columns=columns)
    summaries = []
    for owner, row in enumerate(rows):
        y, x = divmod(owner, 2)
        _, _, n, width = arrays['epoch_1_row_config'][y, x].tolist()
        root_bits = int(arrays['expected_tree_nodes'][y, x, 2*width-2])
        model.require(root_bits == int(saved_hq[row].view(np.uint32)), 'Row tree exactly reproduces saved checkpoint Hq')
        csr = (H[row:row+1] @ q)[0]
        prefix_bits = int(arrays['expected_prefix'][y, x, -1])
        summaries.append(dict(owner=owner, row_id=row, active=n, width=width, root_bits=root_bits,
            sequential_bits=prefix_bits, scipy_csr_bits=int(csr.view(np.uint32)),
            sequential_matches_scipy=prefix_bits == int(csr.view(np.uint32))))
    with (output/'arrays.npz').open('xb') as f:
        np.savez_compressed(f, **arrays)
    authenticate()
    model.require(sources == {name: sha(HERE/name) for name in sources}, 'Builder sources unchanged')
    meta = dict(schema='device-row-tree-fixture-v1', status='PASS_OFFLINE_ROW_TREE_FIXTURE', geometry=model.GEOMETRY,
        sequence=[1, 2], h2d_extents=model.H2D, d2h_spec=model.D2H, arrays_file='arrays.npz',
        arrays_sha256=sha(output/'arrays.npz'), arrays_bytes=(output/'arrays.npz').stat().st_size,
        arrays={name: dict(shape=list(a.shape), dtype=a.dtype.str) for name, a in arrays.items()},
        source_pins=PINS, local_sources=sources, selected_rows=rows, row_summaries=summaries,
        q_selection='Audited first returned step58 last_q equals postcheckpoint q_after; no reproject or solve',
        arithmetic='Separate FP32 products; per-row level-major pairwise tree; sequential +0 prefix independently modeled',
        coverage={name: model.coverage(a) for name, a in arrays.items() if name.startswith('input_') or name in
                  ('expected_products', 'expected_tree_nodes', 'expected_prefix')},
        source_solves=0, native_2d_association=False, full_hq=False, performance_result=None,
        builder_cpu_seconds=time.process_time(), builder_wall_seconds=time.perf_counter()-started)
    write(output/'manifest.json', meta)
    print(json.dumps(dict(status=meta['status'], manifest_sha256=sha(output/'manifest.json'), rows=rows,
                         arrays_sha256=meta['arrays_sha256'], arrays_bytes=meta['arrays_bytes'])))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    raise SystemExit(build(parser.parse_args().output))
