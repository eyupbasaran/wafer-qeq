"""Independent saved-reference checker: zero factorizations/solves or network."""
import time
START=time.perf_counter()
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import stat
import zipfile
import numpy as np
import scipy
from scipy import sparse
from check_equations import need,represented_inputs,saved_equations,REF_KEYS

HERE=Path(__file__).resolve().parent
N=3000
SOURCE_OUTPUTS={'source_hessian_csr.npz','source_vectors.npz'}
OUTPUTS={'solver-only/h32_csr.npz','solver-only/solver-inputs.npz','solver-only/manifest.json',
         'reference/reference-vectors.npz'}
COUNTS=dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,
            solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4)
GATES={'auxiliary_relative_residuals','true_projected_stationarity_aux','true_projected_stationarity_kkt',
       'neutrality_aux','neutrality_kkt','auxiliary_kkt_charge_agreement','saved_kkt_full_relative_residual'}
THRESHOLDS=dict(aux_relative_l2=1e-11,projected_eta=1e-11,neutrality_abs=1e-10,
                cross_q_scaled=1e-10,saved_kkt_full_relative_l2=1e-11)
SOURCE_PINS=dict(snapshot_sha256='7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699',
    audit_sha256='afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508',
    forcefield_sha256='526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
    input_provenance_sha256='5da5e6a5d18f6ce9c423428a94655b0ec39cdb6ae293df8ddf3aa2c7b690d4c8')


def valid_sha(value):return type(value) is str and len(value)==64 and all(c in '0123456789abcdef' for c in value)
def sha_bytes(data):return hashlib.sha256(data).hexdigest()


def identity(path,cap=128*1024**2):
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and not path.is_symlink(),'regular input '+str(path))
    need(st.st_size<=cap,'bounded input '+str(path));h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk)
    need(path.stat().st_size==st.st_size,'file stable size')
    return dict(bytes=st.st_size,sha256=h.hexdigest())


def read_json(path,pin=None):
    meta=identity(path,4*1024**2)
    if pin is not None:need(valid_sha(pin) and meta['sha256']==pin,'JSON expected pin '+str(path))
    def unique(items):
        result={}
        for k,v in items:need(k not in result,'duplicate JSON key');result[k]=v
        return result
    def reject(v):raise ValueError('nonfinite JSON '+v)
    return json.loads(path.read_bytes(),object_pairs_hook=unique,parse_constant=reject)


def authenticate_map(base,mapping,expected):
    need(type(mapping) is dict and set(mapping)==set(expected),'exact output inventory')
    got={}
    for name,meta in mapping.items():
        need(set(meta)=={'bytes','sha256'} and type(meta['bytes']) is int and meta['bytes']>0 and
             valid_sha(meta['sha256']),'file identity schema')
        path=base/name;need(identity(path)==meta,'file expected identity '+name);got[name]=path
    return got


def npz_arrays(path,keys,max_unpacked=128*1024**2):
    with zipfile.ZipFile(path) as z:
        info=z.infolist()
        need({p.filename for p in info}=={name+'.npy' for name in keys} and len(info)==len(keys),
             'exact NPZ field inventory '+str(path))
        need(sum(p.file_size for p in info)<=max_unpacked and all(not p.is_dir() for p in info),
             'bounded NPZ logical size')
    with np.load(path,allow_pickle=False) as z:return {name:z[name] for name in z.files}


def csr_file(path,dtype,n):
    arrays=npz_arrays(path,{'indices','indptr','format','shape','data'})
    need(arrays['format'].shape==() and arrays['format'].item()==b'csr' and
         np.array_equal(arrays['shape'],[n,n]),'CSR archive type/shape')
    need(arrays['data'].dtype==np.dtype(dtype),'CSR stored value dtype')
    need(arrays['indices'].dtype.kind=='i' and arrays['indptr'].dtype.kind=='i','CSR signed index storage')
    return sparse.load_npz(path)


def authenticate_source(validation_path,pin,guard=lambda:None):
    source=read_json(validation_path,pin)
    need(source.get('schema')=='r1-1000-sparse-source-qualification-v1' and source.get('case_id')=='R1_1000'
         and source.get('status')=='PASS_SOURCE_FRAME' and source.get('failed_gates')==[],
         'qualified new evolved source')
    need(type(source.get('gates')) is dict and source['gates'] and
         all(type(v) is bool and v for v in source['gates'].values()),'all source gates true')
    for name,value in SOURCE_PINS.items():need(source['geometry_provenance'][name]==value,'source provenance '+name)
    need(source['raw_atom_value_columns']=='chi eta gamma x y z b_s b_t s0 t0 s t charge'.split(),
         'qualified source vector column ABI')
    paths=authenticate_map(validation_path.parent,source['outputs'],SOURCE_OUTPUTS)
    raw_inventory={}
    for name,meta in source['inputs'].items():
        need(set(meta)=={'path','bytes','sha256'} and type(meta['bytes']) is int and valid_sha(meta['sha256']),
             'raw source input identity')
        actual=identity(Path(meta['path']));need(actual=={k:meta[k] for k in ('bytes','sha256')},
                                                'raw source input hash '+name)
        raw_inventory[name]=actual;guard()
    return source,paths,raw_inventory


def isolated_solver_manifest(directory,manifest,h32):
    need(directory.is_dir() and not directory.is_symlink() and
         {p.name for p in directory.iterdir()}=={'h32_csr.npz','solver-inputs.npz','manifest.json'},
         'solver-only complete three-file closure')
    need(set(manifest)=={'schema','case_id','files','n','nnz','vector_names','vector_dtype'} and
         manifest['schema']=='r1-1000-fp32-solver-only-v1' and manifest['case_id']=='R1_1000',
         'solver-only manifest schema, no reference or source paths')
    need(manifest['n']==h32.shape[0] and manifest['nnz']==h32.nnz and
         manifest['vector_names']==['chi','B','w'] and manifest['vector_dtype']=='float32',
         'solver-only declared geometry/vectors')
    need(set(manifest['files'])=={'h32_csr.npz','solver-inputs.npz'} and
         all(valid_sha(v) for v in manifest['files'].values()),'solver-only data filenames/hash-only values')
    for name,pin in manifest['files'].items():need(identity(directory/name)['sha256']==pin,'isolated solver file hash')


def compare_metrics(producer,independent,h64,h32,chi64,solver):
    eq=independent
    expected=dict(auxiliary_relative_residuals=[eq['auxiliary_s_relative'],eq['auxiliary_t_relative']],
        true_projected_eta_aux=eq['quality']['q_aux']['projected_eta'],
        true_projected_eta_kkt=eq['quality']['q_kkt']['projected_eta'],
        charge_sum_aux_abs=abs(eq['quality']['q_aux']['charge_sum']),
        charge_sum_kkt_abs=abs(eq['quality']['q_kkt']['charge_sum']),
        q_aux_kkt_max_abs=eq['cross_charge_max_abs'],q_aux_kkt_limit=1e-10*eq['cross_charge_scale'],
        kkt_equation_linf=eq['kkt_equation_linf'],kkt_full_relative_l2=eq['kkt_equation_relative'],
        lambda_plus_u_abs=abs(eq['lambda_difference']),canonical_projected_rhs_l2=eq['canonical_projected_rhs_l2'])
    need(set(producer['metrics'])==set(expected),'reference metric schema')
    for name,value in expected.items():
        got=np.asarray(producer['metrics'][name]);want=np.asarray(value)
        need(got.shape==want.shape and np.isfinite(got).all() and
             np.allclose(got,want,rtol=1e-10,atol=1e-13),'independent metric agreement '+name)
    delta=h32.data.astype(np.float64)-h64.data
    rowsums=np.add.reduceat(np.abs(delta),h64.indptr[:-1])
    quant=dict(coordinate_pattern_exact=True,coefficient_max_abs=float(np.max(np.abs(delta))),
        coefficient_frobenius=float(np.linalg.norm(delta)),coefficient_operator_inf=float(np.max(rowsums)),
        chi_max_abs=float(np.max(np.abs(chi64-solver['chi'].astype(np.float64)))),
        stored_zero_coefficients_after_cast=int(np.count_nonzero(h32.data==0.)),H64_charge_reference_computed=False)
    need(set(producer['quantization'])==set(quant),'quantization metadata schema')
    for name,value in quant.items():
        if type(value) is float:
            need(math.isclose(producer['quantization'][name],value,rel_tol=1e-10,abs_tol=1e-13),
                 'quantization agreement '+name)
        else:need(type(producer['quantization'][name]) is type(value) and producer['quantization'][name]==value,
                  'quantization identity '+name)
    return dict(independent_metrics=expected,independent_quantization=quant,
                reported_metric_comparison_tolerance=dict(relative=1e-10,absolute=1e-13))


def audit(args):
    need(all(os.environ.get(k)=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS')),
         'single-thread environment')
    def guard():need(time.perf_counter()-START<=120 and time.process_time()<=120,'whole-child audit budget')
    guard()
    producer=read_json(args.result,args.result_sha256)
    need(producer.get('schema')=='r1-1000-represented-h32-reference-v1' and
         producer.get('case_id')=='R1_1000' and producer.get('status')=='PASS_REPRESENTED_H32_REFERENCE' and
         producer.get('failed_gates')==[] and 'exception' not in producer,'successful reference result required')
    need(type(producer.get('gates')) is dict and set(producer['gates'])==GATES and
         all(type(v) is bool and v for v in producer['gates'].values()),'producer all gates passed')
    need(producer['script_sha256']==args.generator_sha256 and
         identity(HERE.parent/'generate_reference.py')['sha256']==args.generator_sha256,'frozen generator identity')
    need(producer['plan_sha256']==args.plan_sha256 and identity(args.plan)['sha256']==args.plan_sha256,
         'approved reference plan identity')
    need(producer['source_validation_sha256']==args.validation_sha256 and
         Path(producer['source_validation_path']).resolve()==args.source_validation.resolve(),
         'source validation identity')
    need(producer['thresholds']==THRESHOLDS,'prospective reference thresholds')
    need(producer['counts']==COUNTS and all(type(v) is int for v in producer['counts'].values()),
         'declared factorization/RHS/product counts')
    source,source_paths,raw_inputs=authenticate_source(args.source_validation,args.validation_sha256,guard)
    need(producer['source_outputs']==source['outputs'] and producer['source_metadata']==source['source_metadata'],
         'producer new source custody')
    out=args.result.parent
    need({p.name for p in out.iterdir()}=={'solver-only','reference','intent.json','result.json'},
         'reference result exact closure')
    files=authenticate_map(out,producer['outputs'],OUTPUTS)
    need({p.name for p in (out/'reference').iterdir()}=={'reference-vectors.npz'},'reference-only exact closure')
    intent=read_json(out/'intent.json')
    expected_intent={k:producer[k] for k in ('schema','case_id','script_sha256','source_validation_sha256',
        'plan_sha256','thresholds','scope','numpy_version','scipy_version')}
    expected_intent['status']='FAIL_REPRESENTED_H32_REFERENCE'
    need(intent==expected_intent,'producer intent identity')
    resources=producer['resources']
    need(resources['budget_seconds']==120 and resources['parent_hard_process_bound_required'] is True and
         all(type(resources[k]) in (float,int) and math.isfinite(resources[k]) and 0<=resources[k]<=120
             for k in ('active_wall_seconds','process_cpu_seconds')),'producer declared resource budget')
    h64=csr_file(source_paths['source_hessian_csr.npz'],np.float64,N)
    source_arrays=npz_arrays(source_paths['source_vectors.npz'],{'atom_ids','atom_types','raw_atom_values',
        'cell','box_origin','periodic','edge_rows','edge_displacements','edge_values','t_wafer_start','t_wafer_final'})
    raw=source_arrays['raw_atom_values']
    need(raw.dtype==np.dtype(np.float64) and raw.shape==(N,13) and np.isfinite(raw).all(),
         'new source raw vectors')
    need(np.array_equal(raw[:,6],-raw[:,0]) and np.all(raw[:,7]==-1.) and
         np.array_equal(raw[:,1],h64.diagonal()),'source signs/diagonal')
    h32=csr_file(files['solver-only/h32_csr.npz'],np.float32,N)
    solver=npz_arrays(files['solver-only/solver-inputs.npz'],{'chi','B','w'})
    isolation=read_json(files['solver-only/manifest.json'])
    isolated_solver_manifest(out/'solver-only',isolation,h32)
    construction=represented_inputs(h64,raw[:,0],h32,solver);guard()
    reference=npz_arrays(files['reference/reference-vectors.npz'],REF_KEYS)
    equations=saved_equations(h32,solver['chi'],reference,guard);guard()
    metadata=compare_metrics(producer,equations,h64,h32,raw[:,0],solver)
    need(producer['geometry']==dict(n=N,nnz=int(h32.nnz),maximum_row_nnz=int(np.diff(h32.indptr).max())),
         'represented geometry metadata')
    # Re-hash all consumed numerical outputs and the result after evaluation.
    authenticate_map(out,producer['outputs'],OUTPUTS)
    authenticate_map(args.source_validation.parent,source['outputs'],SOURCE_OUTPUTS)
    need(identity(args.result)['sha256']==args.result_sha256 and
         identity(args.source_validation)['sha256']==args.validation_sha256,'final input closure')
    guard()
    return dict(status='PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE',case_id='R1_1000',
        source_validation_sha256=args.validation_sha256,result_sha256=args.result_sha256,
        generator_sha256=args.generator_sha256,plan_sha256=args.plan_sha256,
        source_outputs=source['outputs'],raw_source_inputs=raw_inputs,reference_outputs=producer['outputs'],
        construction=construction,equations=equations,metadata=metadata,counts=COUNTS,
        counts_assurance='Source-pinned producer receipts; no independent observation of factorization internals',
        audit_H32_products=4,audit_factorizations=0,audit_rhs_solves=0,
        solver_only_isolation_passed=True,source_operator_already_qualified=True,
        SPD_certificate=False,forward_error_bound=False,chemistry_accuracy_claim=False)


def main():
    ap=argparse.ArgumentParser()
    for name in ('result','source-validation','plan','output'):ap.add_argument('--'+name,type=Path,required=True)
    for name in ('result-sha256','validation-sha256','generator-sha256','plan-sha256'):
        ap.add_argument('--'+name,required=True)
    args=ap.parse_args()
    for name in ('result_sha256','validation_sha256','generator_sha256','plan_sha256'):
        need(valid_sha(getattr(args,name)),'caller SHA256 '+name)
    args.output.mkdir(parents=False,exist_ok=False)
    try:result=audit(args)
    except Exception as exc:result=dict(status='FAIL_INDEPENDENT_REFERENCE_AUDIT',error=repr(exc),
                                        audit_factorizations=0,audit_rhs_solves=0)
    result.update(auditor_sha256=identity(Path(__file__))['sha256'],
        equation_checker_sha256=identity(HERE/'check_equations.py')['sha256'],
        active_wall_seconds=time.perf_counter()-START,process_cpu_seconds_before_terminal_write=time.process_time(),
        python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    with (args.output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','active_wall_seconds','process_cpu_seconds_before_terminal_write')}))
    return 0 if result['status']=='PASS_INDEPENDENT_REPRESENTED_H32_REFERENCE' else 2


if __name__=='__main__':raise SystemExit(main())
