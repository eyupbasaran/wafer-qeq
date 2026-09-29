"""Input-only repack of a fixed native matrix and three already frozen vectors.

No H applications, references, arithmetic oracle or SDK calls. Outputs are fresh.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[2]/'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
PINS={'manifest.json':'09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47',
      'arrays.npz':'9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'}
MATRIX={'mat_vals_buf':(200,'f4'),'mat_rows_buf':(200,'u2'),
        'mat_col_loc_buf':(24,'u2'),'mat_col_len_buf':(24,'u2'),
        'mat_col_idx_buf':(24,'u2'),'y_rows_init_buf':(24,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
SEQUENCE=['s','t','q','s','t','q']

def require(ok,message):
    if not bool(ok):raise ValueError(message)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def extract(source):
    result={}
    for name,(extent,kind) in MATRIX.items():
        value=source['input_'+name]
        require(value.shape==(8,8,extent) and value.dtype==np.dtype(kind),'Matrix ABI '+name)
        result['input_'+name]=value.copy()
    value=source['global_rhs_bits']
    require(value.shape==(192,3) and value.dtype==np.dtype('u4'),'Global input ABI')
    require(np.isfinite(value.view('f4')).all(),'Finite fixed vectors')
    result['global_rhs_bits']=value.copy()
    require(len(result)==10,'Input-only key set')
    return result

def build(output,source=SOURCE):
    for name,pin in PINS.items():require(sha(source/name)==pin,'Pinned source '+name)
    original=json.loads((source/'manifest.json').read_bytes())
    require(original['source_nnz']==7180 and original['input_labels']==['s','t','q'],'Source interpretation')
    with np.load(source/'arrays.npz',allow_pickle=False) as z:arrays=extract(z)
    output=Path(output);output.mkdir(exist_ok=False)
    with (output/'arrays.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    with np.load(output/'arrays.npz',allow_pickle=False) as z:
        require(set(z.files)==set(arrays),'Repacked closure')
        for name,value in arrays.items():
            require(z[name].dtype==value.dtype and z[name].shape==value.shape and z[name].tobytes()==value.tobytes(),'Exact repacked bits '+name)
    meta=dict(schema='native192-canonical-kahan-input-v1',status='PASS_PINNED_INPUT_REPACK',
        geometry=original['geometry'],capacities=original['capacities'],source_nnz=7180,
        source_matrix_sha256=original['source_matrix_sha256'],source_selected_rows=list(range(192)),
        source_pins=PINS,source_arrays_sha256=PINS['arrays.npz'],included_array_names=list(arrays),
        input_labels=['s','t','q'],call_sequence=SEQUENCE,
        arrays_file='arrays.npz',arrays_sha256=sha(output/'arrays.npz'),arrays_bytes=(output/'arrays.npz').stat().st_size,
        arrays={name:dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes) for name,v in arrays.items()},
        builder_sha256=sha(Path(__file__)),H_applications=0,solver_runs=0,reference_runs=0,SDK_calls=0,
        expected_arithmetic_arrays_packaged=False,
        scope='Exact prior matrix/vector bits only; no H replay, full checkpoint, solver or new physical trajectory')
    with (output/'manifest.json').open('x',encoding='utf8') as f:json.dump(meta,f,indent=2,allow_nan=False)
    for name,pin in PINS.items():require(sha(source/name)==pin,'Unchanged source '+name)
    return meta

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    print(json.dumps(build(args.output),indent=2))
