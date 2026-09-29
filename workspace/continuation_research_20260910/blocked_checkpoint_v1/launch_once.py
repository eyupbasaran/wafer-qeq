"""One local blocked-checkpoint child; bounded process and shared budget.

This launcher never imports a numerical module or reads scientific arrays.
The child is the fixed reviewed driver; no retry or scientific continuation.
"""
import time
START = time.perf_counter()
import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
CUTOFF = datetime(2026, 9, 10, 12, 0, tzinfo=timezone.utc)
CAP = 180.0
CASE_CAP = 30.0
AUDIT_CAP = 60.0
RESOURCE_CAP = 2*1024**3
PREPARATION_CHARGE = 20.0
CLEANUP_RESERVE = 10.0
TAIL_RESERVE = 1.0
PINS = {
    'driver.py':'be2b810317a0880d6ffbe6fb53e3cea574d07343b72c7d45da9866b88a8bb945',
    'core.py':'d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3',
    'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
}
PLAN_SHA = '00791c2e1b4037185b3406159e4d96e847a3598d0388cf67fa0db1735acb58b1'
LEDGER_SHA = 'a5cc0a9f2838d15e6d2b3edb600503be7a36afdc1d112578daafc0f2dc4b4179'
ASSOCIATION_SHA = '998adc70627944954fd0ffe5930dfca68d831391df22a1903c57fa4aeb807a9f'
ASSOCIATION = HERE.parents[1]/'overnight_research_20260910/native_checkpoint_association_v1/review/bounded-audit-v1/evidence/result.json'
BUNDLE_SHA = '8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3'
SCIENTIFIC = {'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}


def require(value, text):
    if not value:
        raise ValueError(text)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def write_json(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def load_ledger(path, expected):
    require(len(expected) == 64 and all(c in '0123456789abcdef' for c in expected), 'Frozen ledger hash')
    require(sha(path) == expected == LEDGER_SHA, 'New-session sealed allocation')
    ledger = json.loads(Path(path).read_text(encoding='utf8'))
    require(set(ledger) == {'schema','resident_remaining_wall_seconds','resident_remaining_cpu_seconds','association_audit_sha256'},
            'Exact new budget ledger schema')
    require(ledger['schema'] == 'blocked-checkpoint-budget-v1', 'Budget ledger identity')
    for key in ('resident_remaining_wall_seconds','resident_remaining_cpu_seconds'):
        v = ledger[key]
        require(type(v) in (int,float) and math.isfinite(v) and v > 0, 'Positive finite resident balance')
    digest = ledger['association_audit_sha256']
    require(type(digest) is str and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'Sealed association audit')
    require(ledger['resident_remaining_wall_seconds'] == ledger['resident_remaining_cpu_seconds'] == CAP,
            'New180-second allocation; old session is unchanged')
    require(digest == ASSOCIATION_SHA, 'Fixed preceding association audit identity')
    return ledger


def authenticate_association():
    require(sha(ASSOCIATION) == ASSOCIATION_SHA, 'Preserved preceding audit file')
    report = json.loads(ASSOCIATION.read_text(encoding='utf8'))
    require(report['scientific_gate_pass'] is True, 'Preceding independent association passed')


def process_cpu(handle):
    # Same GetProcessTimes contract as the qualified resident screen helper.
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.GetProcessTimes.argtypes = [wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    k.GetProcessTimes.restype = wintypes.BOOL
    values = [wintypes.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(int(handle), *[ctypes.byref(v) for v in values]):
        raise OSError(ctypes.get_last_error())
    return sum((v.dwHighDateTime << 32)+v.dwLowDateTime for v in values[2:])*1e-7


def process_rss(handle):
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_ = [('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
            ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
             'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    fn = ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    fn.argtypes = [wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
    fn.restype = wintypes.BOOL
    value = PMC(); value.cb = ctypes.sizeof(value)
    if not fn(int(handle),ctypes.byref(value),value.cb):
        raise OSError(ctypes.get_last_error())
    return int(value.WorkingSetSize)


def tree_bytes(root):
    return sum(p.stat().st_size for p in Path(root).rglob('*') if p.is_file())


def run_child(argv, env, capture, allowance, *, limit=CASE_CAP, output_root=HERE):
    """Exactly one Popen, no implicit context-manager wait, no retries."""
    require(limit in (CASE_CAP,AUDIT_CAP), 'Fixed source or audit stage limit')
    require(math.isfinite(allowance) and 0 < allowance <= limit, 'Positive bounded stage allowance')
    record = dict(accepted=False, termination_ambiguous=True, allowance_seconds=allowance,
                  resource_samples=0, peak_sampled_rss_bytes=None, peak_sampled_output_bytes=0)
    begin = time.perf_counter()
    child = None
    with (capture/'stdout.txt').open('xb') as stdout, (capture/'stderr.txt').open('xb') as stderr:
        try:
            child = subprocess.Popen(argv, cwd=HERE, env=env, stdout=stdout, stderr=stderr)
            record['child_pid'] = child.pid
            try:
                while True:
                    remaining = allowance-(time.perf_counter()-begin)
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(argv,allowance)
                    try:
                        record['returncode'] = child.wait(timeout=min(.25,remaining))
                        break
                    except subprocess.TimeoutExpired:
                        if time.perf_counter()-begin >= allowance:
                            raise
                        try:
                            cpu = process_cpu(child._handle)
                            rss = process_rss(child._handle)
                            size = tree_bytes(output_root)
                        except BaseException as exc:
                            # A process can finish between wait expiry and sampling.
                            if child.poll() is not None:
                                record['sample_exit_race'] = repr(exc)
                                continue
                            record['monitor_error'] = repr(exc)
                            raise
                        require(math.isfinite(cpu) and cpu >= 0, 'Valid sampled child CPU')
                        record['resource_samples'] += 1
                        record['peak_sampled_rss_bytes'] = max(record['peak_sampled_rss_bytes'] or 0,rss)
                        record['peak_sampled_output_bytes'] = max(record['peak_sampled_output_bytes'],size)
                        if cpu >= allowance:
                            raise TimeoutError('Sampled child CPU limit')
                        if rss >= RESOURCE_CAP or size >= RESOURCE_CAP:
                            raise MemoryError('Sampled2GiB child RSS/output limit')
            except BaseException:
                # Timeout and interruptions both make one bounded cleanup attempt.
                try:
                    child.kill()
                except BaseException as exc:
                    record['kill_error'] = repr(exc)
                try:
                    child.wait(timeout=10)
                except BaseException as exc:
                    record['termination_error'] = repr(exc)
                raise
            finally:
                try:
                    record['termination_ambiguous'] = child.poll() is None
                except BaseException as exc:
                    record['termination_probe_error'] = repr(exc)
                if not record['termination_ambiguous']:
                    record['process_cpu_seconds'] = process_cpu(child._handle)
            require(not record['termination_ambiguous'], 'Child termination must be known')
            require(record['returncode'] == 0, 'Evaluator process failure')
            cpu = record['process_cpu_seconds']
            require(math.isfinite(cpu) and 0 <= cpu <= allowance, 'Complete child CPU within allowance')
            record['accepted'] = True
        except BaseException as exc:
            record.update(error=repr(exc), traceback=traceback.format_exc())
    record['wall_seconds'] = time.perf_counter()-begin
    record['charged_cpu_seconds'] = record.get('process_cpu_seconds', allowance)
    return record


def launch(output, prior_wall, prior_cpu, ledger_path, ledger_sha256):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_PREFLIGHT', no_retries=True, scientific_array_reads_in_launcher=0)
    child_cpu = 0.0
    ledger = None
    try:
        require(os.name == 'nt', 'Reviewed complete child CPU helper requires Windows')
        require(all(type(x) in (int,float) and math.isfinite(x) and PREPARATION_CHARGE <= x < CAP
                    for x in (prior_wall, prior_cpu)), 'Finite prior aggregate below cap')
        require(datetime.now(timezone.utc) < CUTOFF, 'No source operation starts at/after12:00 UTC')
        ledger = load_ledger(ledger_path, ledger_sha256)
        authenticate_association()
        require(sha(HERE/'PLAN.md') == PLAN_SHA, 'Frozen prospective plan')
        require(all(sha(HERE/n) == expected for n,expected in PINS.items()), 'Frozen driver/core/model')
        capture = output/'capture'
        capture.mkdir()
        child_prior_wall = prior_wall+(time.perf_counter()-START)
        child_prior_cpu = prior_cpu+time.process_time()
        reserve = CLEANUP_RESERVE+TAIL_RESERVE
        allowance = min(CASE_CAP, CAP-child_prior_wall-reserve, CAP-child_prior_cpu-reserve,
                        ledger['resident_remaining_wall_seconds']-child_prior_wall-reserve,
                        ledger['resident_remaining_cpu_seconds']-child_prior_cpu-reserve,
                        (CUTOFF-datetime.now(timezone.utc)).total_seconds()-reserve)
        require(allowance > 0, 'Budget and start cutoff remain')
        argv = [sys.executable, '-B', str(HERE/'driver.py'), '--output', str((output/'case').resolve()),
                '--allowance', repr(allowance),
                '--prior-wall', repr(child_prior_wall), '--prior-cpu', repr(child_prior_cpu)]
        env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                   NUMEXPR_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
        write_json(output/'intent.json', dict(argv=argv, sources=PINS, prior_wall=prior_wall, prior_cpu=prior_cpu,
            child_prior_wall=child_prior_wall, child_prior_cpu=child_prior_cpu,
            allowance_seconds=allowance, cap_seconds=CAP, case_cap_seconds=CASE_CAP, no_retries=True,
            cleanup_reserve_seconds=CLEANUP_RESERVE, terminalization_reserve_seconds=TAIL_RESERVE,
            ledger=ledger, ledger_path=str(Path(ledger_path).resolve()), ledger_sha256=ledger_sha256,
            cutoff_utc=CUTOFF.isoformat(), launcher_sha256=sha(__file__)))
        require(datetime.now(timezone.utc) < CUTOFF, 'No late child start')
        child = run_child(argv, env, capture, allowance)
        result['child'] = child
        child_cpu = child['charged_cpu_seconds']
        write_json(capture/'result.json', child)
        require(child['accepted'], 'Child failure, timeout, CPU error or uncertain termination')
        require(load_ledger(ledger_path,ledger_sha256) == ledger, 'Before/after audited budget ledger')
        authenticate_association()
        require(all(sha(HERE/n) == expected for n,expected in PINS.items()), 'Source custody after child')
        path = output/'case/result.json'
        producer = json.loads(path.read_text(encoding='utf8'))
        require(producer['status'] in SCIENTIFIC and producer['case_id'] == 'jacobi_blocked_checkpoint', 'Known exact case disposition')
        require(producer['bundle_sha256'] == BUNDLE_SHA, 'Exact solver-only bundle identity')
        require(producer['no_reference_inputs'] is True and producer['performance_result'] is None, 'No online reference or performance claim')
        require(sha(output/'case/vectors.npz') == producer['vectors_sha256'], 'Returned full/partial trace custody')
        reported_cpu = producer['case_cpu_seconds']
        require(type(reported_cpu) in (int,float) and math.isfinite(reported_cpu) and
                0 <= reported_cpu <= child['process_cpu_seconds']+1e-6, 'Full CPU covers internal case ledger')
        result.update(status='COMPLETE_ONE_BLOCKED_CHECKPOINT_CASE', producer_status=producer['status'],
                      producer_result_sha256=sha(path), independent_audit_status='PENDING')
    except BaseException as exc:
        result.update(status='STOPPED_PREFLIGHT_PROCESS_OR_EVIDENCE', error=repr(exc), traceback=traceback.format_exc())
    if not all(type(x) in (int,float) and math.isfinite(x) and PREPARATION_CHARGE <= x < CAP
               for x in (prior_wall, prior_cpu)):
        result.update(prior_wall_repr=repr(prior_wall), prior_cpu_repr=repr(prior_cpu),
                      budget_unavailable='Invalid prior aggregate; no child was started')
        write_json(output/'result.json', result)
        print(json.dumps(result))
        return 2
    active = time.perf_counter()-START
    parent_cpu = time.process_time()
    result.update(prior_wall_seconds=prior_wall, prior_cpu_seconds=prior_cpu,
                  launcher_and_child_wall_seconds=active, launcher_process_cpu_seconds=parent_cpu,
                  child_charged_cpu_seconds=child_cpu,
                  terminalization_charge_seconds=TAIL_RESERVE,
                  aggregate_wall_seconds=prior_wall+active+TAIL_RESERVE,
                  aggregate_cpu_seconds=prior_cpu+parent_cpu+child_cpu+TAIL_RESERVE,
                  remaining_wall_seconds=CAP-prior_wall-active-TAIL_RESERVE,
                  remaining_cpu_seconds=CAP-prior_cpu-parent_cpu-child_cpu-TAIL_RESERVE,
                  resident_remaining_wall_seconds=ledger['resident_remaining_wall_seconds']-prior_wall-active-TAIL_RESERVE if ledger else None,
                  resident_remaining_cpu_seconds=ledger['resident_remaining_cpu_seconds']-prior_cpu-parent_cpu-child_cpu-TAIL_RESERVE if ledger else None)
    budgets = [result['remaining_wall_seconds'], result['remaining_cpu_seconds']]
    if ledger:
        budgets += [result['resident_remaining_wall_seconds'], result['resident_remaining_cpu_seconds']]
    if min(budgets) < 0:
        result['status'] = 'STOPPED_FINAL_BUDGET_EXCEEDED'
    write_json(output/'result.json', result)
    print(json.dumps(result))
    return 0 if result['status'] == 'COMPLETE_ONE_BLOCKED_CHECKPOINT_CASE' else 2


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--prior-wall', type=float, required=True)
    p.add_argument('--prior-cpu', type=float, required=True)
    p.add_argument('--ledger', type=Path, required=True)
    p.add_argument('--ledger-sha256', required=True)
    a = p.parse_args()
    raise SystemExit(launch(a.output, a.prior_wall, a.prior_cpu, a.ledger, a.ledger_sha256))
