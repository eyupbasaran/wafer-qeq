"""Parent-only one-time input isolation; never solves or sends oracle data to core."""
from pathlib import Path
import argparse,json,shutil,time
import numpy as np
from scipy import sparse
from screen import HERE,CASES,require,sha,write_json,write_npz,source_pins

OLD=HERE.parent/'fp32_projected_stability_v1/preparation-v1'
PINNED={'result.json':'97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1',
 'h32_csr.npz':'824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
 'arrays.npz':'fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36'}
PLAN=HERE.parent/'resident_fp32_stopping_plan_v1/PLAN.md'
PLAN_SHA='8bfd4924306a85102a6075b3bce7a1b0842c8c716bb9be5241dffbaec2b725dd'

def prepare(out):
    t=time.perf_counter();c=time.process_time();out.mkdir();bundle=out/'solver-only';bundle.mkdir()
    pins=source_pins();require(sha(PLAN)==PLAN_SHA,'Approved unchanged plan')
    for n,h in PINNED.items():require(sha(OLD/n)==h,'Existing preparation custody')
    old=json.loads((OLD/'result.json').read_bytes());require(old['status']=='PASS_FROZEN_PREPARATION','Existing preparation qualification')
    for p,h in old['input_hashes'].items():require(sha(p)==h,'Preserved source closure')
    write_json(out/'intent.json',dict(scope='isolate four solver-only FP32 inputs without new solve',old=PINNED,scripts=pins,plan_sha256=PLAN_SHA))
    # Lazy NPZ access reads just these three arrays; no reference field is extracted.
    with np.load(OLD/'arrays.npz',allow_pickle=False) as z:
        a={n:z[key].copy() for n,key in [('chi','chi32'),('B','B_jacobi'),('w','w_jacobi')]}
    for v in a.values():require(v.shape==(3000,) and v.dtype==np.float32 and np.isfinite(v).all(),'Exact FP32 input ABI')
    require(np.all(a['B']>0) and np.array_equal(a['B'],a['w']),'Frozen local Jacobi action')
    with (OLD/'h32_csr.npz').open('rb') as src,(bundle/'h32_csr.npz').open('xb') as dst:shutil.copyfileobj(src,dst)
    write_npz(bundle/'solver-inputs.npz',a)
    H=sparse.load_npz(bundle/'h32_csr.npz');maxrow=int(np.max(np.diff(H.indptr)))
    require(H.dtype==np.float32 and H.shape==(3000,3000) and H.has_canonical_format,'Canonical H32 source')
    manifest=dict(schema='resident-fp32-solver-only-v1',files={n:sha(bundle/n) for n in ('h32_csr.npz','solver-inputs.npz')},
        scripts=pins,cases=list(CASES),maxiter=200,online_tol=5e-7,period=16,neutrality_scaled=2**-24)
    write_json(bundle/'manifest.json',manifest)
    for n,h in PINNED.items():require(sha(OLD/n)==h,'Preserved preparation unchanged')
    for p,h in old['input_hashes'].items():require(sha(p)==h,'Preserved source closure unchanged')
    require(pins==source_pins() and sha(PLAN)==PLAN_SHA,'Sources unchanged')
    record=dict(status='PASS_SOLVER_ONLY_INPUT_ISOLATION',schema='resident-fp32-preparation-v1',
        prior_inputs={str((OLD/n).resolve()):h for n,h in PINNED.items()},old_source_inputs=old['input_hashes'],
        plan_sha256=PLAN_SHA,prepare_sha256=sha(Path(__file__)),scripts=pins,bundle_sha256=sha(bundle/'manifest.json'),
        maximum_row_nnz=maxrow,pairwise_one_row_scratch_bytes=4*(1<<(maxrow-1).bit_length()),
        source_solve_count=0,reference_array_extracted=False,preparation_wall_seconds=time.perf_counter()-t,preparation_cpu_seconds=time.process_time())
    write_json(out/'result.json',record);print(json.dumps(record,indent=2));return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);raise SystemExit(prepare(p.parse_args().output))
