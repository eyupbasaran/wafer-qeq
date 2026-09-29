"""Frozen six-geometry static capacity count; no numerical operator execution."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'sdk_partition_capacity_v1'
PLAN_SHA = 'a3d7a264dcb1df4a8ab8c6afb976d0e0ee49b23ee0ce89386b6453c4097187ae'
METHOD_SHA = '71cfca3061000c45de84630e4da8cc177551b8f02c8df6cb79486824f0675be2'
BASELINE_SHA = 'c77c6cebc3c6666917b93b1cd65241cfa00f688b1c1b9bc8a42697c14a624489'
GEOMETRIES = ((100,10),(50,20),(40,25),(25,40),(20,50),(10,100))


def need(ok,message):
    if not bool(ok): raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        return {name:z[name].copy() for name in z.files}


def method():
    path = PARENT/'capacity.py'
    need(identity(path.read_bytes())['sha256'] == METHOD_SHA,'Reviewed existing counting method')
    spec = importlib.util.spec_from_file_location('frozen_sdk_partition_capacity',path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def frozen_plan():
    raw = (HERE/'PLAN.json').read_bytes()
    need(identity(raw)['sha256'] == PLAN_SHA,'Prospectively frozen candidates')
    p = json.loads(raw)
    need(p['geometries_in_frozen_order'] == [list(g) for g in GEOMETRIES] and
         p['orderings_in_frozen_order'] == ['geometric','seed0'],'Exact closed candidate set/order')
    need(all(w*h == 1000 and min(w,h) >= 10 and 3000%w == 3000%h == 0 for w,h in GEOMETRIES),'Six valid fixed geometries')
    return p,raw


def run():
    start = time.monotonic()
    plan,plan_raw = frozen_plan()
    m = method()
    names = ('matrix','geometric','seed','coordinate_oracle','seed_packed')
    raw = {name:m.checked(*m.PINS[name]) for name in names}
    baseline_raw = m.checked(PARENT/'result-v1/result.json',BASELINE_SHA)
    baseline = json.loads(baseline_raw)
    block_raw = (PARENT/'result-v1/block-counts.npz').read_bytes()
    need(identity(block_raw) == baseline['block_counts'],'Original full baseline counts')
    old_blocks = arrays(block_raw)
    for name in names:
        need(identity(raw[name]) == baseline['source_identities'][name],'Identical original inputs '+name)
    h = sparse.load_npz(io.BytesIO(raw['matrix']))
    need(h.shape == (3000,3000) and h.format == 'csr' and h.dtype == np.dtype('<f4') and
         h.nnz == 1259670 and h.has_sorted_indices and h.has_canonical_format,'Exact frozen canonical CSR')
    need(np.isfinite(h.data).all() and np.all(h.data != 0),'Nonzero finite coefficients')
    geo,seed,oracle,packed = (arrays(raw[name]) for name in ('geometric','seed','coordinate_oracle','seed_packed'))
    permutations = {'geometric':(geo['permutation_new_to_old'],geo['permutation_old_to_new']),
                    'seed0':(seed['new_to_old'],seed['old_to_new'])}
    old_rows = np.repeat(np.arange(3000,dtype='<i8'),np.diff(h.indptr))
    old_cols = h.indices.astype('<i8')
    report,block_arrays,proofs = [],{},{}
    for name,(p,inverse) in permutations.items():
        prefix = 'seed' if name == 'seed0' else name
        m.permutation(p,inverse,3000)
        need(np.array_equal(p,oracle[prefix+'_new_to_old']) and
             np.array_equal(inverse,oracle[prefix+'_old_to_new']),'Same independently bound ordering '+name)
        # Reuse the reviewed exact coordinate/coefficient roundtrip. Its returned
        # 40x25 counts are also joined to the already completed baseline.
        bz,bc,br,proof = m.relabel(h,p,inverse)
        proofs[name] = proof
        for key,value in (('nnz',bz),('occupied_columns',bc),('occupied_rows',br)):
            need(np.array_equal(value.reshape(25,40),old_blocks[name+'_'+key]),'Exact prior 40x25 baseline '+name+' '+key)
        if name == 'seed0':
            for value,key in ((bz,'input_local_nnz'),(bc,'input_local_nnz_cols'),(br,'input_local_nnz_rows')):
                need(np.array_equal(value,packed[key].reshape(1000)),'Independent retained SDK packing '+key)
        rows,cols = inverse[old_rows],inverse[old_cols]
        for width,height in GEOMETRIES:
            block_rows,block_cols = 3000//height,3000//width
            z,c,r = (bz,bc,br) if (width,height) == (40,25) else m.count_blocks(rows,cols,h.shape,block_rows,block_cols)
            need(len(z) == len(c) == len(r) == 1000 and int(z.sum()) == h.nnz,'All1000 blocks and every coefficient')
            mz,mc,mr = map(int,(z.max(),c.max(),r.max()))
            cost = m.matrix_bytes(mz,mc,mr)
            baseline_cost = baseline['orderings'][name]['uniform_nine_array_bytes']
            entry = dict(ordering=name,width=width,height=height,PEs=1000,
                         matrix_rows_per_block=block_rows,matrix_columns_per_block=block_cols,
                         maximum_nonzeros=mz,maximum_active_columns=mc,maximum_active_rows=mr,
                         uniform_nine_array_bytes=cost,delta_bytes_vs_same_ordering_40x25=cost-baseline_cost,
                         nonzeros=int(z.sum()),nonempty_blocks=int(np.count_nonzero(z)),
                         minimum_nonzeros=int(z.min()),maximum_nnz_owners=np.flatnonzero(z==mz).tolist(),
                         maximum_columns_owners=np.flatnonzero(c==mc).tolist(),maximum_rows_owners=np.flatnonzero(r==mr).tolist(),
                         compiled_fit_claim=False,performance_proxy=False,network_benefit_claim=False)
            report.append(entry)
            for key,value in (('nnz',z),('active_columns',c),('active_rows',r)):
                block_arrays[f'{name}_{width}x{height}_{key}'] = value.reshape(height,width)
    need(len(report) == 12 and len(block_arrays) == 36,'Closed twelve-case result')
    output = HERE/'result-v1'
    output.mkdir(exist_ok=False)
    with (output/'block-counts.npz').open('xb') as handle:
        np.savez_compressed(handle,**block_arrays)
    result = dict(status='PASS_LOCAL_SIX_GEOMETRY_STATIC_CAPACITY_ONLY',plan=identity(plan_raw),
                  method=identity((PARENT/'capacity.py').read_bytes()),baseline=identity(baseline_raw),
                  matrix_shape=[3000,3000],source_identities={name:identity(raw[name]) for name in names},
                  orderings_unchanged=True,geometric_order_original_mesh=[40,25],cases=report,
                  coefficient_bit_roundtrip=proofs,coefficient_arithmetic_performed=False,
                  uniform_nine_array_formula='6*max_nnz + 6*max_active_columns + 2*max_active_rows + 6',
                  block_counts=identity((output/'block-counts.npz').read_bytes()),
                  compiler_executed=False,simulator_executed=False,SpMV_executed=False,solver_executed=False,
                  native_execution=False,compiled_fit_claim=False,performance_claim=False,novelty_claim=False,
                  current_experiment_modified=False,source_change_or_build_reuse_authorized=False,
                  producer=identity(Path(__file__).read_bytes()),wall_seconds=time.monotonic()-start)
    for name in names:
        need(m.PINS[name][0].read_bytes() == raw[name],'Input remained unchanged '+name)
    need((HERE/'PLAN.json').read_bytes() == plan_raw and (PARENT/'result-v1/result.json').read_bytes() == baseline_raw,
         'Plan and prior evidence remained unchanged')
    with (output/'result.json').open('x',encoding='utf8') as handle:
        json.dump(result,handle,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],cases=[{k:v[k] for k in ('ordering','width','height',
                     'matrix_rows_per_block','matrix_columns_per_block','maximum_nonzeros','maximum_active_columns',
                     'maximum_active_rows','uniform_nine_array_bytes','delta_bytes_vs_same_ordering_40x25')} for v in report],
                     wall_seconds=result['wall_seconds']),indent=2))


if __name__ == '__main__':
    run()
