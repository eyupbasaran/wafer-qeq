"""One bounded independent saved-output audit; no numerical imports here."""
import time
START = time.perf_counter()
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sys
import traceback
import launch_once as shared

HERE = Path(__file__).resolve().parent
SHARED_SHA = 'f200ed5b908e8ffb7c2b297a7d09478b860e5e275f2f88670bc52ea208cb4b5a'
AUDIT_PINS = {
    'audit_actual.py':'e30067adb5c5b8e8b7c253c8cc6ec984c694a80f417c22e03745bfcd4c330b23',
    'audit_trace.py':'27babda1b50ba8bbb0d4c30b15b0f0e5ca0c4f60f7eaa96b70c37f06b4badd9c',
    'independent_association.py':'7cdaacf1cfa5dbf5cb9f5d5203afb1d22cdad88369a815eb25f47480eacf828c',
}


def authenticate_sources():
    shared.require(shared.sha(HERE/'launch_once.py') == SHARED_SHA, 'Reviewed common process guard')
    shared.require(shared.sha(HERE/'PLAN.md') == shared.PLAN_SHA, 'New prospective plan')
    for name,pin in shared.PINS.items():
        shared.require(shared.sha(HERE/name) == pin, 'Frozen source '+name)
    for name,pin in AUDIT_PINS.items():
        shared.require(shared.sha(HERE/'review'/name) == pin, 'Frozen independent auditor '+name)
    shared.authenticate_association()


def completed_source(run, digest):
    shared.require(Path(run).resolve().is_relative_to(HERE), 'Only this fresh session source capture')
    shared.require(shared.sha(run/'result.json') == digest, 'Parent-bound complete source receipt')
    result = json.loads((run/'result.json').read_text(encoding='utf8'))
    intent = json.loads((run/'intent.json').read_text(encoding='utf8'))
    shared.require(result['status'] == 'COMPLETE_ONE_BLOCKED_CHECKPOINT_CASE', 'Completed source operation')
    child = result['child']
    shared.require(child['accepted'] is True and child['termination_ambiguous'] is False and child['returncode'] == 0,
                   'Known terminated source child')
    shared.require(not any(k in child for k in ('error','kill_error','termination_error','termination_probe_error','monitor_error')),
                   'No source process/resource failure')
    shared.require(intent['sources'] == shared.PINS and intent['launcher_sha256'] == SHARED_SHA,
                   'Exact reviewed source launch')
    shared.require(intent['cap_seconds'] == shared.CAP and intent['case_cap_seconds'] == shared.CASE_CAP and
                   intent['cutoff_utc'] == shared.CUTOFF.isoformat(), 'New source operation limits')
    shared.require(result['producer_status'] in {'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL'},
                   'Complete-trace disposition; numerical breakdown needs separate partial interpretation')
    shared.require(result['terminalization_charge_seconds'] == shared.TAIL_RESERVE, 'Source final-record charge')
    shared.require(result['aggregate_wall_seconds'] == result['prior_wall_seconds']+result['launcher_and_child_wall_seconds']+shared.TAIL_RESERVE,
                   'Complete source wall accounting')
    shared.require(result['aggregate_cpu_seconds'] == result['prior_cpu_seconds']+result['launcher_process_cpu_seconds']+result['child_charged_cpu_seconds']+shared.TAIL_RESERVE,
                   'Complete source CPU accounting')
    return result


def launch(output, run, run_sha256, prior_wall, prior_cpu, ledger_path, ledger_sha256):
    output,run = Path(output),Path(run)
    output.mkdir(parents=True,exist_ok=False)
    result = dict(status='FAIL_AUDIT_PREFLIGHT',no_retries=True,source_solver_calls_in_wrapper=0,
                  audit_H_equivalents=None,audit_H_count_status='No audit child started')
    child_cpu = 0.0
    ledger = None
    try:
        shared.require(os.name == 'nt','Reviewed child CPU accounting requires Windows')
        shared.require(all(type(v) in (int,float) and math.isfinite(v) and shared.PREPARATION_CHARGE <= v < shared.CAP
                           for v in (prior_wall,prior_cpu)), 'Finite cumulative prior covering preparation')
        shared.require(datetime.now(timezone.utc) < shared.CUTOFF, 'No audit starts at/after12:00 UTC')
        ledger = shared.load_ledger(ledger_path,ledger_sha256)
        authenticate_sources()
        source = completed_source(run,run_sha256)
        shared.require(prior_wall >= source['aggregate_wall_seconds'] and prior_cpu >= source['aggregate_cpu_seconds'],
                       'Audit prior includes source, its final tail and all intervening tests')
        capture = output/'capture'; capture.mkdir()
        child_prior_wall = prior_wall+(time.perf_counter()-START)
        child_prior_cpu = prior_cpu+time.process_time()
        reserve = shared.CLEANUP_RESERVE+shared.TAIL_RESERVE
        allowance = min(shared.AUDIT_CAP,shared.CAP-child_prior_wall-reserve,shared.CAP-child_prior_cpu-reserve,
                        ledger['resident_remaining_wall_seconds']-child_prior_wall-reserve,
                        ledger['resident_remaining_cpu_seconds']-child_prior_cpu-reserve,
                        (shared.CUTOFF-datetime.now(timezone.utc)).total_seconds()-reserve)
        shared.require(allowance > 0,'Audit budget remains after bounded cleanup and final recording')
        target = output/'evidence'
        argv = [sys.executable,'-B',str(HERE/'review/audit_actual.py'),'--run',str(run.resolve()),
                '--run-sha256',run_sha256,'--driver-sha256',shared.PINS['driver.py'],'--launcher-sha256',SHARED_SHA,
                '--output',str(target.resolve()),'--allowance',repr(allowance),
                '--prior-wall',repr(child_prior_wall),'--prior-cpu',repr(child_prior_cpu)]
        env = dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',
                   NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        shared.write_json(output/'intent.json',dict(argv=argv,auditors=AUDIT_PINS,shared_launcher_sha256=SHARED_SHA,
            audit_launcher_sha256=shared.sha(__file__),source_outer_sha256=run_sha256,
            prior_wall_seconds=prior_wall,prior_cpu_seconds=prior_cpu,
            child_prior_wall_seconds=child_prior_wall,child_prior_cpu_seconds=child_prior_cpu,
            cap_seconds=shared.CAP,audit_cap_seconds=shared.AUDIT_CAP,allowance_seconds=allowance,
            cleanup_reserve_seconds=shared.CLEANUP_RESERVE,terminalization_reserve_seconds=shared.TAIL_RESERVE,
            cutoff_utc=shared.CUTOFF.isoformat(),ledger=ledger,ledger_sha256=ledger_sha256,no_retries=True))
        shared.require(datetime.now(timezone.utc) < shared.CUTOFF,'No late audit child start')
        child = shared.run_child(argv,env,capture,allowance,limit=shared.AUDIT_CAP,output_root=HERE)
        result['child'] = child
        child_cpu = child['charged_cpu_seconds']
        result['audit_H_count_status'] = 'Child started; partial H work unknown unless complete audited ledger returns' if 'child_pid' in child else 'No child started'
        shared.write_json(capture/'result.json',child)
        shared.require(child['accepted'],'Audit process, resource, CPU or termination failure')
        report_path = target/'result.json'
        report = json.loads(report_path.read_text(encoding='utf8'))
        shared.require(report['status'] == 'PASS_INDEPENDENT_BLOCKED_TRACE_AUDIT','Complete independent trace audit')
        shared.require(report['source_outer_sha256'] == run_sha256 and report['source_solver_calls_by_audit'] == 0 and
                       report['source_trajectory_count'] == 1,'Exactly one source case and no audit solver call')
        shared.require(report['auditor_sha256'] == AUDIT_PINS['audit_actual.py'] and
                       report['trace_auditor_sha256'] == AUDIT_PINS['audit_trace.py'],'Actual auditor identity')
        reported_cpu = report['audit_whole_process_cpu_seconds']
        shared.require(type(reported_cpu) in (int,float) and math.isfinite(reported_cpu) and
                       0 <= reported_cpu <= child['process_cpu_seconds']+1e-6,'Whole CPU covers audit imports and execution')
        shared.require(type(report['scientific_gate_pass']) is bool,'Explicit scientific disposition')
        authenticate_sources()
        shared.require(shared.load_ledger(ledger_path,ledger_sha256) == ledger,'Unchanged new allocation')
        shared.require(shared.sha(run/'result.json') == run_sha256,'Source receipt unchanged during audit')
        result.update(status='COMPLETE_ONE_INDEPENDENT_BLOCKED_AUDIT',scientific_gate_pass=report['scientific_gate_pass'],
                      audit_result_sha256=shared.sha(report_path),audit_H_equivalents=report['audit_H_equivalents'],
                      audit_H_count_status='Complete independent ledger reported')
    except BaseException as exc:
        result.update(status='STOPPED_AUDIT_PREFLIGHT_PROCESS_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
    if not all(type(v) in (int,float) and math.isfinite(v) and shared.PREPARATION_CHARGE <= v < shared.CAP
               for v in (prior_wall,prior_cpu)):
        result.update(prior_wall_repr=repr(prior_wall),prior_cpu_repr=repr(prior_cpu),budget_unavailable='Invalid prior; no child started')
        shared.write_json(output/'result.json',result);print(json.dumps(result));return 2
    wall,cpu = time.perf_counter()-START,time.process_time()
    result.update(prior_wall_seconds=prior_wall,prior_cpu_seconds=prior_cpu,
        launcher_and_child_wall_seconds=wall,launcher_process_cpu_seconds=cpu,child_charged_cpu_seconds=child_cpu,
        terminalization_charge_seconds=shared.TAIL_RESERVE,
        aggregate_wall_seconds=prior_wall+wall+shared.TAIL_RESERVE,
        aggregate_cpu_seconds=prior_cpu+cpu+child_cpu+shared.TAIL_RESERVE,
        remaining_wall_seconds=shared.CAP-prior_wall-wall-shared.TAIL_RESERVE,
        remaining_cpu_seconds=shared.CAP-prior_cpu-cpu-child_cpu-shared.TAIL_RESERVE)
    if ledger:
        result.update(resident_remaining_wall_seconds=ledger['resident_remaining_wall_seconds']-result['aggregate_wall_seconds'],
                      resident_remaining_cpu_seconds=ledger['resident_remaining_cpu_seconds']-result['aggregate_cpu_seconds'])
    if min(result['remaining_wall_seconds'],result['remaining_cpu_seconds']) < 0:
        result['status'] = 'STOPPED_FINAL_AUDIT_BUDGET_EXCEEDED'
    shared.write_json(output/'result.json',result);print(json.dumps(result))
    return 0 if result['status'] == 'COMPLETE_ONE_INDEPENDENT_BLOCKED_AUDIT' else 2


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('output','run','ledger'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('run','ledger'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--prior-wall',type=float,required=True);p.add_argument('--prior-cpu',type=float,required=True)
    a = p.parse_args()
    raise SystemExit(launch(a.output,a.run,a.run_sha256,a.prior_wall,a.prior_cpu,a.ledger,a.ledger_sha256))
