"""Parent-triggered saved evidence audit. Never imports screen/core/prepare.

Do not execute before both source cases and their parent capture have completed.
"""
import time
START = time.perf_counter()
import argparse
import hashlib
import json
import math
from pathlib import Path
import traceback
import numpy as np
from scipy import sparse
from audit_trace import audit_trace, check, same

HERE = Path(__file__).resolve().parents[1]
OLD = HERE.parent/'fp32_projected_stability_v1/preparation-v1'
CORE_SHA = '588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe'
AUDITOR_SHA = '81a6b088ee5f59428685993c5a09af23f8a483805e30d372e4e662444bbfc745'
PLAN_SHA = '8bfd4924306a85102a6075b3bce7a1b0842c8c716bb9be5241dffbaec2b725dd'
OLD_PINS = {'result.json':'97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1',
    'h32_csr.npz':'824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
    'arrays.npz':'fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36'}
CASES = ['jacobi_csr_checkpoint', 'jacobi_pairwise_checkpoint']
BATCH_SHA = 'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576), b''): h.update(b)
    return h.hexdigest()


def read(path): return json.loads(Path(path).read_text(encoding='utf8'))


def audit(args):
    pins = {'core.py':CORE_SHA, 'screen.py':args.screen_sha256}
    for name, pin in {**pins, 'prepare.py':args.prepare_sha256}.items(): check(sha(HERE/name)==pin, 'frozen '+name)
    check(sha(Path(__file__).with_name('audit_trace.py'))==AUDITOR_SHA, 'qualified trace auditor')
    check(sha(HERE.parent/'resident_fp32_stopping_plan_v1/PLAN.md')==PLAN_SHA, 'plan')
    prepdir = args.preparation; prep = read(prepdir/'result.json')
    check(sha(prepdir/'result.json')==args.preparation_sha256, 'preparation pin')
    check(prep['status']=='PASS_SOLVER_ONLY_INPUT_ISOLATION' and prep['source_solve_count']==0 and prep['reference_array_extracted'] is False, 'isolation status')
    check(prep['scripts']==pins and prep['prepare_sha256']==args.prepare_sha256 and prep['plan_sha256']==PLAN_SHA, 'preparation source binding')
    batchdir = args.batch; batch = read(batchdir/'batch.json')
    check(sha(batchdir/'batch.json')==BATCH_SHA, 'parent-returned exact batch pin')
    check(batch['status']=='COMPLETE_TWO_RESIDENT_STOPPING_CONTROLS' and batch['unrun_cases']==[], 'completed exact two cases')
    check([r['case_id'] for r in batch['cases']]==CASES and batch['scripts']==pins and batch['no_retries'] is True, 'batch case/source ledger')
    check(batch['old_source_remaining']==757.0021424980223 and batch['limit_seconds']==240 and batch['case_limit']==90, 'fixed budgets')
    check(batch['start_cutoff_utc']=='2026-09-10T04:30:00+00:00', 'source cutoff')
    check(batch['performance_result'] is None and batch['new_remaining_wall_seconds']>=0 and batch['new_remaining_cpu_seconds']>=0, 'no performance/overbudget')
    bundle = prepdir/'solver-only'; manifest = read(bundle/'manifest.json')
    check(sha(bundle/'manifest.json')==args.bundle_sha256==prep['bundle_sha256']==batch['bundle_sha256'], 'bundle identity')
    check({p.name for p in bundle.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'}, 'exclusive solver bundle')
    check(set(manifest)=={'schema','files','scripts','cases','maxiter','online_tol','period','neutrality_scaled'}, 'manifest keys')
    check(manifest['schema']=='resident-fp32-solver-only-v1' and manifest['scripts']==pins and manifest['cases']==CASES, 'manifest sources')
    check((manifest['maxiter'],manifest['online_tol'],manifest['period'],manifest['neutrality_scaled'])==(200,5e-7,16,2**-24), 'manifest fixed parameters')
    check(set(manifest['files'])=={'h32_csr.npz','solver-inputs.npz'}, 'no reference in bundle')
    custody = {}
    for name, pin in OLD_PINS.items(): check(sha(OLD/name)==pin, 'old preparation '+name); custody[str(OLD/name)] = pin
    for name, pin in manifest['files'].items(): check(sha(bundle/name)==pin, 'bundle file'); custody[str(bundle/name)] = pin
    check(manifest['files']['h32_csr.npz']==OLD_PINS['h32_csr.npz'], 'unchanged represented H32')
    for path, pin in prep['old_source_inputs'].items(): check(sha(path)==pin, 'old source closure'); custody[path] = pin
    H = sparse.load_npz(bundle/'h32_csr.npz')
    check(H.dtype==np.float32 and H.shape==(3000,3000) and H.nnz==1259866 and H.has_canonical_format and H.has_sorted_indices, 'source H schema')
    with np.load(bundle/'solver-inputs.npz', allow_pickle=False) as z:
        check(set(z.files)=={'chi','B','w'}, 'solver vector keys'); inputs = {k:z[k].copy() for k in z.files}
    # Reference reads begin only after the completed two-case custody was checked.
    with np.load(OLD/'arrays.npz', allow_pickle=False) as z:
        for key, oldkey in [('chi','chi32'),('B','B_jacobi'),('w','w_jacobi')]: same(inputs[key], z[oldkey], 'old vector '+key)
        qref = z['q_reference_h32'].copy()
    check(qref.shape==(3000,) and qref.dtype==np.float64 and np.isfinite(qref).all(), 'offline qualified reference')
    from audit_trace import true_quality
    reference_quality = true_quality(H, inputs['chi'], qref, qref)
    check(reference_quality['eta_true']<=1e-11 and abs(reference_quality['charge_sum'])<=1e-10, 'independent offline reference residual')
    refquality = true_quality(H, inputs['chi'], qref.astype(np.float32), qref)
    records = []; source_cpu = source_wall = 0.
    for name, arm, receipt in zip(CASES, ['csr','pairwise'], batch['cases']):
        check(receipt['accepted'] is True and receipt['returncode']==0 and receipt['termination_ambiguous'] is False, 'clean child disposition')
        check(not any(k in receipt for k in ('kill_error','termination_error','error')), 'no child guard error')
        check(0<receipt['allowance_seconds']<=90 and 0<=receipt['process_cpu_seconds']<=receipt['allowance_seconds'], 'child CPU bound')
        child = batchdir/name; rec = read(child/'result.json')
        check(sha(child/'result.json')==receipt['result_sha256'], 'child result pin')
        check(rec['case_id']==name and rec['bundle_sha256']==args.bundle_sha256 and rec['status']==receipt['status'], 'child exact identity')
        check(rec['no_reference_inputs'] is True and rec['performance_result'] is None, 'reference isolation declaration')
        check(rec['case_cpu_seconds']<=receipt['process_cpu_seconds']+1e-6 and rec['peak_sampled_rss_bytes']<=2*1024**3, 'reported resource guards')
        check(sha(child/'vectors.npz')==rec['vectors_sha256'], 'vectors custody')
        intent = read(child/'intent.json'); check(intent['scripts']==pins and intent['bundle_sha256']==args.bundle_sha256 and intent['no_reference_inputs'] is True, 'child intent')
        with np.load(child/'vectors.npz',allow_pickle=False) as z: arrays = {k:z[k].copy() for k in z.files}
        result = audit_trace(H, inputs['chi'], inputs['B'], inputs['w'], arm, arrays, rec, 200, qref)
        records.append(dict(case_id=name, source_status=rec['status'], result_sha256=receipt['result_sha256'], vectors_sha256=rec['vectors_sha256'], **result))
        source_cpu += receipt['process_cpu_seconds']; source_wall += receipt['subprocess_wall_seconds']
    check(source_cpu==batch['source_case_cpu_seconds'] and source_wall==batch['source_case_wall_seconds'], 'batch sum conservation')
    check(batch['old_source_remaining_after']==757.0021424980223-source_wall, 'old cumulative source budget')
    check(batch['new_remaining_wall_seconds']==240-batch['prior_active_wall_seconds']-batch['batch_wall_seconds'], 'new wall budget')
    check(batch['new_remaining_cpu_seconds']==240-batch['prior_cpu_seconds']-batch['batch_parent_cpu_seconds']-source_cpu, 'new CPU budget')
    for path, pin in custody.items(): check(sha(path)==pin, 'post-audit preserved input '+path)
    return dict(status='PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT', cases=records,
        qualified_reference_quality=reference_quality,
        rounded_reference_charge_quality_diagnostic=refquality,
        audit_only_H_applications=2+sum(r['audit_only_H_applications'] for r in records),
        source_case_count=2, audit_source_solver_calls=0, online_reference_access=False,
        source_case_wall_seconds=source_wall, source_case_cpu_seconds=source_cpu,
        old_source_remaining_after=batch['old_source_remaining_after'],
        input_files_reauthenticated=len(custody), source_pins=pins,
        preparation_sha256=args.preparation_sha256, bundle_sha256=args.bundle_sha256,
        batch_sha256=sha(batchdir/'batch.json'), whole_row_pairwise_not_native_2d_association=True)


def main():
    p = argparse.ArgumentParser()
    for field in ('preparation','batch','output'): p.add_argument('--'+field, type=Path, required=True)
    for field in ('preparation','bundle','screen','prepare'): p.add_argument('--'+field+'-sha256', required=True)
    args = p.parse_args(); args.output.mkdir()
    try: result = audit(args)
    except BaseException as exc: result = dict(status='FAIL_INDEPENDENT_AUDIT',error=repr(exc),traceback=traceback.format_exc())
    result.update(audit_wall_seconds=time.perf_counter()-START, audit_whole_process_cpu_seconds=time.process_time(),
                  auditor_sha256=sha(__file__), trace_auditor_sha256=sha(Path(__file__).with_name('audit_trace.py')))
    with (args.output/'result.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
    for case in result.get('cases',[]):
        print(json.dumps({k:v for k,v in case.items() if k not in ('checkpoint_quality','counts')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__': raise SystemExit(main())
