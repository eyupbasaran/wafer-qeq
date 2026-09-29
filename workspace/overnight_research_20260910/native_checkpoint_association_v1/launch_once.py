"""One local evaluator child with complete CPU accounting and bounded cleanup.

This launcher never imports a numerical module or reads scientific arrays.
The child is the fixed reviewed evaluator; no retry or scientific continuation.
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
CUTOFF = datetime(2026, 9, 10, 4, 30, tzinfo=timezone.utc)
CAP = 30.0
RESIDENT_WALL = 230.1512983
RESIDENT_CPU = 229.890625
PINS = {
    'evaluate.py':'323b5c6ef209f21552dac448b14d48013677b3568d126d863927a428eff17327',
    'model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
    'EXECUTION_CONTRACT.md':'b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb',
}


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


def run_child(argv, env, capture, allowance):
    """Exactly one Popen, no implicit context-manager wait, no retries."""
    require(math.isfinite(allowance) and 0 < allowance <= CAP, 'Positive bounded allowance')
    record = dict(accepted=False, termination_ambiguous=True, allowance_seconds=allowance)
    begin = time.perf_counter()
    child = None
    with (capture/'stdout.txt').open('xb') as stdout, (capture/'stderr.txt').open('xb') as stderr:
        try:
            child = subprocess.Popen(argv, cwd=HERE, env=env, stdout=stdout, stderr=stderr)
            record['child_pid'] = child.pid
            try:
                record['returncode'] = child.wait(timeout=allowance)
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


def launch(output, prior_wall, prior_cpu):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL_PREFLIGHT', no_retries=True, scientific_array_reads_in_launcher=0)
    child_cpu = 0.0
    try:
        require(os.name == 'nt', 'Reviewed complete child CPU helper requires Windows')
        require(all(type(x) in (int,float) and math.isfinite(x) and 0 <= x < CAP
                    for x in (prior_wall, prior_cpu)), 'Finite prior aggregate below cap')
        require(datetime.now(timezone.utc) < CUTOFF, 'No source operation starts at/after04:30 UTC')
        require(all(sha(HERE/n) == expected for n,expected in PINS.items()), 'Frozen evaluator/model/contract')
        capture = output/'capture'
        capture.mkdir()
        child_prior_wall = prior_wall+(time.perf_counter()-START)
        child_prior_cpu = prior_cpu+time.process_time()
        allowance = min(CAP-child_prior_wall, CAP-child_prior_cpu,
                        RESIDENT_WALL-child_prior_wall, RESIDENT_CPU-child_prior_cpu,
                        (CUTOFF-datetime.now(timezone.utc)).total_seconds())
        require(allowance > 0, 'Budget and start cutoff remain')
        argv = [sys.executable, '-B', str(HERE/'evaluate.py'), '--output', str((output/'evaluation').resolve()),
                '--prior-wall', repr(child_prior_wall), '--prior-cpu', repr(child_prior_cpu)]
        env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                   NUMEXPR_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
        write_json(output/'intent.json', dict(argv=argv, sources=PINS, prior_wall=prior_wall, prior_cpu=prior_cpu,
            child_prior_wall=child_prior_wall, child_prior_cpu=child_prior_cpu,
            allowance_seconds=allowance, cap_seconds=CAP, no_retries=True,
            cutoff_utc=CUTOFF.isoformat(), launcher_sha256=sha(__file__)))
        require(datetime.now(timezone.utc) < CUTOFF, 'No late child start')
        child = run_child(argv, env, capture, allowance)
        result['child'] = child
        child_cpu = child['charged_cpu_seconds']
        write_json(capture/'result.json', child)
        require(child['accepted'], 'Child failure, timeout, CPU error or uncertain termination')
        require(all(sha(HERE/n) == expected for n,expected in PINS.items()), 'Source custody after child')
        path = output/'evaluation/result.json'
        producer = json.loads(path.read_text(encoding='utf8'))
        require(producer['status'] in {'PASS_BLOCKED_ASSOCIATION_FEASIBILITY','BLOCKED_ASSOCIATION_GATE_NOT_MET'},
                'Known finite scientific disposition')
        require(producer['counts']['production_full_H_completed'] == producer['counts']['production_blocked_H_completed'] == 7,
                'Exactly14 production evaluations')
        require(producer['full_row_all_saved_bits_match'] is True and producer['all_blocked_values_finite'] is True,
                'Full saved controls and finite blocked output')
        result.update(status='COMPLETE_ONE_SAVED_ASSOCIATION_EVALUATION', producer_status=producer['status'],
                      producer_result_sha256=sha(path), independent_audit_status='PENDING')
    except BaseException as exc:
        result.update(status='STOPPED_PREFLIGHT_PROCESS_OR_EVIDENCE', error=repr(exc), traceback=traceback.format_exc())
    if not all(type(x) in (int,float) and math.isfinite(x) and 0 <= x < CAP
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
                  aggregate_wall_seconds=prior_wall+active, aggregate_cpu_seconds=prior_cpu+parent_cpu+child_cpu,
                  remaining_wall_seconds=CAP-prior_wall-active,
                  remaining_cpu_seconds=CAP-prior_cpu-parent_cpu-child_cpu,
                  resident_remaining_wall_seconds=RESIDENT_WALL-prior_wall-active,
                  resident_remaining_cpu_seconds=RESIDENT_CPU-prior_cpu-parent_cpu-child_cpu)
    if min(result['remaining_wall_seconds'], result['remaining_cpu_seconds'],
           result['resident_remaining_wall_seconds'], result['resident_remaining_cpu_seconds']) < 0:
        result['status'] = 'STOPPED_FINAL_BUDGET_EXCEEDED'
    write_json(output/'result.json', result)
    print(json.dumps(result))
    return 0 if result['status'] == 'COMPLETE_ONE_SAVED_ASSOCIATION_EVALUATION' else 2


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--prior-wall', type=float, required=True)
    p.add_argument('--prior-cpu', type=float, required=True)
    a = p.parse_args()
    raise SystemExit(launch(a.output, a.prior_wall, a.prior_cpu))
