"""Bounded post-terminal CHO represented-H32 references; no candidate imports.

No reference array is opened or linear system solved before candidate closure,
source/input custody and every saved candidate-file identity are checked.
"""
import os
for _name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[_name] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
from datetime import datetime, timezone, timedelta
import sys
import hashlib
import json
import math
from pathlib import Path
import shutil
import time
import traceback
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = HERE / 'inputs'
STEPS = tuple(range(16))
ARMS = ('jacobi-cold', 'jacobi-cubic', 'fixed-cold', 'fixed-cubic', 'fresh-cold', 'fresh-cubic')
OLD_REFERENCE = ROOT / 'continuation_research_20260928/cho105_review_v1/reference-LOCAL-ONLY-v1/reference.npz'
OLD_REFERENCE_SHA = 'bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a'
START = None
LIMIT = 180.0
SCIENCE_END = datetime(2026,9,29,21,19,54,tzinfo=timezone.utc)
LAST_RESOURCE = 0.0
PEAK_RSS = 0


def guard():
    global LAST_RESOURCE, PEAK_RSS
    if START is not None and datetime.now(timezone.utc) >= SCIENCE_END:
        raise TimeoutError('Absolute authorized science boundary')
    if START is not None and time.perf_counter() - START > LIMIT:
        raise TimeoutError('180-second reference cooperative bound')
    if START is not None and time.perf_counter()-LAST_RESOURCE>1.0:
        import ctypes
        from ctypes import wintypes
        class MemoryCounters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
                ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
                 'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        row=MemoryCounters();row.cb=ctypes.sizeof(row)
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi=ctypes.WinDLL('psapi',use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(MemoryCounters),wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(row),row.cb):
            raise OSError(ctypes.get_last_error(),'Reference memory observation failed')
        PEAK_RSS=max(PEAK_RSS,int(row.WorkingSetSize));LAST_RESOURCE=time.perf_counter()
        if PEAK_RSS>2*1024**3 or shutil.disk_usage(HERE).free<4*1024**3:
            raise RuntimeError('Reference RSS/free-space boundary')


def need(ok, label):
    guard()
    if not bool(ok):
        raise AssertionError(label)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def safe_path(base, name):
    path = (base / name).resolve()
    need(path.is_relative_to(base.resolve()), 'Contained evidence path')
    need(path.is_file() and not path.is_symlink(), 'Preserved regular file')
    return path


def packed(path, **values):
    with Path(path).open('xb') as stream:
        np.savez_compressed(stream, **values)


def bits(a, b, label):
    need(a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), label)


def validate_terminal(terminal):
    need(terminal['planned'] == 288 and terminal['reference_reads'] == 0, 'Closed 288-case plan without references')
    intended = {(r, a, s) for r in range(3) for a in ARMS for s in STEPS}
    keys = [(int(v['repeat']), v['arm'], int(v['step'])) for v in terminal['frames']]
    missing = [(int(v['repeat']), v['arm'], int(v['step'])) for v in terminal['uncompleted']]
    need(len(keys) == len(set(keys)) and len(missing) == len(set(missing)), 'Unique explicit terminal coverage')
    need(not(set(keys) & set(missing)) and set(keys) | set(missing) == intended, 'Every intended case terminal or explicitly uncompleted')
    need(terminal['record_count'] == len(keys), 'Terminal record census')
    need(terminal['status'] in ('COMPLETE_ONLINE_CAMPAIGN', 'PARTIAL_OR_FAILED'), 'Closed candidate status')
    need(math.isfinite(terminal['wall_seconds']) and 0 <= terminal['wall_seconds'] <= 1200, 'Candidate envelope preserved')
    return keys


def source_check(freeze):
    need(all('/reference-v1/' not in name and not name.endswith('reference.npz') for name in freeze['files']), 'Reference-free candidate freeze')
    for name, expected in freeze['files'].items():
        need(sha(safe_path(ROOT, name)) == expected, 'Frozen file identity ' + name)
    need(sha(INPUTS / 'solver-sequence.json') == freeze['sequence_sha256'], 'Frozen sequence identity')


def load_system(step, manifest_sha):
    folder = INPUTS / ('frame-' + str(step)) / 'solver-only'
    need(sha(folder / 'manifest.json') == manifest_sha, 'Bound solver manifest')
    manifest = read(folder / 'manifest.json')
    need(manifest['case_id'] == 'CHO105_' + str(step) and manifest['n'] == 105, 'Complete CHO frame identity')
    need(set(manifest['files']) == {'h32_csr.npz', 'solver-inputs.npz'}, 'Solver input allowlist')
    for name, expected in manifest['files'].items():
        need(sha(safe_path(folder, name)) == expected, 'Bound solver input')
    h = sparse.load_npz(folder / 'h32_csr.npz')
    with np.load(folder / 'solver-inputs.npz', allow_pickle=False) as z:
        need(set(z.files) == {'chi', 'B', 'w'}, 'No truth/history arrays supplied')
        values = {name: z[name].copy() for name in z.files}
    need(h.shape == (105, 105) and h.dtype == np.float32 and h.nnz == manifest['nnz'] and h.has_canonical_format and h.has_sorted_indices, 'Canonical full represented matrix')
    need(np.isfinite(h.data).all() and (h-h.T).nnz == 0 and np.all(h.diagonal() > 0), 'Finite symmetric positive-diagonal matrix')
    for value in values.values():
        need(value.dtype == np.float32 and value.shape == (105,) and np.isfinite(value).all(), 'FP32 solver vectors')
    bits(values['B'], np.divide(np.float32(1), h.diagonal(), dtype=np.float32), 'Exact FP32 reciprocal')
    bits(values['B'], values['w'], 'Original Jacobi w equals B')
    return h, values


def make_reference(h, chi):
    """KKT solve with independent fsum represented-equation checks."""
    n = h.shape[0]
    need(h.shape == (n, n) and h.dtype == chi.dtype == np.float32 and chi.shape == (n,), 'Explicit represented system')
    matrix = h.toarray().astype(np.float64)
    c = chi.astype(np.float64)
    kkt = np.empty((n+1, n+1), dtype=np.float64)
    kkt[:n, :n] = matrix; kkt[:n, n] = 1; kkt[n, :n] = 1; kkt[n, n] = 0
    guard()
    ref = np.linalg.solve(kkt, np.r_[-c, 0.0])
    guard()
    q = ref[:n].copy(); multiplier = ref[n:].copy()
    need(np.isfinite(ref).all(), 'Finite reference solution')
    gradient = np.array([math.fsum(float(matrix[i,j])*float(q[j]) for j in range(n)) + c[i] for i in range(n)])
    residual = gradient - math.fsum(gradient)/n
    projected_rhs = c - math.fsum(c)/n
    denominator = math.fsum(projected_rhs*projected_rhs)
    need(denominator > 0, 'Nonzero constrained RHS')
    eta = math.sqrt(math.fsum(residual*residual)/denominator)
    l1 = math.fsum(abs(x) for x in q)
    xi = abs(math.fsum(q))/l1 if l1 else 0.0
    kkt_inf = max(float(np.max(np.abs(gradient + multiplier[0]))), abs(math.fsum(q)))
    need(eta <= 1e-11 and xi <= 1e-11 and kkt_inf <= 1e-10, 'Reference residual/neutrality/KKT gates')
    return q, multiplier, dict(eta=eta, scaled_neutrality=xi, KKT_inf=kkt_inf)


def capture_binding(path, script_name, expected, limit, clean=False):
    """Authenticate adjacent receipts/logs and exact scoped Python argv."""
    path = Path(path).resolve(); base = path.parent
    intent = read(base/'intent.json'); process = read(base/'process.json'); result = read(path)
    need(path.name == 'result.json', 'Expected supervisor receipt name')
    need(intent.get('no_retry') is True and intent.get('known_terminated') is False, 'Single-launch supervisor intent')
    need(intent.get('scope') == 'single non-spawning child, no shell', 'Owned scoped child contract')
    need(float(intent['limit_seconds']) == limit, 'Exact active-child time limit')
    cwd = Path(intent['cwd']).resolve()
    need(cwd == ROOT.resolve(), 'Captured launch working directory is project root')
    command = intent['command']
    need(len(command) >= 3 and command[1] == '-B', 'Explicit no-bytecode Python child')
    need(Path(command[0]).resolve() == Path(sys.executable).resolve(), 'Same authenticated Python interpreter')
    def resolved(value):
        p = Path(value)
        return (cwd/p).resolve() if not p.is_absolute() else p.resolve()
    script = HERE/script_name
    need(resolved(command[2]) == script.resolve() and intent['script_sha256'] == sha(script), 'Actual launched reviewed script')
    arguments = command[3:]
    need(len(arguments) % 2 == 0, 'Explicit flag/value argument pairs')
    pairs = list(zip(arguments[::2],arguments[1::2]))
    need(len(pairs) == len(dict(pairs)) and set(dict(pairs)) == set(expected), 'Exact unique expected child arguments')
    actual = dict(pairs)
    for flag, value in expected.items():
        if isinstance(value, Path):
            need(resolved(actual[flag]) == value.resolve(), 'Bound launch path '+flag)
        else:
            need(actual[flag] == value, 'Bound launch scalar '+flag)
    need(isinstance(process['pid'],int) and process['pid']>0 and result['pid']==process['pid'], 'Owned process identity binds receipt')
    need(result.get('known_terminated') is True and result.get('returncode') is not None, 'Actual child known terminated')
    if clean:
        need(result['returncode']==0 and result.get('failure') is None and not result.get('timed_out'), 'Clean completed child required')
    need(0 <= float(result['wall_seconds']) <= limit+30, 'Whole supervisor envelope')
    times=[datetime.fromisoformat(d['started_utc'] if 'started_utc' in d else d['finished_utc']) for d in (intent,process,result)]
    need(all(t.tzinfo is not None for t in times) and times[0]<=times[1]<=times[2], 'Chronological launch/process/termination receipts')
    need(sha(base/'stdout.txt')==result['stdout_sha256'] and sha(base/'stderr.txt')==result['stderr_sha256'], 'Captured stdout/stderr identities')
    return result, {name:sha(base/name) for name in ('intent.json','process.json','result.json','stdout.txt','stderr.txt')}

def run(args):
    need(datetime.now(timezone.utc)+timedelta(seconds=240) <= SCIENCE_END, 'Complete reference envelope fits authorized science boundary')
    freeze = read(args.freeze)
    source_check(freeze)
    terminal_path = args.campaign / 'candidates-terminal.json'
    need(sha(terminal_path) == args.terminal_sha256, 'Caller-pinned durable candidate terminal')
    terminal = read(terminal_path); validate_terminal(terminal)
    capture, candidate_binding = capture_binding(args.candidate_capture,'candidate.py',
        {'--freeze':args.freeze,'--freeze-sha256':sha(args.freeze),'--output':args.campaign},1170)
    ci=read(args.campaign/'intent.json')
    need(ci['pid']==capture['pid'] and ci['freeze_sha256']==sha(args.freeze), 'Candidate self-intent binds actual terminated process and freeze')
    need(datetime.fromisoformat(terminal['finished_utc'])<=datetime.fromisoformat(capture['finished_utc'])<=datetime.now(timezone.utc), 'Reference access after terminal and process closure')
    need(terminal['freeze_sha256'] == sha(args.freeze), 'Terminal binds exact source/input freeze')
    seq = read(INPUTS / 'solver-sequence.json')
    need([f['step'] for f in seq['frames']] == list(STEPS), 'Chronological complete 16-frame input sequence')
    pins = {f['step']: f['manifest_sha256'] for f in seq['frames']}
    for item in terminal['frames']:
        result_path = safe_path(args.campaign, item['result_path'])
        need(sha(result_path) == item['result_sha256'], 'Durable candidate result hash')
        row = read(result_path)
        need((row['repeat'], row['arm'], row['step']) == (item['repeat'], item['arm'], item['step']), 'Candidate record identity')
        need(row['input_manifest_sha256'] == pins[row['step']], 'Candidate input identity')
        need(sha(safe_path(args.campaign, row['trace_path'])) == row['trace_sha256'], 'Durable trace identity before reference read')
        if row['factor_path'] is not None:
            need(sha(safe_path(args.campaign, row['factor_path'])) == row['factor_sha256'], 'Durable factor identity before reference read')
    need(not args.output.exists(), 'Fresh reference namespace')
    args.output.mkdir(parents=True, exist_ok=False)
    answer = dict(status='FAIL_POST_TERMINAL_CHO105_REFERENCES', terminal_sha256=args.terminal_sha256,
        freeze_sha256=sha(args.freeze), candidate_capture_sha256=sha(args.candidate_capture), candidate_capture_bindings=candidate_binding, frames={},
        reference_script_sha256=sha(Path(__file__)), source_charge_parsed=False,
        candidate_solver_executed=False, source_H64_references=False, native_execution=False,
        solver_reference_access_order='references only after candidate terminal, process closure and all saved evidence hashes',
        solve_calls=0, planned_solve_calls=16, equations='represented H32 promoted exactly to FP64; full KKT')
    try:
        for step in STEPS:
            guard(); h, values = load_system(step, pins[step])
            q, multiplier, quality = make_reference(h, values['chi']); answer['solve_calls'] += 1
            folder = args.output / ('frame-' + str(step)); folder.mkdir()
            path = folder / 'reference.npz'; packed(path, q_reference=q, multiplier=multiplier)
            row = dict(input_manifest_sha256=pins[step], reference_sha256=sha(path), quality=quality)
            answer['frames'][str(step)] = row
            if step == 0:
                need(sha(OLD_REFERENCE) == OLD_REFERENCE_SHA, 'Authenticated compatible preserved CHO frame0 reference')
                with np.load(OLD_REFERENCE, allow_pickle=False) as old:
                    bits(old['H32'], h.toarray(), 'Preserved reference exactly matches represented matrix')
                    bits(old['chi32'], values['chi'], 'Preserved reference matches chi')
                    bits(old['B32'], values['B'], 'Preserved reference matches reciprocal convention')
                    delta = float(np.max(np.abs(q-old['q_reference'])))
                    need(delta <= 1e-11, 'Fresh reference agrees with compatible preserved frame0 reference')
                row['preserved_frame0_reference_sha256'] = OLD_REFERENCE_SHA
                row['preserved_frame0_max_charge_difference'] = delta
        source_check(freeze)
        need(sha(terminal_path) == args.terminal_sha256, 'Candidate terminal unchanged through reference generation')
        need(answer['solve_calls'] == 16, 'Exactly one KKT solve per frame')
        answer['status'] = 'PASS_POST_TERMINAL_CHO105_REFERENCES'
    except BaseException as exc:
        answer.update(error=repr(exc), traceback=traceback.format_exc())
    answer['wall_seconds'] = time.perf_counter()-START
    answer['peak_sampled_rss_bytes'] = PEAK_RSS
    answer['finished_utc'] = datetime.now(timezone.utc).isoformat()
    with (args.output / 'result.json').open('x', encoding='utf-8') as stream:
        json.dump(answer, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({k:v for k,v in answer.items() if k != 'frames'}, allow_nan=False))
    return 0 if answer['status'].startswith('PASS_') else 2


def main():
    global START
    p = argparse.ArgumentParser()
    p.add_argument('--campaign', type=Path, default=HERE/'evidence-v1')
    p.add_argument('--freeze', type=Path, default=HERE/'FREEZE.json')
    p.add_argument('--candidate-capture', type=Path, required=True)
    p.add_argument('--terminal-sha256', required=True)
    p.add_argument('--output', type=Path, default=HERE/'reference-v1')
    args = p.parse_args(); START = time.perf_counter()
    for name in ('campaign','freeze','candidate_capture','output'):
        setattr(args,name,getattr(args,name).resolve())
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
