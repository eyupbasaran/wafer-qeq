"""Pinned CPU checkpoint inputs and independent host-FP64 product-risk screen.

No SDK, network, compiler or solver. All generated outputs are exclusive and
confined to this directory. A screen result never establishes native custody,
actual device acceptance, 50x30 qualification, complete solves or performance.
"""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '1'
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile
sys.dont_write_bytecode = True
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CPU = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
N = 3000
STEPS = (48, 54, 55)
ONLINE = 5e-7
RESIDUAL = 1e-6
CHARGE = 1e-6
NEUTRALITY = 2**-24
BUDGET = RESIDUAL - ONLINE
COMPILED_RECEIPT_SHA = '84aa93845eac7d98908930696a345efb0272a20def1f6460ae43d3e4b1291328'
COMPILED = ROOT / 'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1'
PINS = {
    'vectors': (CPU/'output/vectors.npz', 'd0f9f158bb4e3c338fbb9847b2cbb48dd13a567b5dc817d2efefcef1c21886b3'),
    'result': (CPU/'output/result.json', '4f8133cde293e9eb93ddc13b42bdbdff8d052c2d2d1b799484c75d1fe58b68ab'),
    'h32': (CPU/'inputs/h32_csr.npz', '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'chi': (CPU/'inputs/solver-inputs.npz', '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
    'permutation': (CPU/'inputs/permutation.npz', '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
    'reference': (CPU/'audit_inputs/reference.npz', 'c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'),
    'reference_audit': (CPU/'audit_inputs/reference-audit.json', '8b5fa6e2f5edfaf978629ac9f2a427ce9aec45a7f8b7d73a9af29c6203178ad6'),
    'compiled_matrix': (COMPILED/'arrays.npz', '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'),
    'compiled_manifest': (COMPILED/'manifest.json', '475be8aa81bbc6df7f87d79b77a9db906c512492a210745d49a1e8ad50be8424'),
}


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, maximum=64*1024*1024):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular non-symlink input: '+str(path))
    before = path.stat()
    need(before.st_size <= maximum, 'Bounded input size')
    raw = path.read_bytes()
    after = path.stat()
    need((before.st_size, before.st_mtime_ns, before.st_ino) ==
         (after.st_size, after.st_mtime_ns, after.st_ino), 'Input changed while reading')
    need(len(raw) == before.st_size, 'Complete input read')
    return raw


def ident(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def json_load(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def archive(raw, max_expanded=64*1024*1024):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        need(len(names) == len(set(names)), 'Unique archive entries')
        need(sum(item.file_size for item in z.infolist()) <= max_expanded, 'Bounded archive expansion')
        need(all('/' not in n and '\\' not in n and n.endswith('.npy') for n in names), 'Flat NPY archive')
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        return {key: z[key].copy() for key in z.files}


def write_json(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as out:
        json.dump(value, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


def write_archive(path, values):
    """Deterministic zip metadata; no timestamps or pickled/object arrays."""
    with Path(path).open('xb') as out:
        with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for name in sorted(values):
                value = np.asarray(values[name])
                need(not value.dtype.hasobject, 'No object array')
                buffer = io.BytesIO()
                np.save(buffer, value, allow_pickle=False)
                info = zipfile.ZipInfo(name+'.npy', date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, buffer.getvalue())


def owned_output(path):
    path = Path(path).resolve()
    need(path.is_relative_to(HERE) and path != HERE, 'Outputs remain inside numerics directory')
    need(not path.exists(), 'Exclusive new output required')
    return path


def vector(a, shape, dtype, label):
    need(isinstance(a, np.ndarray) and a.shape == shape and a.dtype == np.dtype(dtype), label+' shape/dtype')
    need(np.isfinite(a).all(), label+' finite')
    return a


def project(a):
    a = np.asarray(a, dtype=np.float64)
    return a - math.fsum(map(float, a))/len(a)


def norm(a):
    return math.sqrt(math.fsum(float(v)*float(v) for v in a))


def load_problem(check_coefficients=False):
    raw = {}
    for name, (path, sha) in PINS.items():
        raw[name] = read(path)
        need(digest(raw[name]) == sha, 'Pinned source '+name)
    h = sparse.load_npz(io.BytesIO(raw['h32']))
    need(h.format == 'csr' and h.shape == (N,N) and h.dtype == np.dtype('f4')
         and h.has_sorted_indices and h.has_canonical_format and h.nnz == 1259670, 'Canonical frozen H32')
    need(np.isfinite(h.data).all(), 'Finite H32')
    inputs = archive(raw['chi'])
    need(set(inputs) == {'chi','B','w'}, 'Closed original input inventory')
    chi = vector(inputs['chi'], (N,), '<f4', 'chi').astype(np.float64)
    perm = archive(raw['permutation'])
    need(set(perm) == {'new_to_old','old_to_new'}, 'Closed permutation inventory')
    p, inverse = (vector(perm[k], (N,), '<i8', k) for k in ('new_to_old','old_to_new'))
    need(np.array_equal(np.sort(p), np.arange(N)) and np.array_equal(inverse[p], np.arange(N)), 'Permutation inverse')
    reference = archive(raw['reference'])
    ref = vector(reference['q_reference'], (N,), '<f8', 'reference')
    kkt = vector(reference['kkt_reference'], (N+1,), '<f8', 'KKT reference')
    need(np.array_equal(ref, kkt[:N]), 'KKT charge identity')
    h64 = h.astype(np.float64)
    kkt_error = norm(np.append(h64@ref+chi+kkt[N], math.fsum(map(float, ref))))/norm(chi)
    need(kkt_error <= 1e-11 and abs(math.fsum(map(float,ref))) <= 1e-9, 'Independent KKT equation check')
    need(json_load(raw['reference_audit'])['status'] == 'PASS_FRAME997_NUMERICAL_SETUP', 'Reference prior audit status')
    result = json_load(raw['result'])
    need(result['status'] == 'ONLINE_CANDIDATE_RETURNED' and result['vectors'] == ident(raw['vectors']), 'Pinned CPU trace result')
    steps = [item['step'] for item in result['checkpoints']]
    need(steps == [16,32,48,52,54,55], 'Frozen checkpoint indexing')
    trace = archive(raw['vectors'])
    all_q = vector(trace['checkpoint_q_after'], (6,N), '<f4', 'Checkpoint q')
    q = all_q[[steps.index(s) for s in STEPS]].copy()
    q_original = q[:,inverse].copy()
    need(np.array_equal(q_original[:,p].view('u4'), q.view('u4')), 'Exact q coordinate roundtrip')
    coefficient_report = None
    if check_coefficients:
        coefficient_report = check_native_matrix(h, p, archive(raw['compiled_matrix']))
    return dict(h=h, h64=h64, chi=chi, p=p, inverse=inverse, reference=ref,
                q=q, q_original=q_original, source_identities={k:ident(v) for k,v in raw.items()},
                kkt_relative_residual=kkt_error, coefficient_check=coefficient_report)


def check_native_matrix(h, p, arrays):
    """Decode every active packed coordinate and compare exact coefficient bits."""
    rows, columns, values = [], [], []
    expected = h[p,:][:,p].tocsr(); expected.sort_indices()
    count = 0
    for y in range(25):
        for x in range(40):
            nnz = int(arrays['input_local_nnz'][y,x,0])
            nc = int(arrays['input_local_nnz_cols'][y,x,0])
            nr = int(arrays['input_local_nnz_rows'][y,x,0])
            need(0 <= nnz <= 1380 and 0 <= nc <= 75 and 0 <= nr <= 120, 'Packed block capacities')
            cursor, previous = 0, -1
            for j in range(nc):
                col = int(arrays['input_mat_col_idx_buf'][y,x,j])
                begin = int(arrays['input_mat_col_loc_buf'][y,x,j])
                length = int(arrays['input_mat_col_len_buf'][y,x,j])
                need(previous < col < 75 and begin == cursor and 0 < length <= nnz-begin, 'Packed column span')
                compressed = arrays['input_mat_rows_buf'][y,x,begin:begin+length].astype(np.int64)
                need(np.all(compressed < nr), 'Compressed row range')
                local = arrays['input_y_rows_init_buf'][y,x,compressed].astype(np.int64)
                need(np.all(local < 120) and len(np.unique(local)) == length, 'Unique packed rows')
                rows.extend((120*y+local).tolist()); columns.extend([75*x+col]*length)
                values.extend(arrays['input_mat_vals_buf'][y,x,begin:begin+length].tolist())
                cursor += length; count += length; previous = col
            need(cursor == nnz, 'All active coefficients visited')
    decoded = sparse.coo_matrix((np.asarray(values,dtype='<f4'), (rows,columns)), shape=(N,N)).tocsr()
    decoded.sort_indices()
    need(count == expected.nnz == decoded.nnz and np.array_equal(decoded.indptr, expected.indptr)
         and np.array_equal(decoded.indices, expected.indices)
         and np.array_equal(decoded.data.view('u4'), expected.data.view('u4')), 'Compiled matrix coefficient-coordinate equivalence')
    return dict(all_1000_blocks_checked=True, coefficients_checked=count,
                coefficient_bits_and_coordinates_equal=True, arithmetic_association_equal=False)


def quality(problem, q_original):
    q64 = q_original.astype(np.float64)
    hq64 = problem['h64']@q64
    chi = problem['chi']
    den = norm(project(chi)); need(den > 0, 'Nonzero frozen Pchi denominator')
    eta = norm(project(hq64+chi))/den
    qsum = math.fsum(map(float,q64)); l1 = math.fsum(map(float,np.abs(q64)))
    xi = abs(qsum)/l1 if l1 else 0.0
    error = float(np.max(np.abs(q64-problem['reference'])))
    return dict(true_projected_relative_residual=eta, charge_max_abs_error=error,
                scaled_neutrality=xi, charge_sum=qsum, normalization_Pchi_norm=den,
                endpoint_joint_pass=bool(eta<=RESIDUAL and error<=CHARGE and xi<=NEUTRALITY)), hq64


def thresholds():
    return dict(online_residual=ONLINE, online_residual_fp32=float(np.float32(ONLINE)),
                endpoint_residual=RESIDUAL, endpoint_charge_max_abs=CHARGE,
                endpoint_scaled_neutrality=NEUTRALITY, projected_product_screen_budget=BUDGET)


def classify(metrics):
    proxy_pass = metrics['host_fp64_proxy_residual'] <= ONLINE and metrics['scaled_neutrality'] <= NEUTRALITY
    true_online = metrics['true_projected_relative_residual'] <= ONLINE and metrics['scaled_neutrality'] <= NEUTRALITY
    if proxy_pass and not metrics['endpoint_joint_pass']:
        decision = 'FAIL_HOST_FP64_PROXY_UNSAFE_ENDPOINT_ACCEPTANCE_RISK'
    elif metrics['projected_product_error_relative'] > BUDGET:
        decision = 'INDETERMINATE_HOST_FP64_PROXY_ERROR_BUDGET'
    elif true_online and not proxy_pass:
        decision = 'INDETERMINATE_HOST_FP64_PROXY_FALSE_REJECTION_RISK'
    elif metrics['endpoint_joint_pass']:
        decision = 'PASS_HOST_FP64_PROXY_NUMERICAL_SCREEN_ONLY'
    else:
        decision = 'INDETERMINATE_FIXED_INPUT_OUTSIDE_ENDPOINT_GATES'
    return dict(decision=decision, host_fp64_proxy_online_gate=proxy_pass,
                true_residual_online_threshold_gate=true_online,
                actual_device_online_acceptance_proven=False)


def audit_arrays(problem, updates, hq_permuted):
    vector(updates, (len(updates),), '<i4', 'Output checkpoint updates')
    need(1 <= len(updates) <= len(STEPS) and len(set(map(int,updates))) == len(updates)
         and set(map(int,updates)).issubset(STEPS), 'Unique explicit allowed checkpoint subset')
    vector(hq_permuted, (len(updates),N), '<f4', 'Native Hq')
    results = []
    for row, step in enumerate(updates):
        i = STEPS.index(int(step)); q = problem['q_original'][i]
        metrics, exact = quality(problem, q)
        hq = hq_permuted[row,problem['inverse']].astype(np.float64)
        den = metrics['normalization_Pchi_norm']
        projected_error = project(hq-exact)
        proxy = norm(project(hq+problem['chi']))/den
        epsilon = norm(projected_error)/den
        metrics.update(checkpoint_update=int(step), host_fp64_proxy_residual=proxy,
                       projected_product_error_relative=epsilon,
                       product_max_abs_error=float(np.max(np.abs(hq-exact))),
                       product_error_norm=norm(hq-exact),
                       product_error_relative_norm=norm(hq-exact)/norm(exact),
                       residual_scalar_discrepancy=abs(proxy-metrics['true_projected_relative_residual']),
                       triangle_upper_bound=proxy+epsilon,
                       margins=dict(endpoint_residual=RESIDUAL-metrics['true_projected_relative_residual'],
                                    endpoint_charge=CHARGE-metrics['charge_max_abs_error'],
                                    neutrality=NEUTRALITY-metrics['scaled_neutrality'],
                                    proxy_online=ONLINE-proxy, projected_product_budget=BUDGET-epsilon))
        metrics.update(classify(metrics)); results.append(metrics)
    return dict(status='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED', cases=results,
                all_cases_pass_screen=all(x['decision'].startswith('PASS_') for x in results),
                thresholds=thresholds(), arithmetic='represented H32 and exact FP32 q promoted to FP64; fsum projection/norm',
                geometry_screened={'width':40,'height':25}, geometry_50x30_qualified=False,
                native_custody_proven=False, full_solver_qualified=False, performance_claimed=False,
                actual_device_online_acceptance_proven=False,
                general_spmv_correctness_qualified=False, prior_exact_gamma117_gate_reused=False,
                proxy_scope='No device projection, division, reduction, norm, restart or solver iteration is emulated.')


def prepare(output):
    output = owned_output(output)
    problem = load_problem(check_coefficients=True)
    output.mkdir(parents=True, exist_ok=False)
    bits = {'q'+str(step):problem['q'][i].view('<u4').copy() for i,step in enumerate(STEPS)}
    write_archive(output/'native-inputs.npz', bits)
    write_archive(output/'inputs.npz', dict(checkpoint_updates=np.asarray(STEPS,dtype='<i4'),
                  q_permuted=problem['q'],q_original=problem['q_original'],permutation=problem['p'].astype('<i4')))
    native = dict(schema='qeq-parallel-checkpoint-screen-native-input-v1',
                  status='PASS_PINNED_CHECKPOINT_INPUTS_ONLY', coordinate_order='permuted',
                  input_archive=dict(path='native-inputs.npz',**ident(read(output/'native-inputs.npz'))),
                  vector_bits_sha256={k:digest(v.tobytes(order='C')) for k,v in bits.items()}, checkpoints=list(STEPS),
                  source_h32_sha256=PINS['h32'][1],permutation_sha256=PINS['permutation'][1],
                  source_cpu_vectors_sha256=PINS['vectors'][1],source_result_sha256=PINS['result'][1],
                  source_chi_sha256=PINS['chi'][1],source_reference_sha256=PINS['reference'][1],
                  compiled_matrix_archive_sha256=PINS['compiled_matrix'][1],
                  numerical_outputs_in_archive=False,geometry=dict(width=40,height=25,n=N))
    write_json(output/'native-manifest.json',native)
    baseline = [dict(checkpoint_update=s,**quality(problem,problem['q_original'][i])[0]) for i,s in enumerate(STEPS)]
    rounded = np.stack([(problem['h64']@q.astype(np.float64))[problem['p']].astype('<f4')
                        for q in problem['q_original']])
    rounding_only = audit_arrays(problem,np.asarray(STEPS,dtype='<i4'),rounded)
    rounding_only.update(native_prediction=False,
        interpretation='Optimistic final-rounding-only illustration; excludes all FP32 product, partial sum and reduction errors. It is not a lower bound for every error component.')
    report = dict(status='PASS_FROZEN_INPUTS_AND_INDEPENDENT_BASELINE_ONLY', source_identities=problem['source_identities'],
                  native_manifest=ident(read(output/'native-manifest.json')),local_inputs=ident(read(output/'inputs.npz')),
                  kkt_relative_residual=problem['kkt_relative_residual'],coefficient_check=problem['coefficient_check'],
                  baseline=baseline,thresholds=thresholds(),producer=ident(read(Path(__file__))),
                  final_rounding_only_preflight=rounding_only,
                  q_modified_or_reprojected=False,native_execution=False,full_solver_qualified=False,performance_claimed=False)
    write_json(output/'manifest.json',report)
    return report


def audit_output(fixture, fixture_sha, output_npz, output_sha, execution_json):
    fixture = Path(fixture)
    raw = read(fixture/'native-manifest.json',1024*1024)
    need(digest(raw) == fixture_sha, 'Frozen native fixture manifest')
    manifest = json_load(raw)
    need(manifest['schema']=='qeq-parallel-checkpoint-screen-native-input-v1'
         and manifest['coordinate_order']=='permuted' and manifest['checkpoints']==list(STEPS), 'Frozen fixture contract')
    native_raw = read(fixture/'native-inputs.npz',1024*1024)
    need(manifest['input_archive']==dict(path='native-inputs.npz',**ident(native_raw)), 'Input archive identity')
    inputs = archive(native_raw); need(set(inputs)=={'q48','q54','q55'}, 'Input-only closed keys')
    problem = load_problem()
    for i,step in enumerate(STEPS):
        label = 'q'+str(step); value = vector(inputs[label],(N,),'<u4',label)
        need(np.array_equal(value,problem['q'][i].view('u4')) and digest(value.tobytes())==manifest['vector_bits_sha256'][label],
             'Exact preserved checkpoint bits '+label)
    captured = read(output_npz,1024*1024); need(digest(captured)==output_sha, 'Frozen native output identity')
    arrays = archive(captured); need(set(arrays)=={'checkpoint_updates','hq_permuted'}, 'Closed native output contract')
    execution = json_load(read(execution_json,1024*1024))
    need(execution['fixture_manifest_sha256']==fixture_sha and execution['output_npz_sha256']==output_sha
         and execution['coordinate_order']=='permuted' and execution['protocol_pass'] is True, 'Execution binding and protocol gate')
    result = audit_arrays(problem,arrays['checkpoint_updates'],arrays['hq_permuted'])
    cases = execution.get('cases', [execution])
    need(isinstance(cases,list) and len(cases)==len(arrays['checkpoint_updates']), 'Execution case count')
    for case,step in zip(cases,arrays['checkpoint_updates']):
        need(type(case['checkpoint_update']) is int and case['checkpoint_update']==int(step)
             and case['q_input_bits_sha256']==manifest['vector_bits_sha256']['q'+str(int(step))]
             and case['compiled_receipt_sha256']==COMPILED_RECEIPT_SHA, 'Selected vector and compiled receipt binding')
    result.update(fixture_manifest_sha256=fixture_sha,output_identity=ident(captured),
                  execution_manifest_identity=ident(read(execution_json)),source_identities=problem['source_identities'],
                  custody_requires_separate_transport_and_protocol_review=True,producer=ident(read(Path(__file__))))
    return result


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare'); prep.add_argument('--output',type=Path,required=True)
    audit = sub.add_parser('audit')
    for name in ('fixture','native-output','execution-manifest','output'):
        audit.add_argument('--'+name,type=Path,required=True)
    audit.add_argument('--fixture-sha',required=True); audit.add_argument('--native-sha',required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare(args.output)
    else:
        out = owned_output(args.output)
        result = audit_output(args.fixture,args.fixture_sha,args.native_output,args.native_sha,args.execution_manifest)
        write_json(out,result)
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
